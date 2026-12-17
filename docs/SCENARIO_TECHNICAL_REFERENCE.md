# Scenario Technical Reference

This document defines the technical scenario contract used by Scenario Lab.
It is implementation-aligned with the current loader/validator behavior.

## Scope

This reference covers:

- scenario file and folder structure
- file formats and parsing rules
- config schema and validation constraints
- supported prompt override files

This reference does not describe scenario design workflow. Use `docs/SCENARIO_CREATION_WITH_AGENT.md` for process guidance.

## Scenario Directory Contract

Expected scenario root:

```text
scenarios/<scenario-id>/
├── scenario.yaml
├── metrics.md
├── events.md
├── metric-rules.md
├── constitution.md                    # optional
├── system-prompts/                    # optional
├── user-prompts/                      # optional
└── background/
    ├── context.md
    ├── fixed-facts.md                 # optional
    └── actors/
        └── <actor_id>.md              # one file per actor in scenario.yaml
```

Required for successful loading:

- `scenario.yaml`
- `metrics.md`
- `events.md`
- `metric-rules.md`
- `background/context.md`
- `background/actors/<actor_id>.md` for every actor in `scenario.yaml`

## `scenario.yaml`

Required top-level fields:

- `name` (string)
- `description` (string)
- `start_date` (string)
- `time_scale` (string)
- `max_turns` (integer)
- `actors` (list of actor IDs)

Optional top-level fields:

- `output_language` (string)
- `research_questions` (list)
- `base` (relative path to a base scenario YAML)
- `llm` (object)
- `emergent_events` (object)
- `rule_evolution` (object)
- `workshop` (object)
- `constitutional_enforcement` (object)

### `start_date` and `time_scale`

Accepted `start_date` formats:

- `YYYY-MM-DD`
- `YYYY-MM`
- `YYYY`

`time_scale` must contain a quantity and a supported unit:

- `day` / `days`
- `week` / `weeks`
- `month` / `months`
- `year` / `years`

Examples:

- `2 weeks per turn`
- `6 months`
- `1 year per turn`

### `max_turns`

Validation constraints:

- minimum: `1`
- maximum: `100`

### `research_questions`

Optional declaration of what the scenario exists to answer. Consumed by the `synthesize` command, which answers each declared question explicitly before reporting anything undeclared.

Two accepted shapes, mixable in one list:

```yaml
research_questions:
  - "Does public trust recover after a major incident?"
  - id: rq_regulator_timing
    question: "Under what conditions does the regulator act before an incident rather than after?"
    metrics: [regulatory_pressure, public_trust]
    events: [major_incident]
    notes: "The central question; everything else is secondary."
```

Fields on the mapping form:

- `question` (string, required)
- `id` (string, optional – derived from the question text when omitted)
- `metrics` (string or list of strings, optional) – metric IDs bearing on the question
- `events` (string or list of strings, optional) – event IDs bearing on the question
- `notes` (string, optional)

Validation:

- `research_questions` must be a list; each entry must be a string or a mapping with non-empty `question`
- `id` values must be unique within the scenario
- every id in `metrics` must exist in `metrics.md`, and every id in `events` must exist in `events.md` (error) – this is what catches a question the scenario cannot answer before runs are spent on it
- a question naming neither metrics nor events produces a warning: synthesis can then answer it only qualitatively

Inheritance: `research_questions` is a list, so a scenario declaring its own replaces the base's entirely rather than appending.

### `base` Inheritance

If `base` is present:

- the base YAML is loaded first
- current scenario values override base values
- dictionary values are deep-merged recursively
- scalar values and lists are replaced by override values

Security constraint:

- `base` must resolve inside the scenarios directory structure (path traversal outside this scope is rejected)

### `llm` Configuration

Supported shapes:

1. Legacy single-model shape:

```yaml
llm:
  model: provider/model-name
  temperature: 0.7
  max_tokens: 2000
```

2. Per-task shape:

```yaml
llm:
  events: provider/model-name
  actors: provider/model-name
  rules: provider/model-name
  metrics: provider/model-name
  summary: provider/model-name
  referee: provider/model-name
  temperature: 0.7
  max_tokens: 2000
  max_tokens_by_task:
    rules: 3000
  reasoning_effort: minimal    # optional; only for models that reason
```

Model values can be:

- a string (`provider/model`)
- a fallback list (`[provider/model-a, provider/model-b]`)
- for `actors`, also a dict (`actor_id -> model string or fallback list`)

Validation rules:

