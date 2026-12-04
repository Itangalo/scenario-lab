"""Command-line interface for Scenario Lab V4."""

import argparse
import json
import queue
import random
import re
import shlex
import subprocess
import sys
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
import yaml
from typing import Optional

from .analysis import generate_run_analysis
from .loader import load_scenario
from .model_audit import (
    apply_recommendations as apply_model_recommendations,
    audit_model_configs,
    collect_model_hygiene_warnings,
    format_model_audit_report,
    format_recommendations,
    recommend_replacements,
)
from .models import LLMConfig
from .loader import parse_route
from .orchestrator import run_simulation
from .output import OutputManager, is_run_dirname, iter_run_dirs
from .validator import validate_scenario


def apply_model_override(llm_config, model: str):
    """Apply a single model override (provider:model string) to all LLM task slots."""
    route = parse_route(model)
    llm_config.events = route
    llm_config.actors = route
    llm_config.rules = route
    llm_config.metrics = route
    llm_config.summary = route
    llm_config.analysis = route
    llm_config.referee = route


def apply_config_overrides(scenario, overrides) -> None:
    """Apply repeatable `--override key=value` flags to a loaded scenario.

    Shared by `run` and the live commands. Values coerce to int/float/bool
    where they parse, else stay strings; dotted paths navigate the config
    (e.g. `output_language=German`, `llm.temperature=0.5`). Unknown paths
    warn and skip rather than failing.
    """
    for override in overrides or []:
        if "=" not in override:
            print(f"Warning: Invalid override format '{override}', skipping. Use 'key=value'.")
            continue

        key_path, value = override.split("=", 1)
        keys = key_path.split(".")

        # Try to convert value to int/float/bool
        if value.lower() == "true":
            value = True
        elif value.lower() == "false":
            value = False
        else:
            try:
                if "." in value:
                    value = float(value)
                else:
                    value = int(value)
            except ValueError:
                pass  # Keep as string

        # Navigate to the correct object
        target = scenario.config
        for i, key in enumerate(keys[:-1]):
            if hasattr(target, key):
                target = getattr(target, key)
            elif isinstance(target, dict) and key in target:
                target = target[key]
            else:
                print(f"Warning: Could not find key '{key}' in path '{key_path}', skipping override.")
                target = None
                break

        if target is not None:
            last_key = keys[-1]
            if hasattr(target, last_key):
                setattr(target, last_key, value)
                print(f"  → Overrode {key_path} = {value}")
            elif isinstance(target, dict):
                target[last_key] = value
                print(f"  → Overrode {key_path} = {value}")
            else:
                # Special case for ScenarioConfig fields that might not be dicts but we want to set attr
                try:
                    setattr(target, last_key, value)
                    print(f"  → Overrode {key_path} = {value}")
                except Exception as e:
                    print(f"Warning: Could not set '{last_key}' on {type(target)}: {e}")


def run_model_preflight_checks(scenario) -> bool:
    """Run default model hygiene checks before a real simulation run.

    Returns:
        True if execution should continue, False if the run should stop.
    """
    llm_config = getattr(scenario.config, "llm", None)
    if not isinstance(llm_config, LLMConfig):
        return True

    warnings = collect_model_hygiene_warnings(llm_config, scope=scenario.config.name)
    if not warnings:
        return True

    print("\n⚠️  Model hygiene warnings:")
    for warning in warnings:
        print(f"  - {warning}")

    recommendations = recommend_replacements(llm_config)
    if recommendations:
        print()
        print(format_recommendations(recommendations))

    if not sys.stdin.isatty():
        print("Non-interactive terminal detected; continuing with current models.")
        return True

    if recommendations:
        response = input("\nApply the suggested replacements before running? [y/N]: ").strip().lower()
        if response in {"y", "yes"}:
            applied = apply_model_recommendations(llm_config, recommendations)
            print(f"  → Applied {applied} model replacement(s)")
            return True

    response = input("Continue with the current model configuration? [y/N]: ").strip().lower()
    if response in {"y", "yes"}:
        return True

    print("Run cancelled. Adjust model settings or use --skip-model-checks to bypass this prompt.")
    return False


@dataclass
class BatchJobResult:
    """Result of one batch-run child process."""

    target: Path
    returncode: int
    log_path: Path


@dataclass
class BatchJobSpec:
    """Definition of one child process to launch for a batch command."""

    target: Path
    command: list[str]
    log_path: Path


@dataclass
class BatchJobView:
    """Mutable display state for one batch job."""

    label: str
    run_dir: str = "-"
    status: str = "queued"
    turn: str = "-"
    activity: str = "Waiting"
    warning: str = ""
    warning_count: int = 0


def resolve_output_base(scenario_path: Path) -> Path:
    """Resolve the scenario directory that should own the run output."""
    output_base = Path(scenario_path)
    if output_base.is_file():
        original_parent = output_base.parent
        output_base = original_parent
        while output_base != output_base.parent:
            if (output_base / "metrics.md").exists():
                return output_base
            output_base = output_base.parent
        return original_parent
    return output_base


def normalize_batch_targets(targets: list[Path], use_variants: bool, repeat: int) -> list[Path]:
    """Expand batch targets into concrete scenario directories or variant files."""
    normalized: list[Path] = []

    for target in targets:
        if not target.exists():
            raise ValueError(f"Target does not exist: {target}")

        if use_variants and target.is_dir():
            variants_dir = target / "variants"
            if not variants_dir.is_dir():
                raise ValueError(f"No variants/ directory found for: {target}")

            variant_files = sorted(
                path
                for path in variants_dir.iterdir()
                if path.is_file() and path.suffix in {".yaml", ".yml"}
            )
            if not variant_files:
                raise ValueError(f"No variant YAML files found in: {variants_dir}")

            for _ in range(repeat):
                normalized.extend(variant_files)
            continue

        normalized.extend([target] * repeat)

    return normalized


def resolve_initial_state_files(directory: Path, job_count: int) -> list[Path]:
    """Pick one initial-state file per batch job, in sorted order.

    A batch exploring a distribution of starting worlds needs a *distinct* draw
    per run, so too few files is an error rather than something to cycle over:
    reusing draws would silently narrow the distribution the batch reports on.

    Args:
        directory: Directory holding the generated .json draws
        job_count: Number of jobs the batch will launch

    Returns:
        The first ``job_count`` draw files, sorted by name

    Raises:
        ValueError: If the directory is missing, empty, or has too few draws
    """
    if not directory.is_dir():
        raise ValueError(f"Initial-states directory not found: {directory}")

    state_files = sorted(
        path for path in directory.iterdir() if path.is_file() and path.suffix == ".json"
    )
    if not state_files:
        raise ValueError(f"No .json initial-state files found in: {directory}")

    if len(state_files) < job_count:
        raise ValueError(
            f"Need {job_count} initial-state file(s) for {job_count} run(s), but "
            f"{directory} has {len(state_files)}. Generate more draws, or lower --repeat."
        )

    return state_files[:job_count]


FORCE_EVENT_HELP = (
    "Force EVENT_ID to fire in turn TURN, whatever its condition, eligibility "
    "gate, probability or one-shot status (format EVENT_ID@TURN, repeatable)"
)
SUPPRESS_EVENT_HELP = (
    "Keep EVENT_ID from firing in turn TURN (format EVENT_ID@TURN, repeatable)"
)


def add_event_override_arguments(parser: argparse.ArgumentParser) -> None:
    """Add --force-event / --suppress-event (EVENT_ID@TURN) to a run-style parser."""
    parser.add_argument(
        "--force-event", action="append", default=None, metavar="EVENT_ID@TURN",
        help=FORCE_EVENT_HELP,
    )
    parser.add_argument(
        "--suppress-event", action="append", default=None, metavar="EVENT_ID@TURN",
        help=SUPPRESS_EVENT_HELP,
    )


def print_override_errors(message: str) -> None:
    """Print a (possibly multi-line) event-override validation error."""
    print("❌ Error: invalid --force-event/--suppress-event:")
    for line in message.splitlines():
        print(f"  - {line}")


def resolve_run_event_overrides(args: argparse.Namespace, scenario):
    """Parse and validate run/batch-run event overrides against a loaded scenario.

    Turns must be named (EVENT_ID@TURN) and lie in 1..the run's turn count.
    Raises ValueError; returns None when no overrides were given.
    """
    from .event_forcing import build_event_overrides

    last_turn = getattr(args, "turns", None) or scenario.config.max_turns
    return build_event_overrides(
        getattr(args, "force_event", None),
        getattr(args, "suppress_event", None),
        scenario,
        first_turn=1,
        last_turn=last_turn,
    )


def validate_batch_event_overrides(targets: list[Path], args: argparse.Namespace) -> bool:
    """Check batch-run event overrides against every distinct target, up front."""
    if not getattr(args, "force_event", None) and not getattr(args, "suppress_event", None):
        return True
    for target in dict.fromkeys(targets):
        try:
            scenario = load_scenario(target)
            apply_config_overrides(scenario, args.override)
            resolve_run_event_overrides(args, scenario)
        except (FileNotFoundError, ValueError) as e:
            print(f"Target: {target}")
            print_override_errors(str(e))
            return False
    return True


def build_batch_run_command(
    target: Path,
    args: argparse.Namespace,
    initial_state: Optional[Path] = None,
) -> list[str]:
    """Build the child command used for one batch run job."""
    command = [
        sys.executable,
        "-u",
        "-m",
        "scenario_lab.cli",
        "run",
        str(target),
        "--skip-model-checks",
        "--no-progress",
    ]

    if args.turns is not None:
        command.extend(["--turns", str(args.turns)])

    if args.model:
        command.extend(["--model", args.model])

    if args.validate:
        command.append("--validate")

    if getattr(args, "seed", None) is not None:
        command.extend(["--seed", str(args.seed)])

    if getattr(args, "log_llm_io", False):
        command.append("--log-llm-io")

    if getattr(args, "output_subdir", None):
        command.extend(["--output-subdir", args.output_subdir])

    for override in args.override or []:
        command.extend(["--override", override])

    for spec in getattr(args, "force_event", None) or []:
        command.extend(["--force-event", spec])

    for spec in getattr(args, "suppress_event", None) or []:
        command.extend(["--suppress-event", spec])

    if initial_state is not None:
        command.extend(["--initial-state", str(initial_state)])

    return command


def sanitize_batch_label(path: Path) -> str:
    """Create a filesystem-safe label for batch log filenames."""
    source = path.stem if path.is_file() else path.name
    label = re.sub(r"[^A-Za-z0-9._-]+", "-", source).strip("-")
    return label or "scenario"


def detect_regression_manifest_kind(manifest_path: Path) -> str:
    """Infer whether a manifest is pairwise or distribution based on its contents."""
    payload = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
    comparisons = payload.get("comparisons")
    if not isinstance(comparisons, list) or not comparisons:
        raise ValueError(f"Manifest must define a non-empty comparisons list: {manifest_path}")

    baseline = comparisons[0].get("baseline") if isinstance(comparisons[0], dict) else None
    candidate = comparisons[0].get("candidate") if isinstance(comparisons[0], dict) else None

    if isinstance(baseline, str) and isinstance(candidate, str):
        return "pairwise"
    if isinstance(baseline, dict) and isinstance(candidate, dict):
        return "distribution"
    raise ValueError(f"Could not infer manifest kind from: {manifest_path}")


def resolve_regression_manifests(target: Path, expected_kind: str) -> list[Path]:
    """Resolve one or more manifest files from a file path or scenario directory."""
    if target.is_file():
        kind = detect_regression_manifest_kind(target)
        if kind != expected_kind:
            raise ValueError(
                f"Expected a {expected_kind} manifest, but {target} is {kind}"
            )
        return [target]

    if not target.is_dir():
        raise ValueError(f"Target does not exist: {target}")

    regressions_dir = target / "regressions"
    if not regressions_dir.is_dir():
        raise ValueError(f"No regressions/ directory found for: {target}")

    manifest_paths = sorted(
        path for path in regressions_dir.iterdir() if path.is_file() and path.suffix in {".yaml", ".yml"}
    )
    if not manifest_paths:
        raise ValueError(f"No regression manifests found in: {regressions_dir}")

    selected: list[Path] = []
    for manifest_path in manifest_paths:
        kind = detect_regression_manifest_kind(manifest_path)
        if kind == expected_kind:
            selected.append(manifest_path)

    if not selected:
        raise ValueError(
            f"No {expected_kind} manifests found in: {regressions_dir}"
        )

    return selected


def resolve_integrity_targets(target: Path, max_runs: Optional[int] = None) -> list[Path]:
    """Resolve one or more run directories for integrity checking."""
    if not target.exists():
        raise ValueError(f"Target does not exist: {target}")

    if (
        target.is_dir()
        and is_run_dirname(target.name)
        and (target / "config.json").is_file()
    ):
        return [target]

    runs_dir = target
    if target.is_dir() and (target / "runs").is_dir():
        runs_dir = target / "runs"

    if runs_dir.is_dir():
        run_dirs = iter_run_dirs(
            runs_dir, order="recent" if max_runs is not None else "name"
        )
        if max_runs is not None:
            run_dirs = sorted(run_dirs[:max_runs])
        if run_dirs:
            return run_dirs

    raise ValueError(
        "Expected a run directory, a runs/ directory, or a scenario directory containing runs/"
    )


def build_quality_report(
    target: Path,
    integrity_summary: dict,
    regression_reports: list[dict],
    distribution_reports: list[dict],
) -> dict:
    """Build a unified quality-check report."""
    return {
        "target": str(target.resolve()),
        "integrity": integrity_summary,
        "regressions": regression_reports,
        "distributions": distribution_reports,
    }


def format_quality_report(report: dict) -> str:
    """Format a unified quality-check report."""
    integrity = report["integrity"]
    lines = [
        "=" * 60,
        "QUALITY CHECK",
        "=" * 60,
        f"Target              : {report['target']}",
        f"Integrity runs      : {integrity['run_count']}",
        f"Integrity invalid   : {integrity['invalid_count']}",
        f"Integrity warnings  : {integrity['warning_count']}",
        f"Regression suites   : {len(report['regressions'])}",
        f"Distribution suites : {len(report['distributions'])}",
    ]

    if integrity["reports"]:
        lines.extend(["", "Integrity summary:"])
        for item in integrity["reports"]:
            status = "VALID" if item["is_valid"] else "INVALID"
            warning_note = f", warnings={len(item['warnings'])}" if item["warnings"] else ""
            lines.append(f"  - {item['run_name']}: {status}{warning_note}")

    if report["regressions"]:
        lines.extend(["", "Regression summary:"])
        for suite in report["regressions"]:
            lines.append(
                f"  - {Path(suite['manifest_path']).name}: diffs={suite['differing_count']}, errors={suite['error_count']}"
            )

    if report["distributions"]:
        lines.extend(["", "Distribution summary:"])
        for suite in report["distributions"]:
            lines.append(
                f"  - {Path(suite['manifest_path']).name}: comparisons={suite['comparison_count']}, errors={suite['error_count']}"
            )

    return "\n".join(lines)


