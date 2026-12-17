"""Tools for workshop leaders, scenario authors and administrators.

The facilitator server (``facilitator.py``) serves these through its JSON
API: the scenario inspector, events a facilitator adds to a live game,
undoing a turn and rewriting options, branching a game for a debrief, dry
runs, comparing a game with simulated batches, the game archive and batch
runs started from the browser.

Same rule as the rest of the web layer: orchestration only. Everything that
decides what happens in the world stays in prompts and in the engine; this
module moves files, reads results and calls existing engine functions.
"""

from __future__ import annotations

import json
import random
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from .live import (
    LiveError,
    completed_turns,
    find_live_runs,
    merge_events,
    newest_pending_turn,
    read_inject_queue,
    read_menus,
    regenerate_menus,
    rewrite_briefing,
    turn_numbers,
    write_inject_queue,
)
from .output import iter_run_dirs

META_FILENAME = "run-meta.json"
UNDONE_DIRNAME = "undone"
# Above this estimated cost a batch needs an explicit confirmation.
CONFIRM_COST_USD = 1.0

Log = Optional[Callable[[str], None]]


def _emit(log: Log, msg: str) -> None:
    if log is not None:
        log(msg)


# ---------------------------------------------------------------------------
# Paths: write actions stay inside the scenarios folder.
# ---------------------------------------------------------------------------


def within(root: Path, path: str | Path) -> Path:
    """The path, resolved, if it lies inside root; LiveError otherwise."""
    resolved = Path(path).resolve()
    base = Path(root).resolve()
    if resolved != base and base not in resolved.parents:
        raise LiveError(f"Not inside the scenarios folder: {path}")
    return resolved


def scenario_dir_of_run(run_dir: Path) -> Path:
    """The scenario directory a run belongs to (runs/ or runs/<subfolder>/)."""
    for parent in run_dir.parents:
        if parent.name == "runs":
            return parent.parent
    return run_dir.parent.parent


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# Run metadata: labels, archive flag, dry runs, branches (a sidecar file, so
# the engine's own records stay untouched).
# ---------------------------------------------------------------------------


def read_meta(run_dir: Path) -> dict[str, Any]:
    data = _read_json(Path(run_dir) / META_FILENAME)
    return data if isinstance(data, dict) else {}


def update_meta(run_dir: Path, **changes: Any) -> dict[str, Any]:
    """Merge changes into a run's metadata; a None value removes the key."""
    meta = read_meta(run_dir)
    for key, value in changes.items():
        if value is None:
            meta.pop(key, None)
        else:
            meta[key] = value
    path = Path(run_dir) / META_FILENAME
    if meta:
        _write_json(path, meta)
    elif path.exists():
        path.unlink()
    return meta


def set_run_meta(
    run_dir: str, label: Optional[str] = None, archived: Optional[bool] = None
) -> dict[str, Any]:
    """Set a game's label and archive flag (what the archive page edits)."""
    path = Path(run_dir)
    if not (path / "config.json").exists():
        raise LiveError(f"Not a run: {run_dir}")
    changes: dict[str, Any] = {}
    if label is not None:
        changes["label"] = label.strip() or None
    if archived is not None:
        changes["archived"] = True if archived else None
    return update_meta(path, **changes)


def run_cost(run_dir: Path) -> float:
    data = _read_json(Path(run_dir) / "costs.json")
    try:
        return float(data.get("total_cost_usd") or 0.0) if isinstance(data, dict) else 0.0
    except (TypeError, ValueError):
        return 0.0


def _stamp_of(name: str) -> str:
    m = re.search(r"(\d{8})-(\d{6})", name)
    if not m:
        return ""
    d, t = m.groups()
    return f"{d[:4]}-{d[4:6]}-{d[6:]} {t[:2]}:{t[2:4]}"


# ---------------------------------------------------------------------------
# Sync: a cheap fingerprint of a game, so a second window can follow it.
# ---------------------------------------------------------------------------

_STAMP_RUN_FILES = ("summary.json", "live-injects.json", META_FILENAME)
_STAMP_TURN_FILES = (
    "1-events.json", "4-metrics.json",
    "live/menu.json", "live/briefing.md", "live/event-texts.json", "live/outcome.md",
)


def game_stamp(run_dir: str) -> dict[str, str]:
    """A fingerprint that changes whenever the game changes on disk.

    Built from the modification times of the files a turn's view is drawn
    from, so it costs a few stat calls: the player view polls it to notice a
    turn resolved, an event added, options rewritten or a turn undone in
    another window or by the CLI.
    """
    import hashlib

    run = Path(run_dir)
    parts: list[str] = []

    def add(path: Path) -> None:
        try:
            parts.append(f"{path.name}:{path.stat().st_mtime_ns}")
        except OSError:
            parts.append(f"{path.name}:-")

    for name in _STAMP_RUN_FILES:
        add(run / name)
    for n in turn_numbers(run):
        parts.append(f"turn-{n}")
        for name in _STAMP_TURN_FILES:
            add(run / f"turn-{n:02d}" / name)
    return {"run_dir": str(run), "stamp": hashlib.sha1("|".join(parts).encode()).hexdigest()[:16]}


# ---------------------------------------------------------------------------
# Scenario inspector
# ---------------------------------------------------------------------------


