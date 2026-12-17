"""In-world texts for a live turn's events, for the player view.

An event in events.md is written for the Game Master: a general description
of what kind of thing happens ("Something good happens because of AI ...").
Players should meet it as news from their world instead. One model call per
turn turns every triggered event into a short in-world item (headline plus a
few sentences) grounded in the current narrative. The result is display-only:
it is saved next to the turn's handouts and never fed back into any prompt,
so it cannot change how the turn resolves.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable, Optional

FLAVOUR_FILENAME = "event-texts.json"

SYSTEM_PROMPT = (
    "You write the in-world news items that players of a serious strategy "
    "simulation read at the start of a turn. You turn abstract event cards "
    "into concrete reports from the game's world, consistent with what has "
    "happened so far."
)

USER_TEMPLATE = """The game: {scenario_name}
The period now starting: {period}
{audience}
## The world so far

{narrative}

## Events that occur this period

{events}

## Your task

For each event above, write the in-world item players read: a headline of at most ten words and two or three sentences, as a briefing note or news report from inside this world would put it. Make it concrete and specific to the current situation and actors (names, places, institutions where they fit), but do not go beyond what the event description allows: no outcomes, reactions or decisions by the actors, which the players and the Game Master decide. Do not mention game mechanics, probabilities, metrics or scores. {language}

Return ONLY a JSON array, one object per event, in the same order: [{{"id": "<event id>", "headline": "...", "text": "..."}}]
"""


def flavour_path(run_dir: Path, turn: int) -> Path:
    return run_dir / f"turn-{turn:02d}" / "live" / FLAVOUR_FILENAME


def read_event_texts(run_dir: Path, turn: int) -> dict[str, dict[str, str]]:
    """Saved in-world texts by event id ({} when none were generated)."""
    path = flavour_path(run_dir, turn)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    items = data.get("events", []) if isinstance(data, dict) else []
    out: dict[str, dict[str, str]] = {}
    for item in items:
        if isinstance(item, dict) and item.get("id"):
            out[str(item["id"])] = {
                "headline": str(item.get("headline") or "").strip(),
                "text": str(item.get("text") or "").strip(),
            }
    return out


_SENTENCES = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
_MECHANICS = re.compile(r"^Decide\b|Game Master|\bmetrics?\b|\b[a-z]+_[a-z_]+\b|\bprobabilit", re.IGNORECASE)


def card_text(description: str) -> str:
    """The player-facing part of an event description.

    Descriptions in events.md often end with instructions to the Game Master
    (which metrics may move and by how much). The card shows the sentences
    before the first one that mentions the Game Master, metrics or an id.
    """
    kept = []
    for sentence in _SENTENCES.split(" ".join(description.split())):
        if _MECHANICS.search(sentence):
            break
        kept.append(sentence)
    return " ".join(kept) if kept else ""


def describe_events(scenario: Any, triggered: list[dict]) -> list[dict[str, Any]]:
    """Each triggered event's id, card title and general description."""
    from .live import humanize_id

    described = []
    for event in triggered:
        event_id = str(event.get("id", ""))
        listed = next((e for e in scenario.events if e.id == event_id), None)
        if listed is not None:
            described.append(
                {
                    "id": event_id,
                    "title": listed.display_name,
                    "description": " ".join(listed.description.split()),
                    "card": card_text(listed.description),
                    "emergent": False,
                }
            )
        else:
            # A facilitator inject reads as an ordinary event to the players;
            # anything else unlisted is an emergent development.
            injected = bool(event.get("injected"))
            described.append(
                {
                    "id": event_id,
                    "title": str(event.get("title") or "")
                    or humanize_id(event_id.removeprefix("emergent_")),
                    "description": " ".join(str(event.get("description") or "").split()),
                    "card": card_text(str(event.get("description") or "")),
                    "emergent": not injected,
                }
            )
    return described


def _parse(content: str) -> list[dict[str, Any]]:
    text = content.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError("No JSON array in the response.")
    data = json.loads(text[start : end + 1])
    if not isinstance(data, list):
        raise ValueError("Response is not a JSON array.")
    return [d for d in data if isinstance(d, dict)]


def generate_event_texts(
    run_dir: Path,
    turn: int,
    llm_client: Any = None,
    log: Optional[Callable[[str], None]] = None,
) -> dict[str, dict[str, str]]:
    """Write the in-world texts for turn N's events; returns them by id.

    Uses the scenario's summary model. Does nothing when the turn has no
    events or the texts already exist. Errors propagate; callers treat the
    texts as optional and fall back to the general descriptions.
    """
    from .actor_sampling import load_triggered_events
    from .live import attach_output_manager, open_live_state
    from .loader import get_time_period
    from .orchestrator import Orchestrator

    existing = read_event_texts(run_dir, turn)
    if existing:
        return existing
    triggered = load_triggered_events(run_dir, turn, required=False) or []
    if not triggered:
        return {}
    scenario, _ = open_live_state(run_dir, turn)
    # Settings chosen for the game (such as the language) are recorded with
    # the turn's menus rather than in the run's config; apply them here too.
    from .cli import apply_config_overrides
    from .live import recorded_overrides

    overrides = recorded_overrides(run_dir, turn)
    if overrides:
        apply_config_overrides(scenario, overrides)
    events = describe_events(scenario, triggered)
    workshop = getattr(scenario.config, "workshop", None)
    audience = ""
    if workshop is not None:
        parts = []
        if getattr(workshop, "audience", None):
            parts.append(f"Readers: {workshop.audience}.")
        if getattr(workshop, "tone", None):
            parts.append(f"Tone: {workshop.tone}.")
        audience = "\n" + " ".join(parts) + "\n" if parts else ""
    language = getattr(scenario.config, "output_language", None)
    period = get_time_period(scenario.config.start_date, turn, scenario.config.time_scale)
    user = USER_TEMPLATE.format(
        scenario_name=scenario.config.name,
        period=period,
        audience=audience,
        narrative=scenario.world_state.narrative.strip(),
        events="\n\n".join(
            f"- id: {e['id']}\n  card: {e['title']}\n  description: {e['description']}"
            for e in events
        ),
        language=f"Write in {language}." if language else "",
    )
    if log:
        log("Writing the news of the half year for the briefing...")
    output_manager = attach_output_manager(scenario, run_dir)
    orchestrator = Orchestrator(scenario, llm_client=llm_client, output_manager=output_manager)
    try:
        client = orchestrator.llm_clients["summary"]
        response = client.complete(SYSTEM_PROMPT, user)
        orchestrator._record_llm_call(turn, "live:event-texts", response)
        items = _parse(response.content)
        output_manager.save_costs(orchestrator.get_run_costs(), merge_existing=True)
    finally:
        orchestrator.close()
    known = {e["id"] for e in events}
    kept = [
        {"id": str(i["id"]), "headline": str(i.get("headline") or ""), "text": str(i.get("text") or "")}
        for i in items
        if str(i.get("id")) in known
    ]
    path = flavour_path(run_dir, turn)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"turn": turn, "events": kept}, ensure_ascii=False, indent=2), encoding="utf-8")
    return read_event_texts(run_dir, turn)
