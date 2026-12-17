"""Assemble prompt sign-off documents from a run's LLM transcripts.

A scenario is a pile of markdown that only matters insofar as it reaches a
prompt. Nothing in the pipeline tells you when it does not: `europe-2032`
carried 2,619 tokens of actor background -- the ten measure categories, the
rule that the Union cannot see which trajectory it is in -- that `load_actor`
silently dropped, and it went unnoticed through two thirty-run batches.

These documents are the check. They are not a reconstruction of what the
prompts probably look like; they are the bytes that were actually sent, taken
from the `--log-llm-io` transcripts, plus a coverage table showing which
headings of which source files survived the journey into them.

Usage:
    python -m scenario_lab.cli run scenarios/<name> --turns 2 --log-llm-io
    python scripts/render_signoff.py scenarios/<name>/runs/run-YYYYMMDD-HHMMSS

Writes to `scenarios/<name>/sign-off/` unless --out says otherwise.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

# The four prompts worth a human's signature, and why each one is here.
SIGNOFF_TASKS: list[tuple[str, int, str, str]] = [
    (
        "actor-turn-1",
        1,
        "actor",
        "The actor's opening prompt. Everything the actor will ever know about "
        "itself that is not carried by state passes through here. Read it "
        "against the actor's background file section by section.",
    ),
    (
        "actor-turn-2",
        2,
        "actor",
        "The same actor one turn later. The point of reading this next to "
        "turn 1 is the carry-forward: the statement ledger, the portfolio, the "
        "world state from turn 1, and the previous response. Anything that "
        "should persist between turns and does not appear here does not "
        "persist.",
    ),
    (
        "game-master-turn-2",
        2,
        "metrics",
        "The Game Master step that writes the world state. It decides what the "
        "actor's actions achieved and what the metrics become, so the metric "
        "rules must be visible here in full and unambiguous.",
    ),
    (
        "events-turn-2",
        2,
        "events",
        "The events step. Every event condition, gate and probability the "
        "world runs on is either in this prompt or is not enforced at all.",
    ),
]


def find_transcript(run_dir: Path, turn: int, task_prefix: str) -> Optional[Path]:
    """Return the first llm-io transcript for a task in a turn, if logged."""
    io_dir = run_dir / f"turn-{turn:02d}" / "llm-io"
    if not io_dir.is_dir():
        return None
    matches = sorted(p for p in io_dir.glob("*.md") if task_prefix in p.name)
    return matches[0] if matches else None


def split_transcript(text: str) -> dict[str, str]:
    """Split a saved transcript into its labelled blocks.

    The transcript wraps each prompt in a ``` fence, and the prompts themselves
    routinely contain fences -- the output format the actor must follow is
    given as a fenced example. So the fences cannot be matched as delimiters.
    Nor can ``## `` headings in general: the prompts carry their own, several of
    them. Only the three labels the transcript writer emits are safe anchors,
    and the outer fence is stripped as the first and last line between them.
    """
    sections: dict[str, str] = {}
    parts = re.split(r"^## (System prompt|User prompt|Raw response)$", text, flags=re.M)
    for i in range(1, len(parts) - 1, 2):
        label = parts[i].strip().lower()
        body = parts[i + 1].strip("\n").splitlines()
        # A provenance preamble now sits between the heading and the fence, so
        # take what lies between the first fence and the last rather than
        # assuming the block starts on the line after the heading.
        opening = next((n for n, line in enumerate(body) if line.strip() == "```"), None)
        closing = next(
            (n for n in range(len(body) - 1, -1, -1) if body[n].strip() == "```"), None
        )
        if opening is not None and closing is not None and closing > opening:
            body = body[opening + 1 : closing]
        sections[label] = "\n".join(body)
    return sections


def source_headings(path: Path) -> list[tuple[str, str]]:
    """Return (heading, first substantial line beneath it) for one markdown file."""
    out: list[tuple[str, str]] = []
    heading = "(top of file)"
    seeking = True
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            heading = stripped.lstrip("#").strip()
            seeking = True
            continue
        if seeking and len(stripped) > 40 and not stripped.startswith(("|", "{#", "<!--")):
            out.append((heading, stripped))
            seeking = False
    return out


def normalise(text: str) -> str:
    """Collapse whitespace and markdown emphasis so prompt rendering survives comparison."""
    return re.sub(r"[\s*_`>-]+", " ", text).lower()


def store_info_files(scenario_dir: Path) -> list[Path]:
    """Markdown files linked from the store schema (`info_file`).

    They are validated but rendered nowhere yet, so without this they would
    be invisible to sign-off entirely. Listed here they show up honestly as
    uncovered -- the prompt to either render them or stop carrying them.
    """
    import yaml

    try:
        config = yaml.safe_load((scenario_dir / "scenario.yaml").read_text(encoding="utf-8"))
    except OSError:
        return []
    if not isinstance(config, dict):
        return []
    store = config.get("store") or {}
    if not isinstance(store, dict):
        return []
    files = []
    for table in store.values():
        info = table.get("info_file") if isinstance(table, dict) else None
        if isinstance(info, str) and info and ".." not in info.split("/"):
            candidate = scenario_dir / info
            if candidate.is_file():
                files.append(candidate)
    return files