- model strings must use `provider/model` format
- `temperature` must be in `[0, 2]`
- `max_tokens` and `max_tokens_by_task[*]` must be integers in `[100, 100000]`
- `reasoning_effort` is optional and lower-cased at load time; it is not checked against a list of levels, because each provider names its own and an unrecognised value is the provider's error to report. Omit it unless a configured model emits reasoning tokens: a model whose reasoning is mandatory bills its thinking as completion tokens and can exhaust `max_tokens` before writing anything, so this setting decides both what a run costs and whether it completes at all
- `max_tokens_by_task` keys must be one of:
  - `events`, `actors`, `rules`, `metrics`, `summary`, `analysis`, `synthesis`, `referee`
- `probability_samples` must be an integer in `[1, 10]`
- `call_timeout_seconds` must be an integer in `[10, 3600]`

#### `llm.call_timeout_seconds`

Wall-clock deadline for a single LLM call, in seconds (default `300`):

```yaml
llm:
  call_timeout_seconds: 300
```

This bounds the whole request, not each read. The HTTP client's own timeout applies per read operation, so a provider that emits bytes slowly resets it indefinitely and a call can block for as long as the connection stays open – observed in practice as single calls running 11 to 23 minutes with the process idle. Exceeding the deadline raises `LLMCallTimeoutError`, which `FallbackRouter` treats as a route failure and moves past.

Raise it for slow reasoning models; lower it for unattended batches where a stalled run is worse than a failed one.

#### `llm.probability_samples`

Optional multi-sample probability elicitation for the events step (default `1`):

```yaml
llm:
  probability_samples: 3
```

With `N > 1`, the events step elicits the candidate-event list `N` times per turn. Per event, the probability used for the dice roll is the mean across valid samples, counting samples where the event was absent as `0` (absence means the conditions were judged not met). The per-sample values are recorded in `1-event-evaluations.json` as `probability_samples`, together with `samples_present` and `n_samples`. Each sample repeats the full events call, so cost for the events step scales linearly with `N`.

### `emergent_events`

Optional policy allowing the Game Master to propose novel exogenous events that are not listed in `events.md`:

```yaml
emergent_events:
  enabled: true
  max_per_turn: 1
  max_probability: 0.35
```

Supported fields:

- `enabled` (boolean, default `false`)
- `max_per_turn` (integer in `[1, 5]`, default `1`)
- `max_probability` (number in `(0, 1]`, default `0.35`)

Behavior:

- when enabled, the events prompt invites up to `max_per_turn` emergent proposals per turn, each with `"emergent": true`, an id starting with `emergent_`, and a 1–3 sentence description
- proposed probabilities above `max_probability` are capped (the original value is recorded as `probability_capped_from`)
- emergent proposals roll the same seeded dice as listed events and are fully recorded in `1-event-evaluations.json` with `"emergent": true`
- triggered emergent events are passed to the actor/rules/metrics prompts using their proposed description and added to the run's occurred-events list
- when disabled, unknown event ids are skipped exactly as before

Note: scenarios that override `user-prompts/events.md` must include the emergent-events instructions themselves (see `templates/user-prompts/events.md` for the default wording); otherwise the model is never told it may propose emergent events.

### `negotiations`

Optional private rounds before actors describe their actions. Off by default — each round costs one LLM call per participating actor:

```yaml
negotiations:
  enabled: true
  rounds: 1
  max_rounds: 2
  contacts:
    government: [industry, opposition]
```

Supported fields:

- `enabled` (boolean, default `false`)
- `rounds` (integer >= 1, default `1`) — planned rounds; an actor joins rounds 1..k where k is its `actor_rounds` entry or `rounds`
- `max_rounds` (integer >= `rounds`, default `rounds`) — extension cap; past the planned rounds the loop continues only while rounds keep delivering
- `contacts` (mapping, optional) — who may write to whom; absent means any actor may write to any other
- `actor_rounds` (mapping actor id to integer >= 0, optional) — how many rounds one actor joins; 0 sits out

Behavior:

- a silent round ends negotiations (no new information exists, only cost)
- notes outside the contact list, to unknown actors, or to self are rejected with a recorded reason; one bad entry never kills the rest
- every round persists under `turn-XX/2-negotiations/` (`round-NN.md` plus cumulative `messages.json`)
- a custom `user-prompts/actor.md` that never renders `negotiation_messages` gets a validation warning: inboxes are then silently empty

### `event_groups`

