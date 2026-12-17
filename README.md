# Scenario Lab

If you are an AI coding agent working in this repository, read [AGENTS.md](AGENTS.md) before making changes.

Scenario Lab is a framework for running multi-turn scenario simulations with LLMs.

You define a world, a set of actors, a few quantitative metrics, and possible external events. Scenario Lab then simulates how that world evolves over time by using LLMs to:

- determine which events occur
- generate actions for each actor
- update the quantitative rules that shape the world
- produce new metric values and a narrative for each turn

The output is not just a final summary. Each run produces a full turn-by-turn record, which makes it possible to inspect what happened, compare runs, and analyze why a specific future emerged.

## What It Is Good For

Scenario Lab is built for exploratory analysis, not point prediction.

Typical use cases include:

- exploring how a policy, technology shift, or crisis might play out over time
- comparing many runs of the same scenario to see where outcomes converge or diverge
- testing "what if" changes by branching from an earlier run
- studying which events, actor choices, or institutional responses drive a specific outcome

In practice, that means you can use it for questions like:

- What happens if AI adoption rises faster than labor-market adaptation?
- Which responses make the same shock lead to stability in one run and backlash in another?
- How sensitive is an outcome to one changed metric, event, or model choice?

## How It Works

Each turn runs three phases, and every phase is saved before the next one starts:

1. **Events.** The system evaluates which external events happen.
2. **Actor actions.** Optionally, actors first exchange private notes (negotiations, off by default). Each actor then responds to the current situation.
3. **World update.** The system updates the metric rules if the world has changed, updates the metrics and writes the turn narrative, optionally lets a referee check constitutional constraints, and updates the historical summary.

Because each phase is persisted, an interrupted run resumes in the middle of a turn, and a branch can start inside a turn (after the events or after the actors) as well as between turns.

LLMs do the scenario reasoning. Python handles orchestration, validation, persistence, and reporting.

## Quick Start

### Installation

```bash
pip install -e .
cp .env.example .env
```

Then add your API key(s) to `.env`. At least one of the following is required:

- `OPENROUTER_API_KEY` – for OpenRouter (access to most models)
- `ANTHROPIC_API_KEY` – for direct Anthropic API access (claude-opus-4-8, claude-sonnet-4-6, etc.)
- `OPENAI_API_KEY` – for any OpenAI-compatible endpoint (`OPENAI_BASE_URL`, default `https://api.openai.com/v1`). Point it at `http://localhost:11434/v1` for local Ollama models (any non-empty key works there).

Alternatively, no API key is needed if you route through OpenCode (`opencode:<providerID>/<modelID>`, as listed by `opencode models`), which uses whatever is authenticated via `opencode auth login`. The provider spawns its own `opencode serve` in an isolated working directory; set `OPENCODE_SERVER_URL` to attach to a running server instead. Note that per-call `temperature`/`max_tokens` are then owned by the OpenCode model configuration.

A ChatGPT subscription can be used natively via the `codex` provider (`codex:gpt-5.6-sol`), which reads the Codex CLI credential store (`~/.codex/auth.json`, created by `codex login`) and refreshes OAuth tokens as needed. Sampling settings are owned by the Codex side.

Models are specified in `scenario.yaml` as `provider:model`, for example `openrouter:qwen/qwen3-235b-a22b-2507` or `anthropic:claude-sonnet-4-6`.

The events step can use provider-native structured outputs via `llm.structured_outputs` in `scenario.yaml` (`auto` | `true` | `false`, default `auto`). With `auto`, models that support structured output return schema-validated event JSON directly; unsupported models fall back automatically to the regular JSON parsing path. Use `true` to require structured output (hard error if unsupported) or `false` to disable it.

If you run a model that emits reasoning tokens, set `llm.reasoning_effort` in `scenario.yaml` (for example `minimal`) — it is passed straight to OpenRouter. Leaving it unset keeps each model on its own default, which is usually the wrong choice for simulation steps: reasoning bills as completion tokens, so the effort level can change a run's cost and wall clock several times over, and a model whose reasoning is mandatory can spend the whole of `llm.max_tokens` thinking and return nothing parseable. See [docs/MODEL_TESTING.md](docs/MODEL_TESTING.md) for measured figures.

Two optional settings improve how well the event step models genuine uncertainty:

