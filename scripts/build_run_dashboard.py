"""Build a self-contained HTML dashboard for comparing arms of Scenario Lab runs.

Reads every run under `<scenario>/runs/` (including runs in batch subfolders
such as `runs/batch-v1/`), groups them by arm (the scenario or variant file the
run was made from) and writes one HTML page with:

- arm comparison: per metric, every run as a thin line and each arm's mean as a
  thick one, plus end-of-run values per run;
- events: how often each event fired per arm, and in which turns;
- run drill-down: the run's overall story (its final historical summary), its
  metrics per turn, and per turn the events, a short summary, the Game Master's
  full narrative, each actor's actions and any statement changes;
- side-by-side: two runs turn by turn.

No LLM calls: the per-turn summary is the headline and opening paragraph of the
Game Master's `4-world-state.md`, which is written as a lede. Markdown is
rendered here at build time, so the page needs nothing but Chart.js (pinned,
from cdnjs). `runs/` and `dashboard.html` are gitignored; regenerate rather
than commit.

Unlike `build_dashboard.py` (the europe-2032 dashboard, built around one
actor's measure portfolio and start-time batches), this works for any
scenario with several actors, and finds arms from each run's `config.json`.

Usage:

    python scripts/build_run_dashboard.py scenarios/ai-futures-2027
    python scripts/build_run_dashboard.py scenarios/ai-futures-2027 --runs batch-v1 batch-geneva
    python scripts/build_run_dashboard.py scenarios/ai-futures-2027 --out /tmp/dash.html \\
        --metrics catastrophic_risk,international_coordination,northlight_automation

Runs with fewer turns than the scenario's `max_turns` (smoke tests, aborted
runs) are labelled and left out of arm means by default; the page has a toggle
to include them. A run that ended early on a termination condition counts as
complete.

Termination (e.g. a global catastrophe): when `scenario.yaml` has a
`termination` block, the page also shows, per arm, the cumulative share of runs
that have ended on it by each turn (denominator: all complete runs in the arm),
with a Wilson 95% interval at the end. Metric means then use every run: a run
that ended on termination carries its last values forward (drawn dotted, with
a marker where it ended), so the arm with more terminations is not judged on
its survivors alone; a toggle switches back to survivors-only means.

Hazard: the listed event whose description names the termination metric and
whose probability is a formula over metric ids (in ai-futures-2027,
`global_catastrophe_strikes`) gives each turn's implied probability of
termination from the metric values at the start of the turn. The page shows
it per run and turn, the implied chance of reaching the end without
termination, and per arm the expected cumulative share (sum of the hazards of
runs still at risk, divided by the arm's runs), to compare with the realized
share. `--hazard-event` picks the event, `--hazard-formula` overrides the
formula.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scenario_lab.loader import (  # noqa: E402
    get_time_period,
    load_actor,
    load_events,
    load_metrics,
    parse_termination,
)
from scenario_lab.validator import (  # noqa: E402
    eval_boolean_expression,
    eval_probability_formula,
)

TEMPLATE = Path(__file__).with_name("run-dashboard-template.html")

# Folders under runs/ that hold no runs.
SKIP_DIRS = {"batch-logs", "llm-io"}


# --------------------------------------------------------------------------
# Markdown: the small subset the run files use (headings, paragraphs, nested
# bullet lists, bold, italic, code, links).
# --------------------------------------------------------------------------

def inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
                  r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\*\w])\*(?![\s*])(.+?)(?<![\s*])\*(?![\*\w])", r"<em>\1</em>", text)
    text = re.sub(r"(?<!\w)_(?![\s_])(.+?)(?<![\s_])_(?!\w)", r"<em>\1</em>", text)
    return text


BULLET = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def markdown(text: str, shift: int = 2) -> str:
    """Render Markdown to HTML. Headings are shifted down `shift` levels so a
    file's `#` does not compete with the page's own headings."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out: list[str] = []
    para: list[str] = []
    # Stack of open lists: indent of each level.
    stack: list[int] = []

    def flush_para() -> None:
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    def close_lists(to: int = 0) -> None:
        while len(stack) > to:
            stack.pop()
            out.append("</li></ul>")

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush_para()
            continue
        if (h := HEADING.match(line)):
            flush_para()
            close_lists()
            level = min(6, len(h.group(1)) + shift)
            out.append(f"<h{level}>{inline(h.group(2))}</h{level}>")
            continue
        if re.fullmatch(r"\s*(?:-{3,}|\*{3,}|_{3,})\s*", line):
            flush_para()
            close_lists()
            out.append("<hr>")
            continue
        if (b := BULLET.match(line)):
            flush_para()
            indent = len(b.group(1).replace("\t", "    "))
            if not stack or indent > stack[-1]:
                out.append("<ul><li>")
                stack.append(indent)
            else:
                while len(stack) > 1 and indent < stack[-1]:
                    stack.pop()
                    out.append("</li></ul>")
                out.append("</li><li>")
            out.append(inline(b.group(2)))
            continue
        if stack and raw.startswith((" ", "\t")):
            # Continuation of a list item.
            out.append(" " + inline(line.strip()))
            continue
        close_lists()
        para.append(line.strip())
    flush_para()
    close_lists()
    return "".join(out)