Optional. Declares families of events that cannot co-occur, so that exactly one — or at most one — resolves.

```yaml
event_groups:
  - id: us_election_2028
    members: [election_consolidation, election_alliance, election_retrenchment]
    resolution: exactly_one        # or at_most_one
    due_turns: [5]
    default: election_consolidation
    select_by:                     # optional: decide from the run's history instead of dice
      kind: most_recent_event
      map:
        campaign_backlash: election_retrenchment
        campaign_atlanticist: election_alliance
        campaign_security_hawk: election_consolidation
      precedence: [campaign_backlash, campaign_atlanticist, campaign_security_hawk]
```

Fields:

- `id` (string, required) — unique across groups
- `members` (list, required) — at least two event ids, each defined in `events.md`
- `resolution` (string) — `exactly_one` or `at_most_one` (default `at_most_one`)
- `due_turns` (list of integers, optional for `at_most_one`, **required** for `exactly_one`) — the turns in which the group resolves; omitted means every turn
- `default` (string, **required** for `exactly_one`) — the member that wins when every weight is zero
- `select_by` (mapping, optional) — deterministic selection from the event record; `kind` must be `most_recent_event`, `map` sends a source event id to the member it elects, and `precedence` orders sources that fired in the same turn (defaults to `map` order)

Behavior:

- one seeded roll per group per turn, independent of member count
- weights come from the probabilities the events step returned for the members; a member the model omitted counts as zero
- `select_by` ignores the dice entirely and reads only events that fired in turns *before* the resolving turn
- a branch's forced event wins its group; a suppressed member is weighted zero
- the winner enters `occurred_events` and `event_log` as an ordinary event; losers are recorded with `suppressed_by_group`

Validation: unknown members, a member in two groups, fewer than two members, a `due_turn` outside `1..max_turns`, an `exactly_one` group missing `due_turns` or `default`, and a `default` or `select_by` target that is not a member are all errors. A repeatable member in an `exactly_one` group is a warning.

### `rule_evolution`

Optional guardrails for how freely `metric-rules.md` may change during runs:

```yaml
rule_evolution:
  freeze_until_turn: 2
  max_changes_per_turn: 4
```

Supported fields:

- `freeze_until_turn` (integer, default `0`)
- `max_changes_per_turn` (integer, default `6`)

Behavior:

- when `turn <= freeze_until_turn`, the rules LLM step is skipped and the previous rules are carried forward in a new versioned wrapper
- after the freeze window, rule updates are expected to stay within `max_changes_per_turn`

### `workshop`

Optional presentation metadata describing who generated language is for. Rendered into menu-generation (`live_menu`) and turn-narrative (`metrics-update`) prompts as `workshop_guidance`; scenarios without it render exactly as before. Unknown fields are a load error.

```yaml
workshop:
  audience: "professional colleagues with no AI background"
  tone: "plain, jargon-free, brisk"
```

Supported fields:

- `audience` (string) – who reads the handouts and hears the narrative
- `tone` (string) – the register to write in

This tunes the model's wording, not the workshop leader's: she knows the audience and picks the voice herself (partly through this block). Handout *language* (e.g. German) is `output_language`, not this block.

### `store` (optional)

Declares persistent state the framework holds on the actors' behalf, instead of the actor restating it in prose every turn. Absent by default; a scenario that declares nothing here behaves exactly as before.

```yaml
store:
  measures:
    scope: actor
    columns:
      id:            {owner: system,  type: text}
      name:          {owner: actor,   type: text, required: true}
      size:          {owner: actor,   type: enum, values: [large, small], required: true}
      started_turn:  {owner: system,  type: turn}
      finish_turn:   {owner: actor,   type: turn, required: true}
      cost_per_turn: {owner: derived, type: integer, from: size, map: {large: 3, small: 2}}
      status:        {owner: derived, type: text, from: finish_turn,
                      when_reached: finished, else: running}
```

Table fields:

- `scope` — `actor` (written by actors) or `world` (written by the Game Master step, read by every step). An actor entry touching a world table is rejected. The Game Master may additionally move records (`update` with grounds) on actor tables where the scenario gives it scheduling moves; it may never add or remove there, and actors cannot write world tables at all.
- `columns` — an ordered mapping. Every table needs one system-owned `text` column for the record id, and at least one column owned by its writer (`actor` for actor tables, `world` for world tables); the other writer's columns are rejected at load.
- `initial` — optional list of seeded records the run starts with, applied at turn 0 through the same path as any turn's writes. An actor-table entry names `actor` plus `fields`; a world-table entry names `fields` (and optional `grounds`). A dirty seed fails the load, not the first turn.
- `info_file` — optional path, relative to the scenario directory, to a markdown file with rich per-record prose (`## ` sections, one per record). Ledger cells stay typed and aggregatable; the file holds what does not fit in a cell (descriptions, reference values). Missing file is a validation error; a file with no `## ` sections warns. `describe` shows the pointer; turn prompts render only the slice needed, never the whole file.