def coverage_table(scenario_dir: Path, haystack: str) -> list[str]:
    """Report which headings of which scenario source files reached the prompts."""
    haystack_norm = normalise(haystack)
    lines = [
        "| source file | heading | in a prompt |",
        "|---|---|---|",
    ]
    targets = sorted(
        set(scenario_dir.glob("background/**/*.md"))
        | set(scenario_dir.glob("*.md"))
        | set(store_info_files(scenario_dir))
    )
    for path in targets:
        if path.name.lower() in {"readme.md", "design-notes.md", "constraint-ledger.md"}:
            continue
        for heading, probe in source_headings(path):
            probe_norm = normalise(probe)[:60]
            present = probe_norm in haystack_norm
            rel = path.relative_to(scenario_dir)
            lines.append(f"| `{rel}` | {heading} | {'yes' if present else '**NO**'} |")
    return lines



def parse_provenance(transcript: str, which: str) -> Optional[dict]:
    """Read back the provenance preamble the transcript writer emitted.

    ``which`` is "System prompt" or "User prompt". Returns the template label
    and the recorded spans, or None for a transcript written before the prompt
    builder recorded any.
    """
    match = re.search(
        rf"^## {which}\n\n(?P<preamble>.*?)```", transcript, re.S | re.M
    )
    if not match:
        return None
    preamble = match.group("preamble")
    template = re.search(r"^Template: (.+)$", preamble, re.M)
    if not template:
        return None
    spans = []
    for line in re.finditer(
        r"^- characters (\d+)-(\d+): `\{\{(\w+)\}\}` from (.+)$", preamble, re.M
    ):
        spans.append(
            {
                "start": int(line.group(1)),
                "end": int(line.group(2)),
                "variable": line.group(3),
                "source": line.group(4).strip(),
            }
        )
    return {"template": template.group(1).strip(), "spans": spans}


def annotate(prompt: str, provenance: Optional[dict]) -> str:
    """Mark up a rendered prompt with where each part of it came from.

    Not inferred from the finished text: the spans were recorded by the prompt
    builder as it interpolated each value, so a one-line heading inside an
    interpolated block is attributed as confidently as a page of it.

    Blank lines at a block's edges are stripped. They carry no meaning once the
    blocks are separated -- the header says so -- and leaving them in stacked up
    with the blank line between blocks, so a prompt that broke mid-sentence at an
    interpolation reappeared three blank lines below where it left off.
    """
    if provenance is None:
        return (
            "<!-- PROVENANCE: not recorded. This transcript predates provenance "
            "recording; re-run with --log-llm-io on a current build. -->\n\n" + prompt
        )

    template = provenance["template"]
    spans = sorted(provenance["spans"], key=lambda s: s["start"])
    out: list[str] = []
    cursor = 0
    for span in spans:
        if span["start"] > cursor:
            chunk = prompt[cursor : span["start"]]
            if chunk.strip():
                out.append(f"<!-- FROM {template} -->")
                out.append(chunk.strip("\n"))
        chunk = prompt[span["start"] : span["end"]]
        if chunk.strip():
            out.append(f"<!-- FROM {{{{{span['variable']}}}}} = {span['source']} -->")
            out.append(chunk.strip("\n"))
        cursor = max(cursor, span["end"])
    if cursor < len(prompt):
        chunk = prompt[cursor:]
        if chunk.strip():
            out.append(f"<!-- FROM {template} -->")
            out.append(chunk.strip("\n"))
    return "\n\n".join(out)


def fixed_background_section(scenario_dir: Path) -> list[str]:
    """Show what every prompt from turn 2 on asserts as fixed, and from which file.

    The block outranks the evolving narrative for the rest of the run, so a
    dated fact in it (a starting gap, a recent decision) stays true no matter
    what happens. Without fixed-facts.md the whole of context.md fills it,
    which is the case worth a warning.
    """
    fixed = scenario_dir / "background" / "fixed-facts.md"
    if fixed.exists():
        text = fixed.read_text(encoding="utf-8").strip()
        return [
            "From turn 2, every prompt carries `background/fixed-facts.md` as fixed "
            "background that outranks the narrative. Check that each line must hold for "
            "the whole run, and that nothing describes the starting situation:",
            "",
            "```markdown",
            text or "(empty – no fixed background block is rendered)",
            "```",
        ]
    return [
        "**No `background/fixed-facts.md`.** From turn 2, every prompt carries the whole of "
        "`background/context.md` as fixed background that outranks the narrative. Anything "
        "in it that describes the starting situation – who leads, a recent decision, a "
        "dated figure – is re-asserted as permanent for the rest of the run. If the context "
        "contains anything meant to change, write a `fixed-facts.md` with only the facts "
        "that must hold all run.",
    ]


