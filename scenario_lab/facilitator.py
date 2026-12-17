"""Web UI for live games (stdlib only, no new dependencies).

Runs a small localhost server so nobody has to touch the terminal. The page
it serves (``player_page.PLAYER_HTML``) covers the whole game: pick a
scenario and the actors humans play, read the briefing, choose or combine
options, resolve, read the outcome, and print briefings, team sheets and
outcomes for a room.

Thin layer only: every game action delegates to ``live.py`` (``run_menu_turn``,
``run_resolve_turn``, ``read_menus`` …), so a game played in the browser
produces exactly the same artifacts as the CLI flow and the two stay
interoperable on the same run directories. No rule logic lives here.

Usage:
    python -m scenario_lab.facilitator [--port 8000] [--scenarios scenarios]
"""

from __future__ import annotations

import argparse
import itertools
import json
import random
import re
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable, Optional

from .actor_sampling import is_run_dir
from .live import (
    LiveError,
    completed_turns,
    find_live_runs,
    find_live_scenarios,
    is_game_over,
    newest_pending_turn,
    open_live_state,
    pending_live_turns,
    read_menus,
    reached_reference,
    read_outcome,
    read_run_seed,
    resolve_pick,
    run_menu_turn,
    run_resolve_turn,
    turn_numbers,
)

# Test seam, mirroring the ``llm_client`` parameters on the CLI handlers: a
# real server leaves this None (routers are built from scenario config) while
# tests point it at a fake client to avoid network calls.
LLM_CLIENT: Any = None


# ---------------------------------------------------------------------------
# Pure helpers (no HTTP): game inspection and actions, unit-testable directly.
# ---------------------------------------------------------------------------


def scenarios_root(explicit: Optional[Path] = None) -> Path:
    """Directory holding scenario directories (default: ./scenarios)."""
    return Path(explicit) if explicit is not None else Path.cwd() / "scenarios"


def list_scenarios(root: Optional[Path] = None) -> list[dict[str, str]]:
    """Live-ready scenarios: id is the directory path, name is display text."""
    found = find_live_scenarios(scenarios_root(root))
    return [{"id": str(s.path), "name": s.name} for s in found]


def list_runs(scenario_path: str) -> list[dict[str, Any]]:
    """Existing live games for a scenario, newest first; archived ones left out."""
    from .admin import read_meta

    runs = find_live_runs(Path(scenario_path))
    out = []
    for r in runs:
        meta = read_meta(r.run_dir)
        if meta.get("archived"):
            continue
        out.append(
            {
                "run_dir": str(r.run_dir),
                "name": r.run_dir.name,
                "label": str(meta.get("label") or ""),
                "dry_run": bool(meta.get("dry_run")),
                "completed_turns": r.completed_turns,
                "pending_turn": r.pending_turn,
                **_run_end_state(r.run_dir, r.completed_turns),
            }
        )
    return out


def _run_end_state(run_dir: Path, done: Optional[int]) -> dict[str, Any]:
    """Whether a live game is over, read from its own files (no scenario load).

    Over means every turn is played or the run ended early on a termination
    condition (such as a global catastrophe); "ended_early" tells them apart.
    """
    try:
        config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
        max_turns = int(config.get("max_turns") or 0)
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        max_turns = 0
    try:
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        summary = {}
    ended_early = bool(isinstance(summary, dict) and summary.get("termination"))
    finished = ended_early or (bool(max_turns) and (done or 0) >= max_turns)
    return {"max_turns": max_turns or None, "finished": finished, "ended_early": ended_early}


def game_state(run_dir: str) -> dict[str, Any]:
    """Everything the frontend needs to render a game: actors and turn flags."""
    run_path = Path(run_dir)
    scenario, _ = open_live_state(run_path, 1)
    pending = pending_live_turns(run_path)
    turns = []
    for n in turn_numbers(run_path):
        turn_dir = run_path / f"turn-{n:02d}"
        resolved = (turn_dir / "2-actors").is_dir() and (turn_dir / "4-metrics.json").exists()
        turns.append(
            {
                "turn": n,
                "has_menus": (turn_dir / "live" / "menu.json").exists(),
                "resolved": resolved,
            }
        )
    return {
        "run_dir": str(run_path),
        "name": run_path.name,
        "scenario_name": scenario.config.name,
        "max_turns": scenario.config.max_turns,
        "actors": [{"id": aid, "name": a.name} for aid, a in scenario.actors.items()],
        "turns": turns,
        "pending_turn": newest_pending_turn(run_path),
        "completed_turns": completed_turns(run_path),
        "finished": is_game_over(run_path, scenario.config.max_turns),
        "human_actors": _human_actors(run_path),
        "periods": _turn_periods(scenario, scenario.config.max_turns),
        "turn_unit": turn_unit(str(scenario.config.time_scale or "")),
        "actor_actions": scenario.config.workshop.actor_actions,
        "meta": _meta(run_path),
    }


def _meta(run_path: Path) -> dict[str, Any]:
    from .admin import read_meta

    return read_meta(run_path)


def turn_unit(time_scale: str) -> str:
    """What one turn is called in the player view: "half year", "year", "turn"."""
    m = re.match(r"\s*(\d+)\s*(day|week|month|year)s?\b", time_scale.lower())
    if not m:
        return "turn"
    n, unit = int(m.group(1)), m.group(2)
    if unit == "month":
        named = {1: "month", 3: "quarter", 6: "half year", 12: "year"}
        if n in named:
            return named[n]
    if n == 1:
        return unit
    return f"{n} {unit}s"