Column fields:

- `owner` (required) — `system` (stamped by the framework and unreachable by any entry), `actor` (set in an actor entry), `world` (set in a Game Master entry), or `derived` (computed at read time).
- `type` — `text`, `integer`, `number`, `turn` or `enum`. Default `text`. An `enum` must declare `values`.
- `required` — actor-owned columns in actor tables, world-owned columns in world tables. An `add` missing one is rejected.
- `reporting_required` — per column, or per table as `reporting_required: true` beside `scope`. Default off: omitted means unchanged. Set, the writer must report the value every turn and an omission is a fault that re-asks once; the outcome lands in the turn's changelog either way.
- `range` — `[min, max]` or `{min: _, max: _}`, numeric columns only. Out-of-bounds values clamp into range with a note in the changelog; `on_out_of_range: error` rejects instead.
- `verbatim` — text columns only. Keeps the text exactly as written. By default, quotation marks, asterisks and punctuation at either end are stripped, which suits names and labels but not wording that matters.
- `from` plus either `map` or `when_reached`/`else` — derived columns only. `map` is a lookup on another column's value and must cover every value of an enum it reads. `when_reached`/`else` compares a `turn` column against the current turn. Derivation is one step deep: a derived column may not derive from another derived column.

What the writer sends, under a `## Store changes` heading in its response:

```json
{"store": [
  {"op": "add", "table": "measures",
   "fields": {"name": "Compute build-out", "category": 4, "size": "large", "finish_turn": 7},
   "grounds": "the access denial in turn 3"},
  {"op": "update", "table": "measures", "id": "M2", "fields": {"finish_turn": 5}},
  {"op": "delete", "table": "measures", "id": "M1", "grounds": "publicly defeated"}
]}
```

The section is required every turn; `No changes.` (or `{"store": []}`) is the answer when nothing changes, and an absent section is recorded as a fault. One entry names one record (`delete` takes a single `id`). An `update` may carry `adjust` with a numeric delta instead of `fields`, which moves the table's single numeric writer-owned column by that amount -- the change, not the new value. Prior value, adjustment, and result are recorded in the changelog; give `fields` or `adjust`, not both. Values are normalised on the way in (`"Large"` and `"turn 7"` store as `large` and `7`), and anything that will not normalise is rejected with a reason into the turn's changelog rather than stored as something else. Records are addressed by the id the framework assigned (`M1`), never by name. One malformed entry rejects that entry while the rest apply; prose around the block is ignored. What the parser will not do is guess: a block it cannot read is recorded as unparsed rather than dropped, and an `add` whose name already belongs to a live record is applied with a note saying so, because names are not keys and two similar measures may both be legitimate.

What templates can read, in `metric-rules.md` and in prompt overrides:

- `{{ store.rows('measures') }}` — a markdown table of every column, including derived ones
- `{{ store.rows('measures', ['id', 'name', 'cost_per_turn'], status='running') }}` — the same table narrowed to three columns, for the token and attention cost of wide rows
- `{{ store.rows('measures', ['cost_per_turn'], status='running').sum }}`, and `.min`, `.max`, `.mean`, `.count` — reducers on the selector; a bare selector renders, a reduced one yields a number
- one equality filter as a keyword argument: `store.rows('measures', ['cost_per_turn'], status='running').sum`
- `store.actor('eu')` to scope a scenario-wide view to one actor, and `store.actor(none)` to read every actor's records from an actor's own prompt
- `store.records('measures', status='running')` — the same rows as data, for a template to loop over: `{% for m in store.records('measures') %}{{ m.id }}: {{ m.name }}{% endfor %}`. Each record carries every column plus `actor`, who wrote it. For text that does not fit a table cell, and for layouts of a scenario's own
- `store.info('measures', 'M1')` — one record's rich description from the table's `info_file` (titles match record ids case-insensitively; a record with no section reads as empty). This is the turn-prompt slice the proposal promises: render descriptions per record, never the whole file. The record may be a loop variable, e.g. `{% for m in ids %}{{ store.info('metrics', m) }}{% endfor %}`; a literal or variable id is accepted, a missing one is an error. The table must declare `info_file`; validation rejects anything else.