def list_all_scenarios(root: Path) -> list[dict[str, Any]]:
    """Every scenario directory under root, live-ready or not."""
    import yaml

    found: list[dict[str, Any]] = []
    if not root.is_dir():
        return found
    for child in sorted(root.iterdir()):
        config_file = child / "scenario.yaml"
        if not child.is_dir() or not config_file.exists():
            continue
        try:
            config = yaml.safe_load(config_file.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            config = {}
        if not isinstance(config, dict):
            config = {}
        live_variants = 0
        if (child / "live").is_dir():
            for variant in (child / "live").glob("*.yaml"):
                try:
                    data = yaml.safe_load(variant.read_text(encoding="utf-8"))
                except (OSError, yaml.YAMLError):
                    continue
                if isinstance(data, dict) and "workshop" in data:
                    live_variants += 1
        found.append(
            {
                "id": str(child),
                "name": str(config.get("name") or child.name),
                "description": " ".join(str(config.get("description") or "").split()),
                "live": "workshop" in config or live_variants > 0,
            }
        )
    return found


def _variant_files(scenario_dir: Path, folder: str) -> list[dict[str, str]]:
    import yaml

    out = []
    directory = scenario_dir / folder
    if not directory.is_dir():
        return out
    for path in sorted(directory.glob("*.yaml")):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        comment = ""
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
            comment = " ".join(
                line.lstrip("# ").strip() for line in lines[:8] if line.startswith("#")
            )
        except OSError:
            pass
        out.append(
            {
                "path": str(path),
                "file": path.name,
                "name": str(data.get("name") or path.stem),
                "workshop": "workshop" in data,
                "note": comment[:400],
            }
        )
    return out


def inspect_scenario(scenario_path: str) -> dict[str, Any]:
    """Everything an author or workshop leader wants to see about a scenario.

    Built on ``describe_scenario`` (the CLI's ``describe``), plus readable
    names for metrics and events, the live and counterfactual variants,
    the research question, validation results and model warnings.
    """
    from .describe import describe_scenario
    from .loader import load_scenario
    from .validator import validate_scenario

    path = Path(scenario_path)
    try:
        overview = describe_scenario(path)
        scenario = load_scenario(path)
    except (FileNotFoundError, ValueError) as e:
        raise LiveError(f"Cannot load {path.name}: {e}")

    from .live import reached_reference

    metric_by_id = scenario.metrics.metrics
    for item in overview["metrics"]:
        metric = metric_by_id.get(item["id"])
        if metric is not None:
            item["name"] = metric.display_name
            item["reference"] = reached_reference(metric)
            item["reference_points"] = [
                {"value": value, "label": label}
                for value, label in sorted(metric.reference_points.items())
            ]
    event_by_id = {e.id: e for e in scenario.events}
    from .event_flavour import card_text

    for item in overview["events"]:
        event = event_by_id.get(item["id"])
        if event is not None:
            item["title"] = event.display_name
            item["card"] = card_text(event.description)
    for item in overview["actors"]:
        actor = scenario.actors.get(item["id"])
        item["description"] = getattr(actor, "short_description", "") if actor else ""

    validation = validate_scenario(path)
    from .facilitator import model_warnings

    research = ""
    rq = path / "research-question.md"
    if rq.exists():
        try:
            research = rq.read_text(encoding="utf-8")
        except OSError:
            research = ""

    runs = {"live": 0, "dry_runs": 0, "simulated": 0, "batches": 0}
    runs_dir = path / "runs"
    if runs_dir.is_dir():
        folders = set()
        for run in iter_run_dirs(runs_dir):
            if run.name.startswith("live-"):
                if read_meta(run).get("dry_run"):
                    runs["dry_runs"] += 1
                else:
                    runs["live"] += 1
            else:
                runs["simulated"] += 1
                if run.parent != runs_dir:
                    folders.add(run.parent.name)
        runs["batches"] = len(folders)

    overview.update(
        {
            "live_variants": _variant_files(path, "live"),
            "counterfactuals": _variant_files(path, "variants"),
            "research_question_md": research,
            "validation": {"errors": validation.errors, "warnings": validation.warnings},
            "model_warnings": model_warnings(str(path)),
            "run_counts": runs,
            "has_workshop": "workshop" in (_read_yaml_dict(path / "scenario.yaml")),
        }
    )
    return overview


def _read_yaml_dict(path: Path) -> dict[str, Any]:
    import yaml

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def estimate_target(target: str, turns: Optional[int] = None) -> dict[str, Any]:
    """Cost estimate of one simulated run of a scenario or variant.

    The CLI's ``estimate``. A live game adds one menu call per human team
    per turn and the news texts, which the estimate does not count.
    """
    from .estimator import CostEstimator
    from .loader import load_scenario

    try:
        scenario = load_scenario(Path(target))
    except (FileNotFoundError, ValueError) as e:
        raise LiveError(f"Cannot load {target}: {e}")
    n = int(turns or scenario.config.max_turns)
    try:
        estimate = CostEstimator(scenario).estimate_costs(n)
    except Exception as e:  # pricing lookups can fail offline
        raise LiveError(f"Could not estimate the cost: {e}")
    return {
        "target": target,
        "turns": n,
        "per_run_usd": round(float(estimate.get("total_cost_usd") or 0.0), 4),
        "per_turn_usd": round(float(estimate.get("per_turn_cost_usd") or 0.0), 4),
        "warning": str(estimate.get("warning") or ""),
    }


# ---------------------------------------------------------------------------
# Events a facilitator adds to a game
# ---------------------------------------------------------------------------


def _events_file(run_dir: Path, turn: int) -> Path:
    return run_dir / f"turn-{turn:02d}" / "1-events.json"


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:48] or "event"