def _human_actors(run_path: Path) -> list[str]:
    """Actor ids played by humans: those with a menu in the newest menu turn."""
    for n in sorted(turn_numbers(run_path), reverse=True):
        try:
            return list(read_menus(run_path, n))
        except LiveError:
            continue
    return []


def _turn_periods(scenario: Any, max_turns: int) -> dict[str, str]:
    """Readable time period per turn number (0 is the starting point)."""
    from .loader import get_time_period

    start = str(scenario.config.start_date or "")
    scale = str(scenario.config.time_scale or "")
    periods: dict[str, str] = {}
    for n in range(0, max_turns + 1):
        try:
            periods[str(n)] = get_time_period(start, n, scale)
        except Exception:
            periods[str(n)] = f"Turn {n}"
    return periods


def turn_payload(run_dir: str, turn: int) -> dict[str, Any]:
    """Briefing markdown, structured menus, and (once resolved) the outcome."""
    run_path = Path(run_dir)
    turn_dir = run_path / f"turn-{turn:02d}"
    briefing_path = turn_dir / "live" / "briefing.md"
    briefing = briefing_path.read_text(encoding="utf-8") if briefing_path.exists() else ""
    try:
        menus = read_menus(run_path, turn)
    except LiveError:
        menus = None
    resolved = (turn_dir / "2-actors").is_dir() and (turn_dir / "4-metrics.json").exists()
    return {
        "run_dir": str(run_path),
        "turn": turn,
        "briefing_md": briefing,
        "resolved": resolved,
        "outcome_md": read_outcome(run_path, turn) if resolved else "",
        "moves": turn_moves(run_path, turn, list(menus or {})) if resolved else {},
        "events": turn_events(run_path, turn),
        "needs_translation": turn == 1 and _needs_translation(run_path),
        "menus": (
            {
                aid: {
                    "actor_id": m.actor_id,
                    "actor_name": m.actor_name,
                    "options": [
                        {"index": o.index, "title": o.title, "text": o.text}
                        for o in m.options
                    ],
                }
                for aid, m in menus.items()
            }
            if menus is not None
            else None
        ),
    }


_BOLD_HEADLINE = re.compile(r"^\*\*(.+?)\*\*:?\s*(.*)$", re.DOTALL)
_LIST_MARK = re.compile(r"^(?:[-*]|\d+[.)])\s+")
_ACTION_PREFIX = re.compile(r"^(?:(?:action|move)\s*\d+\s*[:.\-–]\s*|\d+[.)]\s+)", re.IGNORECASE)
_FIRST_SENTENCE = re.compile(r"^(.{20,160}?[.;:])\s+(.*)$", re.DOTALL)


def parse_actions(text: str) -> list[dict[str, str]]:
    """Headline and text of each action in an actor's turn document.

    Human picks are written as ``### Title`` followed by the option text.
    Model-played actors write ``**Title:** text`` per action, numbered or
    bulleted lists, or plain paragraphs; a plain paragraph's first sentence
    becomes its headline.
    """
    body = text.split("## Actions", 1)[1] if "## Actions" in text else text
    body = re.split(r"\n## ", body, maxsplit=1)[0]
    actions: list[dict[str, str]] = []
    in_section = False  # under a "### Title": every paragraph belongs to it
    for para in re.split(r"\n\s*\n", body):
        para = " ".join(line.strip() for line in para.strip().splitlines())
        if not para:
            continue
        if para.startswith("### "):
            actions.append({"title": para[4:].strip(), "text": ""})
            in_section = True
            continue
        if in_section:
            actions[-1]["text"] = (actions[-1]["text"] + " " + para).strip()
            continue
        para = _LIST_MARK.sub("", para)
        if (bold := _BOLD_HEADLINE.match(para)):
            title, rest = bold.group(1).strip().rstrip(":"), bold.group(2).strip()
        elif (first := _FIRST_SENTENCE.match(para)):
            title, rest = first.group(1).rstrip(".;:"), first.group(2).strip()
        elif len(para) > 120:
            cut = para[:110].rsplit(" ", 1)[0]
            title, rest = cut.rstrip(",;:") + " …", "… " + para[len(cut):].strip()
        else:
            title, rest = para, ""
        actions.append({"title": _ACTION_PREFIX.sub("", title).strip(), "text": rest})
    return actions


def turn_moves(run_path: Path, turn: int, human_ids: list[str]) -> dict[str, Any]:
    """What every actor did in a resolved turn, human-played ones flagged."""
    actors_dir = run_path / f"turn-{turn:02d}" / "2-actors"
    moves: dict[str, Any] = {}
    if not actors_dir.is_dir():
        return moves
    for path in sorted(actors_dir.glob("*.md")):
        if path.stem.endswith("-statements"):
            continue
        try:
            actions = parse_actions(path.read_text(encoding="utf-8"))
        except OSError:
            continue
        moves[path.stem] = {"human": path.stem in human_ids, "actions": actions}
    return moves


def _needs_translation(run_path: Path) -> bool:
    from .opening_translation import needs_translation

    try:
        return needs_translation(run_path)
    except Exception:
        return False