def plain(text: str) -> str:
    """Markdown inline markup stripped, for short summaries shown as text."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_`]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


# --------------------------------------------------------------------------
# Turn files
# --------------------------------------------------------------------------

SENTENCE_END = re.compile(r"(?<=[.!?])[\"”’)]?\s+(?=[A-Z0-9\"“‘(])")
# A short standalone "Label: text" line or heading in the narrative, e.g.
# "Standing check: 0 of 3 safeguards ..." or "### Ceiling reached: none yet".
# These are the Game Master's explicit reasoning checks.
# The label is at most two words, so ordinary sentences with a colon are not
# mistaken for one.
CHECK_LINE = re.compile(r"^(?:#{1,6}\s*)?\**([A-Z][A-Za-z’'-]+(?: [A-Za-z’'-]+)?)\**:\**\s+(.+)$")


def split_world_state(text: str) -> dict[str, Any]:
    """Headline, short summary and reasoning-check lines from a world state.

    The Game Master writes each turn as a headline followed by a lede
    paragraph ("July-December 2027 was defined by ..."), so the headline plus
    the opening sentences is the turn's natural short summary.
    """
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    title = ""
    if blocks and (h := HEADING.match(blocks[0].split("\n")[0])):
        title = plain(h.group(2))
        rest = blocks[0].split("\n", 1)
        blocks = ([rest[1].strip()] if len(rest) > 1 and rest[1].strip() else []) + blocks[1:]

    checks: list[dict[str, str]] = []
    prose: list[str] = []
    for block in blocks:
        first = block.split("\n")[0].strip()
        if (m := CHECK_LINE.match(first)) and "\n" not in block.strip() and len(first) < 400:
            checks.append({"label": plain(m.group(1)), "text": plain(m.group(2))})
            continue
        if HEADING.match(first) or BULLET.match(first):
            continue
        prose.append(plain(block))

    sentences: list[str] = []
    for para in prose[:2]:
        for s in SENTENCE_END.split(para):
            if s.strip():
                sentences.append(s.strip())
            if len(sentences) >= 3:
                break
        # Only reach into the second paragraph if the first is very short.
        if len(sentences) >= 3 or len(" ".join(sentences).split()) >= 45:
            break
    # Three sentences, or two when three would no longer read at a glance.
    if len(" ".join(sentences[:3]).split()) > 75:
        sentences = sentences[:2]
    return {"title": title, "summary": " ".join(sentences[:3]), "checks": checks}


ACTION_HEADLINE = re.compile(r"^\s*(?:[-*]\s*)?(?:\d+[.)]\s*)?\*\*(?:\d+[.)]\s*)?(.+?)\*\*")


def action_headlines(text: str) -> list[str]:
    """One headline per action: the bold lead-in when the actor wrote one,
    otherwise the clause before the first colon, or the first sentence."""
    headlines = []
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if not block or HEADING.match(block.split("\n")[0]):
            continue
        for line in block.split("\n") if BULLET.match(block) else [block]:
            if (m := ACTION_HEADLINE.match(line)):
                headlines.append(plain(m.group(1)).rstrip(":.").strip())
                continue
            body = plain(BULLET.sub(r"\2", line))
            colon = body.find(":")
            if 0 < colon <= 140:
                head = body[:colon]
            else:
                head = SENTENCE_END.split(body)[0]
                if len(head) > 140:
                    head = head[:140].rsplit(" ", 1)[0] + " …"
            if head:
                headlines.append(head.rstrip(".").strip())
    return headlines


def read_actor(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    headlines = action_headlines(text)
    # The file is one "## Actions" section; the page already says whose actions they are.
    body = re.sub(r"\A\s*#{1,6}\s*Actions\s*\n", "", text, flags=re.I)
    entry: dict[str, Any] = {"headlines": headlines, "html": markdown(body)}
    statements = path.with_name(f"{path.stem}-statements.md")
    if statements.is_file():
        st = statements.read_text(encoding="utf-8")
        m = re.search(r"^##\s*Changes this turn\s*$(.*?)(?=^#{1,2}\s|\Z)", st, re.M | re.S | re.I)
        changes = m.group(1).strip() if m else ""
        if changes and not re.match(r"no statement changes", changes, re.I):
            entry["changes"] = markdown(changes)
    return entry


def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


# --------------------------------------------------------------------------
# Runs
# --------------------------------------------------------------------------

def find_runs(runs_root: Path, selected: list[str] | None) -> list[Path]:
    roots = [runs_root / s for s in selected] if selected else [runs_root]
    found: list[Path] = []
    for root in roots:
        if not root.is_dir():
            print(f"warning: {root} not found", file=sys.stderr)
            continue
        if (root / "config.json").is_file():
            found.append(root)
            continue
        for config in sorted(root.rglob("config.json")):
            run = config.parent
            if any(part in SKIP_DIRS for part in run.relative_to(runs_root).parts):
                continue
            if any(run.glob("turn-*")):
                found.append(run)
    return sorted(set(found))


def arm_of(config: dict[str, Any]) -> tuple[str, str]:
    """(arm id, label): the scenario or variant file the run was made from."""
    source = config.get("scenario_source") or ""
    stem = Path(source).stem if source else ""
    name = str(config.get("name", ""))
    if not stem or stem == "scenario":
        return "base", "Base scenario"
    label = name.split("—")[-1].strip() if "—" in name else stem
    return stem, label


class Catalogue:
    """Event names and descriptions, stored once for the whole page."""

    def __init__(self) -> None:
        self.events: dict[str, dict[str, Any]] = {}
        # Probability text of listed events, for the hazard formula.
        self.probability: dict[str, str] = {}

    def load(self, path: Path, source: str) -> None:
        if not path.is_file():
            return
        names = {}
        current = None
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                current = line[3:].strip()
            elif (m := re.match(r"\*\*ID:\*\*\s*`?([\w-]+)`?", line.strip())) and current:
                names[m.group(1)] = current
        for event in load_events(path):
            self.probability.setdefault(event.id, str(event.probability or ""))
            if event.id not in self.events:
                self.events[event.id] = {
                    "name": names.get(event.id, event.id),
                    "description": event.description,
                    "source": source,
                }

    def note_emergent(self, event: dict[str, Any]) -> None:
        eid = event["id"]
        if eid not in self.events:
            self.events[eid] = {
                "name": event.get("name") or eid.replace("_", " "),
                "description": event.get("description", ""),
                "source": "emergent",
            }


def termination_turn(turns: list[dict[str, Any]], summary: dict[str, Any],
                     conditions: list[Any]) -> tuple[int | None, str]:
    """(turn, condition id) of the run's termination, if it ended on one."""
    recorded = summary.get("termination")
    if isinstance(recorded, dict) and recorded.get("turn"):
        return int(recorded["turn"]), str(recorded.get("condition_id", ""))
    for t in turns:
        for c in conditions:
            try:
                if eval_boolean_expression(c.when, t["metrics"]):
                    return t["turn"], c.id
            except (ValueError, TypeError, NameError, ZeroDivisionError, SyntaxError):
                continue
    return None, ""