def game_events(run_dir: str) -> dict[str, Any]:
    """The scenario's events, this turn's events and the queue of a live game."""
    from .actor_sampling import load_triggered_events
    from .event_flavour import card_text, describe_events
    from .live import open_live_state

    run = Path(run_dir)
    scenario, _ = open_live_state(run, 1)
    pending = newest_pending_turn(run)
    done = completed_turns(run) or 0
    happened: set[str] = set()
    for n in turn_numbers(run):
        for event in load_triggered_events(run, n, required=False) or []:
            if n != pending:
                happened.add(str(event.get("id")))
    current: list[dict[str, Any]] = []
    if pending is not None:
        triggered = load_triggered_events(run, pending, required=False) or []
        described = describe_events(scenario, triggered)
        for raw, item in zip(triggered, described):
            item["injected"] = bool(raw.get("injected"))
            current.append(item)
    queue = {
        turn: [
            {
                "id": e.get("id"),
                "title": e.get("title") or next(
                    (x.display_name for x in scenario.events if x.id == e.get("id")), e.get("id")
                ),
                "description": e.get("description") or "",
            }
            for e in events
        ]
        for turn, events in read_inject_queue(run).items()
    }
    return {
        "run_dir": str(run),
        "pending_turn": pending,
        "completed_turns": done,
        "max_turns": scenario.config.max_turns,
        "events": [
            {
                "id": e.id,
                "title": e.display_name,
                "card": card_text(e.description),
                "can_repeat": e.can_repeat,
                "happened": e.id in happened,
            }
            for e in scenario.events
        ],
        "current": current,
        "queue": queue,
    }


def _build_inject(
    scenario_events: list[Any], event_id: Optional[str], title: Optional[str], description: Optional[str]
) -> dict[str, Any]:
    if event_id:
        listed = next((e for e in scenario_events if e.id == event_id), None)
        if listed is None:
            raise LiveError(f"The scenario has no event '{event_id}'.")
        return {"id": event_id, "probability": 1.0, "injected": True}
    title = (title or "").strip()
    description = (description or "").strip()
    if not title or not description:
        raise LiveError("A new event needs a title and a description.")
    return {
        "id": "inject_" + _slug(title),
        "title": title,
        "description": description,
        "probability": 1.0,
        "injected": True,
    }


def add_event(
    run_dir: str,
    turn: int,
    event_id: Optional[str] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
    rewrite_options: bool = True,
    llm_client: Any = None,
    log: Log = None,
) -> dict[str, Any]:
    """Add a scenario event, or a new one, to a live game.

    The turn the teams are deciding on gets it at once: the event joins the
    turn's events, the news is written again and, unless ``rewrite_options``
    is off, the teams' options are written again so they can respond to it.
    A later turn gets it through the inject queue: it joins that turn's
    events when they are rolled.
    """
    from .live import open_live_state

    run = Path(run_dir)
    scenario, _ = open_live_state(run, 1)
    event = _build_inject(scenario.events, event_id, title, description)
    pending = newest_pending_turn(run)
    done = completed_turns(run) or 0
    if turn <= done:
        raise LiveError(f"Turn {turn} is already resolved.")
    if turn > scenario.config.max_turns:
        raise LiveError(f"The game has {scenario.config.max_turns} turns.")

    if turn == pending:
        path = _events_file(run, turn)
        events = _read_json(path) or []
        if any(str(e.get("id")) == event["id"] for e in events):
            raise LiveError("That event is already part of this turn.")
        _write_json(path, merge_events(events, [event]))
        _emit(log, "Event added to this turn.")
        _refresh_turn(run, turn, rewrite_options, llm_client, log)
        return {"run_dir": str(run), "turn": turn, "event": event, "queued": False}

    queue = read_inject_queue(run)
    entries = queue.setdefault(str(turn), [])
    if any(str(e.get("id")) == event["id"] for e in entries):
        raise LiveError("That event is already queued for that turn.")
    entries.append(event)
    write_inject_queue(run, queue)
    _emit(log, f"Event queued for turn {turn}.")
    return {"run_dir": str(run), "turn": turn, "event": event, "queued": True}


def remove_event(
    run_dir: str,
    turn: int,
    event_id: str,
    rewrite_options: bool = True,
    llm_client: Any = None,
    log: Log = None,
) -> dict[str, Any]:
    """Take back an event a facilitator added (queued or in the current turn)."""
    run = Path(run_dir)
    queue = read_inject_queue(run)
    entries = queue.get(str(turn), [])
    if any(str(e.get("id")) == event_id for e in entries):
        queue[str(turn)] = [e for e in entries if str(e.get("id")) != event_id]
        write_inject_queue(run, queue)
        return {"run_dir": str(run), "turn": turn, "removed": event_id, "queued": True}
    if turn != newest_pending_turn(run):
        raise LiveError("Only events of the current turn or queued events can be taken back.")
    path = _events_file(run, turn)
    events = _read_json(path) or []
    target = next((e for e in events if str(e.get("id")) == event_id), None)
    if target is None:
        raise LiveError(f"Turn {turn} has no event '{event_id}'.")
    if not target.get("injected"):
        raise LiveError("Only events added by the facilitator can be taken back.")
    _write_json(path, [e for e in events if e is not target])
    _emit(log, "Event taken back.")
    _refresh_turn(run, turn, rewrite_options, llm_client, log)
    return {"run_dir": str(run), "turn": turn, "removed": event_id, "queued": False}