def turn_events(run_path: Path, turn: int) -> list[dict[str, Any]]:
    """The turn's events: card title, general description, in-world text."""
    from .actor_sampling import load_triggered_events
    from .event_flavour import describe_events, read_event_texts

    try:
        triggered = load_triggered_events(run_path, turn, required=False) or []
    except ValueError:
        return []
    if not triggered:
        return []
    scenario, _ = open_live_state(run_path, 1)
    texts = read_event_texts(run_path, turn)
    events = describe_events(scenario, triggered)
    for event in events:
        item = texts.get(event["id"], {})
        event["headline"] = item.get("headline", "")
        event["text"] = item.get("text", "")
    return events


def write_event_texts(run_dir: str, turn: int, log: Optional[Callable[[str], None]] = None) -> dict[str, Any]:
    """Generate a turn's display texts; never raises on model errors.

    The in-world event texts, and for turn 1 of a game played in another
    language the translated opening briefing.
    """
    from .event_flavour import generate_event_texts
    from .opening_translation import translate_opening

    if turn == 1:
        try:
            translate_opening(Path(run_dir), llm_client=LLM_CLIENT, log=log)
        except Exception as e:  # display-only: the original opening stays
            if log is not None:
                log(f"Could not translate the opening briefing ({e}).")
    try:
        texts = generate_event_texts(Path(run_dir), turn, llm_client=LLM_CLIENT, log=log)
    except Exception as e:  # display-only: fall back to the general descriptions
        if log is not None:
            log(f"Could not write the news items ({e}); showing the event cards as they are.")
        texts = {}
    return {"run_dir": run_dir, "turn": turn, "count": len(texts)}


def validate_picks(run_dir: str, turn: int, picks: dict[str, str]) -> dict[str, str]:
    """Check picks against the recorded menus; raises LiveError with a reason."""
    menus = read_menus(Path(run_dir), turn)
    actor_ids = list(menus)
    unknown = sorted(set(picks) - set(actor_ids))
    if unknown:
        raise LiveError(
            f"Unknown actor(s): {', '.join(unknown)} "
            f"(this run has: {', '.join(actor_ids)})"
        )
    missing = [aid for aid in actor_ids if aid not in picks or not str(picks[aid]).strip()]
    if missing:
        raise LiveError(f"Missing picks for: {', '.join(missing)}.")
    cleaned: dict[str, str] = {}
    for aid in actor_ids:
        # A move that names options by number gets their texts attached, so
        # "3 and 6, combined" reaches the Game Master with content.
        spec = expand_option_refs(str(picks[aid]).strip(), menus[aid])
        resolve_pick(spec, menus[aid])  # raises on out-of-range / multi-pick
        cleaned[aid] = spec
    return cleaned