def coverage_haystack(transcripts: list[str]) -> str:
    """All prompt text seen, for the source coverage table."""
    return "\n".join(transcripts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", help="Run directory produced with --log-llm-io")
    parser.add_argument("--out", default=None, help="Output directory (default: <scenario>/sign-off)")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    scenario_dir = run_dir.parent.parent
    out_dir = Path(args.out).resolve() if args.out else scenario_dir / "sign-off"
    out_dir.mkdir(parents=True, exist_ok=True)

    all_prompts: list[str] = []
    written: list[tuple[str, str]] = []
    missing: list[str] = []

    for name, turn, task, why in SIGNOFF_TASKS:
        transcript = find_transcript(run_dir, turn, task)
        if transcript is None:
            missing.append(f"{name} (no `{task}` transcript in turn-{turn:02d}/llm-io/)")
            continue
        raw = transcript.read_text(encoding="utf-8")
        sections = split_transcript(raw)
        system = sections.get("system prompt", "")
        user = sections.get("user prompt", "")
        system_prov = parse_provenance(raw, "System prompt")
        user_prov = parse_provenance(raw, "User prompt")
        all_prompts.append(system + "\n" + user)

        body = [
            f"# Sign-off: {name}",
            "",
            why,
            "",
            f"Source: `{transcript.relative_to(scenario_dir)}`, which holds this prompt "
            "byte for byte as it was sent, with the same provenance recorded above it. Every "
            "word below is that prompt in that order; the only difference is that the blocks "
            "are separated here to carry their `FROM` comments, so blank lines between them "
            "are not significant. Regenerate after any change to the templates, the "
            "scenario's prompt overrides, or the background files.",
            "",
            "# ═══ REVIEWER CHECKLIST ═══",
            "",
            "- Every section of the actor and background files you expect is present below, not merely present in the file on disk",
            "- Nothing contradicts anything else: the scenario's own prompt overrides say the same thing as the templates they replace",
            "- No leakage: nothing here tells the actor something the scenario means it to infer",
            "- Numbers, thresholds and category names match the scenario definition exactly",
            "- From turn 2: the Fixed Background block holds only facts that must hold for the whole run, nothing that describes the starting situation (see the README)",
            "",
            "# ═══ WHERE EACH BLOCK CAME FROM ═══",
            "",
            "Each block below carries a `FROM` comment naming its origin. These are not "
            "inferred from the finished text: the prompt builder recorded them as it "
            "interpolated each value, so a one-line heading inside an interpolated block is "
            "attributed as confidently as a page of it. A block marked with a template path "
            "is the template's own words; a block marked `{{variable}}` is a value put into "
            "it, and the note says which file or run-time structure that value came from.",
            "",
            "# ═══ SYSTEM PROMPT ═══",
            "",
            annotate(system, system_prov),
            "",
            "# ═══ USER PROMPT ═══",
            "",
            annotate(user, user_prov),
            "",
        ]
        target = out_dir / f"{name}.md"
        target.write_text("\n".join(body), encoding="utf-8")
        written.append(
            (name, str(target.relative_to(scenario_dir)) if target.is_relative_to(scenario_dir) else str(target))
        )

    index = [
        "# Prompt sign-off",
        "",
        f"Generated from `{run_dir.name}`. These documents exist because a scenario file that never "
        "reaches a prompt changes nothing, and nothing else in the pipeline will tell you which "
        "ones those are.",
        "",
        "Read them once when the scenario is built, and again after any change to the templates, "
        "the scenario's prompt overrides, or the background files. Sign off by saying so in the "
        "scenario's design notes, with the date.",
        "",
        "## Documents",
        "",
    ]
    for name, rel in written:
        index.append(f"- [{name}]({name}.md) – `{rel}`")
    if missing:
        index += ["", "## Not generated", ""]
        index += [f"- {item}" for item in missing]
        index += [
            "",
            "Re-run the source run with `--log-llm-io` and at least two turns to fill these in.",
        ]

    index += ["", "## Fixed background (turn 2 onward)", ""]
    index += fixed_background_section(scenario_dir)

    index += [
        "",
        "## Source coverage",
        "",
        "Every heading in the scenario's background and definition files, and whether the text "
        "under it reached any of the prompts above. A **NO** is not automatically wrong, and "
        "there are three ordinary reasons for one. The heading may be documentation rather than "
        "instruction. Its content may reach the model through a different channel – an event's "
        "prose section is design rationale, while the operative text is the per-event "
        "`Condition:` and `Probability:` fields the events prompt renders from. Or it may belong "
        "to a mechanism that only becomes live in a later turn than the two sampled here, which "
        "these documents cannot show and whose absence proves nothing. What a **NO** must never "
        "be is unexamined: the failure this whole exercise exists to catch looks exactly like "
        "one of the three benign cases until you check.",
        "",
    ]
    index += coverage_table(scenario_dir, coverage_haystack(all_prompts))
    index.append("")

    (out_dir / "README.md").write_text("\n".join(index), encoding="utf-8")

    print(f"Wrote {len(written)} sign-off document(s) to {out_dir}")
    for item in missing:
        print(f"  missing: {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