def _refresh_turn(run: Path, turn: int, rewrite_options: bool, llm_client: Any, log: Log) -> None:
    """After a turn's events change: options (optional), sheets and news."""
    from .event_flavour import FLAVOUR_FILENAME, generate_event_texts

    if rewrite_options:
        _emit(log, f"Preparing turn {turn} menus again (waiting for the model)...")
        regenerate_menus(run, turn, llm_client=llm_client)
    else:
        rewrite_briefing(run, turn)
    texts = run / f"turn-{turn:02d}" / "live" / FLAVOUR_FILENAME
    if texts.exists():
        texts.unlink()
    try:
        _emit(log, "Writing the news for the briefing...")
        generate_event_texts(run, turn, llm_client=llm_client, log=log)
    except Exception as e:  # display only
        _emit(log, f"Could not write the news items ({e}).")


def rewrite_options(
    run_dir: str, turn: int, actors: Optional[list[str]] = None, llm_client: Any = None, log: Log = None
) -> dict[str, Any]:
    """Write a pending turn's options again, for all teams or some."""
    run = Path(run_dir)
    _emit(log, f"Preparing turn {turn} menus again (waiting for the model)...")
    menus = regenerate_menus(run, turn, actors=actors, llm_client=llm_client)
    return {"run_dir": str(run), "turn": turn, "actors": sorted(actors or menus)}


# ---------------------------------------------------------------------------
# Undo and branch
# ---------------------------------------------------------------------------

# What a turn holds before it is resolved: its events and the teams' menus.
_KEEP_IN_TURN = {"1-events.json", "1-event-evaluations.json", "live"}


def _strip_resolution(turn_dir: Path, backup: Optional[Path]) -> None:
    """Remove a turn's resolution, leaving the turn as it was before resolve."""
    for child in list(turn_dir.iterdir()):
        if child.name in _KEEP_IN_TURN:
            continue
        _move_or_delete(child, backup / child.name if backup else None)
    outcome = turn_dir / "live" / "outcome.md"
    if outcome.exists():
        _move_or_delete(outcome, backup / "live-outcome.md" if backup else None)


def _move_or_delete(path: Path, dest: Optional[Path]) -> None:
    if dest is not None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest))
    elif path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def _trim_summary(run: Path, keep_through: int) -> None:
    """Summary as it stood after turn ``keep_through`` (events of the next
    turn, which keeps its rolled events, stay in the log)."""
    path = run / "summary.json"
    summary = _read_json(path)
    if not isinstance(summary, dict):
        return
    history = [h for h in summary.get("history") or [] if isinstance(h, dict) and int(h.get("turn", 0)) <= keep_through]
    summary["history"] = history
    summary["total_turns"] = keep_through
    summary["final_metrics"] = history[-1]["metrics"] if history else {}
    log = summary.get("event_log")
    if isinstance(log, list):
        summary["event_log"] = [
            e for e in log if isinstance(e, dict) and int(e.get("turn", 0) or 0) <= keep_through + 1
        ]
        ids = {e.get("id") for e in summary["event_log"]}
        if isinstance(summary.get("occurred_events"), list):
            summary["occurred_events"] = [e for e in summary["occurred_events"] if e in ids]
    term = summary.get("termination")
    if isinstance(term, dict) and int(term.get("turn", 0) or 0) > keep_through:
        summary.pop("termination", None)
    phases = summary.get("phases")
    if isinstance(phases, dict):
        summary["phases"] = {k: v for k, v in phases.items() if str(k).isdigit() and int(k) <= keep_through}
    summary["status"] = "running"
    summary["last_updated"] = datetime.now().isoformat()
    _write_json(path, summary)


def undo_last_turn(run_dir: str, log: Log = None) -> dict[str, Any]:
    """Take back the last resolved turn of a live game.

    The turn goes back to waiting for picks, with the same events and
    options; the next turn's prepared menus (if any) are removed. Nothing is
    deleted: the removed files move to ``undone/<time>/`` inside the run.
    Events a facilitator had added to the removed next turn go back into the
    queue. Money spent stays in costs.json.
    """
    run = Path(run_dir)
    done = completed_turns(run) or 0
    if done < 1:
        raise LiveError("No turn has been resolved yet, so there is nothing to undo.")
    backup = run / UNDONE_DIRNAME / datetime.now().strftime("%Y%m%d-%H%M%S")
    queue = read_inject_queue(run)
    for n in turn_numbers(run):
        if n > done:
            turn_dir = run / f"turn-{n:02d}"
            injected = [e for e in (_read_json(turn_dir / "1-events.json") or []) if isinstance(e, dict) and e.get("injected")]
            if injected:
                queue[str(n)] = merge_events(queue.get(str(n), []), injected)
            _move_or_delete(turn_dir, backup / turn_dir.name)
    write_inject_queue(run, queue)
    turn_dir = run / f"turn-{done:02d}"
    _strip_resolution(turn_dir, backup / f"{turn_dir.name}-resolution")
    _trim_summary(run, done - 1)
    _emit(log, f"Turn {done} is open again.")
    return {"run_dir": str(run), "turn": done, "backup": str(backup)}