- `emergent_events.enabled: true` lets the Game Master propose novel exogenous events that are not listed in `events.md` (capped in number and probability per turn) – the mechanism for exploring futures the scenario author did not enumerate. Proposals are fully recorded in `1-event-evaluations.json` with `"emergent": true`.
- `llm.probability_samples: N` elicits event probabilities N times per turn and rolls the dice on the aggregated value, recording the per-sample spread in the run artifacts.

See [docs/SCENARIO_TECHNICAL_REFERENCE.md](docs/SCENARIO_TECHNICAL_REFERENCE.md) for details on both.

### Recommended workflow

Scenario Lab works much better with a terminal-based AI coding agent assisting your workflow, for example:

- Claude Code
- OpenAI Codex
- Gemini CLI

You can run scenarios manually, but an agent is especially useful for reviewing run outputs, comparing trajectories, and iterating quickly on prompts/rules.

### Run the example scenario

```bash
python -m scenario_lab.cli run scenarios/sweden-ai-2030
```

### Run a shorter test

```bash
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --turns 3
```

### Estimate cost before running

```bash
python -m scenario_lab.cli estimate scenarios/sweden-ai-2030 --turns 10
```

### Validate a scenario without running it

```bash
python -m scenario_lab.cli validate scenarios/sweden-ai-2030
```

## Core Commands

### Run a scenario

```bash
python -m scenario_lab.cli run scenarios/sweden-ai-2030
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --turns 5
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --dry-run
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --override output_language=Swedish
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --skip-model-checks
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --seed 42
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --log-llm-io
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --force-event taiwan_blockade@3 --suppress-event ai_breakthrough@2
```

By default, `run` performs model hygiene checks before execution and warns if the configured models look stale or risky.

Each run records a `random_seed` in `config.json`. The seed makes the event *dice* deterministic (same seed, same rolls across `run`, `resume`, and `branch`), while the LLM outputs themselves remain nondeterministic. Pass `--seed INT` to fix the seed, or let Scenario Lab generate a random 64-bit seed. Use `--log-llm-io` to capture every LLM prompt/response under each turn's `llm-io/` directory.

To make a specific event happen in a specific turn, use `--force-event EVENT_ID@TURN` (repeatable; `--suppress-event EVENT_ID@TURN` keeps one from happening). A forced event fires in that turn whatever its condition, eligibility gate, probability and one-shot status, and wins its event group if it belongs to one; every other event is judged and rolled as usual. The event's description reaches the actors and the Game Master like any triggered event, but how the narrative treats it stays the Game Master's judgment. The turn is required (a bare id is an error for `run`), emergent events cannot be forced, and ids and turns are checked before any model call. The overrides are recorded in `config.json`, honoured by `resume`, and marked `"forced": true` / `"suppressed": true` in `1-event-evaluations.json`. `batch-run` accepts the same flags and passes them to every job.

### Output subfolders, negotiations and market anchors

- `--output-subdir NAME` (on `run`, `batch-run`, `live`) puts runs in `runs/NAME/` so batches stay apart; analysis commands find them and `--filter subdir=NAME` restricts a cohort. The name cannot start with `run-` or `live-` and cannot be `batch-logs`.
- Negotiations are enabled per scenario with a `negotiations:` block (`enabled`, `rounds`, `max_rounds`, `contacts`, `actor_rounds`). They multiply the actors phase's LLM calls, so `validate` and `estimate` show the cost. Artifacts land in `turn-XX/2-negotiations/`.
- `events.md` may carry a silent market anchor per event (`**Market:**` URL, `**Retrieved:**`, `**Market probability:**`; `**Metaculus:**`, `**Manifold:**` and `**Polymarket:**` work as labels). Anchors are never rendered into a prompt. `python -m scenario_lab.cli market-fetch URL...` reads current Manifold and Polymarket figures (public APIs; Metaculus is recorded by hand), `market-fetch scenarios/NAME` re-checks a scenario's anchored events read-only, and `market-check RUN_DIR` compares the Game Master's turn-1 pricing with the snapshots.

### Run a live workshop game

```bash
python -m scenario_lab.cli live --skip-model-checks
```