There are no joins and no arithmetic between reducers, a second filter is a validation error, and a reducer other than `count` over anything but exactly one selected column is a validation error. **Render the rows beside any total** — the validator warns when a template aggregates over a table whose rows it never shows, because a number the reader cannot check against its terms is one they stop checking. The legacy `store.sum('measures', 'cost_per_turn', ...)` form still runs but new templates should use the selector.

Two things to know before using this:

- **`metric-rules.md` is rendered for the metrics step and not for the rules step.** The rules step rewrites the rule set from its own output, so an expression there survives only if a model copies it back verbatim. Freeze rule evolution when you put store expressions in the rules; the validator warns when you have not.
- **The schema is physics.** It is recorded in each run's `config.json`, a variant inherits its base's schema, and two batches run under different schemas are not comparable.

Artifacts: `turn-XX/2-actors/<actor_id>-store.md` (records plus this turn's changelog, written every turn) and `<actor_id>-store.json` (the state `resume` reads back); world tables additionally land in `turn-XX/4-world-store.md` and `turn-XX/4-world-store.json` from the Game Master step, and `resume` prefers the latter when present because it holds the whole turn. `python -m scenario_lab.store --self-test` checks the mechanism itself. Mass-read: `read_table_history(run_dir, table, record_id?, column?, turns?)` replays those snapshots turn by turn for analysis (whole records, or one cell's value per turn); turns without a snapshot are skipped.

### `store.metrics`: metrics as a world table (optional)

A scenario may hold its metric levels in the store instead of only in the metrics step's JSON:

```yaml
store:
  metrics:
    scope: world
    reporting_required: true
    columns:
      id:    {owner: system, type: text}
      value: {owner: world,  type: number, range: [0, 100], on_out_of_range: clamp}
```

Convention: the table is named `metrics`, world-scoped, with its levels in exactly one numeric world-owned column under any name. One record per metric is seeded from the starting values, addressed by metric id, and `scenario.metrics` syncs from the records -- every reader (gates, termination, prompts, analysis) is unchanged. The Game Master reports metrics as store entries (`adjust` for deltas, field sets for levels); a legacy levels map is accepted entry by entry. `reporting_required` is expected here and warned about when absent: without it an omitted metric persists silently. Starting-state draws set both the metric and its record.

### `constitutional_enforcement`

Optional guardrails for the constitutional referee retry/fallback policy:

```yaml
constitutional_enforcement:
  max_attempts: 2
  on_failure: accept_with_violations
```

Supported fields:

- `max_attempts` (integer, default `2`)
- `on_failure` (string, one of `accept_with_violations` or `revert_to_previous`)

## `metrics.md`

Canonical metric block format:

```markdown
## metric_id
**Description:** ...
**ID:** metric_id
**Name:** Readable name
**Min:** 0
**Max:** 100
**Unit:** percent
**Start value:** 50
**Reference points:**
- 0: description
- 50: description
```

Parsing behavior:

- each `##` heading starts a new metric
- heading text is used as metric ID
- `Name` is optional and human-facing only: live-game handouts (briefing, menu sheets, outcome) show it instead of the id. It never reaches a prompt. Without it the handouts derive a name from the id (`northlight_automation` → "Northlight automation")
- reference points are parsed from `- number: text`
- accepted start-value labels:
  - `Start value`
  - `Starting value`
  - `Value`

Validation:

- metric start value must be within `[min, max]`
- `min < max`

## `events.md`

Canonical event block format:

```markdown
# Events (one H1 title, then H2 sections – sub-H2 headings are folded into
# prose, not parsed as structure, and `validate` warns about them)
## Event Name
**ID:** event_id
**Condition:** ...
**Probability:** ...
**Can repeat:** Yes
**Description:** ...
```

The `## Event Name` heading is the event's human-facing title: live-game handouts list a triggered event by it, with the first sentence of its `Description`, instead of by id. Prompts address events by id only.

`Eligible` is the sixth field the parser reads: a deterministic gate evaluated in Python against current metric values.

A gate may reference metric ids, the regime flags `is_fast`, `is_plateau` and `is_rlvr_limited`, and `turn` (the current turn number, starting at 1). A false gate hides the event from the events prompt and rejects any candidate for it. `turn` is the way to bind a single event to specific turns:

```markdown
**Eligible:** turn == 1 or turn == 3 or turn == 5
```

Gates combine freely, e.g. `turn >= 4 and public_sentiment_to_ai < 30`. For a family of mutually exclusive events that resolves in set turns, use an event group with `due_turns` instead (see `event_groups` above). Validation evaluates every gate against starting values with `turn = 1`, rejects names that are not metrics, flags or `turn`, and warns when a gate says `turn == N` for an `N` outside `1..max_turns`.

Optional market anchor – a silent property for scenario builders (snapshot, never fetched during a run, **never rendered into a prompt**):

```markdown
**Market:** https://manifold.markets/someone/will-my-event-happen
**Retrieved:** 2026-10-01
**Market probability:** 34%
```

Supported sources are Metaculus (`metaculus.com/questions/<id>/…`), Manifold (`manifold.markets/<user>/<slug>`) and Polymarket (`polymarket.com/event/<event>/<market>`), recognised from the URL. The field label may be `Market`, `Metaculus`, `Manifold` or `Polymarket`; the label is cosmetic. Market odds are unconditional and tied to a resolution date, while scenario events are conditional on the simulated world and priced per turn, so the figure informs what the author writes in `Probability`; it is not the probability. Because the Game Master never sees it, `market-check RUN_DIR` can compare its own turn-1 pricing against the snapshot. `market-fetch URL…` reads the current Manifold or Polymarket figure (Metaculus is recorded by hand) and prints lines to paste; `market-fetch scenarios/NAME` re-checks every anchored event read-only. The pointer is also what the `update-scenario` skill re-checks. Malformed anchors (unrecognised URL, non-date retrieval, unparseable figure) are validation errors; a missing anchor is fine.

Parsing behavior:

- an event is only materialized if `ID` exists
- `Can repeat` is true for `yes` or `true` (case-insensitive)
- **nine fields are read** (the market URL under any of its four labels) — `ID`, `Condition`, `Probability`, `Can repeat`, `Description`, `Eligible`, `Market` (or its labels `Metaculus`, `Manifold`, `Polymarket`), `Retrieved`, `Market probability`. Any other `**Field:**` inside an event block is parsed and then discarded, so it reaches no prompt and never errors. `validate` warns about these; the warning names the labels and the number of events carrying them. Anything an author needs the model to act on belongs in the read fields, in the metric rules, or in a prompt — not in a field of its own invention. Anchors are also patchable per event (`variants/*.events.patch.md`).

Probability values support:

- static values (for example `10%`, `10 percent`, `0.1`)
- formulas (for example `unemployment / 100`, `min(risk_index, 50) / 100`)
- natural-language probability descriptions (accepted; interpreted by LLM)

Formula validation allows:

- arithmetic operators
- comparisons
- boolean operators
- `min()` and `max()`
- metric variable references

## `metric-rules.md`

`metric-rules.md` is loaded as raw markdown text.

Recommended format:

- numbered rules (`1.`, `2.`, `3.`) with clear quantitative relationships

The file may evolve during simulation and is versioned in turn outputs.

When the scenario declares a `store:` block, this file is additionally rendered as a Jinja template before the metrics step sees it, so a rule can state a total the framework computed rather than asking the Game Master to sum a list while it also writes the narrative. See `store` above.

## `background/context.md`

`background/context.md` is loaded as raw markdown text and used as initial world narrative. It is the world state in turn 1 only; from turn 2 the Game Master's narrative replaces it. That makes it the place for the starting situation: dated facts, who leads by how much, recent decisions.

From turn 2, every prompt also carries a fixed-background block that outranks the narrative. Without `background/fixed-facts.md` that block is the whole of `context.md`, so any dated fact in the context is re-asserted as permanent for the rest of the run. If the context describes a starting situation that is meant to change, write a `fixed-facts.md` (below).

## `background/fixed-facts.md` (optional)

The compact standing restatement of `context.md`, loaded as raw markdown. The full context is the world state in turn 1 and is replaced by the Game Master's narrative after it, so from turn 2 onward every prompt carries a fixed-background block to keep the scenario's settled facts from decaying. That block renders this file when it exists and the whole of `context.md` when it does not, which is why a long opening description is worth restating here: only the facts that must not drift belong in it, not the scene-setting.