def branch_game(run_dir: str, turn: int, label: Optional[str] = None) -> dict[str, Any]:
    """A new live game that replays a game from the start of one turn.

    The copy keeps everything before ``turn`` and the turn's own events and
    options, so the room can choose differently and see where it leads. The
    original game is not touched.
    """
    run = Path(run_dir)
    done = completed_turns(run) or 0
    pending = newest_pending_turn(run)
    last = pending if pending is not None else done
    if turn < 1 or turn > last:
        raise LiveError(f"Choose a turn between 1 and {last}.")
    if not (run / f"turn-{turn:02d}" / "live" / "menu.json").exists():
        raise LiveError(f"Turn {turn} has no recorded options to replay.")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = run.parent / f"live-{stamp}"
    suffix = 1
    while dest.exists():
        dest = run.parent / f"live-{stamp}-{suffix:02d}"
        suffix += 1

    def _ignore(directory: str, names: list[str]) -> set[str]:
        if Path(directory) != run:
            return set()
        skip = {UNDONE_DIRNAME, META_FILENAME}
        for name in names:
            if name.startswith("turn-"):
                try:
                    if int(name.split("-")[1]) > turn:
                        skip.add(name)
                except (IndexError, ValueError):
                    continue
        return skip

    shutil.copytree(run, dest, ignore=_ignore)
    turn_dir = dest / f"turn-{turn:02d}"
    _strip_resolution(turn_dir, None)
    _trim_summary(dest, turn - 1)
    queue = {k: v for k, v in read_inject_queue(dest).items() if int(k) > turn}
    write_inject_queue(dest, queue)
    parent_meta = read_meta(run)
    update_meta(
        dest,
        label=label or (f"Replay of {parent_meta.get('label') or run.name} from turn {turn}"),
        branched_from={"run": run.name, "turn": turn},
    )
    return {"run_dir": str(dest), "turn": turn}


# ---------------------------------------------------------------------------
# Dry run: stand-in players pick options, the game plays to the end.
# ---------------------------------------------------------------------------


def dry_run(
    target: str,
    human_actors: list[str],
    max_options: int = 6,
    strategy: str = "direct",
    overrides: Optional[list[str]] = None,
    turns: Optional[int] = None,
    log: Log = None,
) -> dict[str, Any]:
    """Play a whole live game with stand-ins choosing a random option.

    Gives the real timing and cost of a game with this setup, and a full set
    of briefings, options and outcomes to read through before the workshop.
    The game is an ordinary live run, marked as a dry run.
    """
    from . import facilitator as fac

    llm_actors = fac.llm_actors_for(target, human_actors)
    timings: list[dict[str, Any]] = []
    t0 = time.monotonic()
    _emit(log, "Dry run: setting up the game...")
    first = fac.prepare_turn(
        target, turn=1, max_options=max_options, strategy=strategy,
        overrides=overrides, log=log, llm_actors=llm_actors,
    )
    run = Path(first["run_dir"])
    timings.append({"step": "Opening briefing and options", "turn": 1, "seconds": round(time.monotonic() - t0, 1)})
    update_meta(run, dry_run=True, label="Dry run")
    rng_seed = (_read_json(run / "config.json") or {}).get("random_seed") or 0
    limit = int(turns) if turns else None
    while True:
        pending = newest_pending_turn(run)
        if pending is None or (limit is not None and pending > limit):
            break
        menus = read_menus(run, pending)
        picks = {}
        for aid, menu in menus.items():
            rng = random.Random(f"{rng_seed}:{pending}:{aid}")
            picks[aid] = str(rng.choice(menu.options).index)
        _emit(log, f"Dry run: turn {pending}, stand-ins pick " + ", ".join(f"{a}={p}" for a, p in picks.items()))
        t1 = time.monotonic()
        fac.resolve_turn(str(run), pending, picks, log=log)
        timings.append({"step": "Resolve and next briefing", "turn": pending, "seconds": round(time.monotonic() - t1, 1)})
        update_meta(run, dry_run={"timings": timings, "picker": "random"})
    total = round(time.monotonic() - t0, 1)
    update_meta(run, dry_run={"timings": timings, "picker": "random", "total_seconds": total})
    return {
        "run_dir": str(run),
        "timings": timings,
        "total_seconds": total,
        "cost_usd": round(run_cost(run), 4),
        "turns": completed_turns(run) or 0,
    }


# ---------------------------------------------------------------------------
# Debrief: one game against the simulated runs of the same scenario.
# ---------------------------------------------------------------------------


def _quantile(sorted_vals: list[float], q: float) -> float:
    if not sorted_vals:
        return 0.0
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def _simulated_runs(scenario_dir: Path) -> list[Path]:
    runs_dir = scenario_dir / "runs"
    out = []
    for run in iter_run_dirs(runs_dir):
        if not run.name.startswith("run-"):
            continue
        summary = _read_json(run / "summary.json")
        if isinstance(summary, dict) and (summary.get("history") or []):
            out.append(run)
    return out


def _group_of(run: Path, scenario_dir: Path) -> str:
    return run.parent.name if run.parent != scenario_dir / "runs" else "(no folder)"