`live` starts or resumes a game with guided questions (which scenario, new or resume – each skipped when there is only one answer). It prepares the turn menus under `turn-NN/live/`; run it again once the teams have deliberated and it enters the picks, resolves, and prepares the next menus – the whole workshop runs on that one command. (`live-resolve` settles a turn directly, with an interactive picker or repeatable `--actor-action actor_id=pick` flags.) See [docs/LIVE_GAMES.md](docs/LIVE_GAMES.md) for the facilitator guide.

Prefer no terminal at all? Run the web UI instead: play on screen, combine options, follow each turn as it resolves and print handouts for a room (same games, same files, localhost only):

```bash
scenario-lab-facilitate   # then open http://127.0.0.1:8000/
```

### Show a scenario overview

```bash
python -m scenario_lab.cli describe scenarios/sweden-ai-2030
python -m scenario_lab.cli describe scenarios/sweden-ai-2030 --output overview.md
```

`describe` renders any scenario as a compact one-page summary: actors with goals, metrics with ranges, events with conditions and probabilities, world-model settings, LLM configuration, and file/run inventory. Useful both for reviewing newly created scenarios and for getting oriented in existing ones. No API calls.

### Validate a scenario

```bash
python -m scenario_lab.cli validate scenarios/sweden-ai-2030
python -m scenario_lab.cli run scenarios/sweden-ai-2030 --validate
```

Validation checks:

- scenario structure and required files
- actor references
- metric references in prompts and rules
- event probability expressions
- LLM configuration
- model hygiene warnings

### Inspect or control cost

```bash
python -m scenario_lab.cli estimate scenarios/sweden-ai-2030 --turns 10
python -m scenario_lab.cli costs scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS
python -m scenario_lab.cli costs scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --detailed
python -m scenario_lab.cli refresh-pricing
```

### Analyze a completed run

```bash
python -m scenario_lab.cli analyze scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS
python -m scenario_lab.cli analyze scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --model openai/gpt-5
python -m scenario_lab.cli analyze scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --json
python -m scenario_lab.cli analyze scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --output report.md
```

`analyze` reads the saved run artifacts and writes a structured post-run report that summarizes the trajectory, highlights turning points, reviews event and actor behavior, and calls out caveats or calibration issues.

### Resume or branch from an earlier run

```bash
python -m scenario_lab.cli resume scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS
python -m scenario_lab.cli resume scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --turns 12

python -m scenario_lab.cli branch scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --from-turn 4
python -m scenario_lab.cli branch scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --from-turn 4 --modify-metric unemployment=12
python -m scenario_lab.cli branch scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --from-turn 4 --force-event ai_breakthrough
python -m scenario_lab.cli branch scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --from-turn 4 --suppress-event taiwan_blockade --seed 7
python -m scenario_lab.cli branch scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --from-turn 4 --from-phase events --model some-other-model
```

`resume` continues the same run; a turn interrupted between phases continues from the next phase instead of replaying. `branch` creates a new run starting from a previous turn, which is useful for "what if" analysis.

`--from-phase events|actors` moves the branch point inside `--from-turn`: the child keeps that turn's artifacts up to and including the phase and reruns the rest. `--from-turn 4 --from-phase events` means "same events in turn 4, different actors and world"; `--from-phase actors` means "same events and actor actions (and negotiations), different world update". Without `--from-phase` the branch point is the end of the turn. `--force-event` and `--suppress-event` cannot be combined with `--from-phase`, since they shape the events phase that the branch keeps.