Write it as facts rather than as narration, and keep it short: it is repeated in every prompt of every turn from turn 2 to the end of the run, which is where a paragraph of scene-setting becomes thousands of wasted tokens. **The file is inserted verbatim under a heading the template supplies, with a sentence already explaining what it is and that it outranks the evolving narrative** – so it needs no title, no introduction and no explanation of its own purpose, and any it carries will be sent to the model as content. Headings inside it are usually not worth their lines either. Do not put anything here that is not also true in `context.md`; the two must not be able to disagree. Nothing renders it in turn 1, where `context.md` itself is the world state, so it never duplicates the opening.

Check the result in the prompt sign-off documents rather than assuming it: `python scripts/render_signoff.py <run-dir>` shows both turns side by side, with each block labelled by the file it came from.

### `termination` (optional)

Ends a run before `max_turns` when the scenario reaches its own finish line.

```yaml
termination:
  - id: government_formed
    when: "viability_left_bloc >= 100 or viability_right_bloc >= 100"
    description: "A government has been formed"
  - id: snap_election_called
    when: "snap_election_risk >= 100"
    description: "Four votes failed; an extraordinary election is called"
```

- `when` is evaluated in Python after each turn, against current metric values, using the same safe evaluator as event probability formulas. Arithmetic, comparisons, boolean operators, `min()` and `max()`, and metric references are allowed; nothing else is.
- `turn`, the number of the turn just completed, is also available, so `turn >= 10 and progress < 1` gives a deadline that only binds when something is unfinished.
- Conditions are checked in order and the first match ends the run.
- Validation rejects unknown metric references and warns if a condition is already true at the starting values, which would end every run at turn 1.
- The triggering condition is recorded in the run's `summary.json` under `termination`.

Use this whenever the scenario has a definite end. Without it, a run that resolves at turn 8 keeps simulating through turn 20, which costs money and lets the narrative drift away from its own conclusion.

## Starting-State Draws (optional)

A scenario normally starts from the values declared in `metrics.md`, so repeated runs differ only in their event dice. When the *starting* world is itself uncertain, a run can be given a draw: a JSON file that sets metric values and adds context before turn 1.

```json
{
  "metrics": { "seats_left_bloc": 168, "seats_right_bloc": 181 },
  "context": "## Election Result\n\nThe Liberals fell below the threshold.",
  "notes": "draw 07, sampler seed 12345"
}
```

All three keys are optional; unknown top-level keys are rejected.

- `metrics` – metric id to number. Ids must exist in `metrics.md` and values must fall inside the declared bounds. Both are hard errors, never clamped: a miss means the generator is broken, and repairing it silently would bias the batch.
- `context` – markdown appended to `background/context.md` and to the initial world narrative.
- `notes` – free text, recorded for provenance.

Usage:

```bash
# Inspect the world one draw starts from, without running anything
python -m scenario_lab.cli describe scenarios/<id> --initial-state draws/draw-07.json

# One run from one draw
python -m scenario_lab.cli run scenarios/<id> --initial-state draws/draw-07.json

# A batch where each run gets its own draw, assigned in sorted order
python -m scenario_lab.cli batch-run scenarios/<id> --repeat 20 --initial-states draws/
```

`--initial-states` needs at least as many `.json` files as there are runs; too few is an error rather than a cycle, since reusing draws would narrow the distribution the batch reports on. The applied draw is stored in each run's `config.json` under `initial_state`.

### Output subfolders

`run --output-subdir NAME` (and `batch-run --output-subdir NAME` for the whole batch) places runs under `runs/NAME/` instead of directly under `runs/`. Discovery commands (`ensemble`, `calibrate`, `batch-resume`, `check-run-integrity`, live-game lookup, causal baselines) find subfoldered runs without further flags; explicit run paths keep working wherever they did. The name must stay inside `runs/` (no absolute paths, no `..`). One level only: deeper nesting is not a run location and is not discovered.

The subfolder is recorded in each run's `config.json` (`subdir`), so analysis keeps batches apart: `ensemble --filter subdir=NAME`, `--group-by subdir`, and the same flags on `synthesize`. This is also the answer after an in-place scenario update – name and actors no longer distinguish the batches, `subdir` does.

Scenario Lab reads draws as data and never runs generator code. A scenario that needs draws should ship its generator as an ordinary script in its own directory and document how to run it; generating the draws stays a deliberate step you take, not something loading a scenario triggers.

## Actor Files (`background/actors/<actor_id>.md`)

Canonical format:

```markdown
# Actor Name

## Short description
One sentence.

## Long description
Detailed actor context.

### Statements
- `statement_id` (position): A working stance that moves with strategy
- `other_id` (commitment): A staked position whose reversal costs something
- `third_id` (identity): What the actor would have to stop being to drop

### Behavioral traits
- Trait 1
- Trait 2
```