def _version_of(config: dict[str, Any], scenario_dir: Path) -> str:
    """A run's scenario version, relative to the scenario directory.

    ``scenario.yaml`` for the base, ``variants/<file>`` for a counterfactual,
    ``live/<file>`` for a live variant. Falls back to the file name when the
    recorded path lies elsewhere (a run moved between machines).
    """
    source = str(config.get("scenario_source") or "")
    if not source:
        return "scenario.yaml"
    path = Path(source)
    if path.is_dir():
        return "scenario.yaml"
    try:
        return str(path.resolve().relative_to(scenario_dir.resolve()))
    except (ValueError, OSError):
        return path.name


def _base_version(version: str, scenario_dir: Path) -> str:
    """The version a live variant plays: its ``base:``, else itself.

    A live variant changes only wording and pacing for the room, so the
    simulated runs worth comparing with are those of the version it builds on.
    """
    if not version.startswith("live/"):
        return version
    data = _read_yaml_dict(scenario_dir / version)
    base = data.get("base")
    if not isinstance(base, str):
        return "scenario.yaml"
    try:
        return str((scenario_dir / version).parent.joinpath(base).resolve().relative_to(scenario_dir.resolve()))
    except (ValueError, OSError):
        return "scenario.yaml"


def _actor_model(config: dict[str, Any]) -> str:
    llm = config.get("llm")
    return str(llm.get("actors") or "") if isinstance(llm, dict) else ""


def _version_label(version: str, scenario_dir: Path) -> str:
    if version == "scenario.yaml":
        return "base scenario"
    name = _read_yaml_dict(scenario_dir / version).get("name")
    return f"{name} ({Path(version).name})" if name else version


def comparison_sets(scenario_dir: Path) -> list[dict[str, Any]]:
    """Simulated runs grouped by folder and scenario version.

    One folder can hold several arms (``batch-v6`` holds base and Geneva
    runs), so the folder alone is not a comparable set.
    """
    groups: dict[str, dict[str, Any]] = {}
    for run in _simulated_runs(scenario_dir):
        config = _read_json(run / "config.json") or {}
        version = _version_of(config, scenario_dir)
        folder = _group_of(run, scenario_dir)
        # Runs with --force-event/--suppress-event are their own arm: never
        # part of the default comparison, even on the game's own variant.
        forced = bool(config.get("event_overrides"))
        key = f"{folder}|{version}" + ("|forced" if forced else "")
        label = f"{folder} · {_version_label(version, scenario_dir)}" + (" · forced events" if forced else "")
        entry = groups.setdefault(
            key,
            {"id": key, "folder": folder, "version": version, "forced": forced,
             "label": label, "runs": 0, "_runs": []},
        )
        entry["runs"] += 1
        entry["_runs"].append((run, _actor_model(config)))
    return [groups[k] for k in sorted(groups)]