def prepare_turn(
    target: str,
    turn: Optional[int] = None,
    max_options: int = 6,
    strategy: str = "direct",
    samples: int = 4,
    seed: Optional[int] = None,
    model: Optional[str] = None,
    overrides: Optional[list[str]] = None,
    log: Optional[Callable[[str], None]] = None,
    llm_actors: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Prepare one turn's menus; creates a new live game for a scenario target.

    Mirrors ``run_live_menu_command`` without the terminal interaction.
    Returns {"run_dir": ..., "turn": ...}.
    """
    from .cli import apply_config_overrides, apply_model_override
    from .live import mark_live_run
    from .output import OutputManager

    from .cli import resolve_output_base

    target_path = Path(target)
    if not target_path.exists():
        raise LiveError(f"Target does not exist: {target}")
    if is_run_dir(target_path) and turn is None:
        last = completed_turns(target_path)
        if last is None:
            raise LiveError(f"Cannot read completed turns in {target_path.name}.")
        if newest_pending_turn(target_path) is not None:
            raise LiveError(
                f"Turn {newest_pending_turn(target_path)} menus are already prepared – "
                "collect picks and resolve instead."
            )
        turn = last + 1
    if turn is None:
        turn = 1
    if max_options < 1:
        raise LiveError(f"max_options must be at least 1, got {max_options}")

    def emit(msg: str) -> None:
        if log is not None:
            log(msg)

    try:
        scenario, run_dir = open_live_state(target_path, turn)
    except (FileNotFoundError, ValueError) as e:
        raise LiveError(str(e))
    if scenario.config.requires_initial_state and scenario.initial_state is None:
        raise LiveError("This scenario declares requires_initial_state.")
    if turn > scenario.config.max_turns:
        raise LiveError(
            f"{scenario.config.name} plays {scenario.config.max_turns} turns – "
            f"turn {turn} does not exist. The game is over."
        )
    if model:
        apply_model_override(scenario.config.llm, model)
    apply_config_overrides(scenario, overrides)

    if run_dir is None:
        if seed is not None:
            scenario.config.random_seed = seed
        elif scenario.config.random_seed is None:
            scenario.config.random_seed = random.getrandbits(64)
        output_manager = OutputManager(scenario, resolve_output_base(target_path))
        run_dir = output_manager.start_run(prefix="live-")
        mark_live_run(run_dir)
        emit(f"New live game: {run_dir.name}")
    else:
        seed_from_run = read_run_seed(run_dir)
        if seed_from_run is not None:
            scenario.config.random_seed = seed_from_run
        output_manager = OutputManager(scenario, run_dir.parent.parent)
        output_manager.run_dir = run_dir

    emit(f"Generating menus for turn {turn} (waiting for the model)...")
    menus = run_menu_turn(
        scenario,
        output_manager,
        run_dir,
        turn,
        max_options=max_options,
        strategy=strategy,
        samples=samples,
        llm_client=LLM_CLIENT,
        config_overrides=overrides,
        llm_actors=llm_actors,
    )
    for menu in menus.values():
        emit(f"  {menu.actor_name}: {len(menu.options)} options")
    write_event_texts(str(run_dir), turn, log=emit)
    return {"run_dir": str(run_dir), "turn": turn}


_REF_ONLY = re.compile(
    r"^(?:options?|nr|no|#|\d+|and|or|plus|with|both|together|combined|combine|"
    r"the|of|[\s,.&+/;:()\-–])*$",
    re.IGNORECASE,
)
_REF_AFTER_WORD = re.compile(r"\boptions?\s+((?:\d+\s*(?:,|and|&|\+|or|/)?\s*)+)", re.IGNORECASE)


def expand_option_refs(spec: str, menu: Any) -> str:
    """Add the full text of menu options a free-text move refers to by number.

    Players type things like "3 and 6, combined" or "option 2 plus a public
    statement". The Game Master never sees the menu, so such a move arrives
    without content; this appends the options' titles and texts. A move made
    only of numbers and joining words counts all its numbers; otherwise only
    numbers after "option(s)" count. Out-of-range numbers are ignored.
    """
    text = spec.strip()
    if not text or text.isdigit():
        return spec
    if _REF_ONLY.match(text):
        numbers = re.findall(r"\d+", text)
    else:
        numbers = [n for group in _REF_AFTER_WORD.findall(text) for n in re.findall(r"\d+", group)]
    by_index = {o.index: o for o in menu.options}
    refs = []
    for n in numbers:
        i = int(n)
        if i in by_index and i not in refs and by_index[i].text.strip() not in text:
            refs.append(i)
    if not refs:
        return spec
    listed = "\n".join(f"- Option {i}, {by_index[i].title}: {by_index[i].text}" for i in refs)
    return f"{text}\n\nThe menu options this move refers to:\n\n{listed}"


def resolve_turn(
    run_dir: str,
    turn: int,
    picks: dict[str, str],
    model: Optional[str] = None,
    log: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Resolve a turn from validated picks; returns the post-resolve game state."""
    cleaned = validate_picks(run_dir, turn, picks)

    def emit(msg: str) -> None:
        if log is not None:
            log(msg)

    result = run_resolve_turn(
        Path(run_dir),
        turn,
        cleaned,
        interactive=False,
        model_override=model,
        llm_client=LLM_CLIENT,
    )
    emit(f"Turn {result.turn} resolved.")
    next_turn = newest_pending_turn(Path(run_dir))
    if next_turn is not None and next_turn > turn:
        write_event_texts(run_dir, next_turn, log=emit)
    state = game_state(run_dir)
    return {
        "run_dir": str(Path(run_dir)),
        "turn": result.turn,
        "time_period": result.time_period,
        "events": [e.get("id", "?") for e in result.triggered_events],
        "game": state,
    }


def model_warnings(scenario_path: str) -> list[str]:
    """Non-blocking model hygiene warnings for a scenario (info banner only)."""
    from .loader import load_scenario
    from .model_audit import collect_model_hygiene_warnings

    try:
        scenario = load_scenario(Path(scenario_path))
    except (FileNotFoundError, ValueError):
        return []
    llm_config = getattr(scenario.config, "llm", None)
    if llm_config is None:
        return []
    warnings: list[str] = []
    try:
        from .describe import _route_str
        from .keys import missing_key_warning

        routes = [
            _route_str(getattr(llm_config, task))
            for task in ("events", "actors", "rules", "metrics", "summary", "referee")
            if getattr(llm_config, task, None) is not None
        ]
        missing = missing_key_warning(routes)
        if missing:
            warnings.append(missing)
    except Exception:
        pass
    try:
        return warnings + [str(w) for w in collect_model_hygiene_warnings(llm_config)]
    except Exception:
        return warnings


# ---------------------------------------------------------------------------
# Player view helpers: scenario and variant choice, actors, metric history.
# ---------------------------------------------------------------------------


def _read_yaml(path: Path) -> Optional[dict[str, Any]]:
    import yaml

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    return data if isinstance(data, dict) else None


def list_play_scenarios(root: Optional[Path] = None) -> list[dict[str, Any]]:
    """Scenarios playable live, each with its playable targets.

    A target is the scenario itself when its scenario.yaml has a
    ``workshop:`` block, plus every variant under ``live/`` that has one.
    Scenarios without any such target are left out. Existing live games are
    listed per scenario directory, since games started from a variant are
    stored under the scenario's own runs/.
    """
    base = scenarios_root(root)
    found: list[dict[str, Any]] = []
    if not base.is_dir():
        return found
    for child in sorted(base.iterdir()):
        config = _read_yaml(child / "scenario.yaml") if child.is_dir() else None
        if config is None:
            continue
        targets = []
        if "workshop" in config:
            targets.append({"path": str(child), "label": "Base scenario"})
        live_dir = child / "live"
        if live_dir.is_dir():
            for variant in sorted(live_dir.glob("*.yaml")):
                data = _read_yaml(variant)
                if data is not None and "workshop" in data:
                    label = str(data.get("name") or variant.stem)
                    targets.append({"path": str(variant), "label": label})
        if not targets:
            continue
        found.append(
            {
                "id": str(child),
                "name": str(config.get("name") or child.name),
                "description": " ".join(str(config.get("description") or "").split()),
                "targets": targets,
            }
        )
    return found


def target_info(target: str) -> dict[str, Any]:
    """What the setup screen shows for a scenario or variant: frame and actors."""
    from .loader import load_scenario

    try:
        scenario = load_scenario(Path(target))
    except (FileNotFoundError, ValueError) as e:
        raise LiveError(f"Cannot load {target}: {e}")
    return {
        "target": target,
        "name": scenario.config.name,
        "description": " ".join(str(scenario.config.description or "").split()),
        "start_date": str(scenario.config.start_date or ""),
        "time_scale": str(scenario.config.time_scale or ""),
        "max_turns": scenario.config.max_turns,
        "actors": [
            {"id": aid, "name": a.name, "description": a.short_description}
            for aid, a in scenario.actors.items()
        ],
    }


def llm_actors_for(target: str, human_actors: list[str]) -> list[str]:
    """The actors the model plays, given the ones humans play; validates both."""
    actor_ids = [a["id"] for a in target_info(target)["actors"]]
    humans = [str(h) for h in human_actors]
    unknown = sorted(set(humans) - set(actor_ids))
    if unknown:
        raise LiveError(f"Unknown actor(s): {', '.join(unknown)}.")
    if not humans:
        raise LiveError("Choose at least one actor for a human player.")
    return [aid for aid in actor_ids if aid not in humans]


def metric_history(run_dir: str) -> dict[str, Any]:
    """Each metric's value at the start and after every resolved turn."""
    run_path = Path(run_dir)
    opening, _ = open_live_state(run_path, 1)
    metrics = opening.metrics.metrics
    series = {mid: [float(m.value)] for mid, m in metrics.items()}
    for n in turn_numbers(run_path):
        path = run_path / f"turn-{n:02d}" / "4-metrics.json"
        if not path.exists():
            break
        try:
            values = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            break
        for mid, points in series.items():
            raw = values.get(mid, points[-1]) if isinstance(values, dict) else points[-1]
            try:
                points.append(float(raw))
            except (TypeError, ValueError):
                points.append(points[-1])
    out = []
    for mid, metric in metrics.items():
        metric.value = series[mid][-1]
        out.append(
            {
                "id": mid,
                "name": metric.display_name,
                "unit": metric.unit,
                "min": metric.min_value,
                "max": metric.max_value,
                "values": series[mid],
                "reference": reached_reference(metric),
            }
        )
    return {"run_dir": str(run_path), "metrics": out, "events": game_event_log(run_path)}


def game_event_log(run_path: Path) -> list[dict[str, Any]]:
    """Every event of the game's resolved turns, in order, with its turn.

    Catalogue events, emergent developments the Game Master introduced and
    events a facilitator added, each marked by kind; card text as on the
    briefing's event cards, news headline where one was written.
    """
    from .actor_sampling import load_triggered_events

    done = completed_turns(run_path) or 0
    log: list[dict[str, Any]] = []
    for n in turn_numbers(run_path):
        if n > done:
            continue
        try:
            raw = load_triggered_events(run_path, n, required=False) or []
        except ValueError:
            continue
        described = turn_events(run_path, n)
        for item, event in zip(raw, described):
            kind = "injected" if item.get("injected") else ("emergent" if event.get("emergent") else "listed")
            log.append(
                {
                    "turn": n,
                    "id": event["id"],
                    "title": event["title"],
                    "kind": kind,
                    "card": event.get("card", ""),
                    "headline": event.get("headline", ""),
                }
            )
    return log


# ---------------------------------------------------------------------------
# Background jobs: LLM calls take minutes, so POSTs return a job id to poll.
# ---------------------------------------------------------------------------

_JOB_SEQ = itertools.count(1)
_JOBS: dict[str, dict[str, Any]] = {}
_JOBS_LOCK = threading.Lock()
# One action per run directory at a time: guards double-submit during slow calls.
_RUN_LOCKS: dict[str, threading.Lock] = {}
_RUN_LOCKS_GUARD = threading.Lock()


def _run_lock(key: str) -> threading.Lock:
    with _RUN_LOCKS_GUARD:
        lock = _RUN_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _RUN_LOCKS[key] = lock
        return lock


class _JobStdout:
    """Copies what the engine prints during a job into that job's log.

    The engine reports progress with print() – which actor is deciding, which
    Game Master step is running – from the job's thread and from worker
    threads it starts, so lines go to the most recently started running job.
    Everything is still written to the real stdout as before.
    """

    def __init__(self, real: Any) -> None:
        self.real = real
        self._buffer = ""
        self._lock = threading.Lock()

    def write(self, text: str) -> int:
        self.real.write(text)
        with self._lock:
            self._buffer += text
            *lines, self._buffer = self._buffer.split("\n")
        for line in lines:
            line = line.strip()
            if line:
                _append_to_active_job(line)
        return len(text)

    def flush(self) -> None:
        self.real.flush()

    def __getattr__(self, name: str) -> Any:
        return getattr(self.real, name)


_ACTIVE_JOBS: list[str] = []


def _append_to_active_job(line: str) -> None:
    with _JOBS_LOCK:
        if _ACTIVE_JOBS:
            job = _JOBS.get(_ACTIVE_JOBS[-1])
            if job is not None and job["log"][-1:] != [line]:
                job["log"].append(line)


def _install_stdout_capture() -> None:
    if not isinstance(sys.stdout, _JobStdout):
        sys.stdout = _JobStdout(sys.stdout)


def submit_job(kind: str, fn: Callable[[], dict[str, Any]]) -> str:
    """Run fn in a background thread; the frontend polls /api/job?id=."""
    job_id = f"job-{next(_JOB_SEQ)}"
    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "id": job_id,
            "kind": kind,
            "status": "running",
            "log": ["Started."],
            "result": None,
            "error": None,
        }

    def append(msg: str) -> None:
        with _JOBS_LOCK:
            _JOBS[job_id]["log"].append(msg)

    def work() -> None:
        with _JOBS_LOCK:
            _ACTIVE_JOBS.append(job_id)
        try:
            result = fn(append)
            with _JOBS_LOCK:
                _JOBS[job_id]["result"] = result
                _JOBS[job_id]["log"].append("Done.")
                _JOBS[job_id]["status"] = "done"
        except LiveError as e:
            with _JOBS_LOCK:
                _JOBS[job_id]["error"] = str(e)
                _JOBS[job_id]["status"] = "error"
        except Exception as e:  # never leave the UI polling forever
            with _JOBS_LOCK:
                _JOBS[job_id]["error"] = f"Unexpected error: {e}"
                _JOBS[job_id]["status"] = "error"
        finally:
            with _JOBS_LOCK:
                if job_id in _ACTIVE_JOBS:
                    _ACTIVE_JOBS.remove(job_id)

    threading.Thread(target=work, daemon=True).start()
    return job_id


