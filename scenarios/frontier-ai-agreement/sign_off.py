#!/usr/bin/env python3
"""Create this scenario's sign-off documents from a logged run.

    python3 sign_off.py runs/run-...

Uses scripts/render_signoff.py, but picks the prompts that matter here: every
party's opening prompt, the private notes, the final reading and the Game
Master. The run must be made with --log-llm-io and have reached a final reading.
Run it again after any change to the prompts, metrics, rules or background.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))

import render_signoff  # noqa: E402

PARTIES = {"china": "China", "us-government": "The United States", "middle-powers": "The middle powers"}


def first_reading(run: Path) -> int:
    """The first session that opened with a final reading."""
    for turn_dir in sorted(run.glob("turn-*")):
        for path in (turn_dir / "llm-io").glob("*-actor-*.md"):
            if "## Final reading: the treaty" in path.read_text(encoding="utf-8"):
                return int(turn_dir.name.split("-")[1])
    sys.exit("The run never reached a final reading, or was made without --log-llm-io.")


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    run = Path(sys.argv[1]).resolve()
    reading = first_reading(run)
    tasks = [
        (f"{n}-session-1-{party}", 1, f"actor-{party}",
         f"{name}: everything it knows about itself and the talks when they begin. "
         f"Read it against `background/actors/{party}.md`.")
        for n, (party, name) in enumerate(PARTIES.items(), 1)
    ]
    tasks += [
        ("4-session-2-private-notes-china", 2, "negotiation-china-r2",
         "A round of private notes. China sees the register, its own stances and memo, and the "
         "notes it has received. Check that it sees nobody else's stances, memo or assessment."),
        ("5-session-2-china", 2, "actor-china",
         "An ordinary session with clauses on the table. Read it beside session 1: the register, "
         "the previous response and the private memo must have carried over."),
        (f"6-final-reading-session-{reading}-china", reading, "actor-china",
         "The first final reading in the run. Check the assembled treaty, the list of gaps, the "
         "questions and the sentence about the sessions left."),
        (f"7-game-master-session-{reading - 1}", reading - 1, "metrics",
         "The Game Master in the session before the final reading, with clauses agreed on topics "
         "A to E. Check the rules for signing, rating and finding gaps, and that it is never "
         "asked to decide what is agreed."),
        ("8-summary-session-2", 2, "summary",
         "The summary of earlier sessions that every party reads. It is built from the public "
         "report only."),
        ("9-events-session-2", 2, "events",
         "The events step. The base scenario has no events, so nothing here should be able to "
         "make anything happen."),
    ]
    render_signoff.SIGNOFF_TASKS = tasks
    out = HERE / "sign-off"
    for old in out.glob("*.md"):
        old.unlink()
    sys.argv = ["render_signoff.py", str(run), "--out", str(out)]
    render_signoff.main()


if __name__ == "__main__":
    main()