def build_batch_run_specs(targets: list[Path], args: argparse.Namespace, batch_id: str) -> list[BatchJobSpec]:
    """Build batch-run job specs."""
    states_dir = getattr(args, "initial_states", None)
    state_files: list[Optional[Path]]
    if states_dir:
        state_files = list(resolve_initial_state_files(Path(states_dir), len(targets)))
    else:
        state_files = [None] * len(targets)

    specs: list[BatchJobSpec] = []
    for index, target in enumerate(targets, start=1):
        output_base = resolve_output_base(target)
        log_dir = output_base / "runs" / "batch-logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / f"batch-{batch_id}-{index:03d}-{sanitize_batch_label(target)}.log"
        specs.append(
            BatchJobSpec(
                target=target,
                command=build_batch_run_command(target, args, state_files[index - 1]),
                log_path=log_path,
            )
        )
    return specs


def is_incomplete_run(run_dir: Path) -> bool:
    """Check whether a run directory should be included in batch-resume discovery."""
    from .resume import detect_last_turn, validate_run_directory

    is_valid, _ = validate_run_directory(run_dir)
    if not is_valid:
        return False

    try:
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return True

    try:
        config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
        max_turns = int(config.get("max_turns", 0))
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        max_turns = 0

    completed_turns = detect_last_turn(run_dir)
    if max_turns and completed_turns < max_turns:
        return True

    return summary.get("status") != "completed"


def collect_batch_resume_runs(targets: list[Path]) -> list[Path]:
    """Expand batch-resume targets into concrete run directories."""
    collected: list[Path] = []

    for target in targets:
        if not target.exists():
            raise ValueError(f"Target does not exist: {target}")

        if (
            target.is_dir()
            and is_run_dirname(target.name)
            and (target / "config.json").is_file()
        ):
            collected.append(target)
            continue

        if target.is_dir() and target.name == "runs":
            collected.extend(
                run_dir for run_dir in iter_run_dirs(target) if is_incomplete_run(run_dir)
            )
            continue

        if target.is_dir() and (target / "runs").is_dir():
            runs_dir = target / "runs"
            collected.extend(
                run_dir for run_dir in iter_run_dirs(runs_dir) if is_incomplete_run(run_dir)
            )
            continue

        raise ValueError(f"Unsupported batch-resume target: {target}")

    deduped: list[Path] = []
    seen: set[Path] = set()
    for run_dir in collected:
        resolved = run_dir.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        deduped.append(run_dir)

    return deduped


def build_batch_resume_command(run_dir: Path, args: argparse.Namespace) -> list[str]:
    """Build the child command used for one batch resume job."""
    command = [
        sys.executable,
        "-u",
        "-m",
        "scenario_lab.cli",
        "resume",
        str(run_dir),
        "--no-progress",
    ]

    if args.turns is not None:
        command.extend(["--turns", str(args.turns)])

    if args.model:
        command.extend(["--model", args.model])

    if args.from_turn is not None:
        command.extend(["--from-turn", str(args.from_turn)])

    for override in args.override or []:
        command.extend(["--override", override])

    return command


def build_batch_resume_specs(run_dirs: list[Path], args: argparse.Namespace, batch_id: str) -> list[BatchJobSpec]:
    """Build batch-resume job specs."""
    specs: list[BatchJobSpec] = []
    for index, run_dir in enumerate(run_dirs, start=1):
        log_dir = run_dir.parent / "batch-logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / f"batch-resume-{batch_id}-{index:03d}-{sanitize_batch_label(run_dir)}.log"
        specs.append(
            BatchJobSpec(
                target=run_dir,
                command=build_batch_resume_command(run_dir, args),
                log_path=log_path,
            )
        )
    return specs


def truncate_batch_text(text: str, limit: int = 56) -> str:
    """Trim long status text for inline batch display."""
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..."


def normalize_batch_activity_text(text: str) -> str:
    """Map raw child output onto stable batch activity labels."""
    normalized = " ".join(text.split())
    if normalized.lower() in {"done", "complete", "completed"}:
        return "Done"
    return truncate_batch_text(normalized)


def summarize_batch_activity(text: str) -> str:
    """Convert verbose child output into short, stable batch activity labels."""
    normalized = " ".join(text.split())
    activity_aliases = {
        "Determining external events": "Determining events",
        "Getting actor actions": "Getting actions",
        "Updating metric rules": "Adjusting rules",
        "Updating metrics and narrative": "Updating metrics",
        "Validating constitutional constraints": "Validating contraints",
        "Updating historical summary": "Writing history",
    }
    if normalized in activity_aliases:
        return activity_aliases[normalized]
    return truncate_batch_text(normalized)


def batch_warning_is_new(warnings_before: int, view: BatchJobView, use_live: bool) -> bool:
    """True when a freshly consumed child line raised a new batch warning.

    The non-terminal fallback print must fire only on the transition, not
    whenever a warning is stored: otherwise the stored warning re-prints on
    every subsequent child output line (thousands of duplicates per batch).
    """
    return not use_live and bool(view.warning) and view.warning_count > warnings_before


def update_batch_view_from_line(view: BatchJobView, line: str):
    """Update one batch job's display state from a child output line."""
    text = line.strip()
    if not text:
        return

    turns_match = re.match(r"^Turns:\s+(?:(\d+)\s+to\s+)?(\d+)$", text)
    if turns_match:
        start_turn = turns_match.group(1)
        end_turn = turns_match.group(2)
        if start_turn:
            view.turn = f"{start_turn}-{end_turn}"
        elif view.turn == "-":
            view.turn = f"0/{end_turn}"
        return

    turn_match = re.match(r"^TURN\s+(\d+)(?:/(\d+))?:", text)
    if turn_match:
        current = turn_match.group(1)
        total = turn_match.group(2)
        view.turn = f"{current}/{total}" if total else current
        view.activity = "Running turn"
        return

    quiet_turn_match = re.match(r"^Turn\s+(\d+)/(\d+):", text)
    if quiet_turn_match:
        view.turn = f"{quiet_turn_match.group(1)}/{quiet_turn_match.group(2)}"
        view.activity = "Running turn"
        return

    step_match = re.match(r"^\[\d+/\d+\]\s+(.+?)\.\.\.$", text)
    if step_match:
        view.activity = summarize_batch_activity(step_match.group(1))
        return

    if text.startswith("Warning:") or text.startswith("⚠️") or " Warning:" in text:
        view.warning = truncate_batch_text(text)
        view.warning_count += 1
        return

    if text.startswith("❌"):
        view.warning = truncate_batch_text(text)
        view.warning_count += 1
        view.activity = "Error"
        return

    if text.startswith("SIMULATION COMPLETE") or text.startswith("RESUMED SIMULATION COMPLETE"):
        view.activity = "Finalizing"
        return

    if text.startswith("Cost report saved:"):
        view.activity = "Saving costs"
        return

    if text.startswith("Output directory:"):
        run_dir = text.partition(":")[2].strip()
        if run_dir:
            view.run_dir = run_dir
        view.activity = "Run dir ready"
        return

    if text.startswith("Results saved to:"):
        saved_path = text.partition(":")[2].strip()
        if saved_path:
            view.run_dir = Path(saved_path).name
        view.activity = "Saved results"
        return

    if text.startswith("Loading scenario from"):
        view.activity = "Loading scenario"
        return

    if text.startswith("Resuming run:"):
        resumed_path = text.partition(":")[2].strip()
        if resumed_path:
            view.run_dir = Path(resumed_path).name
        view.activity = "Loading run"
        return

    if text.startswith("→ ") or text.startswith("✓ "):
        view.activity = normalize_batch_activity_text(text[2:])
        return


def render_batch_table(
    title: str,
    views: list[BatchJobView],
    pending_count: int,
    running_count: int,
    completed_count: int,
    failed_count: int,
):
    """Render an inline table for batch progress."""
    from rich import box
    from rich.table import Table

    table = Table(title=title, box=box.SIMPLE_HEAVY)
    table.caption = (
        f"Pending: {pending_count}  Running: {running_count}  "
        f"Completed: {completed_count}  Failed: {failed_count}"
    )
    table.add_column("#", style="dim", width=4)
    table.add_column("Scenario", overflow="fold")
    table.add_column("Run", overflow="fold")
    table.add_column("Status", width=11)
    table.add_column("Turn", width=9)
    table.add_column("Activity", overflow="fold")
    table.add_column("Warning", overflow="fold")

    for index, view in enumerate(views, start=1):
        warning_text = ""
        if view.warning:
            warning_text = view.warning
            if view.warning_count > 1:
                warning_text = f"{warning_text} ({view.warning_count})"

        table.add_row(
            str(index),
            view.label,
            view.run_dir,
            view.status,
            view.turn,
            view.activity,
            warning_text,
        )

    return table


