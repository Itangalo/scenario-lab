"""Parse and validate ``--force-event`` / ``--suppress-event`` specs.

A spec is ``EVENT_ID@TURN``: the event fires (or is kept from firing) in that
turn. ``run`` and ``batch-run`` require the turn. ``branch`` also accepts a bare
``EVENT_ID``, meaning the first turn the branch executes, which is what the
flag meant before turns could be named; there is no "every turn" form.

Everything here runs before any LLM call, so a typo in an id or a turn outside
the run fails at once instead of after a paid turn.
"""

from __future__ import annotations

from typing import Iterable, Optional

from .models import EventOverride, EventOverrides


def parse_override_spec(spec: str, flag: str, default_turn: Optional[int]) -> EventOverride:
    """Parse one ``EVENT_ID@TURN`` spec. Raises ValueError with a readable message."""
    text = (spec or "").strip()
    if "@" in text:
        event_id, _, turn_text = text.rpartition("@")
        event_id = event_id.strip()
        turn_text = turn_text.strip()
        if not event_id or not turn_text.isdigit() or int(turn_text) < 1:
            raise ValueError(
                f"Malformed {flag} '{spec}': expected EVENT_ID@TURN with a positive "
                f"integer turn, e.g. {flag} my_event@3."
            )
        return EventOverride(event_id, int(turn_text))

    if not text:
        raise ValueError(f"Empty {flag} value: expected EVENT_ID@TURN.")
    if default_turn is None:
        raise ValueError(
            f"{flag} '{text}' needs a turn: write {text}@TURN (e.g. {text}@3). "
            "Only `branch` accepts a bare id, meaning its first executed turn."
        )
    return EventOverride(text, default_turn)


def _dedupe(entries: Iterable[EventOverride]) -> list[EventOverride]:
    seen: set[EventOverride] = set()
    out: list[EventOverride] = []
    for entry in entries:
        if entry not in seen:
            seen.add(entry)
            out.append(entry)
    return out


def build_event_overrides(
    force_specs: Optional[list[str]],
    suppress_specs: Optional[list[str]],
    scenario,
    first_turn: int,
    last_turn: int,
    default_turn: Optional[int] = None,
) -> Optional[EventOverrides]:
    """Parse and validate the CLI specs against a loaded scenario.

    ``first_turn..last_turn`` is the range of turns this invocation executes
    (``1..max_turns`` for ``run``; the branch's own turns for ``branch``).
    Returns None when no specs were given. Raises ValueError listing every
    problem found, so one invocation reports them all.
    """
    if not force_specs and not suppress_specs:
        return None

    errors: list[str] = []
    force: list[EventOverride] = []
    suppress: list[EventOverride] = []
    for specs, flag, bucket in (
        (force_specs, "--force-event", force),
        (suppress_specs, "--suppress-event", suppress),
    ):
        for spec in specs or []:
            try:
                bucket.append(parse_override_spec(spec, flag, default_turn))
            except ValueError as exc:
                errors.append(str(exc))

    overrides = EventOverrides(force=_dedupe(force), suppress=_dedupe(suppress))
    errors.extend(validate_event_overrides(overrides, scenario, first_turn, last_turn))
    if errors:
        raise ValueError("\n".join(errors))
    return overrides


def validate_event_overrides(
    overrides: EventOverrides, scenario, first_turn: int, last_turn: int
) -> list[str]:
    """Return every reason these overrides cannot apply to this scenario run."""
    errors: list[str] = []
    known = {event.id for event in scenario.events}

    for flag, entries in (
        ("--force-event", overrides.force),
        ("--suppress-event", overrides.suppress),
    ):
        for entry in entries:
            label = f"{flag} {entry.event_id}@{entry.turn}"
            if entry.event_id not in known:
                if entry.event_id.startswith("emergent_"):
                    errors.append(
                        f"{label}: emergent events have no fixed id until the Game "
                        "Master proposes one, so they cannot be forced or suppressed. "
                        "Add the event to events.md to force it."
                    )
                else:
                    errors.append(
                        f"{label}: unknown event id. Known events: "
                        + ", ".join(sorted(known))
                    )
            if not first_turn <= entry.turn <= last_turn:
                errors.append(
                    f"{label}: turn {entry.turn} is outside the turns this command "
                    f"runs ({first_turn}..{last_turn})."
                )

    both = {(o.event_id, o.turn) for o in overrides.force} & {
        (o.event_id, o.turn) for o in overrides.suppress
    }
    for event_id, turn in sorted(both):
        errors.append(f"{event_id}@{turn} is both forced and suppressed; pick one.")

    # A mutually exclusive family cannot have two winners in one turn.
    groups = list(getattr(scenario.config, "event_groups", []) or [])
    for group in groups:
        by_turn: dict[int, list[str]] = {}
        for entry in overrides.force:
            if entry.event_id in group.members:
                by_turn.setdefault(entry.turn, []).append(entry.event_id)
        for turn, members in sorted(by_turn.items()):
            if len(members) > 1:
                errors.append(
                    f"Turn {turn}: {', '.join(members)} are members of the mutually "
                    f"exclusive event group '{group.id}'; at most one can be forced per turn."
                )
    return errors


def describe_overrides(overrides: EventOverrides) -> str:
    """One-line summary for console output."""
    parts = [f"force {o.event_id}@{o.turn}" for o in overrides.force]
    parts += [f"suppress {o.event_id}@{o.turn}" for o in overrides.suppress]
    return ", ".join(parts)