def get_job(job_id: str) -> Optional[dict[str, Any]]:
    """Current job snapshot (copies the log so polling cannot race the worker)."""
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return None
        return {
            "id": job["id"],
            "kind": job["kind"],
            "status": job["status"],
            "log": list(job["log"]),
            "result": job["result"],
            "error": job["error"],
        }


# ---------------------------------------------------------------------------
# HTTP layer: JSON API plus the single-page frontend. Localhost only.
# ---------------------------------------------------------------------------


class FacilitatorHandler(BaseHTTPRequestHandler):
    """Routes. GET / serves the page; /api/* is JSON (see api_dispatch)."""

    server_version = "ScenarioLabFacilitator/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        pass  # keep the facilitator's terminal quiet; job logs live in the UI

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, page: str) -> None:
        body = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}
        return data if isinstance(data, dict) else {}

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        arg = lambda k: query.get(k, [None])[0]  # noqa: E731
        try:
            if parsed.path in ("/", "/play"):
                from .player_page import PLAYER_HTML

                self._send_html(PLAYER_HTML)
            elif parsed.path == "/api/play/scenarios":
                root = self.server.scenarios_dir  # type: ignore[attr-defined]
                self._send_json({"scenarios": list_play_scenarios(root)})
            elif parsed.path == "/api/target":
                self._send_json(target_info(self._path(arg("path"), "path")))
            elif parsed.path == "/api/history":
                self._send_json(metric_history(self._path(arg("run"), "run")))
            elif parsed.path == "/api/scenarios":
                root = self.server.scenarios_dir  # type: ignore[attr-defined]
                self._send_json({"scenarios": list_scenarios(root)})
            elif parsed.path == "/api/runs":
                self._send_json({"runs": list_runs(self._path(arg("scenario"), "scenario"))})
            elif parsed.path == "/api/game":
                self._send_json(game_state(self._path(arg("run"), "run")))
            elif parsed.path == "/api/turn":
                run = self._path(arg("run"), "run")
                turn_raw = _require(arg("turn"), "turn")
                self._send_json(turn_payload(run, int(turn_raw)))
            elif parsed.path == "/api/job":
                job = get_job(_require(arg("id"), "id"))
                if job is None:
                    self._send_json({"error": "Unknown job id."}, status=404)
                else:
                    self._send_json(job)
            elif parsed.path in ("/admin", "/admin/"):
                from .admin_page import ADMIN_HTML

                self._send_html(ADMIN_HTML)
            elif parsed.path.startswith("/api/admin/") or parsed.path in ADMIN_GET:
                self._send_json(self._admin_get(parsed.path, arg))
            elif parsed.path == "/api/hygiene":
                self._send_json(
                    {"warnings": model_warnings(self._path(arg("scenario"), "scenario"))}
                )
            else:
                self._send_json({"error": "Not found."}, status=404)
        except LiveError as e:
            self._send_json({"error": str(e)}, status=400)
        except (FileNotFoundError, ValueError) as e:
            self._send_json({"error": f"Cannot load: {e}"}, status=400)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        body = self._read_json()
        try:
            if parsed.path == "/api/prepare":
                target = self._path(body.get("target"), "target")
                params = {
                    "target": target,
                    "turn": body.get("turn"),
                    "max_options": int(body.get("max_options") or 6),
                    "strategy": str(body.get("strategy") or "direct"),
                    "samples": int(body.get("samples") or 4),
                    "seed": body.get("seed"),
                    "model": body.get("model") or None,
                    "overrides": body.get("overrides") or None,
                }
                humans = body.get("human_actors")
                if humans is not None:
                    if not isinstance(humans, list):
                        self._send_json({"error": "'human_actors' must be a list."}, status=400)
                        return
                    try:
                        params["llm_actors"] = llm_actors_for(target, humans)
                    except LiveError as e:
                        self._send_json({"error": str(e)}, status=400)
                        return
                lock_key = f"prepare:{target}"
                job_id = submit_job("prepare", lambda log: _locked(lock_key, log, params))
                self._send_json({"job": job_id})
            elif parsed.path == "/api/event-texts":
                run = body.get("run")
                turn = body.get("turn")
                if not run or turn is None:
                    self._send_json({"error": "Missing 'run' or 'turn'."}, status=400)
                    return
                r, t = self._path(str(run), "run"), int(turn)
                job_id = submit_job("event-texts", lambda log: write_event_texts(r, t, log=log))
                self._send_json({"job": job_id})
            elif parsed.path == "/api/resolve":
                run = body.get("run")
                turn = body.get("turn")
                picks = body.get("picks")
                if not run or turn is None or not isinstance(picks, dict):
                    self._send_json(
                        {"error": "Missing 'run', 'turn', or 'picks'."}, status=400
                    )
                    return
                run = self._path(str(run), "run")
                try:
                    validate_picks(run, int(turn), {k: str(v) for k, v in picks.items()})
                except LiveError as e:
                    self._send_json({"error": str(e)}, status=400)
                    return
                model = body.get("model") or None
                r, t = self._path(str(run), "run"), int(turn)
                p = {k: str(v) for k, v in picks.items()}
                job_id = submit_job(
                    "resolve",
                    lambda log: _locked_resolve(f"resolve:{r}:{t}", r, t, p, model, log),
                )
                self._send_json({"job": job_id})
            elif parsed.path in ADMIN_POST:
                self._send_json(self._admin_post(parsed.path, body))
            else:
                self._send_json({"error": "Not found."}, status=404)
        except LiveError as e:
            self._send_json({"error": str(e)}, status=400)
        except (ValueError, TypeError) as e:
            self._send_json({"error": f"Bad request: {e}"}, status=400)

    # -- Facilitator and admin tools (see admin.py) ---------------------------

    def _root(self) -> Path:
        return Path(self.server.scenarios_dir)  # type: ignore[attr-defined]

    def _path(self, value: Any, name: str) -> str:
        """A path parameter, required and inside the scenarios folder."""
        from .admin import within

        if not value or not isinstance(value, str):
            raise LiveError(f"Missing '{name}'.")
        return str(within(self._root(), value))

    def _admin_get(self, path: str, arg: Callable[[str], Optional[str]]) -> Any:
        from . import admin

        if path == "/api/admin/scenarios":
            return {"scenarios": admin.list_all_scenarios(self._root())}
        if path == "/api/admin/scenario":
            return admin.inspect_scenario(self._path(arg("path"), "path"))
        if path == "/api/estimate":
            turns = arg("turns")
            return admin.estimate_target(self._path(arg("target"), "target"), int(turns) if turns else None)
        if path == "/api/stamp":
            return admin.game_stamp(self._path(arg("run"), "run"))
        if path == "/api/game-events":
            return admin.game_events(self._path(arg("run"), "run"))
        if path == "/api/debrief":
            return admin.debrief(self._path(arg("run"), "run"), batch=arg("batch") or None)
        if path == "/api/archive":
            return admin.archive_listing(self._path(arg("scenario"), "scenario"))
        if path == "/api/keys":
            from .keys import key_status, keys_file

            return {"keys": key_status(), "local": self._local(), "file": str(keys_file())}
        raise LiveError("Not found.")

    def _local(self) -> bool:
        from .keys import is_local_host

        return is_local_host(str(self.server.server_address[0]))  # type: ignore[index]

    def _admin_post(self, path: str, body: dict[str, Any]) -> Any:
        from . import admin

        if path == "/api/run-meta":
            archived = body.get("archived")
            return admin.set_run_meta(
                self._path(body.get("run"), "run"),
                label=body.get("label") if isinstance(body.get("label"), str) else None,
                archived=bool(archived) if archived is not None else None,
            )
        if path == "/api/undo":
            run = self._path(body.get("run"), "run")
            lock = _run_lock(f"prepare:{run}")
            if not lock.acquire(blocking=False):
                raise LiveError("An action for this game is already running – wait for it.")
            try:
                return admin.undo_last_turn(run)
            finally:
                lock.release()
        if path == "/api/branch":
            return admin.branch_game(
                self._path(body.get("run"), "run"), int(body.get("turn") or 0),
                label=body.get("label") or None,
            )
        if path == "/api/batch/start":
            return admin.start_batch(
                self._path(body.get("target"), "target"),
                repeat=int(body.get("repeat") or 0),
                name=str(body.get("name") or ""),
                turns=int(body["turns"]) if body.get("turns") else None,
                concurrency=int(body.get("concurrency") or 4),
                confirm=bool(body.get("confirm")),
            )
        if path == "/api/batch/stop":
            return admin.stop_batch(str(body.get("id") or ""))
        if path in ("/api/keys", "/api/keys/remove", "/api/keys/test"):
            from . import keys

            # Keys are only handled when the server listens on this machine
            # alone: on a shared network anyone could spend on them.
            if not self._local():
                raise LiveError(
                    "API keys can only be managed when the server listens on this "
                    "computer alone (the default --host 127.0.0.1)."
                )
            provider = str(body.get("provider") or "")
            if path == "/api/keys":
                return {"keys": keys.set_key(provider, str(body.get("key") or ""), bool(body.get("remember")))}
            if path == "/api/keys/remove":
                return {"keys": keys.remove_key(provider)}
            return keys.check_key(provider)
        # Model calls: background jobs, one action per game at a time.
        if path == "/api/inject":
            run = self._path(body.get("run"), "run")
            turn = int(body.get("turn") or 0)
            params = dict(
                event_id=body.get("event_id") or None,
                title=body.get("title") or None,
                description=body.get("description") or None,
                rewrite_options=bool(body.get("rewrite_options", True)),
            )
            return {"job": _game_job("inject", run, lambda log: admin.add_event(run, turn, llm_client=LLM_CLIENT, log=log, **params))}
        if path == "/api/inject/remove":
            run = self._path(body.get("run"), "run")
            turn = int(body.get("turn") or 0)
            event_id = str(body.get("event_id") or "")
            rewrite = bool(body.get("rewrite_options", True))
            return {"job": _game_job("inject", run, lambda log: admin.remove_event(run, turn, event_id, rewrite_options=rewrite, llm_client=LLM_CLIENT, log=log))}
        if path == "/api/rewrite-options":
            run = self._path(body.get("run"), "run")
            turn = int(body.get("turn") or 0)
            actors = body.get("actors") or None
            if actors is not None and not isinstance(actors, list):
                raise LiveError("'actors' must be a list.")
            return {"job": _game_job("rewrite", run, lambda log: admin.rewrite_options(run, turn, actors=actors, llm_client=LLM_CLIENT, log=log))}
        if path == "/api/dry-run":
            target = self._path(body.get("target"), "target")
            humans = body.get("human_actors")
            if not isinstance(humans, list):
                raise LiveError("'human_actors' must be a list.")
            llm_actors_for(target, humans)  # validates before the job starts
            params = dict(
                human_actors=[str(h) for h in humans],
                max_options=int(body.get("max_options") or 6),
                strategy=str(body.get("strategy") or "direct"),
                overrides=body.get("overrides") or None,
                turns=int(body["turns"]) if body.get("turns") else None,
            )
            return {"job": submit_job("dry-run", lambda log: admin.dry_run(target, log=log, **params))}
        raise LiveError("Not found.")