Parsing behavior:

- `# ...` sets actor display name
- `## Short description` is parsed into `short_description`
- `## Long description` is parsed into `long_description`. Paragraphs are joined into one block of text.
- `### Statements` is parsed into the actor's statement ledger. Each entry must have the form `` - `id` (position|commitment|identity): text ``; ids are lowercase letters, digits and underscores, unique per actor. A malformed entry is a load error. A line that does not start a new entry is read as a continuation of the entry above. Tier semantics and the change mechanism are described in `docs/ARCHITECTURE.md` ("Actor Statement Ledgers").
- `### Behavioral traits` (and `### Behavioural traits` / `### Traits`) is parsed into `behavioral_traits`
- statements and traits support `-`, `*`, and numbered list items (`1.`)
- `### Initial goals` no longer exists; the loader rejects it with an error pointing to `### Statements`
- **Any other `##` or `###` heading ends the section it is in, and the text under it is dropped.** A subheading inside the long description (for example `### Internal debate`) silently cuts everything from that point out of every prompt. Write the long description as plain paragraphs, or use bold lead-ins instead of headings.
- Everything in the file reaches a prompt: the long description, statements and traits go to the actor's own prompts every turn, and the short description is shown to the other actors. Authoring notes, review markers and open questions therefore do not belong in actor files; keep them in `design-notes.md`.

Which prompts see what:

- The actor's own prompts get its long description, statement ledger and traits, in every turn of the run. Write the file as what stays true about the actor throughout the run; anything that describes the situation at the start (who leads by how much, a recent decision) belongs in `background/context.md`, which only turn 1 sees.
- Other actors and the Game Master see only the short description. What an actor knows privately reaches the world only through what it does.

Validation warnings are emitted when an actor is missing:

- display name
- short description
- statements
- behavioral traits

## Prompt Overrides

Scenario-specific prompt override directories are optional.

### `system-prompts/`

Recognized files:

- `events.md`
- `actor.md`
- `metric-rules.md`
- `metrics-update.md`
- `constitutional-referee.md`
- `constitutional-referee-correction.md`
- `live_menu.md` (workshop menu generation)
- `actor_<actor_id>.md` (actor-specific system prompt)

### `user-prompts/`

Recognized files:

- `events.md`
- `actor.md`
- `metric-rules.md`
- `metrics-update.md`
- `summarize.md`
- `constitutional-referee.md`
- `constitutional-referee-correction.md`
- `live_menu.md` (workshop menu generation)

### Rendering and Available Variables

Both override directories are rendered as Jinja templates in a sandboxed environment. Conditionals, loops, and spaced placeholders (`{{ actor_name }}`) all work, and legacy space-free placeholders (`{{actor_name}}`) behave identically.

`system-prompts/` templates receive:

- `scenario_name`, `scenario_description`
- `actors_list`, `metrics_list` (pre-rendered text blocks)
- `constitution` (empty string when the scenario defines none)
- `output_language`
- `workshop_guidance` (empty string unless the scenario declares a `workshop:` block)
- `actor_id`, `actor_name`, `actor_description`, `actor_short_description` (populated only for actor prompts)
- `metric_<metric_id>` for every metric, carrying its current value

`user-prompts/` templates receive a turn-aware context instead: `turn`, `time_period`, `metrics_json`, `world_state`, `historical_summary`, `notepad`, `output_language`, `workshop_guidance`, and `metric_<metric_id>`.

When the scenario declares a `store:` block they also receive `store` (see `store` above) and `has_store`. In an actor prompt `store` is scoped to that actor's own records; elsewhere it spans every actor.

Because system prompts are built without a turn number, turn-specific variables are unavailable there – reference them from a user prompt instead.

Validation parses every override: invalid Jinja syntax is an error, and a variable the context does not supply is a warning. Heed the warning. Jinja renders an undefined variable as empty text rather than failing, so the resulting prompt is silently missing whatever that variable was meant to carry while the file itself still reads correctly.

Notes:

- default shared templates also include summarization and format-fix prompts under `templates/`
- scenario-local overrides are currently supported only for the files listed above

## Validation Command

Run:

```bash
python -m scenario_lab.cli validate scenarios/<scenario-id>
```

Validation reports:

- structural errors (missing actor files, invalid config values, etc.)
- metric range errors
- event probability errors/warnings
- actor/content warnings