def hazard_path(turns: list[dict[str, Any]], start: dict[str, float], formula: str) -> list[float | None]:
    """Implied termination probability for each played turn, from the metric
    values at the start of that turn (the previous turn's end values)."""
    out: list[float | None] = []
    prev = dict(start)
    for t in turns:
        try:
            p = eval_probability_formula(formula, prev)
            out.append(max(0.0, min(1.0, p)))
        except (ValueError, TypeError, NameError, ZeroDivisionError, SyntaxError):
            out.append(None)
        prev = {**prev, **t["metrics"]}
    return out


def read_run(run_dir: Path, runs_root: Path, scenario_dir: Path, catalogue: Catalogue,
             start_date: str, time_scale: str, actor_ids: list[str],
             conditions: list[Any] | None = None) -> dict[str, Any] | None:
    config = read_json(run_dir / "config.json", {})
    turn_dirs = sorted(d for d in run_dir.glob("turn-*") if d.is_dir())
    if not turn_dirs:
        return None
    arm, arm_label = arm_of(config)

    # Events added by a variant patch are not in the scenario's events.md.
    for patch in config.get("patches") or []:
        if patch.get("resource") == "events":
            path = Path(patch.get("path", ""))
            if not path.is_absolute():
                path = scenario_dir / path
            if not path.is_file():
                path = scenario_dir / "variants" / path.name
            catalogue.load(path, arm)

    summary = read_json(run_dir / "summary.json", {}) or {}
    for event in summary.get("emerging_events") or []:
        if isinstance(event, dict) and event.get("id"):
            catalogue.note_emergent({**event, "emergent": True})

    turns = []
    for turn_dir in turn_dirs:
        m = re.match(r"turn-(\d+)$", turn_dir.name)
        if not m:
            continue
        n = int(m.group(1))
        metrics = read_json(turn_dir / "4-metrics.json")
        if not isinstance(metrics, dict):
            continue  # turn not finished
        described = {e["id"]: e for e in read_json(turn_dir / "1-events.json", []) or []
                     if isinstance(e, dict) and "id" in e}
        fired, emergent = [], []
        for ev in read_json(turn_dir / "1-event-evaluations.json", []) or []:
            if not isinstance(ev, dict) or not ev.get("triggered"):
                continue
            merged = {**described.get(ev["id"], {}), **ev}
            fired.append(ev["id"])
            if merged.get("emergent") or ev["id"] not in catalogue.events:
                catalogue.note_emergent(merged)
                emergent.append(ev["id"])

        world = turn_dir / "4-world-state.md"
        world_text = world.read_text(encoding="utf-8") if world.is_file() else ""
        lede = split_world_state(world_text)
        notepad = turn_dir / "5-notepad.md"
        hist = turn_dir / "6-historical-summary.md"

        actors: dict[str, Any] = {}
        actor_dir = turn_dir / "2-actors"
        ids = actor_ids or sorted(p.stem for p in actor_dir.glob("*.md")
                                  if not p.stem.endswith("-statements"))
        for actor in ids:
            entry = read_actor(actor_dir / f"{actor}.md")
            if entry:
                actors[actor] = entry

        try:
            period = get_time_period(start_date, n, time_scale) if start_date else ""
        except (ValueError, TypeError):
            period = ""
        turns.append({
            "turn": n,
            "period": period,
            "metrics": {k: v for k, v in metrics.items() if isinstance(v, (int, float))},
            "events": fired,
            "emergent": emergent,
            "title": lede["title"],
            "summary": lede["summary"],
            "checks": lede["checks"],
            "narrative": markdown(world_text),
            "notepad": markdown(notepad.read_text(encoding="utf-8")) if notepad.is_file() else "",
            "history": markdown(hist.read_text(encoding="utf-8")) if hist.is_file() else "",
            "actors": actors,
        })
    if not turns:
        return None
    turns.sort(key=lambda t: t["turn"])

    planned = int(config.get("max_turns") or 0)
    end_turn, end_condition = termination_turn(turns, summary, conditions or [])
    terminated = end_turn is not None or summary.get("status") in ("terminated",)
    partial = bool(planned) and len(turns) < planned and not terminated
    rel = run_dir.relative_to(runs_root)
    group = str(rel.parent) if str(rel.parent) != "." else ""
    note = ""
    if partial:
        note = (f"smoke test, {len(turns)} of {planned} turns" if not group
                else f"partial, {len(turns)} of {planned} turns")
    costs = read_json(run_dir / "costs.json", {}) or {}
    # The final turn's historical summary is the run's overall story; it is
    # already in the last turn, so the page reads it from there.
    return {
        "id": str(rel),
        "name": run_dir.name,
        "group": group,
        "arm": arm,
        "arm_label": arm_label,
        "seed": str(config.get("random_seed", "")),
        "planned_turns": planned,
        "partial": partial,
        "note": note,
        "terminated_turn": end_turn,
        "terminated_by": end_condition,
        "cost": costs.get("total_cost_usd"),
        "turns": turns,
    }