def debrief(run_dir: str, batch: Optional[str] = None) -> dict[str, Any]:
    """Compare a live game with simulated runs of its scenario.

    For every measure: the game's path and the spread of the simulated runs
    turn by turn (10th–90th and 25th–75th percentiles, median), and where
    the game ends among them. For every event: how often it happened in the
    simulated runs and whether it happened in the game.

    ``batch`` picks the runs: empty for those of the same version as the
    game (a live variant counts as its base) played with the same actor
    model, ``"all"`` for every simulated run, or a set id from ``sets``
    (``<folder>|<version>``).
    """
    from .ensemble import _read_triggered_events_by_turn
    from .facilitator import metric_history

    run = Path(run_dir)
    scenario_dir = scenario_dir_of_run(run)
    history = metric_history(run_dir)
    game_turns = len(history["metrics"][0]["values"]) - 1 if history["metrics"] else 0
    groups = comparison_sets(scenario_dir)
    game_config = _read_json(run / "config.json") or {}
    game_version = _base_version(_version_of(game_config, scenario_dir), scenario_dir)
    game_model = _actor_model(game_config)
    matching = [
        r for g in groups if g["version"] == game_version and not g["forced"]
        for r, model in g["_runs"] if model == game_model
    ]
    if batch == "all":
        sims = [r for g in groups for r, _ in g["_runs"]]
    elif batch:
        sims = [r for g in groups if g["id"] == batch for r, _ in g["_runs"]]
    else:
        sims = matching
    sets = [{k: v for k, v in g.items() if k != "_runs"} for g in groups]
    total = sum(g["runs"] for g in groups)
    match_label = f"Same variant and model as this game ({_version_label(game_version, scenario_dir)}, {game_model.split(':')[-1] or 'default model'})"

    per_run: list[dict[int, dict[str, float]]] = []
    terminations = 0
    for sim in sims:
        summary = _read_json(sim / "summary.json") or {}
        by_turn = {}
        for entry in summary.get("history") or []:
            if isinstance(entry, dict) and isinstance(entry.get("metrics"), dict):
                by_turn[int(entry.get("turn", 0))] = entry["metrics"]
        per_run.append(by_turn)
        term = summary.get("termination")
        if isinstance(term, dict) and int(term.get("turn", 0) or 0) <= max(game_turns, 1):
            terminations += 1

    metrics_out = []
    for metric in history["metrics"]:
        mid = metric["id"]
        bands = []
        for t in range(0, game_turns + 1):
            if t == 0:
                vals = [metric["values"][0]] * len(per_run)
            else:
                vals = []
                for by_turn in per_run:
                    raw = by_turn.get(t, {}).get(mid)
                    try:
                        vals.append(float(raw))
                    except (TypeError, ValueError):
                        continue
            vals.sort()
            bands.append(
                {
                    "turn": t,
                    "n": len(vals),
                    "p10": _quantile(vals, 0.1),
                    "p25": _quantile(vals, 0.25),
                    "p50": _quantile(vals, 0.5),
                    "p75": _quantile(vals, 0.75),
                    "p90": _quantile(vals, 0.9),
                }
                if vals
                else {"turn": t, "n": 0}
            )
        final_vals = sorted(
            float(by_turn[game_turns][mid])
            for by_turn in per_run
            if game_turns in by_turn and isinstance(by_turn[game_turns].get(mid), (int, float))
        )
        game_value = metric["values"][-1]
        below = sum(1 for v in final_vals if v < game_value)
        equal = sum(1 for v in final_vals if v == game_value)
        percentile = round(100 * (below + equal / 2) / len(final_vals)) if final_vals else None
        metrics_out.append(
            {
                "id": mid,
                "name": metric["name"],
                "unit": metric["unit"],
                "min": metric["min"],
                "max": metric["max"],
                "game": metric["values"],
                "bands": bands,
                "final": {"value": game_value, "percentile": percentile, "n": len(final_vals)},
            }
        )

    # Events: share of simulated runs where each happened within the game's
    # span, and the game's own events turn by turn.
    from .event_flavour import describe_events
    from .live import open_live_state

    scenario, _ = open_live_state(run, 1)
    game_by_turn = {t: ids for t, ids in _read_triggered_events_by_turn(run).items() if t <= game_turns}
    game_events = set().union(*game_by_turn.values()) if game_by_turn else set()
    counts: dict[str, int] = {}
    same_turn: dict[tuple[int, str], int] = {}
    reached: dict[int, int] = {}
    for sim in sims:
        seen = set()
        for t, ids in _read_triggered_events_by_turn(sim).items():
            if t <= game_turns:
                seen |= ids
                reached[t] = reached.get(t, 0) + 1
                for eid in ids:
                    same_turn[(t, eid)] = same_turn.get((t, eid), 0) + 1
        for eid in seen:
            counts[eid] = counts.get(eid, 0) + 1
    titles = {e.id: e.display_name for e in scenario.events}
    events_out = sorted(
        (
            {
                "id": eid,
                "title": titles.get(eid, eid),
                "share": round(counts.get(eid, 0) / len(sims), 3) if sims else None,
                "in_game": eid in game_events,
            }
            for eid in (set(counts) | game_events)
            # Emergent and facilitator-written events are unique to their run.
            if not eid.startswith(("emergent_", "inject_"))
        ),
        key=lambda e: (-(e["share"] or 0), e["title"]),
    )
    from .actor_sampling import load_triggered_events

    timeline = []
    for t in sorted(game_by_turn):
        raw = load_triggered_events(run, t, required=False) or []
        for item, described in zip(raw, describe_events(scenario, raw)):
            eid = described["id"]
            listed = not eid.startswith(("emergent_", "inject_"))
            kind = "injected" if item.get("injected") else ("listed" if listed else "emergent")
            timeline.append(
                {
                    "turn": t,
                    "id": eid,
                    "title": described["title"],
                    "kind": kind,
                    "forced": bool(item.get("forced")),
                    "share": round(counts.get(eid, 0) / len(sims), 3) if sims and listed else None,
                    "share_same_turn": (
                        round(same_turn.get((t, eid), 0) / reached[t], 3) if listed and reached.get(t) else None
                    ),
                }
            )
    game_summary = _read_json(run / "summary.json") or {}
    return {
        "run_dir": str(run),
        "turns": game_turns,
        "sets": sets,
        "batch": batch or "",
        "matching": {"label": match_label, "runs": len(matching)},
        "total_runs": total,
        "runs": len(sims),
        "metrics": metrics_out,
        "events": events_out,
        "timeline": timeline,
        "terminations": {
            "simulated": terminations,
            "game": bool(isinstance(game_summary, dict) and game_summary.get("termination")),
        },
    }


# ---------------------------------------------------------------------------
# Archive: every game and batch of a scenario.
# ---------------------------------------------------------------------------


def archive_listing(scenario_path: str) -> dict[str, Any]:
    """Live games (with dry runs and replays) and batch folders of a scenario."""
    from .facilitator import _run_end_state

    scenario_dir = Path(scenario_path)
    games = []
    for live in find_live_runs(scenario_dir):
        meta = read_meta(live.run_dir)
        games.append(
            {
                "run_dir": str(live.run_dir),
                "name": live.run_dir.name,
                "started": _stamp_of(live.run_dir.name),
                "completed_turns": live.completed_turns,
                "pending_turn": live.pending_turn,
                "label": meta.get("label") or "",
                "archived": bool(meta.get("archived")),
                "dry_run": bool(meta.get("dry_run")),
                "branched_from": meta.get("branched_from"),
                "cost_usd": round(run_cost(live.run_dir), 4),
                **_run_end_state(live.run_dir, live.completed_turns),
            }
        )
    games.sort(key=lambda g: g["name"], reverse=True)
    return {"scenario": str(scenario_dir), "games": games, "batches": list_batches(scenario_dir)}


# ---------------------------------------------------------------------------
# Batches started from the browser
# ---------------------------------------------------------------------------