ADMIN_GET = {"/api/stamp", "/api/estimate", "/api/game-events", "/api/debrief", "/api/archive", "/api/keys"}
ADMIN_POST = {
    "/api/keys", "/api/keys/remove", "/api/keys/test",
    "/api/run-meta", "/api/undo", "/api/branch", "/api/batch/start", "/api/batch/stop",
    "/api/inject", "/api/inject/remove", "/api/rewrite-options", "/api/dry-run",
}


def _game_job(kind: str, run: str, fn: Callable[[Callable[[str], None]], dict[str, Any]]) -> str:
    """A background job holding the game's lock, like prepare does."""

    def work(log: Callable[[str], None]) -> dict[str, Any]:
        lock = _run_lock(f"prepare:{run}")
        if not lock.acquire(blocking=False):
            raise LiveError("An action for this game is already running – wait for it.")
        try:
            return fn(log)
        finally:
            lock.release()

    return submit_job(kind, work)


def _require(value: Optional[str], name: str) -> str:
    if not value:
        raise LiveError(f"Missing query parameter: {name}.")
    return value


def _locked(lock_key: str, log: Callable[[str], None], params: dict[str, Any]) -> dict[str, Any]:
    lock = _run_lock(lock_key)
    if not lock.acquire(blocking=False):
        raise LiveError("An action for this game is already running – wait for it.")
    try:
        return prepare_turn(log=log, **params)
    finally:
        lock.release()