A branch keeps its parent's `random_seed` by default (so shared turns reproduce identically); pass `--seed INT` to override it. For controlled event counterfactuals, use repeatable `--force-event` and `--suppress-event`. A bare `EVENT_ID` applies to the first turn executed in the branch; `EVENT_ID@TURN` names any later turn the branch runs. Forcing and suppression work as for `run` (see above). The overrides are recorded in the new run's `config.json` (a branch does not inherit its parent's) and marked in `1-event-evaluations.json`.

### Sample an actor's choice under identical conditions

```bash
python -m scenario_lab.cli sample-actor scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --turn 4 --samples 10
python -m scenario_lab.cli sample-actor scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --turn 4 --actor government --temperature 1.0
python -m scenario_lab.cli sample-actor scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS --turn 4 --events-from scenarios/sweden-ai-2030/runs/run-OTHER
python -m scenario_lab.cli sample-actor scenarios/sweden-ai-2030 --turn 1 --samples 10
python -m scenario_lab.cli sample-actor scenarios/forking-futures/variants/plateau.yaml --turn 1 --samples 10
```

`sample-actor` answers "what would this actor have done here", where `branch` answers "what futures follow from here". It rebuilds the actor prompt for one situation and sends it N times. For turn N >= 2 that situation is an already-simulated turn: state as of the end of turn N-1, plus turn N's recorded events. Turn 1 is the opening move, where the actor acts on the scenario's initial state, so it can be sampled from a scenario or variant directly – before a single run exists.

Use it instead of N branches when you want the distribution of an actor's choices rather than their consequences. Branching cannot hold conditions fixed: the events step runs *before* the actor and makes its own LLM call, so with emergent events enabled each branch hands its actor a slightly different situation, and any variation in choices is confounded with that. Here the prompt is built once, so the conditions are identical by construction.

Samples land in `turn-NN/actor-samples/` for a run, or `<scenario>/actor-samples/<name>-turn-NN/` when sampling a scenario's opening move: the shared `prompt-system.md` and `prompt-user.md`, one `sample-NN.md` per draw, and an `index.json` recording the model, temperature, per-sample cost, and a `prompt_hash` that lets a reader verify every sample answered the same question. Each sample is written as it arrives. `--events-from` borrows another run's events for the same turn, which is how a situation gets composed deliberately rather than being whatever the dice produced. Events are optional on turn 1 – an authored world before anything has happened is a situation in its own right – and required after it. `--initial-state` applies a starting-state draw to the opening move; sampling turn 1 of a run that recorded one applies that draw automatically.

### Compare two saved runs

```bash
python -m scenario_lab.cli compare-runs scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS-01
python -m scenario_lab.cli compare-runs path/to/baseline-run path/to/candidate-run --fail-on-diff
```

`compare-runs` highlights differences in final metrics, per-turn metrics, occurred events, rules versions, and total cost. `--fail-on-diff` makes it suitable for regression checks in scripts or CI.

### Validate a saved run's integrity

```bash
python -m scenario_lab.cli check-run-integrity scenarios/sweden-ai-2030/runs/run-YYYYMMDD-HHMMSS
python -m scenario_lab.cli check-run-integrity tests/fixtures/regression/pairwise/run-baseline
python -m scenario_lab.cli check-run-integrity scenarios/sweden-ai-2030 --max-runs 5
```

`check-run-integrity` performs strict structural validation of saved runs: required files, JSON readability, turn numbering, summary/history consistency, and alignment between `summary.json` and persisted turn metrics. You can point it at a single run, a `runs/` directory, or a whole scenario directory.

### Check a regression manifest

```bash
python -m scenario_lab.cli check-regressions regressions.yaml
python -m scenario_lab.cli check-regressions regressions.yaml --fail-on-diff
python -m scenario_lab.cli check-regressions tests/fixtures/regression/pairwise-regressions.yaml
python -m scenario_lab.cli check-regressions scenarios/sweden-ai-2030
```

`check-regressions` runs one or more YAML manifests of saved-run comparisons and produces a summary report for each suite. You can pass either a manifest file or a scenario directory; when given a scenario directory, it auto-discovers pairwise manifests under `regressions/`.

### Compare distributions across sets of runs

```bash
python -m scenario_lab.cli compare-distributions distributions.yaml
python -m scenario_lab.cli compare-distributions tests/fixtures/regression/distribution-comparison.yaml
python -m scenario_lab.cli compare-distributions scenarios/ai-safety-race
```

`compare-distributions` compares sets of saved runs and reports shifts in final metric distributions, occurred-event rates, run status mix, turn counts, and cost distributions. You can pass either a manifest file or a scenario directory; when given a scenario directory, it auto-discovers distribution manifests under `regressions/`. This is intended for behavioral analysis across multiple runs rather than binary pass/fail on a single trajectory.

Concrete scenario-local examples are included in:

- `scenarios/sweden-ai-2030/regressions/`
- `scenarios/ai-safety-race/regressions/`

### Run a combined quality check

```bash
python -m scenario_lab.cli quality-check scenarios/sweden-ai-2030 --max-runs 5
python -m scenario_lab.cli quality-check scenarios/ai-safety-race --fail-on-diff
```

`quality-check` combines run integrity checks with any auto-discovered pairwise regression and distribution manifests for a scenario. By default it fails on structural errors; `--fail-on-diff` additionally makes pairwise regression differences fail the command.

### Run many scenarios in parallel

```bash
python -m scenario_lab.cli batch-run scenarios/sweden-ai-2030 --repeat 10 --max-concurrency 4
python -m scenario_lab.cli batch-run scenarios/sweden-ai-2030 --variants --max-concurrency 4
python -m scenario_lab.cli batch-run scenarios/sweden-ai-2030/variants/quick-test.yaml scenarios/sweden-ai-2030/variants/high-adoption.yaml --max-concurrency 2
```

Use `--repeat` when you want to run the same scenario multiple times. Use `--variants` when you want to expand a scenario directory to all YAML files in `variants/`.

`batch-run` launches multiple isolated child processes and limits concurrency with `--max-concurrency`, which is safer than starting many foreground runs manually. In an interactive terminal it shows an inline batch dashboard with one row per job, including current turn, current activity, and the latest warning.

### Vary the starting world, not just the dice

By default every run starts from the metric values in `metrics.md`, so repeated runs differ only in their event rolls. When the starting world is itself uncertain, give each run its own draw:

```bash
python -m scenario_lab.cli describe scenarios/<id> --initial-state draws/draw-07.json
python -m scenario_lab.cli run scenarios/<id> --initial-state draws/draw-07.json
python -m scenario_lab.cli batch-run scenarios/<id> --repeat 20 --initial-states draws/
```

A draw is a small JSON file that sets metric values and adds context before turn 1. `--initial-states` assigns one distinct draw per run in sorted order, and needs at least as many files as runs. Each run records the draw it used in `config.json`. See [docs/SCENARIO_TECHNICAL_REFERENCE.md](docs/SCENARIO_TECHNICAL_REFERENCE.md) for the file format.

### Resume many incomplete runs in parallel

```bash
python -m scenario_lab.cli batch-resume scenarios/sweden-ai-2030 --max-concurrency 4
python -m scenario_lab.cli batch-resume scenarios/sweden-ai-2030/runs --max-concurrency 4 --turns 10
```

`batch-resume` discovers incomplete `run-*` directories and resumes them in parallel. You can target a specific run directory, a `runs/` directory, or a scenario directory. In an interactive terminal it uses the same inline batch dashboard as `batch-run`.

### Calibrate from existing runs

```bash
python -m scenario_lab.cli calibrate scenarios/sweden-ai-2030
python -m scenario_lab.cli calibrate scenarios/sweden-ai-2030 --max-runs 10
```

This analyzes saved runs without making new API calls.

### Analyze an ensemble of runs

```bash
python -m scenario_lab.cli ensemble scenarios/sweden-ai-2030
python -m scenario_lab.cli ensemble scenarios/sweden-ai-2030 --max-runs 20
python -m scenario_lab.cli ensemble scenarios/sweden-ai-2030 --json
python -m scenario_lab.cli ensemble scenarios/sweden-ai-2030 --output report.md
```

`ensemble` analyzes all completed runs for a scenario and produces a markdown report covering: run overview (N, status, cost), per-metric trajectories (mean, min, max, p10/p50/p90 per turn), event occurrence rates and mean evaluated probabilities (when available), divergence detection (which turns show the largest spread increase and which events are associated), narrative diversity (how lexically similar the final storylines are – metric spread can hide storyline monoculture), and automatic caveats about small N or mixed model configs. No API calls.

### Synthesize many runs into one answer

```bash
python -m scenario_lab.cli synthesize scenarios/sweden-ai-2030 --dry-run
python -m scenario_lab.cli synthesize scenarios/sweden-ai-2030
python -m scenario_lab.cli synthesize scenarios/sweden-ai-2030 --max-runs 20
python -m scenario_lab.cli synthesize scenarios/sweden-ai-2030 --json --output synthesis.json
```

`ensemble` tells you how often things happened; `analyze` tells you what happened in one run. `synthesize` joins them. It ensures every completed run has a structured `analysis.json` (generating the missing ones in parallel, reusing the rest), then makes a single LLM call that reads all of those readings against the ensemble statistics. The report covers outcome patterns with run counts and example runs, recurring turning points, actor dynamics, one-off surprises, and caveats about which apparent findings may be artifacts of the scenario design rather than facts about the world. It is saved as `synthesis.md` in the scenario directory.

Where the scenario declares `research_questions` (see below), the report answers each of them explicitly – with a frequency, the conditions the answer depends on, and the runs that evidence it – before reporting anything undeclared.

Cost scales with how many runs still need analyzing, so start with `--dry-run`: it lists exactly which runs would need a new analysis and makes no API calls. Per-run analyses are cached in each run directory, so a second `synthesize` over the same runs costs one call. Use `--refresh-analyses` to rebuild them, `--analysis-model` to analyze with a cheaper model than the synthesis itself, and `--max-concurrency` to control parallelism.

### Declare what a scenario is meant to answer

```yaml
# in scenario.yaml
research_questions:
  - id: rq_regulator_timing
    question: "Under what conditions does the regulator act before an incident rather than after?"
    metrics: [regulatory_pressure, public_trust]
    events: [major_incident]
```

A scenario records what the world is; `research_questions` records what you wanted to learn from it. `validate` checks that every metric and event named actually exists, which catches a question the scenario cannot answer before you spend runs on it, and `describe` shows the questions alongside the rest of the scenario. Bare strings work too when a question has no obvious quantitative anchor, though `synthesize` can then only answer it qualitatively.

### Estimate an event's causal impact

```bash
python -m scenario_lab.cli causal-impact scenarios/sweden-ai-2030 --event ai_incident_sweden --repeats 5
python -m scenario_lab.cli causal-impact scenarios/sweden-ai-2030 --event ai_incident_sweden --dry-run
python -m scenario_lab.cli causal-impact scenarios/sweden-ai-2030 --event ai_incident_sweden --report-only
```

`causal-impact` runs matched batches of branches that force respectively suppress a specific event (each pair shares a dice seed, so all other events roll identically within the pair), then compares final-metric distributions between the two groups. The report shows each metric's mean effect of the event, with paired estimates where available. Use `--dry-run` to inspect the planned branch commands, and `--report-only` to re-analyze existing forced/suppressed branches without new API calls. Without `--event`, the command lists available events – pick candidates from the `ensemble` report's divergence associations.

### Analyze model sensitivity

```bash
python -m scenario_lab.cli model-sensitivity scenarios/sweden-ai-2030
python -m scenario_lab.cli model-sensitivity scenarios/sweden-ai-2030 --max-runs 20
python -m scenario_lab.cli model-sensitivity scenarios/sweden-ai-2030 --json
python -m scenario_lab.cli model-sensitivity scenarios/sweden-ai-2030 --output sensitivity.md
```

`model-sensitivity` groups completed runs by their LLM configuration and compares outcomes across groups. It reports per-metric final-value distributions and event occurrence rates side by side, then labels metrics and events as robust or sensitive based on simple descriptive thresholds. If only one model group exists, it explains how to create multiple groups using `variants/` and `batch-run`. No API calls.

### Audit configured models

```bash
python -m scenario_lab.cli audit-models
python -m scenario_lab.cli audit-models scenarios/sweden-ai-2030
python -m scenario_lab.cli audit-models scenarios/sweden-ai-2030 --json
```

This helps catch stale or poor model choices before they quietly affect run quality or cost.

## What a Run Produces

Each run is saved in a timestamped directory:

```text
scenarios/<scenario>/runs/run-YYYYMMDD-HHMMSS/
├── config.json
├── summary.json
├── costs.json
└── turn-XX/
    ├── 1-events.json
    ├── 1-event-evaluations.json      # full per-candidate event record (probability, roll, triggered)
    ├── llm-io/                       # per-call LLM transcripts (only with --log-llm-io)
    ├── 2-actors/
    ├── 3-metric-rules.md
    ├── 3-metric-rules-metadata.json
    ├── 4-metrics.json
    ├── 4-world-state.md
    ├── 5-constitutional-check.json   # if the scenario uses a constitution
    ├── 5-notepad.md
    └── 6-historical-summary.md
```

If two runs start in the same second, Scenario Lab now adds a numeric suffix instead of reusing the same directory (for example `run-YYYYMMDD-HHMMSS-01`).

Batch commands also write per-job logs under `scenarios/<scenario>/runs/batch-logs/`.

This structure is one of the main strengths of the project: you can inspect intermediate artifacts instead of treating the simulation as a black box.

## Scenario Structure

A scenario usually lives in its own directory under `scenarios/` and includes:

```text
scenarios/my-scenario/
├── scenario.yaml
├── metrics.md
├── metric-rules.md
├── events.md
├── constitution.md           # optional
├── system-prompts/           # optional
├── user-prompts/             # optional
├── background/
│   ├── context.md
│   └── actors/
│       ├── actor-a.md
│       └── actor-b.md
└── variants/                 # optional
```

At a high level:

- `scenario.yaml` defines time scale, turn count, actors, models, and general configuration
- `metrics.md` defines the tracked metrics and their ranges
- `metric-rules.md` defines the starting quantitative rules of the world
- `events.md` defines external events and their trigger logic
- `background/` provides the contextual material the models use
- `constitution.md` adds hard plausibility constraints when needed

## Creating New Scenarios

The recommended workflow is to build new scenarios together with a terminal-based AI coding agent (for example Claude Code, OpenAI Codex, or Gemini CLI), then iterate based on test runs.

For Claude Code, the repository ships an executable pipeline for this, in two skills.

`frame-scenario` (`.claude/skills/frame-scenario/`) is the front end, for when you have a question rather than a folder of documents. Tell Claude Code what you want to explore and it proposes candidate research questions, tests each against seven criteria – simulable, bounded in time, paced, populated with conflicting actors, measurable, genuinely uncertain, and open rather than leading – and iterates with you until you approve one. The criteria are diagnostic rather than decorative: their answers are the time scale, actor set, and candidate metrics. It then researches against the approved question and writes an information bank to `source-material/`, tagging each claim by whether it came from you, a source, model knowledge, or an assumption, with an `INDEX.md` recording what each file does not cover.

`create-scenario` (`.claude/skills/create-scenario/`) takes it from there. Ask Claude Code to "create a scenario from …" and it runs a phased workflow – ingest source material, ask you only the questions it cannot answer itself, draft all files, then `validate` + `describe` + a short smoke run with a quality checklist. Assumptions it makes on your behalf are logged in the scenario's `design-notes.md`. When a `research-question.md` from `frame-scenario` is present it drafts to that frame instead of re-interviewing you.

Use the docs as separate sources of truth:

- [docs/SCENARIO_CREATION_WITH_AGENT.md](docs/SCENARIO_CREATION_WITH_AGENT.md) (process/workflow)
- [docs/SCENARIO_TECHNICAL_REFERENCE.md](docs/SCENARIO_TECHNICAL_REFERENCE.md) (technical format/specification)
- [docs/REGRESSION_TESTING.md](docs/REGRESSION_TESTING.md) (saved-run regression workflow)

In short:

1. Settle what you actually want to know, as a question a simulation can answer.
2. Gather the material needed to describe that world at its starting point.
3. Create a scenario directory (optionally with `source-material/` for background input).
4. Ask the agent to build the scenario in that directory.
5. Let the agent interview you for missing requirements, draft files, and run validation.
6. Run short simulations, review outcomes, and iterate.

## Included Example Scenario

The main example scenario is `scenarios/sweden-ai-2030`.

It explores how AI development, adoption, labor-market pressure, and public sentiment might evolve in Sweden from 2026 onward. It is a good starting point for understanding how Scenario Lab is intended to be used:

- it has multiple actors with different incentives
- it includes exogenous events
- it tracks both technical and social metrics
- it is rich enough for analysis, but still practical to run repeatedly

If you want to understand the project quickly, this is the best place to start.

## Reading Results

The most useful way to work with Scenario Lab is usually:

1. Run the same scenario multiple times.
2. Compare the trajectories in `summary.json`.
3. Inspect the turn folders where runs diverge.
4. Look at the events, rule changes, and narratives that caused the divergence.

This is where the framework becomes valuable: it does not just generate futures, it preserves the causal chain that led to them.

## Contributing and Further Documentation

The main architecture document is:

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

That document is the canonical reference for how the system is intended to work.

Useful places to look next:

- `scenarios/` for example scenarios
- `templates/` for prompt templates
- `tests/` for automated checks and evals

## Security

Scenario Lab uses a few simple but important safety measures:

- sandboxed Jinja2 template rendering
- safe YAML loading
- path validation for scenario inheritance
- API keys loaded from environment variables
- a safe expression evaluator instead of `eval()`

## License

Apache-2.0