_BATCH_PROCS: dict[str, dict[str, Any]] = {}
_BATCH_LOCK = threading.Lock()
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,60}$")


def list_batches(scenario_dir: Path) -> list[dict[str, Any]]:
    """Simulated runs grouped by runs/ subfolder, with progress and cost."""
    runs_dir = scenario_dir / "runs"
    groups: dict[str, dict[str, Any]] = {}
    for run in iter_run_dirs(runs_dir):
        if not run.name.startswith("run-"):
            continue
        group = _group_of(run, scenario_dir)
        entry = groups.setdefault(
            group, {"id": group, "runs": 0, "completed": 0, "cost_usd": 0.0, "started": "", "latest": ""}
        )
        entry["runs"] += 1
        summary = _read_json(run / "summary.json")
        if isinstance(summary, dict) and summary.get("status") == "completed":
            entry["completed"] += 1
        entry["cost_usd"] += run_cost(run)
        stamp = _stamp_of(run.name)
        if stamp and (not entry["started"] or stamp < entry["started"]):
            entry["started"] = stamp
        if stamp > entry["latest"]:
            entry["latest"] = stamp
    with _BATCH_LOCK:
        procs = [dict(p) for p in _BATCH_PROCS.values() if Path(p["scenario"]) == scenario_dir]
    for proc in procs:
        entry = groups.setdefault(
            proc["subdir"], {"id": proc["subdir"], "runs": 0, "completed": 0, "cost_usd": 0.0, "started": "", "latest": ""}
        )
        entry["job"] = _proc_status(proc)
    for entry in groups.values():
        entry["cost_usd"] = round(entry["cost_usd"], 4)
        dash = runs_dir / entry["id"] / "dashboard.html"
        entry["dashboard"] = str(dash) if dash.exists() else ""
    return sorted(groups.values(), key=lambda g: g["latest"] or g["started"], reverse=True)


def _proc_status(proc: dict[str, Any]) -> dict[str, Any]:
    p = proc["popen"]
    code = p.poll()
    tail: list[str] = []
    try:
        text = Path(proc["log"]).read_text(encoding="utf-8", errors="replace")
        text = _ANSI.sub("", text).replace("\r", "\n")
        tail = [line.rstrip() for line in text.splitlines() if line.strip()][-6:]
    except OSError:
        pass
    return {
        "id": proc["id"],
        "repeat": proc["repeat"],
        "running": code is None,
        "exit_code": code,
        "stopped": proc.get("stopped", False),
        "log": proc["log"],
        "tail": tail,
    }


def start_batch(
    target: str,
    repeat: int,
    name: str,
    turns: Optional[int] = None,
    concurrency: int = 4,
    confirm: bool = False,
) -> dict[str, Any]:
    """Start ``batch-run`` in the background, after a cost check.

    Above $1 in estimated cost the batch starts only with ``confirm``; the
    estimate comes back so the page can show it first.
    """
    if repeat < 1 or repeat > 500:
        raise LiveError("Number of runs must be between 1 and 500.")
    name = name.strip()
    if not name.startswith("batch-"):
        name = "batch-" + name
    if not _SAFE_NAME.match(name):
        raise LiveError("Use letters, digits, dots, dashes and underscores in the batch name.")
    from .cli import resolve_output_base

    scenario_dir = resolve_output_base(Path(target))
    with _BATCH_LOCK:
        for proc in _BATCH_PROCS.values():
            if proc["subdir"] == name and Path(proc["scenario"]) == scenario_dir and proc["popen"].poll() is None:
                raise LiveError(f"{name} is already running.")
    estimate = estimate_target(target, turns)
    total = round(estimate["per_run_usd"] * repeat, 2)
    if total > CONFIRM_COST_USD and not confirm:
        return {"needs_confirm": True, "estimate_usd": total, "per_run_usd": estimate["per_run_usd"]}
    log_dir = scenario_dir / "runs" / "batch-logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"web-{name}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.log"
    command = [
        sys.executable, "-u", "-m", "scenario_lab.cli", "batch-run", str(target),
        "--repeat", str(repeat), "--output-subdir", name,
        "--max-concurrency", str(max(1, min(int(concurrency), 16))),
    ]
    if turns:
        command.extend(["--turns", str(int(turns))])
    project_root = Path(__file__).resolve().parent.parent
    handle = open(log_path, "w", encoding="utf-8")
    popen = subprocess.Popen(command, cwd=str(project_root), stdout=handle, stderr=subprocess.STDOUT)
    handle.close()
    batch_id = f"{name}@{popen.pid}"
    with _BATCH_LOCK:
        _BATCH_PROCS[batch_id] = {
            "id": batch_id, "popen": popen, "scenario": str(scenario_dir), "subdir": name,
            "repeat": repeat, "log": str(log_path), "started": time.time(),
        }
    return {"id": batch_id, "subdir": name, "estimate_usd": total, "log": str(log_path)}


def stop_batch(batch_id: str) -> dict[str, Any]:
    """Stop a batch started from the browser. Finished runs stay; others
    stop where they are and can be resumed with ``batch-resume``."""
    with _BATCH_LOCK:
        proc = _BATCH_PROCS.get(batch_id)
    if proc is None:
        raise LiveError("Unknown batch.")
    if proc["popen"].poll() is None:
        proc["popen"].terminate()
        proc["stopped"] = True
    return _proc_status(proc)