def _locked_resolve(
    lock_key: str,
    run: str,
    turn: int,
    picks: dict[str, str],
    model: Optional[str],
    log: Callable[[str], None],
) -> dict[str, Any]:
    lock = _run_lock(lock_key)
    if not lock.acquire(blocking=False):
        raise LiveError("An action for this turn is already running – wait for it.")
    # Facilitator tools (undo, events, rewritten options) hold the game's own
    # lock; a resolve must not run alongside them.
    game_lock = _run_lock(f"prepare:{run}")
    if not game_lock.acquire(blocking=False):
        lock.release()
        raise LiveError("An action for this game is already running – wait for it.")
    try:
        return resolve_turn(run, turn, picks, model=model, log=log)
    finally:
        game_lock.release()
        lock.release()


def create_server(
    port: int = 8000, host: str = "127.0.0.1", scenarios_dir: Optional[Path] = None
) -> HTTPServer:
    """Build (not yet serve) the facilitator server; tests use port 0."""
    _install_stdout_capture()
    from .keys import load_saved_keys

    load_saved_keys()
    server = HTTPServer((host, port), FacilitatorHandler)
    server.scenarios_dir = scenarios_root(scenarios_dir)  # type: ignore[attr-defined]
    return server


def main(argv: Optional[list[str]] = None) -> int:
    """Entry point: `python -m scenario_lab.facilitator`."""
    parser = argparse.ArgumentParser(
        description="Web UI for live Scenario Lab games (localhost only)."
    )
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", type=str, default="127.0.0.1")
    parser.add_argument("--scenarios", type=Path, default=None)
    args = parser.parse_args(argv)
    try:  # same as the CLI: a .env in the working folder supplies keys
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    server = create_server(args.port, args.host, args.scenarios)
    url = f"http://{args.host}:{server.server_port}/"
    print(f"Scenario Lab live games: {url}")
    print("Open it in a browser – leave this running for the whole game.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