# --------------------------------------------------------------------------
# Scenario
# --------------------------------------------------------------------------

def scenario_info(scenario_dir: Path) -> dict[str, Any]:
    import yaml

    data = {}
    path = scenario_dir / "scenario.yaml"
    if path.is_file():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data


def metric_list(scenario_dir: Path, scenario: dict[str, Any], order: list[str] | None) -> list[dict[str, Any]]:
    metrics = load_metrics(scenario_dir / "metrics.md").metrics
    # Default order: metrics named in research questions first (in order of
    # first mention), then the rest in file order.
    preferred: list[str] = []
    for rq in scenario.get("research_questions") or []:
        for mid in (rq.get("metrics") or []) if isinstance(rq, dict) else []:
            if mid in metrics and mid not in preferred:
                preferred.append(mid)
    # 0/1 flags (e.g. a termination flag) read poorly as lines; put them last.
    is_flag = {mid: m.max_value - m.min_value <= 1 for mid, m in metrics.items()}
    preferred = [m for m in preferred if not is_flag[m]] + [m for m in preferred if is_flag[m]]
    if order:
        preferred = [m for m in order if m in metrics] + [m for m in preferred if m not in order]
    ids = preferred + [m for m in metrics if m not in preferred]
    shown = set(ids[: len(order) if order else 8])
    out = []
    for mid in ids:
        m = metrics[mid]
        out.append({
            "id": mid,
            "label": mid.replace("_", " "),
            "min": m.min_value,
            "max": m.max_value,
            "unit": m.unit,
            "start": m.value,
            "description": m.description,
            "show": mid in shown,
        })
    return out


