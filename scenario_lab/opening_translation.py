"""Translate a live game's opening briefing into the game's language.

From turn 2 on, the briefing narrative is written by the Game Master, which
follows ``output_language``. The turn-1 briefing instead shows the scenario's
opening world state (background/context.md) as authored, usually in English.
When a game is played in another language, one model call translates that
opening text and the turn-1 briefing handout is rewritten with it.

Display only: the simulation keeps the original opening as its world state,
so nothing the model reasons from changes. A marker file records which
language the briefing was translated into, so the step runs once.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Optional

MARKER = "opening-translation.json"

SYSTEM_PROMPT = (
    "You translate briefing texts for a serious strategy simulation. You "
    "translate faithfully and completely, in natural, plain prose."
)

USER_TEMPLATE = """Translate the text below into {language}.

- Keep the Markdown structure: headings, lists and paragraphs.
- Keep names of people, countries, companies, organizations and AI systems as they are, unless they have an established form in {language}.
- Keep every number, date and fact; add nothing and leave nothing out.
- Return only the translation.

---

{text}
"""


def _language(run_dir: Path, turn: int = 1) -> Optional[str]:
    from .live import recorded_overrides

    for override in recorded_overrides(run_dir, turn):
        key, _, value = override.partition("=")
        if key.strip() == "output_language" and value.strip():
            return value.strip()
    return None


def needs_translation(run_dir: Path) -> bool:
    """Whether the turn-1 briefing still shows the untranslated opening."""
    language = _language(run_dir)
    if not language:
        return False
    try:
        marker = json.loads((run_dir / "turn-01" / "live" / MARKER).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return True
    return marker.get("language") != language


def translate_opening(
    run_dir: Path,
    llm_client: Any = None,
    log: Optional[Callable[[str], None]] = None,
) -> bool:
    """Translate the opening narrative in turn 1's briefing; True if done.

    Does nothing when the game has no language set or the briefing is
    already translated. Errors propagate; callers treat this as optional.
    """
    from .live import attach_output_manager, open_live_state
    from .orchestrator import Orchestrator

    if not needs_translation(run_dir):
        return False
    language = _language(run_dir)
    briefing_path = run_dir / "turn-01" / "live" / "briefing.md"
    briefing = briefing_path.read_text(encoding="utf-8")
    scenario, _ = open_live_state(run_dir, 1)
    original = scenario.world_state.narrative.strip()
    if not original or original not in briefing:
        return False
    if log:
        log(f"Translating the opening briefing into {language}...")
    output_manager = attach_output_manager(scenario, run_dir)
    orchestrator = Orchestrator(scenario, llm_client=llm_client, output_manager=output_manager)
    try:
        client = orchestrator.llm_clients["summary"]
        response = client.complete(SYSTEM_PROMPT, USER_TEMPLATE.format(language=language, text=original))
        orchestrator._record_llm_call(1, "live:opening-translation", response)
        output_manager.save_costs(orchestrator.get_run_costs(), merge_existing=True)
    finally:
        orchestrator.close()
    translated = response.content.strip()
    if translated.startswith("```"):
        translated = translated.strip("`").split("\n", 1)[-1].strip()
    if not translated:
        return False
    briefing_path.write_text(briefing.replace(original, translated, 1), encoding="utf-8")
    (briefing_path.parent / MARKER).write_text(
        json.dumps({"language": language, "original": original}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return True