def execute_batch_specs(specs: list[BatchJobSpec], max_concurrency: int, title: str) -> tuple[list[BatchJobResult], list[tuple[Path, str]]]:
    """Run batch jobs with bounded concurrency and inline status updates."""
    from rich.console import Console
    from rich.live import Live

    views = [BatchJobView(label=sanitize_batch_label(spec.target)) for spec in specs]
    results: list[BatchJobResult] = []
    failures: list[tuple[Path, str]] = []

    console = Console()
    use_live = console.is_terminal

    pending = list(enumerate(specs, start=1))
    line_queue: "queue.Queue[tuple[int, str | None]]" = queue.Queue()
    active: dict[int, dict] = {}

    def start_job(job_id: int, spec: BatchJobSpec):
        view = views[job_id - 1]
        view.status = "starting"
        view.activity = "Launching"

        try:
            log_file = spec.log_path.open("w", encoding="utf-8")
            log_file.write(f"$ {' '.join(shlex.quote(part) for part in spec.command)}\n\n")
            log_file.flush()
            process = subprocess.Popen(
                spec.command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
        except Exception as exc:
            failures.append((spec.target, str(exc)))
            view.status = "failed"
            view.activity = "Launch error"
            view.warning = truncate_batch_text(str(exc))
            return

        def pump_output():
            try:
                assert process.stdout is not None
                for raw_line in process.stdout:
                    log_file.write(raw_line)
                    log_file.flush()
                    line_queue.put((job_id, raw_line.rstrip("\n")))
            finally:
                if process.stdout is not None:
                    process.stdout.close()
                line_queue.put((job_id, None))

        thread = threading.Thread(target=pump_output, daemon=True)
        thread.start()

        active[job_id] = {
            "spec": spec,
            "process": process,
            "log_file": log_file,
            "thread": thread,
            "output_done": False,
        }
        view.status = "running"
        view.activity = "Starting"

    def refresh_live(live):
        if not use_live:
            return
        pending_count = len(pending)
        running_count = sum(1 for view in views if view.status == "running")
        completed_count = sum(1 for view in views if view.status == "completed")
        failed_count = sum(1 for view in views if view.status == "failed")
        live.update(
            render_batch_table(
                title,
                views,
                pending_count,
                running_count,
                completed_count,
                failed_count,
            ),
            refresh=True,
        )

    def finalize_finished_jobs():
        finished_ids: list[int] = []
        for job_id, state in active.items():
            process = state["process"]
            if process.poll() is None or not state["output_done"]:
                continue

            view = views[job_id - 1]
            thread = state["thread"]
            thread.join(timeout=0.1)
            state["log_file"].close()

            result = BatchJobResult(
                target=state["spec"].target,
                returncode=process.returncode or 0,
                log_path=state["spec"].log_path,
            )
            results.append(result)

            if result.returncode == 0:
                view.status = "completed"
                view.activity = "Done"
            else:
                view.status = "failed"
                view.activity = f"Exit {result.returncode}"
                if not view.warning:
                    view.warning = f"Exited with code {result.returncode}"

            finished_ids.append(job_id)

        for job_id in finished_ids:
            active.pop(job_id, None)

    live = None
    if use_live:
        live = Live(
            render_batch_table(title, views, len(pending), 0, 0, 0),
            console=console,
            refresh_per_second=8,
        )
        live.start()

    try:
        while pending or active:
            while pending and len(active) < max_concurrency:
                job_id, spec = pending.pop(0)
                start_job(job_id, spec)
                refresh_live(live)

            try:
                job_id, line = line_queue.get(timeout=0.1)
                if job_id in active:
                    if line is None:
                        active[job_id]["output_done"] = True
                    else:
                        warnings_before = views[job_id - 1].warning_count
                        update_batch_view_from_line(views[job_id - 1], line)
                        if batch_warning_is_new(warnings_before, views[job_id - 1], use_live):
                            print(f"⚠️  {specs[job_id - 1].target}: {views[job_id - 1].warning}")
                refresh_live(live)
            except queue.Empty:
                pass

            finalize_finished_jobs()
            refresh_live(live)
    finally:
        if live is not None:
            live.stop()

    if use_live:
        console.print(
            render_batch_table(
                title,
                views,
                pending_count=0,
                running_count=0,
                completed_count=sum(1 for view in views if view.status == "completed"),
                failed_count=sum(1 for view in views if view.status == "failed"),
            )
        )

    return results, failures


def main():
    """CLI entry point."""
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Scenario Lab V4 - LLM-driven scenario simulation"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Run command (default)
    run_parser = subparsers.add_parser("run", help="Run a simulation")
    run_parser.add_argument("scenario", type=Path, help="Path to scenario directory")
    run_parser.add_argument(
        "--turns",
        type=int,
        default=None,
        help="Number of turns to run (default: from config)",
    )
    run_parser.add_argument(
        "--model", type=str, default=None, help="Override LLM model"
    )
    run_parser.add_argument(
        "--dry-run", action="store_true", help="Print prompts without calling LLM"
    )
    run_parser.add_argument(
        "--override",
        action="append",
        help="Override scenario config (e.g. 'output_language=Swedish' or 'llm.temperature=0.5')",
    )
    run_parser.add_argument(
        "--no-progress", action="store_true", help="Disable progress display"
    )
    run_parser.add_argument(
        "--quiet", action="store_true", help="Minimal output mode"
    )
    run_parser.add_argument(
        "--validate", action="store_true", help="Validate scenario before running"
    )
    run_parser.add_argument(
        "--skip-model-checks",
        action="store_true",
        help="Skip default model hygiene checks before running",
    )
    run_parser.add_argument(
        "--initial-state",
        type=str,
        default=None,
        help="JSON file with starting-state overrides (metric values and extra context)",
    )
    run_parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for the dice RNG (default: random 64-bit seed)",
    )
    run_parser.add_argument(
        "--log-llm-io",
        action="store_true",
        help="Write per-call LLM prompt/response transcripts to turn-XX/llm-io/",
    )
    run_parser.add_argument(
        "--output-subdir",
        type=str,
        default=None,
        help="Named subfolder under runs/ for this run (e.g. a batch arm)",
    )
    add_event_override_arguments(run_parser)

    # Batch run command
    batch_run_parser = subparsers.add_parser(
        "batch-run",
        help="Run multiple scenarios or variants in parallel",
    )
    batch_run_parser.add_argument(
        "targets",
        nargs="+",
        type=Path,
        help="Scenario directories or variant YAML files",
    )
    batch_run_parser.add_argument(
        "--variants",
        action="store_true",
        help="Expand directory targets to all YAML files in variants/",
    )
    batch_run_parser.add_argument(
        "--max-concurrency",
        type=int,
        default=4,
        help="Maximum number of runs to execute at the same time",
    )
    batch_run_parser.add_argument(
        "--turns",
        type=int,
        default=None,
        help="Number of turns to run for each scenario (default: from config)",
    )
    batch_run_parser.add_argument(
        "--model", type=str, default=None, help="Override LLM model for all batch jobs"
    )
    batch_run_parser.add_argument(
        "--override",
        action="append",
        help="Override scenario config for all batch jobs (repeatable)",
    )
    batch_run_parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate each scenario before running",
    )
    batch_run_parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="Run each resolved target N times",
    )
    batch_run_parser.add_argument(
        "--initial-states",
        type=str,
        default=None,
        help=(
            "Directory of JSON initial-state files; one distinct draw is assigned "
            "per run, in sorted order"
        ),
    )
    batch_run_parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Forward a fixed dice RNG seed to every job (shared across jobs)",
    )
    batch_run_parser.add_argument(
        "--log-llm-io",
        action="store_true",
        help="Forward --log-llm-io to every job",
    )
    batch_run_parser.add_argument(
        "--output-subdir",
        type=str,
        default=None,
        help="Named subfolder under runs/ shared by every job in the batch",
    )
    add_event_override_arguments(batch_run_parser)

    # Batch resume command
    batch_resume_parser = subparsers.add_parser(
        "batch-resume",
        help="Resume multiple runs in parallel",
    )
    batch_resume_parser.add_argument(
        "targets",
        nargs="+",
        type=Path,
        help="Run directories, runs/ directories, or scenario directories",
    )
    batch_resume_parser.add_argument(
        "--max-concurrency",
        type=int,
        default=4,
        help="Maximum number of resumes to execute at the same time",
    )
    batch_resume_parser.add_argument(
        "--turns",
        type=int,
        default=None,
        help="Total turns to run for each resumed scenario",
    )
    batch_resume_parser.add_argument(
        "--model", type=str, default=None, help="Override LLM model for all resumed jobs"
    )
    batch_resume_parser.add_argument(
        "--override",
        action="append",
        help="Override config for all resumed jobs (repeatable)",
    )
    batch_resume_parser.add_argument(
        "--from-turn",
        type=int,
        default=None,
        help="Force all resumes to load from a specific turn",
    )

    # Validate command
    describe_parser = subparsers.add_parser(
        "describe", help="Show a one-page overview of a scenario definition"
    )
    describe_parser.add_argument("scenario", type=Path, help="Path to scenario directory")
    describe_parser.add_argument("--json", action="store_true", help="Print JSON instead of markdown")
    describe_parser.add_argument("--output", type=Path, default=None, help="Write report to file")
    describe_parser.add_argument(
        "--initial-state",
        type=str,
        default=None,
        help="Apply a JSON starting-state draw before describing (inspect one draw)",
    )

    validate_parser = subparsers.add_parser("validate", help="Validate a scenario")
    validate_parser.add_argument("scenario", type=Path, help="Path to scenario directory")

    # Resume command
    resume_parser = subparsers.add_parser("resume", help="Resume an interrupted or completed run")
    resume_parser.add_argument("run_dir", type=Path, help="Path to run directory")
    resume_parser.add_argument("--turns", type=int, default=None, help="Total turns to run")
    resume_parser.add_argument("--model", type=str, default=None, help="Override all LLM models")
    resume_parser.add_argument("--override", action="append", help="Override config (e.g., 'llm.temperature=0.5')")
    resume_parser.add_argument("--from-turn", type=int, default=None, help="Resume after a specific turn (names the last complete turn; a turn interrupted between phases continues mid-turn automatically)")
    resume_parser.add_argument(
        "--no-progress", action="store_true", help="Disable progress display"
    )
    resume_parser.add_argument(
        "--log-llm-io",
        action="store_true",
        help="Write per-call LLM prompt/response transcripts to turn-XX/llm-io/",
    )

    # Branch command
    branch_parser = subparsers.add_parser("branch", help="Create a branch from an existing run")
    branch_parser.add_argument("run_dir", type=Path, help="Path to parent run directory")
    branch_parser.add_argument("--from-turn", type=int, required=True, help="Turn number to branch from")
    branch_parser.add_argument(
        "--from-phase",
        choices=["events", "actors"],
        default=None,
        help=(
            "Branch inside --from-turn, after this phase: the child keeps that "
            "turn's artifacts up to and including the phase and reruns the rest "
            "(e.g. --from-turn 5 --from-phase events keeps turn 5's events and "
            "redoes actors and world). Without it the branch point is the end "
            "of --from-turn."
        ),
    )
    branch_parser.add_argument("--turns", type=int, default=None, help="Total turns to run from branch point")
    branch_parser.add_argument("--modify-metric", action="append", help="Modify metric: 'metric_id=value'")
    branch_parser.add_argument("--modify-narrative", type=str, help="Replace narrative text")
    branch_parser.add_argument("--model", type=str, help="Override all LLM models")
    branch_parser.add_argument("--override", action="append", help="Override config values")
    branch_parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Override the dice RNG seed (default: keep parent run's seed)",
    )
    branch_parser.add_argument(
        "--force-event",
        action="append",
        default=None,
        metavar="EVENT_ID[@TURN]",
        help=(
            FORCE_EVENT_HELP + "; a bare EVENT_ID means the first turn the branch executes"
        ),
    )
    branch_parser.add_argument(
        "--suppress-event",
        action="append",
        default=None,
        metavar="EVENT_ID[@TURN]",
        help=(
            SUPPRESS_EVENT_HELP + "; a bare EVENT_ID means the first turn the branch executes"
        ),
    )
    branch_parser.add_argument(
        "--log-llm-io",
        action="store_true",
        help="Write per-call LLM prompt/response transcripts to turn-XX/llm-io/",
    )

    # Sample-actor command
    sample_parser = subparsers.add_parser(
        "sample-actor",
        help="Sample an actor's choice repeatedly under identical conditions",
    )
    sample_parser.add_argument(
        "target",
        type=Path,
        help="Run supplying the situation, or (turn 1 only) a scenario directory or variant YAML",
    )
    sample_parser.add_argument(
        "--turn", type=int, required=True, help="Turn whose actor step to sample"
    )
    sample_parser.add_argument(
        "--samples", type=int, default=10, help="How many responses to draw (default: 10)"
    )
    sample_parser.add_argument(
        "--actor", type=str, default=None, help="Actor id (default: the only actor)"
    )
    sample_parser.add_argument(
        "--events-from",
        type=Path,
        default=None,
        help="Borrow this run's events for the same turn instead of the target's",
    )
    sample_parser.add_argument(
        "--initial-state",
        type=Path,
        default=None,
        help="JSON file with starting-state overrides (turn 1 only)",
    )
    sample_parser.add_argument("--model", type=str, default=None, help="Override the actor model")
    sample_parser.add_argument(
        "--temperature", type=float, default=None, help="Override sampling temperature"
    )
    sample_parser.add_argument(
        "--max-concurrency", type=int, default=4, help="Samples drawn at once (default: 4)"
    )
    sample_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Where to write samples (default: <run>/turn-NN/actor-samples/)",
    )

    # Live-menu command (live workshop games)
    live_menu_parser = subparsers.add_parser(
        "live-menu",
        help="Generate printable per-actor menus for one live workshop turn",
    )
    live_menu_parser.add_argument(
        "target",
        type=Path,
        help="Scenario directory (turn 1: starts a new live game) or live run directory",
    )
    live_menu_parser.add_argument(
        "--turn", type=int, required=True, help="Turn to generate menus for"
    )
    live_menu_parser.add_argument(
        "--max-options", type=int, default=6, help="Options per actor at most (default: 6)"
    )
    live_menu_parser.add_argument(
        "--strategy",
        choices=["direct", "sample-distill"],
        default="direct",
        help="Menu strategy (default: direct)",
    )
    live_menu_parser.add_argument(
        "--samples",
        type=int,
        default=4,
        help="Drafts per actor for sample-distill (default: 4)",
    )
    live_menu_parser.add_argument(
        "--initial-state",
        type=Path,
        default=None,
        help="JSON file with starting-state overrides (scenario target only)",
    )
    live_menu_parser.add_argument("--model", type=str, default=None, help="Override all LLM models")
    live_menu_parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Dice RNG seed for a new live game (default: random)",
    )
    live_menu_parser.add_argument(
        "--skip-model-checks",
        action="store_true",
        help="Bypass the model hygiene prompt",
    )
    live_menu_parser.add_argument(
        "--override",
        action="append",
        default=None,
        help="Override config (e.g. 'output_language=German'); carried into every turn",
    )
    live_menu_parser.add_argument(
        "--log-llm-io",
        action="store_true",
        help="Write per-call LLM prompt/response transcripts to turn-XX/llm-io/",
    )
    live_menu_parser.add_argument(
        "--llm-actors",
        type=str,
        default=None,
        help="Comma-separated actors the model plays (no menu, no team), e.g. 'industry,media'",
    )
    live_menu_parser.add_argument(
        "--output-subdir",
        type=str,
        default=None,
        help="Subfolder under runs/ for a new live game (batches stay apart)",
    )

    # Live-resolve command (live workshop games)
    live_resolve_parser = subparsers.add_parser(
        "live-resolve",
        help="Resolve one live workshop turn from the teams' picks",
    )
    live_resolve_parser.add_argument("run_dir", type=Path, help="Path to live run directory")
    live_resolve_parser.add_argument(
        "--turn", type=int, required=True, help="Turn to resolve"
    )
    live_resolve_parser.add_argument(
        "--actor-action",
        action="append",
        default=None,
        help="Fix a pick non-interactively: 'actor_id=3' or 'actor_id=free text' (repeatable)",
    )
    live_resolve_parser.add_argument("--model", type=str, default=None, help="Override all LLM models")
    live_resolve_parser.add_argument(
        "--no-auto-menu",
        action="store_true",
        help="Do not auto-generate the next turn's menus after resolving",
    )
    live_resolve_parser.add_argument(
        "--log-llm-io",
        action="store_true",
        help="Write per-call LLM prompt/response transcripts to turn-XX/llm-io/",
    )
    live_resolve_parser.add_argument(
        "--llm-actors",
        type=str,
        default=None,
        help="Comma-separated actors the model plays (defaults to the menu.json record)",
    )
    live_resolve_parser.add_argument(
        "--override",
        action="append",
        default=None,
        help="Override config (e.g. 'output_language=German'); applied on top of the menu.json record and carried into later turns",
    )

    # Live launcher command (guided start/resume for workshop games)
    live_parser = subparsers.add_parser(
        "live",
        help="Start or resume a live workshop game, guided",
    )
    live_parser.add_argument(
        "target",
        type=Path,
        nargs="?",
        default=None,
        help="Scenario directory (new game) or live run directory (resume); "
        "skips the questions when given",
    )
    live_parser.add_argument(
        "--turn", type=int, default=None, help="Turn to prepare (default: 1 for a new game, next unfinished for a resume)"
    )
    live_parser.add_argument(
        "--scenarios",
        type=Path,
        default=Path("scenarios"),
        help="Directory holding scenario directories (default: scenarios)",
    )
    live_parser.add_argument(
        "--max-options", type=int, default=6, help="Options per actor at most (default: 6)"
    )
    live_parser.add_argument(
        "--strategy",
        choices=["direct", "sample-distill"],
        default="direct",
        help="Menu strategy (default: direct)",
    )
    live_parser.add_argument(
        "--samples",
        type=int,
        default=4,
        help="Drafts per actor for sample-distill (default: 4)",
    )
    live_parser.add_argument(
        "--initial-state",
        type=Path,
        default=None,
        help="JSON file with starting-state overrides (new game from a scenario only)",
    )
    live_parser.add_argument("--model", type=str, default=None, help="Override all LLM models")
    live_parser.add_argument(
        "--actor-action",
        action="append",
        default=None,
        help="Fix a pick non-interactively: 'actor_id=pick' (repeatable; "
        "used when resolving a pending turn without the picker)",
    )
    live_parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Dice RNG seed for a new live game (default: random)",
    )
    live_parser.add_argument(
        "--skip-model-checks",
        action="store_true",
        help="Bypass the model hygiene prompt",
    )
    live_parser.add_argument(
        "--override",
        action="append",
        default=None,
        help="Override config (e.g. 'output_language=German'); carried into every turn",
    )
    live_parser.add_argument(
        "--log-llm-io",
        action="store_true",
        help="Write per-call LLM prompt/response transcripts to turn-XX/llm-io/",
    )
    live_parser.add_argument(
        "--llm-actors",
        type=str,
        default=None,
        help="Comma-separated actors the model plays (no menu, no team)",
    )
    live_parser.add_argument(
        "--output-subdir",
        type=str,
        default=None,
        help="Subfolder under runs/ for a new live game (batches stay apart)",
    )

    # Market-check command (Game Master turn-1 pricing vs market snapshots)
    market_check_parser = subparsers.add_parser(
        "market-check",
        help="Compare turn-1 evaluated event probabilities with market snapshots",
    )
    market_check_parser.add_argument("run_dir", type=Path, help="Path to run directory")
    market_check_parser.add_argument("--json", action="store_true", help="Print JSON instead of text report")

    # Market-fetch command (current market figures, for snapshotting anchors)
    market_fetch_parser = subparsers.add_parser(
        "market-fetch",
        help="Fetch current Manifold/Polymarket figures for question URLs, or for a scenario's anchored events",
    )
    market_fetch_parser.add_argument(
        "targets",
        nargs="+",
        help="Question URL(s), or one scenario directory to re-check its anchored events (read-only)",
    )
    market_fetch_parser.add_argument("--json", action="store_true", help="Print JSON instead of text")

    # Costs command
    costs_parser = subparsers.add_parser("costs", help="Display cost report for a run")
    costs_parser.add_argument("run_dir", type=Path, help="Path to run directory")
    costs_parser.add_argument("--detailed", action="store_true", help="Show detailed breakdown by turn")

    analyze_parser = subparsers.add_parser("analyze", help="Generate a post-run analysis report")
    analyze_parser.add_argument("run_dir", type=Path, help="Path to run directory")
    analyze_parser.add_argument("--model", type=str, default=None, help="Override analysis model")
    analyze_parser.add_argument("--output", type=Path, default=None, help="Write report to a custom path")
    analyze_parser.add_argument("--json", action="store_true", help="Write structured JSON instead of markdown")
    analyze_parser.add_argument("--no-save", action="store_true", help="Print report summary only without saving")

    # Compare runs command
    compare_runs_parser = subparsers.add_parser(
        "compare-runs",
        help="Compare two saved runs for regressions or divergences",
    )
    compare_runs_parser.add_argument("baseline_run", type=Path, help="Baseline run directory")
    compare_runs_parser.add_argument("candidate_run", type=Path, help="Candidate run directory")
    compare_runs_parser.add_argument("--json", action="store_true", help="Print JSON instead of text report")
    compare_runs_parser.add_argument(
        "--fail-on-diff",
        action="store_true",
        help="Exit with status 1 if any differences are detected",
    )

    integrity_parser = subparsers.add_parser(
        "check-run-integrity",
        help="Run strict structural validation on a saved run",
    )
    integrity_parser.add_argument(
        "run_dir",
        type=Path,
        help="Run directory, runs/ directory, or scenario directory to validate",
    )
    integrity_parser.add_argument("--json", action="store_true", help="Print JSON instead of text report")
    integrity_parser.add_argument(
        "--max-runs",
        type=int,
        default=None,
        help="When checking a runs/ or scenario directory, only inspect the most recent N runs",
    )

    regression_parser = subparsers.add_parser(
        "check-regressions",
        help="Run a manifest of saved-run regression comparisons",
    )
    regression_parser.add_argument(
        "manifest",
        type=Path,
        help="Path to a regression manifest YAML or a scenario directory with regressions/",
    )
    regression_parser.add_argument("--json", action="store_true", help="Print JSON instead of text report")
    regression_parser.add_argument(
        "--fail-on-diff",
        action="store_true",
        help="Exit with status 1 if any comparison differs or errors",
    )

    distribution_parser = subparsers.add_parser(
        "compare-distributions",
        help="Compare output distributions across sets of saved runs",
    )
    distribution_parser.add_argument(
        "manifest",
        type=Path,
        help="Path to a distribution manifest YAML or a scenario directory with regressions/",
    )
    distribution_parser.add_argument("--json", action="store_true", help="Print JSON instead of text report")

    quality_parser = subparsers.add_parser(
        "quality-check",
        help="Run integrity, regression, and distribution checks for a target",
    )
    quality_parser.add_argument(
        "target",
        type=Path,
        help="Run directory, runs/ directory, scenario directory, or manifest-backed scenario target",
    )
    quality_parser.add_argument("--json", action="store_true", help="Print JSON instead of text report")
    quality_parser.add_argument(
        "--max-runs",
        type=int,
        default=None,
        help="When checking runs from a scenario or runs/ directory, only inspect the most recent N runs",
    )
    quality_parser.add_argument(
        "--fail-on-diff",
        action="store_true",
        help="Exit with status 1 when pairwise regression suites contain differences",
    )

    # Estimate command
    estimate_parser = subparsers.add_parser("estimate", help="Estimate costs before running")
    estimate_parser.add_argument("scenario", type=Path, help="Path to scenario directory")
    estimate_parser.add_argument("--turns", type=int, help="Number of turns (default: from config)")
    estimate_parser.add_argument("--model", type=str, help="Override all LLM models for estimation")

    refresh_pricing_parser = subparsers.add_parser(
        "refresh-pricing",
        help="Refresh the cached LLM pricing snapshot(s)",
    )
    refresh_pricing_parser.add_argument(
        "--json",
        action="store_true",
        help="Print refresh metadata as JSON",
    )
    refresh_pricing_parser.add_argument(
        "--provider",
        choices=["openrouter", "anthropic"],
        default=None,
        help="Refresh only this provider (default: all)",
    )

    # Calibrate command
    calibrate_parser = subparsers.add_parser(
        "calibrate",
        help="Analyze existing runs for scenario calibration (no API calls)",
    )
    calibrate_parser.add_argument("scenario", type=Path, help="Path to scenario directory")
    calibrate_parser.add_argument("--max-runs", type=int, default=None, help="Analyze most recent N runs")
    calibrate_parser.add_argument(
        "--filter",
        action="append",
        default=None,
        help="Restrict to runs matching KEY=VALUE cohort metadata (repeatable, e.g. subdir=arm-fast)",
    )
    calibrate_parser.add_argument("--json", action="store_true", help="Print JSON instead of text report")
    calibrate_parser.add_argument("--output", type=Path, default=None, help="Write report to file")

    # Ensemble command
    ensemble_parser = subparsers.add_parser(
        "ensemble",
        help="Analyze all completed runs of a scenario as an ensemble (no API calls)",
    )
    ensemble_parser.add_argument("scenario", type=Path, help="Path to scenario directory")
    ensemble_parser.add_argument("--max-runs", type=int, default=None, help="Analyze most recent N runs")
    ensemble_parser.add_argument(
        "--filter",
        action="append",
        dest="filters",
        metavar="KEY=VALUE",
        default=None,
        help="Restrict to runs whose metadata matches (repeatable; e.g. arm=fast)",
    )
    ensemble_parser.add_argument(
        "--group-by",
        metavar="KEY",
        default=None,
        help="Add a per-cohort comparison section (e.g. arm, scenario, initial_state)",
    )
    ensemble_parser.add_argument("--json", action="store_true", help="Print JSON instead of markdown report")
    ensemble_parser.add_argument("--output", type=Path, default=None, help="Write report to file")

    # Synthesize command
    synthesize_parser = subparsers.add_parser(
        "synthesize",
        help="Synthesize many completed runs into one report (uses the LLM)",
    )
    synthesize_parser.add_argument("scenario", type=Path, help="Path to scenario directory")
    synthesize_parser.add_argument(
        "--max-runs", type=int, default=None, help="Synthesize the most recent N completed runs"
    )
    synthesize_parser.add_argument(
        "--filter",
        action="append",
        dest="filters",
        metavar="KEY=VALUE",
        default=None,
        help="Restrict to runs whose metadata matches (repeatable; e.g. arm=fast)",
    )
    synthesize_parser.add_argument(
        "--group-by",
        metavar="KEY",
        default=None,
        help=(
            "Synthesize each cohort separately (saved under syntheses/), then one "
            "comparison call stitches them; e.g. arm, scenario, initial_state"
        ),
    )
    synthesize_parser.add_argument(
        "--model", type=str, default=None, help="Override the model used for the synthesis call"
    )
    synthesize_parser.add_argument(
        "--analysis-model",
        type=str,
        default=None,
        help="Override the model used for any missing per-run analyses",
    )
    synthesize_parser.add_argument(
        "--refresh-analyses",
        action="store_true",
        help="Regenerate every per-run analysis instead of reusing cached analysis.json files",
    )
    synthesize_parser.add_argument(
        "--max-concurrency",
        type=int,
        default=4,
        help="Parallel per-run analysis calls (default: 4)",
    )
    synthesize_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report which runs would need a new analysis, without making API calls",
    )
    synthesize_parser.add_argument("--json", action="store_true", help="Write structured JSON instead of markdown")
    synthesize_parser.add_argument("--output", type=Path, default=None, help="Write report to a custom path")
    synthesize_parser.add_argument(
        "--no-save", action="store_true", help="Print the report without saving it"
    )

    # Model sensitivity command
    model_sensitivity_parser = subparsers.add_parser(
        "model-sensitivity",
        help="Show how outcomes depend on which LLM was used (no API calls)",
    )
    model_sensitivity_parser.add_argument("scenario", type=Path, help="Path to scenario directory")
    model_sensitivity_parser.add_argument("--max-runs", type=int, default=None, help="Analyze most recent N runs")
    model_sensitivity_parser.add_argument("--json", action="store_true", help="Print JSON instead of markdown report")
    model_sensitivity_parser.add_argument("--output", type=Path, default=None, help="Write report to file")

    # Causal impact command
    causal_parser = subparsers.add_parser(
        "causal-impact",
        help="Estimate an event's causal effect via forced/suppressed branch batches",
    )
    causal_parser.add_argument(
        "target", type=Path, help="Scenario directory or parent run directory"
    )
    causal_parser.add_argument(
        "--event", action="append", dest="events", default=None,
        help="Event id to test (repeatable)",
    )
    causal_parser.add_argument(
        "--repeats", type=int, default=5,
        help="Seed-matched force/suppress pairs per event (default: 5)",
    )
    causal_parser.add_argument(
        "--from-turn", type=int, default=1, dest="from_turn",
        help="Branch point; overrides apply to the following turn (default: 1)",
    )
    causal_parser.add_argument("--turns", type=int, default=None, help="Total turns per branch")
    causal_parser.add_argument("--max-concurrency", type=int, default=2)
    causal_parser.add_argument("--seed", type=int, default=None, help="Base seed for matched pairs")
    causal_parser.add_argument(
        "--report-only", action="store_true",
        help="Analyze existing forced/suppressed branches without running new ones",
    )
    causal_parser.add_argument(
        "--dry-run", action="store_true",
        help="Print the planned branch commands without executing them",
    )
    causal_parser.add_argument("--json", action="store_true", help="Print JSON instead of markdown")
    causal_parser.add_argument("--output", type=Path, default=None, help="Write report to file")

    # Audit models command
    audit_models_parser = subparsers.add_parser(
        "audit-models",
        help="Audit configured LLM models for stale or risky selections",
    )
    audit_models_parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        default=Path("scenarios"),
        help="Path to a scenario, scenario config, or directory tree (default: scenarios/)",
    )
    audit_models_parser.add_argument("--json", action="store_true", help="Print JSON instead of text report")
    audit_models_parser.add_argument(
        "--offline",
        action="store_true",
        help="Skip the OpenRouter catalog check (withdrawn models, reasoning models)",
    )

    args = parser.parse_args()

    # Default to run if no command specified (backward compatibility)
    if args.command is None and hasattr(args, "scenario"):
        args.command = "run"
    elif args.command is None:
        parser.print_help()
        return

    if args.command == "batch-run":
        if args.max_concurrency < 1:
            print("❌ --max-concurrency must be at least 1")
            return 1
        if args.repeat < 1:
            print("❌ --repeat must be at least 1")
            return 1

        try:
            targets = normalize_batch_targets(args.targets, args.variants, args.repeat)
        except ValueError as e:
            print(f"❌ {e}")
            return 1

        if not targets:
            print("No batch targets resolved.")
            return 1

        if not validate_batch_event_overrides(targets, args):
            return 1

        batch_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        worker_count = min(args.max_concurrency, len(targets))
        print(f"Launching batch: {len(targets)} run(s)")
        print(f"Max concurrency: {worker_count}")

        if args.variants:
            print("Mode: variants")

        try:
            specs = build_batch_run_specs(targets, args, batch_id)
        except ValueError as e:
            print(f"❌ {e}")
            return 1
        results, failures = execute_batch_specs(specs, worker_count, "Batch Run Progress")

        success_count = sum(1 for result in results if result.returncode == 0)
        failed_results = [result for result in results if result.returncode != 0]
        total_failures = len(failed_results) + len(failures)

        print(f"\n{'='*60}")
        print("BATCH RUN COMPLETE")
        print(f"{'='*60}")
        print(f"Successful: {success_count}")
        print(f"Failed: {total_failures}")

        for result in failed_results:
            print(f"  - {result.target} (log: {result.log_path})")

        for target, error_text in failures:
            print(f"  - {target} (launch error: {error_text})")

        return 1 if total_failures else 0

    if args.command == "batch-resume":
        if args.max_concurrency < 1:
            print("❌ --max-concurrency must be at least 1")
            return 1

        try:
            run_dirs = collect_batch_resume_runs(args.targets)
        except ValueError as e:
            print(f"❌ {e}")
            return 1

        if not run_dirs:
            print("No incomplete runs found.")
            return 0

        batch_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        worker_count = min(args.max_concurrency, len(run_dirs))
        print(f"Launching batch resume: {len(run_dirs)} run(s)")
        print(f"Max concurrency: {worker_count}")

        specs = build_batch_resume_specs(run_dirs, args, batch_id)
        results, failures = execute_batch_specs(specs, worker_count, "Batch Resume Progress")

        success_count = sum(1 for result in results if result.returncode == 0)
        failed_results = [result for result in results if result.returncode != 0]
        total_failures = len(failed_results) + len(failures)

        print(f"\n{'='*60}")
        print("BATCH RESUME COMPLETE")
        print(f"{'='*60}")
        print(f"Successful: {success_count}")
        print(f"Failed: {total_failures}")

        for result in failed_results:
            print(f"  - {result.target} (log: {result.log_path})")

        for run_dir, error_text in failures:
            print(f"  - {run_dir} (launch error: {error_text})")

        return 1 if total_failures else 0

    if args.command == "causal-impact":
        from .causal import (
            analyze_causal_impact,
            format_causal_report,
            plan_causal_jobs,
        )

        target = args.target.resolve()

        # Resolve the scenario directory and the baseline parent run.
        def _is_baseline_completed(run_dir: Path) -> bool:
            try:
                config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
                summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return False
            return (
                summary.get("status") == "completed"
                and not config.get("event_overrides")
            )

        if is_run_dirname(target.name) and (target / "config.json").exists():
            parent_run = target
            scenario_dir = target.parent.parent
        else:
            scenario_dir = target
            runs_dir = scenario_dir / "runs"
            candidates = [
                d for d in iter_run_dirs(runs_dir)
                if _is_baseline_completed(d)
            ] if runs_dir.is_dir() else []
            if not candidates and not args.report_only:
                print(f"❌ No completed baseline run found in {runs_dir}")
                return 1
            parent_run = candidates[-1] if candidates else None

        # Resolve and validate target events.
        known_event_ids: set[str] = set()
        try:
            scenario = load_scenario(scenario_dir)
            known_event_ids = {event.id for event in scenario.events}
        except Exception as e:
            print(f"❌ Error loading scenario: {e}")
            return 1

        if not args.events:
            print("No --event given. Available events:")
            for eid in sorted(known_event_ids):
                print(f"  - {eid}")
            print(
                "\nTip: run 'ensemble' first and pick events with strong divergence "
                "associations, then rerun with --event <id>."
            )
            return 1

        unknown = sorted(set(args.events) - known_event_ids)
        if unknown:
            print(f"❌ Unknown event id(s): {', '.join(unknown)}")
            return 1

        if not args.report_only:
            jobs = plan_causal_jobs(
                parent_run,
                args.events,
                repeats=args.repeats,
                from_turn=args.from_turn,
                turns=args.turns,
                base_seed=args.seed,
            )
            print(f"Parent run: {parent_run}")
            print(
                f"Planned branches: {len(jobs)} "
                f"({args.repeats} seed-matched pair(s) per event, "
                f"overrides apply to turn {args.from_turn + 1})"
            )

            if args.dry_run:
                for job in jobs:
                    print(f"  [{job.event_id} {job.mode} seed={job.seed}] " + " ".join(job.command))
                return 0

            batch_id = datetime.now().strftime("%Y%m%d-%H%M%S")
            log_dir = scenario_dir / "runs" / "batch-logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            specs = [
                BatchJobSpec(
                    target=parent_run,
                    command=job.command,
                    log_path=log_dir / (
                        f"causal-{batch_id}-{index:03d}-{job.event_id}-{job.mode}.log"
                    ),
                )
                for index, job in enumerate(jobs, start=1)
            ]
            worker_count = min(args.max_concurrency, len(specs))
            results, failures = execute_batch_specs(
                specs, worker_count, "Causal Impact Branches"
            )
            failed = [r for r in results if r.returncode != 0]
            if failed or failures:
                print(f"\n⚠️  {len(failed) + len(failures)} branch job(s) failed:")
                for result in failed:
                    print(f"  - log: {result.log_path}")
                for job_target, error_text in failures:
                    print(f"  - {job_target} (launch error: {error_text})")

        # Analyze whatever forced/suppressed branches now exist.
        reports = []
        for event_id in args.events:
            try:
                reports.append(analyze_causal_impact(scenario_dir, event_id))
            except ValueError as e:
                print(f"⚠️  {event_id}: {e}")

        if not reports:
            print("❌ No analyzable forced/suppressed branch groups found.")
            return 1

        if args.json:
            output_text = json.dumps(reports, indent=2, ensure_ascii=False)
        else:
            output_text = "\n\n".join(format_causal_report(r) for r in reports)

        if args.output:
            args.output.write_text(output_text + "\n", encoding="utf-8")
            print(f"✓ Report written to {args.output}")
        else:
            print()
            print(output_text)
        return 0

    if args.command == "describe":
        from .describe import describe_scenario, format_describe_report

        try:
            overview = describe_scenario(
                args.scenario, initial_state=getattr(args, "initial_state", None)
            )
        except Exception as e:
            print(f"❌ Error describing scenario: {e}")
            return 1

        if args.json:
            output_text = json.dumps(overview, indent=2, ensure_ascii=False)
        else:
            output_text = format_describe_report(overview)

        if args.output:
            args.output.write_text(output_text + "\n", encoding="utf-8")
            print(f"✓ Overview written to {args.output}")
        else:
            print(output_text)
        return 0

    if args.command == "validate":
        print(f"Validating scenario: {args.scenario}...")
        result = validate_scenario(args.scenario)

        if result.errors:
            print("\n❌ Validation FAILED with the following errors:")
            for error in result.errors:
                print(f"  - {error}")
        else:
            print("\n✅ Scenario is valid!")

        if result.warnings:
            print("\n⚠️ Warnings:")
            for warning in result.warnings:
                print(f"  - {warning}")
        return

    if args.command == "market-fetch":
        from .market_sources import MarketError, fetch_quote, format_quote

        urls: list[tuple[str, Optional[object]]] = []
        for target in args.targets:
            if target.startswith(("http://", "https://")):
                urls.append((target, None))
                continue
            scenario_path = Path(target)
            if not scenario_path.exists():
                print(f"❌ Not a URL or an existing scenario: {target}")
                return 1
            scenario = load_scenario(scenario_path)
            anchored = [e for e in scenario.events if e.market_url]
            if not anchored:
                print(f"No anchored events in {target}")
            urls.extend((e.market_url, e) for e in anchored)

        results = []
        failed = False
        for url, event in urls:
            try:
                quote = fetch_quote(url)
            except MarketError as exc:
                failed = True
                results.append({"url": url, "event": getattr(event, "id", None), "error": str(exc)})
                continue
            entry = {
                "url": url,
                "event": getattr(event, "id", None),
                "source": quote.source,
                "title": quote.title,
                "probability": quote.probability,
                "figure": quote.figure,
                "retrieved": quote.retrieved,
                "closes": quote.closes,
            }
            if event is not None:
                entry["snapshot"] = event.market_probability
                entry["snapshot_retrieved"] = event.market_retrieved
            results.append(entry)

        if args.json:
            print(json.dumps(results, indent=2, ensure_ascii=False))
        else:
            for entry in results:
                label = f"[{entry['event']}] " if entry["event"] else ""
                if "error" in entry:
                    print(f"- {label}{entry['error']}")
                    continue
                print(f"- {label}{entry['title']}")
                print(f"    now {entry['figure']} ({entry['retrieved']}, {entry['source']}"
                      + (f", closes {entry['closes']}" if entry["closes"] else "") + ")")
                if "snapshot" in entry:
                    print(f"    snapshot {entry['snapshot'] or 'none'} ({entry['snapshot_retrieved'] or 'undated'})")
                else:
                    print(f"    **Market:** {entry['url']}")
                    print(f"    **Retrieved:** {entry['retrieved']}")
                    print(f"    **Market probability:** {entry['figure']}")
            print("\nRead-only: paste figures into events.md yourself (or via an approved update).")
        return 1 if failed else 0

    if args.command == "market-check":
        from .market_check import format_market_check, market_check

        report = market_check(args.run_dir)
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print(format_market_check(report))
        return 0

    if args.command == "costs":
        costs_file = args.run_dir / "costs.json"

        if not costs_file.exists():
            print(f"❌ No costs.json found in {args.run_dir}")
            print("   This run may not have cost tracking enabled.")
            return

        try:
            costs_data = json.loads(costs_file.read_text())
        except json.JSONDecodeError as e:
            print(f"❌ Error reading costs.json: {e}")
            return

        # Display cost report
        print("=" * 60)
        print("COST REPORT")
        print("=" * 60)
        print(f"Run: {args.run_dir.name}")
        print(f"\nTotal cost: ${costs_data['total_cost_usd']:.4f}")
        print(f"Total tokens: {costs_data['total_tokens']:,}")

        num_turns = len(costs_data.get('by_turn', []))
        if num_turns > 0:
            avg_cost = costs_data['total_cost_usd'] / num_turns
            avg_tokens = costs_data['total_tokens'] / num_turns
            print(f"Average per turn: ${avg_cost:.4f} ({avg_tokens:,.0f} tokens)")

        # By task summary
        if 'by_task_total' in costs_data:
            print("\nBy Task (Total):")
            sorted_tasks = sorted(
                costs_data['by_task_total'].items(),
                key=lambda x: x[1]['cost_usd'],
                reverse=True
            )
            for task_name, task_data in sorted_tasks:
                print(
                    f"  {task_name:20s}: ${task_data['cost_usd']:.4f} "
                    f"({task_data['tokens']:,} tokens, {task_data['calls']} calls)"
                )

        # By model summary
        if 'by_model' in costs_data:
            print("\nBy Model:")
            sorted_models = sorted(
                costs_data['by_model'].items(),
                key=lambda x: x[1]['cost_usd'],
                reverse=True
            )
            for model, data in sorted_models:
                print(
                    f"  {model:40s}: ${data['cost_usd']:.4f} "
                    f"({data['tokens']:,} tokens, {data['calls']} calls)"
                )

        # Detailed: by turn
        if args.detailed and 'by_turn' in costs_data:
            print("\nBy Turn:")
            for turn_data in costs_data['by_turn']:
                turn = turn_data['turn']
                print(
                    f"  Turn {turn:2d}: ${turn_data['cost_usd']:.4f} "
                    f"({turn_data['tokens']:,} tokens)"
                )

                # Task breakdown for this turn
                if 'by_task' in turn_data:
                    for task_name, task_data in sorted(turn_data['by_task'].items()):
                        print(
                            f"    {task_name:18s}: ${task_data['cost_usd']:.4f} "
                            f"({task_data['tokens']:,} tokens)"
                        )

        print("=" * 60)
        return

    if args.command == "analyze":
        try:
            result = generate_run_analysis(
                args.run_dir,
                model=args.model,
                output_path=args.output,
                json_output=args.json,
                no_save=args.no_save,
            )
        except Exception as e:
            print(f"❌ Run analysis failed: {e}")
            return 1

        if result.output_path is not None:
            print(f"Analysis saved to: {result.output_path}")
        elif not args.no_save:
            print("Analysis generated.")

        if result.summary_text:
            print()
            print(result.summary_text)

        return 0

    if args.command == "compare-runs":
        from .regression import compare_runs, format_run_comparison

        try:
            report = compare_runs(args.baseline_run, args.candidate_run)
        except Exception as e:
            print(f"❌ Run comparison failed: {e}")
            return 1

        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print(format_run_comparison(report))

        return 1 if args.fail_on_diff and report["has_differences"] else 0

    if args.command == "check-run-integrity":
        from .regression import (
            check_run_integrity,
            format_integrity_suite,
            format_run_integrity,
            summarize_integrity_reports,
        )

        try:
            run_dirs = resolve_integrity_targets(args.run_dir, max_runs=args.max_runs)
        except Exception as e:
            print(f"❌ Integrity check failed: {e}")
            return 1

        reports = [check_run_integrity(run_dir) for run_dir in run_dirs]
        if len(reports) == 1 and run_dirs[0] == args.run_dir:
            report = reports[0]
            if args.json:
                print(json.dumps(report, indent=2, ensure_ascii=False))
            else:
                print(format_run_integrity(report))
            return 0 if report["is_valid"] else 1

        summary = summarize_integrity_reports(reports, str(args.run_dir.resolve()))
        if args.json:
            print(json.dumps(summary, indent=2, ensure_ascii=False))
        else:
            print(format_integrity_suite(summary))
        return 0 if summary["invalid_count"] == 0 else 1

    if args.command == "check-regressions":
        from .regression import format_regression_suite, run_regression_suite

        try:
            manifests = resolve_regression_manifests(args.manifest, "pairwise")
        except Exception as e:
            print(f"❌ Regression check failed: {e}")
            return 1

        reports = [run_regression_suite(manifest) for manifest in manifests]

        if args.json:
            payload = reports[0] if len(reports) == 1 else {"reports": reports}
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            for index, report in enumerate(reports):
                if index:
                    print()
                print(format_regression_suite(report))

        should_fail = any(report["has_differences"] or report["has_errors"] for report in reports)
        return 1 if args.fail_on_diff and should_fail else 0

    if args.command == "compare-distributions":
        from .regression import compare_distributions, format_distribution_comparison

        try:
            manifests = resolve_regression_manifests(args.manifest, "distribution")
        except Exception as e:
            print(f"❌ Distribution comparison failed: {e}")
            return 1

        reports = [compare_distributions(manifest) for manifest in manifests]

        if args.json:
            payload = reports[0] if len(reports) == 1 else {"reports": reports}
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            for index, report in enumerate(reports):
                if index:
                    print()
                print(format_distribution_comparison(report))
        return 0 if all(report["error_count"] == 0 for report in reports) else 1

    if args.command == "quality-check":
        from .regression import (
            check_run_integrity,
            compare_distributions,
            run_regression_suite,
            summarize_integrity_reports,
        )

        try:
            run_dirs = resolve_integrity_targets(args.target, max_runs=args.max_runs)
        except Exception as e:
            print(f"❌ Quality check failed during integrity target resolution: {e}")
            return 1

        integrity_reports = [check_run_integrity(run_dir) for run_dir in run_dirs]
        integrity_summary = summarize_integrity_reports(
            integrity_reports,
            str(args.target.resolve()),
        )

        regression_reports: list[dict] = []
        distribution_reports: list[dict] = []
        if args.target.is_dir() and (args.target / "regressions").is_dir():
            try:
                manifests = resolve_regression_manifests(args.target, "pairwise")
                regression_reports = [run_regression_suite(manifest) for manifest in manifests]
            except ValueError:
                regression_reports = []

            try:
                manifests = resolve_regression_manifests(args.target, "distribution")
                distribution_reports = [compare_distributions(manifest) for manifest in manifests]
            except ValueError:
                distribution_reports = []

        report = build_quality_report(
            args.target,
            integrity_summary,
            regression_reports,
            distribution_reports,
        )

        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print(format_quality_report(report))

        has_invalid_integrity = integrity_summary["invalid_count"] > 0
        has_regression_errors = any(item["has_errors"] for item in regression_reports)
        has_distribution_errors = any(item["error_count"] > 0 for item in distribution_reports)
        has_regression_diffs = any(item["has_differences"] for item in regression_reports)

        should_fail = has_invalid_integrity or has_regression_errors or has_distribution_errors
        if args.fail_on_diff:
            should_fail = should_fail or has_regression_diffs
        return 1 if should_fail else 0

    if args.command == "estimate":
        from .estimator import CostEstimator, format_estimate_report

        print(f"Loading scenario: {args.scenario}...")
        try:
            scenario = load_scenario(args.scenario)
        except Exception as e:
            print(f"❌ Error loading scenario: {e}")
            return

        # Override model if specified
        if args.model:
            apply_model_override(scenario.config.llm, args.model)

        # Determine number of turns
        num_turns = args.turns or scenario.config.max_turns

        # Estimate costs
        print(f"Estimating costs for {num_turns} turns...\n")
        estimator = CostEstimator(scenario)
        estimate = estimator.estimate_costs(num_turns)

        # Display report
        report = format_estimate_report(estimate, scenario.config.name, num_turns)
        print(report)
        return

    if args.command == "refresh-pricing":
        from .pricing import OpenRouterPricingCache, AnthropicPricingCache

        provider_filter = getattr(args, "provider", None)
        results = []

        providers_to_refresh = []
        if provider_filter in (None, "openrouter"):
            providers_to_refresh.append(("openrouter", OpenRouterPricingCache()))
        if provider_filter in (None, "anthropic"):
            providers_to_refresh.append(("anthropic", AnthropicPricingCache()))

        if not args.json:
            label = provider_filter or "all"
            print(f"Refreshing pricing cache ({label})...")

        any_failure = False
        for provider_name, cache in providers_to_refresh:
            ok = cache.refresh()
            if ok:
                snapshot = cache._snapshot or {"models": {}, "fetched_at": None}
                results.append({
                    "provider": provider_name,
                    "status": "ok",
                    "cache_path": str(cache.cache_path),
                    "fetched_at": snapshot.get("fetched_at"),
                    "model_count": len(snapshot.get("models", {})),
                })
            else:
                any_failure = True
                results.append({
                    "provider": provider_name,
                    "status": "error",
                    "cache_path": str(cache.cache_path),
                    "message": f"Could not fetch pricing from {provider_name}.",
                })

        if args.json:
            print(json.dumps(results, indent=2, ensure_ascii=False))
        else:
            for entry in results:
                if entry["status"] == "ok":
                    print(
                        f"  ✅ {entry['provider']}: {entry['model_count']} models "
                        f"(fetched_at: {entry['fetched_at']})"
                    )
                else:
                    print(f"  ❌ {entry['provider']}: {entry['message']}")

        return 1 if any_failure else 0

    if args.command == "ensemble":
        from .cohorts import parse_filter
        from .ensemble import analyze_ensemble, format_ensemble_report

        scenario_dir = args.scenario if args.scenario.is_dir() else args.scenario.parent
        print(f"Analyzing ensemble for: {scenario_dir}")

        try:
            filters = [parse_filter(spec) for spec in (args.filters or [])]
            analysis = analyze_ensemble(
                scenario_dir, max_runs=args.max_runs, filters=filters, group_by=args.group_by
            )
        except Exception as e:
            print(f"❌ Ensemble analysis failed: {e}")
            return 1

        if args.json:
            report = json.dumps(analysis, indent=2, ensure_ascii=False)
        else:
            report = format_ensemble_report(analysis)

        if args.output:
            args.output.write_text(report, encoding="utf-8")
            print(f"✅ Ensemble report written to: {args.output}")
        else:
            print(report)
        return

    if args.command == "synthesize":
        from .cohorts import apply_filters, parse_filter, partition_runs
        from .ensemble import _discover_completed_runs
        from .synthesis import read_cached_analysis, synthesize_scenario

        scenario_dir = args.scenario if args.scenario.is_dir() else args.scenario.parent

        try:
            filters = [parse_filter(spec) for spec in (args.filters or [])]
        except ValueError as e:
            print(f"❌ {e}")
            return 1

        if args.dry_run:
            run_dirs = _discover_completed_runs(scenario_dir, args.max_runs)
            if not run_dirs:
                print(f"❌ No completed runs found in: {scenario_dir / 'runs'}")
                return 1

            if filters:
                run_dirs, excluded = apply_filters(run_dirs, filters)
                print(
                    f"Filter {' AND '.join(f'{k}={v}' for k, v in filters)}: "
                    f"{len(run_dirs)} of {len(run_dirs) + len(excluded)} runs match"
                )
                if not run_dirs:
                    return 1

            if args.group_by:
                groups = partition_runs(run_dirs, args.group_by)
                total_missing = 0
                print(f"Grouped by '{args.group_by}': {len(groups)} cohort(s)")
                for value, dirs in groups:
                    missing = sum(
                        1
                        for d in dirs
                        if args.refresh_analyses or read_cached_analysis(d) is None
                    )
                    total_missing += missing
                    print(
                        f"  - {value}: {len(dirs)} runs "
                        f"({len(dirs) - missing} cached analyses, {missing} to generate)"
                    )
                calls = len(groups) + 1
                print()
                print(
                    f"Then {len(groups)} group synthesis calls + 1 comparison call "
                    f"({total_missing} per-run analyses to generate first)."
                )
                print(f"Total LLM calls after analyses: {calls}")
                return 0

            missing = [
                d for d in run_dirs
                if args.refresh_analyses or read_cached_analysis(d) is None
            ]
            print(f"Completed runs: {len(run_dirs)}")
            print(f"Cached analyses reusable: {len(run_dirs) - len(missing)}")
            print(f"Per-run analyses to generate: {len(missing)}")
            for run_dir in missing:
                print(f"  - {run_dir.name}")
            print()
            print(f"Then 1 synthesis call over {len(run_dirs)} runs.")
            return 0

        print(f"Synthesizing runs for: {scenario_dir}")

        def _report_progress(run_dir: Path, status: str) -> None:
            if status.startswith("cohort:"):
                _, value, count = status.split(":", 2)
                print(f"\n▶ Cohort '{value}' ({count} runs)")
            elif status != "reused":
                print(f"  {status}: {run_dir.name}")

        try:
            result = synthesize_scenario(
                scenario_dir,
                max_runs=args.max_runs,
                model=args.model,
                analysis_model=args.analysis_model,
                refresh_analyses=args.refresh_analyses,
                max_concurrency=args.max_concurrency,
                output_path=args.output,
                json_output=args.json,
                no_save=args.no_save,
                on_progress=_report_progress,
                filters=filters,
                group_by=args.group_by,
            )
        except Exception as e:
            print(f"❌ Synthesis failed: {e}")
            return 1

        coverage = result.coverage
        print(
            f"Runs synthesized: {result.num_runs} "
            f"({coverage.reused} cached, {coverage.generated} newly analyzed, "
            f"{len(coverage.failures)} failed)"
        )
        if coverage.failures:
            for run_dir, error in coverage.failures:
                print(f"  ⚠️  {run_dir.name}: {error}")
        if result.cohorts:
            print(f"Compared {len(result.cohorts)} cohort syntheses:")
            for cohort in result.cohorts:
                dest = (
                    f" -> {cohort.result.output_path.name}"
                    if cohort.result.output_path is not None
                    else ""
                )
                print(f"  - {cohort.cohort}: {cohort.n_runs} runs{dest}")
        if result.prompt_context_mode != "full":
            print(f"Prompt context density: {result.prompt_context_mode}")

        if result.output_path is not None:
            print(f"✅ Synthesis written to: {result.output_path}")
        if args.no_save:
            print()
            print(result.report)
        elif result.summary_text:
            print()
            print(result.summary_text)

        return 0

    if args.command == "model-sensitivity":
        from .model_sensitivity import analyze_model_sensitivity, format_model_sensitivity_report

        scenario_dir = args.scenario if args.scenario.is_dir() else args.scenario.parent
        print(f"Analyzing model sensitivity for: {scenario_dir}")

        try:
            analysis = analyze_model_sensitivity(scenario_dir, max_runs=args.max_runs)
        except Exception as e:
            print(f"❌ Model sensitivity analysis failed: {e}")
            return 1

        if args.json:
            report = json.dumps(analysis, indent=2, ensure_ascii=False)
        else:
            report = format_model_sensitivity_report(analysis)

        if args.output:
            args.output.write_text(report, encoding="utf-8")
            print(f"✅ Model sensitivity report written to: {args.output}")
        else:
            print(report)
        return

    if args.command == "calibrate":
        from .calibration import analyze_runs, format_analysis_report
        from .cohorts import parse_filter

        scenario_dir = args.scenario if args.scenario.is_dir() else args.scenario.parent
        print(f"Analyzing runs for: {scenario_dir}")

        try:
            filters = [parse_filter(spec) for spec in (args.filter or [])]
            analysis = analyze_runs(scenario_dir, max_runs=args.max_runs, filters=filters or None)
        except Exception as e:
            print(f"❌ Calibration analysis failed: {e}")
            return

        if args.json:
            report = json.dumps(analysis, indent=2, ensure_ascii=False)
        else:
            report = format_analysis_report(analysis)

        if args.output:
            args.output.write_text(report, encoding="utf-8")
            print(f"✅ Calibration report written to: {args.output}")
        else:
            print(report)
        return

    if args.command == "audit-models":
        try:
            report = audit_model_configs(args.path)
        except Exception as e:
            print(f"❌ Model audit failed: {e}")
            return

        if not args.offline:
            from .model_audit import audit_catalog_availability

            catalog_findings = audit_catalog_availability(args.path)
            if catalog_findings:
                report.findings.extend(catalog_findings)
            elif not args.json:
                print("(catalog check skipped or clean – no network, no key, or nothing found)")

        if args.json:
            print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(format_model_audit_report(report))
        return

    if args.command == "resume":
        from .resume import (
            detect_last_phase,
            detect_last_turn,
            load_initial_scenario,
            load_run_state,
            next_phase,
            validate_run_directory,
        )

        print(f"Resuming run: {args.run_dir}")

        # Validate
        is_valid, errors = validate_run_directory(args.run_dir)
        if not is_valid:
            print(f"❌ Invalid run directory:")
            for error in errors:
                print(f"  - {error}")
            return 1

        # Determine resume point
        from_turn = (
            args.from_turn
            if args.from_turn is not None
            else detect_last_turn(args.run_dir)
        )
        # A turn interrupted between phases keeps its completed phases on
        # disk; continue it mid-turn instead of replaying it. ("world" here
        # cannot happen: detect_last_turn would have counted the turn.)
        start_phase = "events"
        partial = detect_last_phase(args.run_dir, from_turn + 1)
        if partial in ("events", "actors"):
            start_phase = next_phase(partial)
        if from_turn == 0 and partial is None:
            print("❌ No completed turns found")
            return 1
        print(f"  Resuming from turn {from_turn}")

        # Load state
        if from_turn == 0:
            scenario = load_initial_scenario(args.run_dir)
            loaded_turn = 0
            print("  ✓ Loaded initial scenario state (first turn interrupted)")
        else:
            scenario, loaded_turn = load_run_state(args.run_dir, from_turn)
            print(f"  ✓ Loaded scenario state from turn {loaded_turn}")
        if start_phase != "events":
            print(f"  → Continuing turn {from_turn + 1} from the {start_phase} phase")

        # Restore the dice RNG seed from config.json so rolls stay reproducible.
        # Legacy runs without a seed get a fresh one written back to config.json.
        config_path = args.run_dir / "config.json"
        run_config = {}
        if config_path.exists():
            try:
                run_config = json.loads(config_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                run_config = {}
        saved_seed = run_config.get("random_seed") if isinstance(run_config, dict) else None
        if isinstance(saved_seed, int):
            scenario.config.random_seed = saved_seed
            print(f"  Random seed: {saved_seed}")
        else:
            scenario.config.random_seed = random.getrandbits(64)
            if config_path.exists() and isinstance(run_config, dict):
                run_config["random_seed"] = scenario.config.random_seed
                config_path.write_text(
                    json.dumps(run_config, indent=2, ensure_ascii=False), encoding="utf-8"
                )
            print(f"  Random seed: {scenario.config.random_seed} (generated for legacy run)")

        if getattr(args, "log_llm_io", False):
            scenario.config.logging.llm_io = True

        # Honour the forced/suppressed events the run was started with. Turns
        # already executed are unaffected; an interrupted turn whose events
        # phase finished keeps the events it recorded.
        from .models import EventOverrides

        recorded_overrides = EventOverrides.from_dict(
            run_config.get("event_overrides") if isinstance(run_config, dict) else None
        )
        if recorded_overrides is not None:
            from .event_forcing import describe_overrides

            scenario.config.event_overrides = recorded_overrides
            print(f"  Event overrides (recorded): {describe_overrides(recorded_overrides)}")

        # Apply overrides (reuse existing logic from run command)
        if args.override:
            for override in args.override:
                if "=" not in override:
                    print(f"Warning: Invalid override format '{override}', skipping. Use 'key=value'.")
                    continue

                key_path, value = override.split("=", 1)
                keys = key_path.split(".")

                # Try to convert value to int/float/bool
                if value.lower() == "true":
                    value = True
                elif value.lower() == "false":
                    value = False
                else:
                    try:
                        if "." in value:
                            value = float(value)
                        else:
                            value = int(value)
                    except ValueError:
                        pass  # Keep as string

                # Navigate to the correct object
                target = scenario.config
                for i, key in enumerate(keys[:-1]):
                    if hasattr(target, key):
                        target = getattr(target, key)
                    elif isinstance(target, dict) and key in target:
                        target = target[key]
                    else:
                        print(f"Warning: Could not find key '{key}' in path '{key_path}', skipping override.")
                        target = None
                        break

                if target is not None:
                    last_key = keys[-1]
                    if hasattr(target, last_key):
                        setattr(target, last_key, value)
                        print(f"  → Overrode {key_path} = {value}")
                    elif isinstance(target, dict):
                        target[last_key] = value
                        print(f"  → Overrode {key_path} = {value}")
                    else:
                        try:
                            setattr(target, last_key, value)
                            print(f"  → Overrode {key_path} = {value}")
                        except Exception as e:
                            print(f"Warning: Could not set '{last_key}' on {type(target)}: {e}")

        if args.model:
            apply_model_override(scenario.config.llm, args.model)
            print(f"  → Overrode all models to: {args.model}")

        # Setup OutputManager for existing directory. The run may sit in an
        # output subfolder (runs/<sub>/run-*); resolve the scenario dir from
        # the run itself rather than assuming a fixed depth.
        from .resume import get_scenario_path_from_run

        try:
            scenario_dir = get_scenario_path_from_run(args.run_dir)
        except ValueError:
            scenario_dir = args.run_dir.parent.parent
        output_manager = OutputManager(scenario, scenario_dir)
        output_manager.run_dir = args.run_dir  # Use existing directory

        num_turns = args.turns or scenario.config.max_turns
        start_turn = loaded_turn + 1
        if start_turn > num_turns and start_phase != "events":
            # The interrupted turn lies beyond the requested range, but it is
            # still unfinished business: complete its remaining phases first.
            num_turns = start_turn

        # Update summary.json resume metadata
        summary_path = args.run_dir / "summary.json"
        summary = json.loads(summary_path.read_text())
        summary["resumed_at"] = datetime.now().isoformat()
        summary["resumed_from_turn"] = loaded_turn
        summary["resumed_from_phase"] = start_phase
        if start_turn <= num_turns:
            summary["status"] = "running"
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False))

        # Run simulation
        print(f"\nContinuing simulation from turn {start_turn}")
        print(f"LLM Configuration:")
        print(f"  Events: {scenario.config.llm.events}")
        actors_cfg = scenario.config.llm.actors
        if isinstance(actors_cfg, dict):
            print(f"  Actors:")
            for actor_id, model in actors_cfg.items():
                print(f"    {actor_id}: {model}")
        else:
            print(f"  Actors: {actors_cfg} (all)")
        print(f"  Rules: {scenario.config.llm.rules}")
        print(f"  Metrics: {scenario.config.llm.metrics}")
        print(f"Turns: {start_turn} to {num_turns}")

        if start_turn > num_turns:
            print("No additional turns to run. Finalizing existing run state.")
            output_manager.finalize_summary([])
            print(f"\n{'='*60}")
            print(f"RESUMED SIMULATION COMPLETE")
            print(f"{'='*60}")
            print(f"Results saved to: {args.run_dir}")
            return 0

        results = run_simulation(
            scenario,
            llm_client=None,
            num_turns=num_turns,
            output_manager=output_manager,
            start_turn=start_turn,
            start_phase=start_phase,
        )

        # Finalize
        output_manager.finalize_summary(results)
        print(f"\n{'='*60}")
        print(f"RESUMED SIMULATION COMPLETE")
        print(f"{'='*60}")
        print(f"Results saved to: {args.run_dir}")
        return 0

    if args.command == "live-menu":
        return run_live_menu_command(args)

    if args.command == "live-resolve":
        return run_live_resolve_command(args)

    if args.command == "live":
        return run_live_command(args)

    if args.command == "sample-actor":
        from .actor_sampling import is_run_dir, sample_actor, write_samples

        if args.output:
            output_dir = args.output
        elif is_run_dir(args.target):
            output_dir = args.target / f"turn-{args.turn:02d}" / "actor-samples"
        else:
            # Sampling a scenario's opening move, before any run exists: keep
            # the samples beside the scenario rather than inventing a run.
            scenario_dir = args.target if args.target.is_dir() else args.target.parent
            if scenario_dir.name == "variants":
                scenario_dir = scenario_dir.parent
            output_dir = (
                scenario_dir / "actor-samples" / f"{args.target.stem}-turn-{args.turn:02d}"
            )

        print(f"Sampling actor choices from: {args.target}")
        print(f"  Turn: {args.turn}   Samples: {args.samples}")
        if args.events_from:
            print(f"  Events borrowed from: {args.events_from}")
        if args.initial_state:
            print(f"  Starting state: {args.initial_state}")

        # Persist each sample the moment it lands, so an interrupted sampling
        # run keeps whatever it already paid for.
        output_dir.mkdir(parents=True, exist_ok=True)
        landed = [0]

        def on_sample(sample):
            (output_dir / f"sample-{sample.index:02d}.md").write_text(
                sample.content, encoding="utf-8"
            )
            landed[0] += 1
            print(f"  → sample {landed[0]}/{args.samples}")

        try:
            result = sample_actor(
                args.target,
                turn=args.turn,
                samples=args.samples,
                actor_id=args.actor,
                events_from=args.events_from,
                initial_state=args.initial_state,
                model=args.model,
                temperature=args.temperature,
                max_concurrency=args.max_concurrency,
                on_sample=on_sample,
            )
        except ValueError as e:
            print(f"❌ Error: {e}")
            return 1

        write_samples(result, output_dir)

        events = [event.get("id") for event in result.triggered_events]
        print(f"\n{'='*60}")
        print("ACTOR SAMPLING COMPLETE")
        print(f"{'='*60}")
        print(f"Actor:       {result.actor_id}")
        print(f"Model:       {result.model} @ temperature {result.temperature}")
        print(f"Conditions:  turn {result.turn}, events: {', '.join(events) or '(none)'}")
        print(f"Prompt hash: {result.prompt_hash} (identical for all samples)")
        print(f"Cost:        ${result.total_cost_usd:.4f} ({result.total_tokens:,} tokens)")
        print(f"Written to:  {output_dir}")
        return 0

    if args.command == "branch":
        from .resume import (
            load_run_state,
            create_branch,
            get_scenario_path_from_run,
            load_initial_scenario,
            next_phase,
            persist_scenario_state_at_turn,
            sync_summary_turn_state,
        )

        print(f"Creating branch from: {args.run_dir}")
        from_phase = getattr(args, "from_phase", None)
        if from_phase:
            print(f"  Branch point: Turn {args.from_turn}, after the {from_phase} phase")
            if args.force_event or args.suppress_event:
                print(
                    "❌ Error: --force-event/--suppress-event shape the events "
                    "phase, which a --from-phase branch keeps from the parent. "
                    "Branch at the end of the previous turn instead."
                )
                return 1
            if args.from_turn == 1 and (args.modify_metric or args.modify_narrative):
                print(
                    "❌ Error: --modify-metric/--modify-narrative edit the state "
                    "at the end of the previous turn, and turn 1 has none."
                )
                return 1
        else:
            print(f"  Branch point: Turn {args.from_turn}")

        # Parse state modifications
        state_mods = {}
        if args.modify_metric:
            state_mods["metrics"] = {}
            for mod in args.modify_metric:
                if "=" not in mod:
                    print(f"Warning: Invalid metric modification format '{mod}', skipping. Use 'metric_id=value'.")
                    continue
                metric_id, value = mod.split("=", 1)
                try:
                    state_mods["metrics"][metric_id] = float(value)
                except ValueError:
                    print(f"Warning: Invalid metric value '{value}' for metric '{metric_id}', skipping.")
                    continue

        if args.modify_narrative:
            state_mods["narrative"] = args.modify_narrative

        # Parse config overrides
        config_overrides = {}
        if args.override:
            for override in args.override:
                if "=" not in override:
                    print(f"Warning: Invalid override format '{override}', skipping. Use 'key=value'.")
                    continue
                key, value = override.split("=", 1)
                config_overrides[key] = value

        if args.model:
            config_overrides["llm.events"] = args.model
            config_overrides["llm.actors"] = args.model
            config_overrides["llm.rules"] = args.model
            config_overrides["llm.metrics"] = args.model
            config_overrides["llm.summary"] = args.model
            config_overrides["llm.referee"] = args.model

        # Seed override: keep parent's seed by default, override if --seed given.
        if getattr(args, "seed", None) is not None:
            config_overrides["random_seed"] = args.seed

        # Determine output location
        try:
            scenario_path = get_scenario_path_from_run(args.run_dir)
            output_base = scenario_path if scenario_path.is_dir() else scenario_path.parent
        except Exception as e:
            print(f"❌ Error determining scenario path: {e}")
            return

        # Create branch
        try:
            new_run_dir = create_branch(
                args.run_dir,
                args.from_turn,
                output_base,
                state_modifications=state_mods if state_mods else None,
                config_overrides=config_overrides if config_overrides else None,
                from_phase=from_phase,
            )
            print(f"  ✓ Created branch: {new_run_dir.name}")
        except Exception as e:
            print(f"❌ Error creating branch: {e}")
            return

        # Load branched state
        try:
            # A mid-turn branch loads the state at the end of the previous
            # turn (the starting world of the branch turn); the kept phases
            # are reloaded from the turn's artifacts when the turn continues.
            state_turn = args.from_turn - 1 if from_phase else args.from_turn
            if state_turn == 0:
                scenario, loaded_turn = load_initial_scenario(new_run_dir), 0
                print("  ✓ Loaded initial scenario state (branching inside turn 1)")
            else:
                scenario, loaded_turn = load_run_state(
                    new_run_dir,
                    from_turn=state_turn,
                    state_modifications=state_mods if state_mods else None
                )
                print(f"  ✓ Loaded scenario state from turn {loaded_turn}")
            if from_phase and state_mods:
                print(
                    "  Note: state modifications apply to the world before the "
                    f"branch turn; the kept {from_phase} phase was computed "
                    "from the parent's unmodified state."
                )
        except Exception as e:
            print(f"❌ Error loading branched state: {e}")
            return

        # Apply config overrides to scenario
        if args.override:
            for override in args.override:
                if "=" not in override:
                    continue

                key_path, value = override.split("=", 1)
                keys = key_path.split(".")

                # Try to convert value to int/float/bool
                if value.lower() == "true":
                    value = True
                elif value.lower() == "false":
                    value = False
                else:
                    try:
                        if "." in value:
                            value = float(value)
                        else:
                            value = int(value)
                    except ValueError:
                        pass  # Keep as string

                # Navigate to the correct object
                target = scenario.config
                for i, key in enumerate(keys[:-1]):
                    if hasattr(target, key):
                        target = getattr(target, key)
                    elif isinstance(target, dict) and key in target:
                        target = target[key]
                    else:
                        print(f"Warning: Could not find key '{key}' in path '{key_path}', skipping override.")
                        target = None
                        break

                if target is not None:
                    last_key = keys[-1]
                    if hasattr(target, last_key):
                        setattr(target, last_key, value)
                        print(f"  → Overrode {key_path} = {value}")
                    elif isinstance(target, dict):
                        target[last_key] = value
                        print(f"  → Overrode {key_path} = {value}")
                    else:
                        try:
                            setattr(target, last_key, value)
                            print(f"  → Overrode {key_path} = {value}")
                        except Exception as e:
                            print(f"Warning: Could not set '{last_key}' on {type(target)}: {e}")

        if args.model:
            apply_model_override(scenario.config.llm, args.model)
            print(f"  → Overrode all models to: {args.model}")

        # Resolve the dice RNG seed: keep parent's unless --seed overrides it.
        new_config_path = new_run_dir / "config.json"
        new_config = {}
        if new_config_path.exists():
            try:
                new_config = json.loads(new_config_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                new_config = {}
        if not isinstance(new_config, dict):
            new_config = {}
        if getattr(args, "seed", None) is not None:
            scenario.config.random_seed = args.seed
        else:
            parent_seed = new_config.get("random_seed")
            if isinstance(parent_seed, int):
                scenario.config.random_seed = parent_seed
                print(
                    "  Note: child shares the parent run's seed, so any turn it "
                    "re-draws rolls identical dice — pass --seed for independent "
                    "exploration."
                )
            else:
                scenario.config.random_seed = random.getrandbits(64)
        new_config["random_seed"] = scenario.config.random_seed
        print(f"  Random seed: {scenario.config.random_seed}")

        if getattr(args, "log_llm_io", False):
            scenario.config.logging.llm_io = True
            new_config.setdefault("logging", {})["llm_io"] = True

        # Event forcing/suppression. A bare EVENT_ID means the first turn the
        # branch executes (the original meaning); EVENT_ID@TURN names any
        # turn the branch runs. The parent's recorded overrides are not
        # inherited: its turns are already on disk, and the child's config
        # should say only what the child was asked to do.
        first_turn = loaded_turn + 1
        new_config.pop("event_overrides", None)
        if args.force_event or args.suppress_event:
            from .event_forcing import build_event_overrides, describe_overrides

            try:
                branch_overrides = build_event_overrides(
                    args.force_event,
                    args.suppress_event,
                    scenario,
                    first_turn=first_turn,
                    last_turn=max(args.turns or scenario.config.max_turns, first_turn),
                    default_turn=first_turn,
                )
            except ValueError as e:
                print_override_errors(str(e))
                return 1

            scenario.config.event_overrides = branch_overrides
            new_config["event_overrides"] = branch_overrides.to_dict()
            print(f"  Event overrides: {describe_overrides(branch_overrides)}")

        new_config_path.write_text(
            json.dumps(new_config, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # Run from branch point
        output_manager = OutputManager(scenario, output_base)
        output_manager.run_dir = new_run_dir

        # Persist branched state at branch point so modifications are durable on disk.
        if loaded_turn >= 1:
            persist_scenario_state_at_turn(new_run_dir, loaded_turn, scenario)
            branch_point_metrics = {m.id: m.value for m in scenario.metrics.metrics.values()}
            sync_summary_turn_state(new_run_dir, loaded_turn, branch_point_metrics)

        start_turn = loaded_turn + 1
        start_phase = next_phase(from_phase) if from_phase else "events"
        if from_phase:
            print(f"  → Turn {start_turn} continues from the {start_phase} phase")
        num_turns = args.turns or scenario.config.max_turns
        print(f"\nRunning simulation from turn {start_turn}")
        print(f"LLM Configuration:")
        print(f"  Events: {scenario.config.llm.events}")
        actors_cfg = scenario.config.llm.actors
        if isinstance(actors_cfg, dict):
            print(f"  Actors:")
            for actor_id, model in actors_cfg.items():
                print(f"    {actor_id}: {model}")
        else:
            print(f"  Actors: {actors_cfg} (all)")
        print(f"  Rules: {scenario.config.llm.rules}")
        print(f"  Metrics: {scenario.config.llm.metrics}")
        if from_phase and start_turn > num_turns:
            # The branch turn is unfinished business, as on resume.
            num_turns = start_turn
        print(f"Turns: {start_turn} to {num_turns}")

        if start_turn > num_turns:
            print("No additional turns to run from branch point. Finalizing branch state.")
            output_manager.finalize_summary([])
            print(f"\n{'='*60}")
            print(f"BRANCH SIMULATION COMPLETE")
            print(f"{'='*60}")
            print(f"Results saved to: {new_run_dir}")
            return

        results = run_simulation(
            scenario,
            llm_client=None,
            num_turns=num_turns,
            output_manager=output_manager,
            start_turn=start_turn,
            start_phase=start_phase,
        )

        # Finalize
        output_manager.finalize_summary(results)
        print(f"\n{'='*60}")
        print(f"BRANCH SIMULATION COMPLETE")
        print(f"{'='*60}")
        print(f"Results saved to: {new_run_dir}")
        return

    # Run logic starts here
    # Load scenario
    print(f"Loading scenario from {args.scenario}...")
    initial_state_path = getattr(args, "initial_state", None)
    try:
        scenario = load_scenario(args.scenario, initial_state=initial_state_path)
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ Error loading scenario: {e}")
        return 1

    if scenario.config.requires_initial_state and scenario.initial_state is None:
        print(
            "❌ This scenario declares requires_initial_state: it is incoherent without "
            "a starting-state draw."
        )
        print("   Pass --initial-state <file.json>, or --initial-states <dir> for a batch.")
        return 1

    if scenario.initial_state is not None:
        state = scenario.initial_state
        print(f"  Initial state: {initial_state_path}")
        if state.metrics:
            preview = ", ".join(
                f"{k}={v:g}" for k, v in sorted(state.metrics.items())
            )
            print(f"    Metrics set ({len(state.metrics)}): {preview}")
        if state.context:
            print(f"    Context added: {len(state.context)} chars")
        if state.notes:
            print(f"    Notes: {state.notes}")
    
    # Apply overrides
    apply_config_overrides(scenario, args.override)

    # Forced/suppressed events: validated here, before any LLM call.
    try:
        event_overrides = resolve_run_event_overrides(args, scenario)
    except ValueError as e:
        print_override_errors(str(e))
        return 1
    if event_overrides is not None:
        from .event_forcing import describe_overrides

        scenario.config.event_overrides = event_overrides
        print(f"  Event overrides: {describe_overrides(event_overrides)}")

    print(f"✓ Loaded: {scenario.config.name}")
    print(f"  Actors: {len(scenario.actors)}")
    print(f"  Metrics: {len(scenario.metrics.metrics)}")
    print(f"  Events: {len(scenario.events)}")

    # Validate scenario if requested
    if hasattr(args, 'validate') and args.validate:
        print("\nValidating scenario...")
        result = validate_scenario(args.scenario)

        if result.warnings:
            print("⚠️  Warnings:")
            for warning in result.warnings:
                print(f"  - {warning}")

        if result.errors:
            print("\n❌ Validation FAILED with the following errors:")
            for error in result.errors:
                print(f"  - {error}")
            print("\nFix the errors above before running the simulation.")
            return 1
        else:
            print("✅ Scenario validation passed!\n")

    if args.model:
        # Override all task models if --model is specified
        apply_model_override(scenario.config.llm, args.model)

    # Resolve the dice RNG seed (random 64-bit if not provided).
    if getattr(args, "seed", None) is not None:
        scenario.config.random_seed = args.seed
    elif scenario.config.random_seed is None:
        scenario.config.random_seed = random.getrandbits(64)
    print(f"  Random seed: {scenario.config.random_seed}")

    # Enable LLM I/O transcript logging if requested via flag or scenario.yaml.
    if getattr(args, "log_llm_io", False):
        scenario.config.logging.llm_io = True

    if args.dry_run:
        run_dry(scenario)
        return

    if not getattr(args, "skip_model_checks", False):
        if not run_model_preflight_checks(scenario):
            return 1

    # Run simulation
    print(f"\nRunning simulation: {scenario.config.name}")
    print(f"LLM Configuration:")
    print(f"  Events: {scenario.config.llm.events}")
    actors_cfg = scenario.config.llm.actors
    if isinstance(actors_cfg, dict):
        print(f"  Actors:")
        for actor_id, model in actors_cfg.items():
            print(f"    {actor_id}: {model}")
    else:
        print(f"  Actors: {actors_cfg} (all)")
    print(f"  Rules: {scenario.config.llm.rules}")
    print(f"  Metrics: {scenario.config.llm.metrics}")
    print(f"Turns: {args.turns or scenario.config.max_turns}")

    # Determine output directory (use parent dir if args.scenario is a .yaml file)
    output_base = resolve_output_base(args.scenario)

    output_manager = OutputManager(scenario, output_base)
    try:
        run_dir = output_manager.start_run(
            subdir=getattr(args, "output_subdir", None)
        )
    except ValueError as e:
        print(f"❌ Error: {e}")
        return 1
    print(f"Output directory: {run_dir.name}\n")

    # Create progress tracker
    from .progress import ProgressTracker

    num_turns = args.turns or scenario.config.max_turns
    progress_tracker = ProgressTracker(
        total_turns=num_turns,
        actors=scenario.config.actor_ids,
        enabled=not args.no_progress,
        quiet=args.quiet,
        has_constitution=bool(getattr(scenario, "constitution", None)),
    )

    # run_simulation will create LLM clients and write incrementally
    results = run_simulation(
        scenario,
        llm_client=None,
        num_turns=args.turns,
        output_manager=output_manager,
        progress_tracker=progress_tracker
    )

    # Mark simulation as complete
    output_manager.finalize_summary(results)
    print(f"\n{'='*60}")
    print(f"SIMULATION COMPLETE")
    print(f"{'='*60}")
    print(f"Results saved to: {run_dir}")
    return 0


def run_dry(scenario):
    """Print prompts without calling LLM."""
    from .prompts import PromptBuilder

    builder = PromptBuilder(scenario)

    print("\n" + "=" * 60)
    print("DRY RUN - PROMPT PREVIEW")
    print("=" * 60)

    print("\n=== EVENTS PROMPT (Turn 1) ===")
    system, user = builder.build_events_prompt(1)
    print("\nSYSTEM PROMPT:")
    print(system[:500] + "..." if len(system) > 500 else system)
    print("\nUSER PROMPT:")
    print(user[:500] + "..." if len(user) > 500 else user)

    if scenario.actors:
        first_actor_id = list(scenario.actors.keys())[0]
        actor_name = scenario.actors[first_actor_id].name
        print(f"\n=== ACTOR PROMPT ({actor_name}, Turn 1) ===")
        system, user = builder.build_actor_prompt(first_actor_id, 1, [])
        print("\nSYSTEM PROMPT:")
        print(system[:500] + "..." if len(system) > 500 else system)
        print("\nUSER PROMPT:")
        print(user[:500] + "..." if len(user) > 500 else user)

    print("\n" + "=" * 60)
    print("Dry run complete. Use without --dry-run to execute.")
    print("=" * 60)


def run_live_menu_command(args, llm_client=None) -> int:
    """Handler for `live-menu`: events + printable menus for one live turn."""
    from .live import (
        LiveError,
        is_live_run,
        latest_llm_actors,
        mark_live_run,
        open_live_state,
        parse_llm_actors_flag,
        read_run_seed,
        recorded_llm_actors,
        run_menu_turn,
    )

    if args.max_options < 1:
        print("❌ --max-options must be at least 1.")
        return 1
    if args.strategy == "sample-distill" and args.samples < 1:
        print("❌ --samples must be at least 1.")
        return 1

    try:
        scenario, run_dir = open_live_state(
            args.target, args.turn, initial_state=args.initial_state
        )
    except LiveError as e:
        print(f"❌ Error: {e}")
        return 1
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ Error loading: {e}")
        return 1

    if scenario.config.requires_initial_state and scenario.initial_state is None:
        print("❌ This scenario declares requires_initial_state: pass --initial-state.")
        return 1

    if args.turn is not None and args.turn > scenario.config.max_turns:
        print(
            f"❌ {scenario.config.name} plays {scenario.config.max_turns} turns – "
            f"turn {args.turn} does not exist. The game is over: start a new "
            "one, or branch this run for what-if analysis."
        )
        return 1

    if args.model:
        apply_model_override(scenario.config.llm, args.model)

    # Config overrides apply to this turn's calls and ride along in menu.json
    # so later turns (separate processes) resolve under the same settings.
    apply_config_overrides(scenario, getattr(args, "override", None))

    if run_dir is None:
        # New live game from a scenario.
        if args.seed is not None:
            scenario.config.random_seed = args.seed
        elif scenario.config.random_seed is None:
            scenario.config.random_seed = random.getrandbits(64)
        output_base = resolve_output_base(args.target)
        output_manager = OutputManager(scenario, output_base)
        run_dir = output_manager.start_run(
            prefix="live-", subdir=getattr(args, "output_subdir", None)
        )
        mark_live_run(run_dir)
        print(f"New live game: {run_dir}")
    else:
        if not is_live_run(run_dir):
            print(
                f"⚠️  {run_dir.name} is not marked as a live game – continuing anyway."
            )
        if getattr(args, "seed", None) is not None:
            print(
                "⚠️  --seed only applies to new live games; this game keeps "
                "the seed recorded in its config.json."
            )
        seed = read_run_seed(run_dir)
        if seed is not None:
            scenario.config.random_seed = seed
        from .resume import get_scenario_path_from_run

        try:
            live_base = get_scenario_path_from_run(run_dir)
        except ValueError:
            live_base = run_dir.parent.parent
        output_manager = OutputManager(scenario, live_base)
        output_manager.run_dir = run_dir

    if args.log_llm_io:
        scenario.config.logging.llm_io = True

    if not args.skip_model_checks:
        if not run_model_preflight_checks(scenario):
            return 1

    # An explicit flag wins (including "none" back to all-human); otherwise
    # an existing game keeps the mode its menus recorded, falling back to
    # the latest earlier record for hand-made menus, so regenerating menus
    # never silently turns a mixed game all-human.
    flag_actors = parse_llm_actors_flag(getattr(args, "llm_actors", None))
    if flag_actors is not None:
        llm_actors = flag_actors
    else:
        # An existing menu.json speaks for its own turn, including an
        # explicit all-human record ([]): falling back to an older mixed
        # record here would resurrect a mode the facilitator switched off.
        from .live import menu_json_path

        llm_actors = recorded_llm_actors(run_dir, args.turn)
        if not llm_actors and not menu_json_path(run_dir, args.turn).is_file():
            llm_actors = latest_llm_actors(run_dir, args.turn)
        if llm_actors:
            print(f"  Keeping model-played actors from menu.json: {', '.join(llm_actors)}")
    try:
        menus = run_menu_turn(
            scenario,
            output_manager,
            run_dir,
            args.turn,
            max_options=args.max_options,
            strategy=args.strategy,
            samples=args.samples,
            llm_client=llm_client,
            config_overrides=getattr(args, "override", None),
            llm_actors=llm_actors,
        )
    except LiveError as e:
        print(f"❌ Error: {e}")
        return 1

    print(f"\nHandouts in: {run_dir / f'turn-{args.turn:02d}' / 'live'}")
    for actor_id, menu in menus.items():
        print(f"  {menu.actor_name}: {len(menu.options)} options")
    print("Print briefing.md + menu-<actor>.md, let the teams deliberate, then:")
    print(f"  python -m scenario_lab.cli live {run_dir}")
    print("  (or live-resolve directly)")
    return 0


def run_live_resolve_command(args, llm_client=None, input_fn=input) -> int:
    """Handler for `live-resolve`: settle one live turn from the teams' picks."""
    from .live import (
        LiveCancelled,
        LiveError,
        parse_actor_action_specs,
        parse_llm_actors_flag,
        run_resolve_turn,
    )

    specs: dict[str, str] = {}
    try:
        specs = parse_actor_action_specs(args.actor_action)
    except LiveError as e:
        print(f"❌ Error: {e}")
        return 1

    llm_actors = parse_llm_actors_flag(getattr(args, "llm_actors", None))

    try:
        result = run_resolve_turn(
            args.run_dir,
            args.turn,
            specs,
            interactive=True,
            model_override=args.model,
            log_llm_io=args.log_llm_io,
            llm_client=llm_client,
            input_fn=input_fn,
            llm_actors=llm_actors,
            extra_overrides=getattr(args, "override", None),
        )
    except LiveCancelled as e:
        print(f"Cancelled: {e}")
        return 1
    except LiveError as e:
        print(f"❌ Error: {e}")
        return 1
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ Error loading: {e}")
        return 1

    print(f"\nTurn {result.turn} ({result.time_period}) resolved in {args.run_dir.name}:")
    for actor_id in result.actor_outputs:
        print(f"  {actor_id}: pick recorded")
    print(f"Events: {', '.join(e.get('id', '?') for e in result.triggered_events) or '(none)'}")
    if not args.no_auto_menu:
        print(f"Turn {result.turn + 1} handouts are ready – print and deliberate.")
    else:
        print("Generate the next turn with:")
        print(f"  python -m scenario_lab.cli live-menu {args.run_dir} --turn {result.turn + 1}")
    return 0


def run_live_command(args, input_fn=input, llm_client=None) -> int:
    """Handler for `live`: guided start-or-resume for a workshop game.

    With a target it behaves like `live-menu` (scenario → new game, run →
    next unfinished turn). Without one it asks: which live-ready scenario
    (skipped when only one exists), then resume-or-new (skipped when no
    previous live games exist).
    """
    import argparse

    from .actor_sampling import is_run_dir
    from .live import (
        LiveCancelled,
        LiveError,
        ask_choice,
        completed_turns,
        find_live_runs,
        find_live_scenarios,
        newest_pending_turn,
    )

    def menu_namespace(target, turn):
        return argparse.Namespace(
            target=target,
            turn=turn,
            max_options=args.max_options,
            strategy=args.strategy,
            samples=args.samples,
            initial_state=args.initial_state,
            model=args.model,
            seed=args.seed,
            skip_model_checks=args.skip_model_checks,
            log_llm_io=args.log_llm_io,
            override=args.override,
            llm_actors=getattr(args, "llm_actors", None),
            output_subdir=getattr(args, "output_subdir", None),
        )

    if args.target is not None:
        if not args.target.exists():
            print(f"❌ Target does not exist: {args.target}")
            return 1
        if is_run_dir(args.target):
            return _live_resume_target(args, args.target, llm_client, input_fn)
        return run_live_menu_command(
            menu_namespace(args.target, args.turn or 1), llm_client=llm_client
        )

    if not sys.stdin.isatty() and input_fn is input:
        print(
            "❌ Nothing to start from: pass a scenario or run directory, "
            "or run in a terminal for the guided questions."
        )
        return 1

    try:
        scenarios = find_live_scenarios(args.scenarios)
    except OSError as e:
        print(f"❌ Error scanning scenarios: {e}")
        return 1
    if not scenarios:
        print(
            f"❌ No live-ready scenarios under {args.scenarios}. A scenario "
            "becomes live-ready by declaring a `workshop:` block in "
            "scenario.yaml (see scenarios/live-toy-example)."
        )
        return 1
    if len(scenarios) == 1:
        scenario = scenarios[0]
        print(f"Scenario: {scenario.name} (the only live-ready one)")
    else:
        try:
            picked = ask_choice(
                "Which scenario?", [s.name for s in scenarios], input_fn
            )
        except LiveCancelled as e:
            print(f"Cancelled: {e}")
            return 1
        scenario = scenarios[picked]

    runs = find_live_runs(scenario.path)
    if not runs:
        print("No previous live games – starting a new one.")
        return run_live_menu_command(
            menu_namespace(scenario.path, 1), llm_client=llm_client
        )

    options = ["Start a new game"]
    for run in runs:
        if run.pending_turn is not None:
            options.append(
                f"Resume {run.run_dir.name} – turn {run.pending_turn} menus ready"
            )
        elif run.completed_turns is not None:
            options.append(
                f"Resume {run.run_dir.name} – {run.completed_turns} turn(s) complete"
            )
        else:
            options.append(f"Resume {run.run_dir.name} – state unreadable")
    try:
        picked = ask_choice(
            "Resume a previous game or start a new one?", options, input_fn
        )
    except LiveCancelled as e:
        print(f"Cancelled: {e}")
        return 1
    if picked == 0:
        return run_live_menu_command(
            menu_namespace(scenario.path, 1), llm_client=llm_client
        )
    run = runs[picked - 1]
    return _live_continue_game(args, run.run_dir, llm_client, input_fn)


def _live_continue_game(args, run_dir, llm_client=None, input_fn=input) -> int:
    """Continue a live game at its next unfinished turn.

    A turn with ready menus resolves right here (picker when interactive,
    flags or a printed pointer otherwise); anything older prepares the next
    turn's menus. This is what keeps the whole workshop on one command.
    """
    import argparse

    from .live import completed_turns, newest_pending_turn

    pending = newest_pending_turn(run_dir)
    if pending is None:
        last = completed_turns(run_dir)
        if last is None:
            print(f"❌ Cannot read completed turns in {run_dir.name}.")
            return 1
        return run_live_menu_command(
            argparse.Namespace(
                target=run_dir,
                turn=last + 1,
                max_options=args.max_options,
                strategy=args.strategy,
                samples=args.samples,
                initial_state=None,
                model=args.model,
                seed=args.seed,
                skip_model_checks=args.skip_model_checks,
                log_llm_io=args.log_llm_io,
                override=args.override,
                llm_actors=getattr(args, "llm_actors", None),
                output_subdir=getattr(args, "output_subdir", None),
            ),
            llm_client=llm_client,
        )
    if args.actor_action:
        return run_live_resolve_command(
            argparse.Namespace(
                run_dir=run_dir,
                turn=pending,
                actor_action=args.actor_action,
                no_auto_menu=False,
                model=args.model,
                log_llm_io=args.log_llm_io,
                override=getattr(args, "override", None),
                llm_actors=getattr(args, "llm_actors", None),
            ),
            llm_client=llm_client,
            input_fn=input_fn,
        )
    if input_fn is input and not sys.stdin.isatty():
        print(f"Turn {pending} menus are already prepared – print handouts, then:")
        print(f"  python -m scenario_lab.cli live-resolve {run_dir} --turn {pending}")
        return 0
    print(f"Turn {pending} menus are ready – entering picks now.")
    return run_live_resolve_command(
        argparse.Namespace(
            run_dir=run_dir,
            turn=pending,
            actor_action=None,
            no_auto_menu=False,
            model=args.model,
            log_llm_io=args.log_llm_io,
            override=getattr(args, "override", None),
            llm_actors=getattr(args, "llm_actors", None),
        ),
        llm_client=llm_client,
        input_fn=input_fn,
    )


def _live_resume_target(args, run_dir, llm_client=None, input_fn=input) -> int:
    """Continue a live run at its next unfinished turn (shared helper)."""
    import argparse

    turn = args.turn
    if turn is None:
        return _live_continue_game(args, run_dir, llm_client, input_fn)
    # An explicit turn with ready menus means "continue this turn", not
    # "regenerate its menus" (live-menu covers regeneration). Without this,
    # following the printed pointer reprints menus forever and never resolves.
    from .live import newest_pending_turn

    if newest_pending_turn(run_dir) == turn:
        return _live_continue_game(args, run_dir, llm_client, input_fn)
    return run_live_menu_command(
        argparse.Namespace(
            target=run_dir,
            turn=turn,
            max_options=args.max_options,
            strategy=args.strategy,
            samples=args.samples,
            initial_state=None,
            model=args.model,
            seed=args.seed,
            skip_model_checks=args.skip_model_checks,
            log_llm_io=args.log_llm_io,
            override=args.override,
            llm_actors=getattr(args, "llm_actors", None),
            output_subdir=getattr(args, "output_subdir", None),
        ),
        llm_client=llm_client,
    )


if __name__ == "__main__":
    raise SystemExit(main() or 0)