def find_hazard(catalogue: Catalogue, conditions: list[Any], metric_ids: set[str],
                event_id: str | None, formula: str | None) -> dict[str, Any] | None:
    """The formula that turns metric values into a per-turn termination
    probability: from `--hazard-formula`, from `--hazard-event`, or from the
    one listed event whose description names a termination metric and whose
    probability is a formula over metric ids."""
    if formula:
        return {"event": event_id or "", "formula": formula, "source": "--hazard-formula"}
    term_metrics = {m for c in conditions for m in re.findall(r"[A-Za-z_]\w*", c.when) if m in metric_ids}
    candidates = [event_id] if event_id else [
        eid for eid, ev in catalogue.events.items()
        if ev["source"] != "emergent" and any(m in (ev.get("description") or "") for m in term_metrics)]
    for eid in candidates:
        text = catalogue.probability.get(eid or "", "")
        names = set(re.findall(r"[A-Za-z_]\w*", text))
        if text and names and names <= metric_ids | {"min", "max"}:
            return {"event": eid, "formula": text, "source": f"Probability of {eid} in events.md"}
    return None


def actor_names(scenario_dir: Path, ids: list[str]) -> dict[str, str]:
    names = {}
    for actor in ids:
        path = scenario_dir / "background" / "actors" / f"{actor}.md"
        try:
            names[actor] = load_actor(path, actor).name or actor
        except Exception:  # noqa: BLE001 - a display name is never worth failing over
            names[actor] = actor
    return names


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenario", type=Path, help="scenario directory")
    parser.add_argument("--runs", nargs="+", metavar="SUBPATH",
                        help="run folders or batch folders under runs/ to include (default: all)")
    parser.add_argument("--metrics", help="comma-separated metric ids to put first and show by default")
    parser.add_argument("--out", type=Path, help="output HTML (default: <scenario>/dashboard.html)")
    parser.add_argument("--title", help="page title")
    parser.add_argument("--hazard-event", help="event whose probability formula is the per-turn "
                        "termination hazard (default: detected from the termination metric)")
    parser.add_argument("--hazard-formula", help="per-turn termination probability as a formula over "
                        "metric ids, e.g. 'catastrophic_risk * catastrophic_risk / 40000'")
    args = parser.parse_args()

    scenario_dir: Path = args.scenario.resolve()
    runs_root = scenario_dir / "runs"
    scenario = scenario_info(scenario_dir)
    actor_ids = [a for a in scenario.get("actors") or [] if isinstance(a, str)]
    order = [m.strip() for m in args.metrics.split(",")] if args.metrics else None
    conditions = parse_termination(scenario.get("termination"))

    catalogue = Catalogue()
    catalogue.load(scenario_dir / "events.md", "base")

    runs = []
    for run_dir in find_runs(runs_root, args.runs):
        run = read_run(run_dir, runs_root, scenario_dir, catalogue,
                       str(scenario.get("start_date", "")), str(scenario.get("time_scale", "")),
                       actor_ids, conditions)
        if run:
            runs.append(run)
    if not runs:
        print("no runs found", file=sys.stderr)
        return 1

    # Runs made with an older metric set (renamed or rescaled metrics) get an
    # arm of their own, so arm means never mix runs from different metric sets.
    metric_defs = load_metrics(scenario_dir / "metrics.md").metrics
    current_ids = set(metric_defs)
    hazard = find_hazard(catalogue, conditions, current_ids, args.hazard_event, args.hazard_formula) \
        if conditions or args.hazard_formula else None
    if hazard:
        start = {mid: m.value for mid, m in metric_defs.items()}
        for run in runs:
            run["hazard"] = hazard_path(run["turns"], start, hazard["formula"])
    for run in runs:
        if not current_ids <= set(run["turns"][0]["metrics"]):
            run["arm"] += "-old-metrics"
            run["arm_label"] += " (older metric set)"

    arms: dict[str, dict[str, Any]] = {}
    for run in runs:
        arm = arms.setdefault(run["arm"], {"id": run["arm"], "label": run["arm_label"], "runs": 0})
        arm["runs"] += 1
    arm_list = sorted(arms.values(), key=lambda a: (a["id"] != "base", a["id"]))
    runs.sort(key=lambda r: ([a["id"] for a in arm_list].index(r["arm"]), r["partial"], r["id"]))

    all_actors = actor_ids or sorted({a for r in runs for t in r["turns"] for a in t["actors"]})
    payload = {
        "title": args.title or f"{scenario.get('name', scenario_dir.name)} – runs",
        "scenario": {
            "dir": scenario_dir.name,
            "name": scenario.get("name", scenario_dir.name),
            "description": scenario.get("description", ""),
            "time_scale": scenario.get("time_scale", ""),
            "start_date": str(scenario.get("start_date", "")),
        },
        "metrics": metric_list(scenario_dir, scenario, order),
        "events": catalogue.events,
        "actors": [{"id": a, "name": n} for a, n in actor_names(scenario_dir, all_actors).items()],
        "arms": arm_list,
        "runs": runs,
        "termination": [{"id": c.id, "when": c.when, "description": c.description} for c in conditions],
        "hazard": hazard,
    }

    out: Path = args.out or (scenario_dir / "dashboard.html")
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    # Keep the JSON from closing the script element it is embedded in.
    data = data.replace("</", "<\\/")
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__TITLE__", html.escape(payload["title"]))
    page = page.replace("/*__DATA__*/null", data)
    out.write_text(page, encoding="utf-8")

    print(f"{out}  ({out.stat().st_size / 1_000_000:.1f} MB)")
    print(f"{len(runs)} runs: " + ", ".join(
        f"{a['label']} {a['runs']}" for a in arm_list))
    partial = [r["id"] for r in runs if r["partial"]]
    if partial:
        print("partial (excluded from means by default): " + ", ".join(partial))
    if conditions:
        for a in arm_list:
            rs = [r for r in runs if r["arm"] == a["id"] and not r["partial"]]
            ended = [r for r in rs if r["terminated_turn"]]
            line = f"{a['label']}: {len(ended)}/{len(rs)} ended on termination"
            if hazard and rs:
                exp = sum(sum(h or 0 for h in r["hazard"]) for r in rs) / len(rs)
                line += f", expected share from hazard {exp:.2f}"
            print(line)
        print("hazard: " + (f"{hazard['formula']} ({hazard['source']})" if hazard else "none found"))
    emergent = [e for e, v in catalogue.events.items() if v["source"] == "emergent"]
    print(f"{len(catalogue.events)} events in catalogue, {len(emergent)} emergent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
