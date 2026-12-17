# Scenario Lab Architecture

This document serves as the "ground truth" for the Scenario Lab architecture. It describes how the system is intended to work and should be updated before adding new functionality.

## 1. Design Philosophy: Pure LLM Architecture

V5 keeps the V4 simplification and groups the turn into three resumable phases. Instead of complex Python game logic, **we lean into the LLM**.

- **LLMs handle ALL complexity:** Narrative generation, metric updates, rule interpretation, and event evaluation are all performed by the LLM.
- **Python is minimal orchestration:** The Python code is strictly for loading data, constructing prompts, calling APIs, and persisting results to files. It does *not* contain game rules or simulation logic.
- **Negotiations are delivery only:** The optional private-note rounds between actors have no Python judgment of content – Python owns delivery lists and persistence. (See *Negotiations* under Actors.)
- **No hybrid architecture:** We do not mix Python-based rules with LLM-based reasoning. The simulation is purely LLM-driven.
- **A three-phase turn cycle:** Each turn runs events → actors → world. Every phase persists before the next starts, and resume/branch can continue mid-turn. (See *The Turn Loop*.)

## 2. Core Concepts

### Metrics
- **Definition:** Pure quantitative values representing the state of the world (e.g., `ai_capability`, `unemployment`, `public_sentiment`).
- **Structure:** Each metric has a unique ID, a value, min/max bounds, a unit, and optional reference points for interpretation.
- **Handling:** Metrics are passed to the LLM as JSON and updated by the LLM as JSON. The Python code only validates that values are within bounds (clamping if necessary).

### Metric Rules
- **Definition:** Quantitative rules describing how metrics change over time or in relation to each other.
- **Examples:** "ai_capability doubles every 6 months", "high unemployment decreases public_sentiment".
- **Evolution:** The LLM reviews and updates these rules *every turn* based on world events. This allows the "physics" of the simulation to evolve.
- **Guardrails:** Rule evolution can be constrained per scenario via `rule_evolution` config. Scenarios may freeze substantive rule changes through an early turn window and cap the number of allowed changes per turn. When a turn should not materially change the rules, the intended output is a version bump plus a changelog line stating `No material rule changes.`
- **Versioning:** Each rules update increments a version number (v1, v2, v3...) to track rule evolution over time.
- **Changelog:** All rule modifications require a structured changelog documenting:
  * **What changed** (Added/Modified/Removed rules)
  * **Motivation** (why the change is needed based on simulation state)
  * **Expected impact** (how this will affect future metrics)
- **Transparency:** Versioning and changelogs make rule evolution visible and debuggable across turns.

### World State
- **Definition:** A narrative description of what happened during the turn, plus a persistent summary of history.
- **Components:**
  * `narrative`: Detailed description of the *current* turn.
  * `historical_summary`: Concise summary of all *previous* turns.
- **Purpose:** It serves as the shared context for all actors in the next turn. There is no information asymmetry; all actors see the same world state.

### Actors
- **Definition:** Simulation participants (governments, organizations, companies) with defined goals and behaviors.
- **Statements:** Each actor holds a **statement ledger** – a list of what it stands for, wants, and is, tagged with a changeability tier: `position` (working stances, move with strategy), `commitment` (staked positions whose reversal costs something someone will collect), and `identity` (what the actor would have to stop being to drop). Absolutes live outside the ledger in `constitution.md`. See *Actor Statement Ledgers* below.
- **Actions:** Actors review their statements and describe actions each turn. These are descriptive text, not structured data.
- **Negotiations (optional, off by default):** Before the action write-up, actors may exchange short private notes for up to `max_rounds` rounds (`orchestrator._run_negotiations`, pure delivery logic in `negotiations.py`). Each round's prompts run in parallel; delivered notes join each recipient's inbox for the next round and the final actions, rendered as "Message from ..." lines, while each sender sees its own offers plus delivery failures ("You wrote to ..." / "was not delivered") so it can act on replies and never reads a lost note as ignored. Message rounds render a dedicated prompt variant on both system and user templates (`negotiation_round`), so they never carry the action write-up format; the validator warns on custom templates missing any of the three variables. Notes are written as `{"messages": [{"to", "text"}]}` under `## Messages`; silence is not a fault. Python enforces the contact allowlist and per-actor round participation and persists every round under `turn-XX/2-negotiations/` (`round-NN.md` plus cumulative `messages.json`, replaced wholesale on an actors-phase rerun); content is never judged, and quoting a note onward (leaking) is possible by design. Rounds run at least `rounds` and at most `max_rounds` (the larger of the two caps the loop, so a config override of `rounds` alone is honoured), and a silent round past the planned ones ends the loop early. A writer with nobody to write to (an empty `contacts` list, or in live games every other actor human-played) sits out rather than paying for notes that can only bounce, and `You may write to:` never lists an unavailable recipient. The full record rides into the metrics prompt (`negotiation_record`), where the Game Master -- the only reader of every note -- holds actors to agreements and prices leaks. Validation warns about the multiplied LLM cost and about custom templates that drop the inbox, the outbox, the round variant, or the Game Master record.
- **Market anchors (silent, authoring-time):** An event may carry a forecasting-market snapshot (`market_url`, `market_retrieved`, `market_probability`; `events.md` fields `**Market:**` or the labels `**Metaculus:**` / `**Manifold:**` / `**Polymarket:**`, plus `**Retrieved:**` and `**Market probability:**`). They are properties for the people building a scenario and are deliberately **not rendered into any prompt**: the Game Master prices events without seeing the market, which keeps `market-check` an honest comparison of its turn-1 pricing against the snapshots, and avoids anchoring later turns on a figure that is unconditional, tied to a resolution date, and growing stale. `market_sources.py` recognises the three platforms from the URL (the validator rejects anything else) and fetches current figures for Manifold (binary markets) and Polymarket (Yes/No markets) from their public APIs via `market-fetch`; Metaculus' API needs a token, so its figure is recorded by hand. Fetching is a read-only authoring command – nothing is fetched during a run, and nothing is written to `events.md` without a human.

### Events
- **Definition:** Exogenous happenings with probabilities and conditions.
- **Evaluation:** The LLM evaluates whether conditions are met and calculates probabilities. The Python orchestrator then "rolls the dice" to see if the event actually triggers.
- **Deterministic Dice:** The roll for each event is derived from a recorded run seed: `random.Random(f"{seed}:{turn}:{event_id}").random()`. This makes the dice deterministic given the seed and independent of evaluation order, so `resume` and `branch` reproduce identical rolls without saving RNG state. Note that this only makes the dice deterministic – the LLM outputs (probabilities, narrative, actor actions) remain nondeterministic.
- **Full Provenance:** Every candidate event the LLM returns is recorded in `turn-XX/1-event-evaluations.json` with its `id`, evaluated `probability`, the `roll`, a `triggered` flag, and any extra fields the LLM returned (for example reasoning). Invalid or unknown entries are recorded with a `skipped` field describing the reason. The legacy `turn-XX/1-events.json` still contains only the triggered events in their original shape.
- **Eligibility Gates (optional, per event):** An event may declare an `**Eligible:**` expression in `events.md` (for example `public_sentiment_to_ai < 30`). Python evaluates it against the current metric values, the trajectory-regime flags and the current turn number (`turn`, so `turn == 1 or turn == 3` binds a single event to specific turns; mutually exclusive families use event groups with `due_turns` instead) with the same sandboxed evaluator used for termination conditions; a false gate removes the event from the rendered events prompt entirely and rejects any candidate for it the model proposed anyway (recorded as a skip reason). Gates exist because long event lists made prose conditions unreliable in practice — models listed ineligible events "just in case", and anything listed gets rolled. Deterministic thresholds become deterministic; prose conditions the metrics cannot express (prior events, portfolio state) stay in `Condition:` for the LLM to judge. Validation rejects gates referencing unknown names or failing to evaluate against starting values in turn 1, and warns when `turn == N` names a turn outside `1..max_turns`.
- **The Occurred-Events Record:** Every event that fires is added to `scenario.occurred_events` and persisted to `summary.json`, repeatable or not. This is the run's history — what happened, for gate judgments, precursor analysis and reporting. It is deliberately distinct from `Event.occurred`, the one-shot suppression flag, which is set only for non-repeatable listed events and is what the always-eligible contract checks before skipping a candidate. Resume restores the record in full but re-derives the suppression flag, so a repeatable event in the record is never mistaken for a spent one. Before this separation the record held only non-repeatable events, which silently omitted every precursor (all of them repeat) from per-run analysis; `ensemble.py` and `model_sensitivity.py` had already worked around it by reading `turn-XX/1-events.json` directly, and per-run analysis now reads the same artifacts to build a turn-stamped timeline that works for runs saved before the change.
- **Structured Event History in the Events Prompt:** The events step is given `scenario.event_log` — a turn-stamped record of every event that fired, rendered as one line per completed turn and excluding the current turn — and is told to judge windowed conditions against it and nothing else. Gate conditions are written as windows ("if X occurred in any of the previous 4 completed turns"), which the flat `occurred_events` set cannot answer; before this the step had to recover dates from the narrative and the historical summary, prose that condenses and drops them. The log persists in `summary.json` under `event_log`, is restored by resume, and is truncated at the branch point by branch, so a branch inherits only what had happened by then. Because scenario `user-prompts/events.md` overrides replace the default template rather than merging with it, every such override must render `{{event_history}}` itself; all four in-repo overrides do.
- **Mutually Exclusive Event Families (optional):** `event_groups` in `scenario.yaml` declares families where the members cannot co-occur — an election returning one administration, a crisis that either escalates or is negotiated away. Independent dice cannot express that constraint: two members can fire in one turn, or none can, and neither is a possible world. A group takes one seeded roll for the whole family, keyed `f"{seed}:{turn}:group:{group_id}"` so adding a member does not shift the dice for the others. The events step still prices each member and those prices become the family's *relative* weights, keeping judgment with the LLM and structure with Python. Two resolutions: `exactly_one` (a member fires whenever the group is due; requires `due_turns` and a `default` member for the case where every weight is zero) and `at_most_one` (the summed weight decides whether, the shares decide which). A group may instead select deterministically from the run's own record with `select_by: {kind: most_recent_event, map: {...}, precedence: [...]}` — for an outcome that is a consequence of earlier events rather than a fresh draw; the most recently fired mapped event elects the member, ties inside a turn break by precedence, and no dice are involved. Members are recorded in `1-event-evaluations.json` with `event_group`, `group_roll`, `group_basis` and, for the losers, `suppressed_by_group`; a winner the events step never listed is synthesised into the record with `unlisted_by_model: true`. Because each outcome is its own event id, it enters `occurred_events` and `event_log` like any other event, so later gates, resume, and cross-run analysis read it without parsing narrative. This replaces the older workaround of one event whose description carried every outcome plus a prose rule for choosing between them, which failed twice in practice: multi-sample probability elicitation turned a "certain" event into a probabilistic one when the model omitted it from some samples, and the prose rule was applied against a history the metrics step cannot see, so it silently defaulted. Validation rejects unknown members, a member claimed by two groups, a `due_turn` outside the run, and an `exactly_one` group without `due_turns` or `default`.
- **Event Forcing and Suppression (`event_forcing.py`, `EventOverrides`):** `run`, `batch-run` and `branch` accept repeatable `--force-event EVENT_ID@TURN` and `--suppress-event EVENT_ID@TURN`. A forced event fires in its turn regardless of its `Condition`, `Eligible` gate, probability, roll and `Can repeat`/already-occurred status, and regardless of whether the events step listed it; a suppressed event never fires in its turn. The events step and the dice run as normal for every other event. The override puts the event in the triggered list, so its description flows to actors, rules and the Game Master like any triggered event. (ECHO 2026-12-10) The shared templates state that every triggered event – forced, rolled or added by a facilitator – is a fact of its turn: the Game Master shows it happening and applies what it sets, a contradicting actor move becomes a response to it, and setbacks apply to actors' actions rather than to events (`metrics-update` system and user prompts; one line each in `actor` and `live_menu`). Before this, the Game Master often let actors' refusals override a forced agreement and sometimes left a rolled catastrophe unenacted. Scenarios with their own `metrics-update` user template do not get the instruction unless they add it. In `run`/`batch-run` the turn is required: a bare id is an error rather than "every turn", because the same bare form means "first executed turn" in `branch`, which keeps that meaning for backward compatibility (`causal-impact` relies on it). Specs are parsed and validated before any LLM call: malformed specs, unknown ids, emergent ids (they have no fixed id, so cannot be forced), turns outside the turns the command runs, an id both forced and suppressed in one turn, and two forced members of one event group in one turn are all errors, reported together. Event groups: a forced member wins its group (`resolve_group(forced=...)`) and makes the group resolve in that turn even outside its `due_turns`; a member suppressed in a turn never fires, so if the default or the run's history would elect it the group fires nothing (`group_basis: "suppressed"`). Recording: listed entries get `"forced": true` or `"suppressed": true` in `1-event-evaluations.json`; a forced event the events step did not list gets a synthesised record with `"unlisted_by_model": true` and `probability: null`; `forced_past` names any gate or one-shot check the override overrode. The forced event enters `occurred_events` and `event_log` like any fired event.
- **Emergent Events (optional):** With `emergent_events.enabled: true` in `scenario.yaml`, the Game Master may additionally propose novel exogenous events that are *not* in `events.md` — up to `emergent_events.max_per_turn` per turn (default 1). Each proposal must carry an `id` starting with `emergent_`, a `probability`, `"emergent": true`, and a short `description`. Python applies guardrails only: it validates the shape, caps the probability at `emergent_events.max_probability` (default 0.35, recorded as `probability_capped_from` when applied), enforces the per-turn limit, and rolls the same seeded dice as for listed events. Triggered emergent events flow into the actor/rules/metrics prompts using their proposed description and are added to the run's occurred-events list; their evaluation records are marked `"emergent": true`. When the feature is disabled (the default), unknown event ids are skipped exactly as before. This is the mechanism for exploring futures the scenario author did not enumerate, while keeping full provenance.
- **Emerging Developments (opt-in, with emergent events):** When `emergent_events.track_unfired: true` is also set (default `false`, so enabling emergent events alone keeps one-shot semantics), an emergent proposal that did *not* fire is not discarded. Python carries it forward as an emerging development (`EmergingDevelopment`: id, description, first/last turn) for at most `emergent_events.window_turns` (default 3) consecutive listed turns; a proposal that fires leaves the list as an occurred event, and one that stops being re-proposed has fizzled and is dropped. Each turn, the tracked list is rendered into the notepad every LLM step sees (`## Emerging developments (tracked)`), regenerated idempotently so stale copies written back by a model are replaced. The events step is instructed to re-list entries still considered plausible at whatever probability it then judges them to have, read from the world as it currently stands and still capped, or omit them to end them. It is told explicitly not to escalate an entry for having been listed before: an arithmetic ratchet (previously ~1.5–2× per turn) makes the carried-forward set drift toward firing regardless of what the world does, which is the opposite of what tracking them is for; the Game Master is instructed to let tracked developments colour the narrative only as faint, unconfirmed signals. This gives slow-moving dangers narrative presence before they materialise – traces a regulator-grade actor can act on – while Python owns only bookkeeping: what a development means, and how likely it is, remain LLM judgments. The list persists in `summary.json` under `emerging_events` and is restored by resume/branch.
- **Probability Sampling (optional):** `llm.probability_samples: N` (default 1) makes the events step elicit the candidate list N times instead of once. Per event id, the probability used for the dice is the mean across valid samples, counting samples where the event was absent as 0 (absence ≈ conditions judged not met). The evaluation record then includes `probability_samples` (the per-sample values), `samples_present`, and `n_samples`, so probability uncertainty is visible in the artifact. Samples that end in a parse failure are excluded from the denominator; if every sample fails, the turn records the usual parse-failure marker. Multi-sample elicitation naturally down-weights one-off proposals that appear in only some samples; an emerging development that the prompt requires be re-listed every turn appears in all samples and is therefore not diluted.

### Constitutional Constraints
- **Definition:** Invariant "must-hold" rules that the LLM must respect throughout the simulation.
- **Purpose:** Prevent unrealistic outcomes by enforcing fundamental constraints on how the world works.
- **Examples:**
  * Economic: "Budget cannot exceed revenue without explicit borrowing"
  * Regulatory: "New legislation requires minimum 1 turn from proposal to effect"
  * Organizational: "Agency capacity grows max 30% per turn organically"
  * Physical: "Compute/hardware has supply constraints"
- **Format:** Optional `constitution.md` file per scenario with 5-15 short, clear constraints.
- **Enforcement:** Lightweight LLM-based "referee" step that validates metrics updates against the constitution.
- **Fallback Policy:** Constitutional enforcement can be configured per scenario via `constitutional_enforcement`, including maximum referee attempts and whether unresolved violations should be accepted or fall back to the previous state.
- **Philosophy:** Maintains pure LLM architecture while preventing common failure modes (instant budgets, magical scaling, etc.).

## 3. System Architecture

### File Structure & Loading (`loader.py`)
- **`scenario.yaml`**: Configuration (time scale, actors, LLM settings, output language).
  * **LLM Settings:** Includes per-task model configuration (`events`, `actors`, `rules`, `metrics`, `summary`, `analysis`, `referee`). Every task defaults to `openrouter:meta/muse-spark-1.3-contributor` when the scenario does not name a model.
  * **Token Budgets:** Supports global `llm.max_tokens` (default 3000) plus optional per-task overrides via `llm.max_tokens_by_task` (for example, higher cap for `rules` to reduce truncation).
  * **Model-Scoped Limits:** Optional `llm.model_limits` maps a model route (`"provider:model"`) to limit floors: `max_tokens` and/or `call_timeout_seconds`. Both limits actually depend on which model runs the call, not which step – a reasoning model needs a large budget and a long deadline whatever step it runs. Entries compose with task-scoped values as lower bounds and the larger wins (a task entry says "this step needs room"; a model entry says "this model cannot work below this"), so limits resolve per route attempt inside `FallbackRouter` and a fallback list can pair a reasoning model with an instruct one without either inheriting the other's limits. Unknown fields in an entry are a load error; validator warns when an entry's key matches no configured route.
  * **Structured Outputs:** Optional `llm.structured_outputs: auto | true | false` (default `auto`) controls provider-native structured outputs for the events step. YAML booleans are normalized to the canonical strings at load time.
  * **Reasoning Effort:** `llm.reasoning_effort` (for example `minimal`, `low`, `medium`, `high`; default `minimal`) is passed to providers that accept it, currently OpenRouter, as `reasoning: {"effort": …}`. An explicit null omits the field entirely, so a scenario can still let a model stay on its own default. The default is `minimal` because the default model reasons mandatorily (see below). It matters more than its size suggests, because a model whose reasoning is mandatory spends output tokens on thinking whether or not the step needs it, and reasoning tokens bill as completion tokens. Measured on one events-shaped prompt, `meta/muse-spark-1.3-contributor` spent 1 599 completion tokens and 18.2s at its default effort against 304 tokens and 3.3s at `minimal`, for the same answer – the difference between 2.1x the cost of `qwen/qwen3-235b-a22b-2507` and 0.46x of it. It also decides whether such a model fits `llm.max_tokens` at all: at the 3 000 europe-2032 declares, the events step exhausted the whole budget on reasoning and returned nothing parseable, raising `LLMReasoningBudgetError`. The value is not validated against a list, since each provider names its own levels and an unknown one is the provider's error to report.
  * **Probability Sampling:** Optional `llm.probability_samples` (integer ≥ 1, default 1) controls how many times the events step elicits candidate events per turn; probabilities are aggregated as described under Events above.
  * **Emergent Events Policy:** Optional `emergent_events` block (`enabled`, default false; `max_per_turn`, default 1; `max_probability`, default 0.35) lets the Game Master propose novel exogenous events not listed in `events.md`.
  * **Rule Evolution Policy:** Optional `rule_evolution.freeze_until_turn` and `rule_evolution.max_changes_per_turn` let scenarios make early rules effectively fixed and keep later rule edits small.
  * **Declared Persistent State:** Optional `store:` block declaring tables of records the framework holds on the actors' behalf, each column carrying an `owner` (`system` | `actor` | `derived`) and a `type`. See *Declared Persistent State: the Store* below. A variant inherits its base's schema; the schema is physics, and arms holding different columns would not be comparable.
  * **Constitutional Enforcement Policy:** Optional `constitutional_enforcement.max_attempts` and `constitutional_enforcement.on_failure` tune how hard the referee gate is.
  * **Logging:** Optional `logging.llm_io` enables per-call LLM prompt/response transcripts. It can also be turned on per run with the `--log-llm-io` CLI flag.
  * **Run-time Config Fields:** `config.json` additionally records `random_seed` (the dice RNG seed for the run), `logging.llm_io`, and, when events were forced or suppressed, `event_overrides: {"force": [{"id": ..., "turn": N}], "suppress": [...]}`. Branch runs before per-turn forcing recorded the single-turn shape `{"turn": N, "force": [ids], "suppress": [ids]}`; `EventOverrides.from_dict` reads both, and `causal.py` groups branches through it. `random_seed` and `event_overrides` are set at run time rather than declared in `scenario.yaml`. The run's `llm` block snapshot also records `call_timeout_seconds`, `model_limits` and `reasoning_effort`, so a run's effective limits are traceable from its artifacts. `reasoning_effort` is recorded for the same reason the others are: it moves a reasoning model's cost and wall clock by several times, so a batch whose artifacts do not carry it cannot be compared against any other batch. When a run is given a starting-state draw, `config.json` also records `initial_state` (see Starting-State Draws below). `scenario_source` records the absolute path of the YAML the run was loaded from – the variant file for a variant run, `scenario.yaml` otherwise – so `resume` and `branch` reload the same definition. Without it they resolved a run only to its scenario *directory* and therefore reloaded the base `scenario.yaml`, silently replacing a variant's actors and resource patches with the base ones. Runs predating the field, and runs whose recorded path no longer exists, fall back to the directory; a variant that merely moved is recovered by file name under `variants/`.
- **Markdown Resources**: `metrics.md`, `events.md`, `metric-rules.md`, `background/*.md`.
- **Optional Resources**:
  * `constitution.md`: Constitutional constraints (invariant rules) for the scenario.
- **Inheritance:** Scenarios can inherit from others via the `base` field in `scenario.yaml`. Chained inheritance works (a variant whose base is another variant), and a variant's resource patches compose down the chain by extension.
- **Variant Resource Patches:** A variant may declare `patches:` – a list of `{resource, path}` entries applied in order after the base resources load (`resource_patches.py`). Patch files reuse the resource's own markdown grammar and match by stable key: events by `**ID:**`, metric rules by leading number. Present fields override; absent ones inherit; an event section matching no existing ID is a new event when complete (ID + Probability + Description) and a hard error otherwise (a typo'd key must not silently become an addition); `**Remove:** yes` deletes; rule numbers beyond the current maximum append, gaps error. Patchable resources are an explicit allowlist (`events`, `metric_rules`) – actor statement ledgers are living framework state and deliberately out of reach, as is background context (shared by design so arms cannot drift apart). All validators run on the merged result, and applied patches are recorded in the run's `config.json` snapshot and shown by `describe`. Motivation: regime-conditioned prose ("PLATEAU 12%; FAST 18%; …") relied on the events model picking the right column every turn, and an audit of 84 runs showed evaluated probabilities converging across arms instead of tracking their declared figures – flat per-arm patches remove that silent failure mode entirely.

### Actor Statement Ledgers (`statements.py`, `orchestrator.py`)

Every actor carries a ledger of statements that persists across turns and changes only through explicit, structured proposals. The mechanism exists because two earlier designs failed in measured runs: goal re-derivation from prose (actors re-invented their goals each turn, unrecorded) and rules evolution with mandatory re-emission (one rewrite per turn, always the rule nearest the action – format pressure became drift). The statements design removes the slot whose emptiness looks like an incomplete answer.

- **Storage:** Statements are authored per actor in `background/actors/<id>.md` under `### Statements`, one per bullet: `` - `statement_id` (tier): text ``. The loader rejects the old `### Initial goals` section with a pointing error rather than silently reading prose. The live ledger is carried forward **verbatim by Python**; actors never restate their statements, so silent drift is structurally impossible.
- **Tiers:** `position`, `commitment`, `identity`. The tier is defined by what the actor has *staked* on the statement, not by whether it was announced publicly – sunk investment, organizational culture and doctrine count as stakes. Tier semantics are scenario-authoring data; the machinery is framework code.
- **Proposal grammar:** An optional `## Statement changes` section in the actor output holds one proposal per bullet: `modify` (with full replacement text), `add`, `reclassify <id> to <tier>`, or `retire`, plus indented `- Trigger:` / `- Grounds:` lines. An absent section or the literal line `No statement changes.` means the ledger carries forward untouched.
- **Structural check (Python, formatting-only):** Unknown ids, invalid tiers, missing replacement text, identical-to-current text, and missing `Trigger:` on gated proposals are rejected with a recorded reason – mirroring how unknown event ids are skipped. Deliberately absent: any cap, budget, cooldown or counter. Rule evolution's `max_changes_per_turn: 1` behaved as a quota ("exactly one"), and nothing here recreates that shape.
- **Relevance check (LLM, gated tiers only):** A `commitment` or `identity` change must name a triggering development from this turn's inputs. A cheap referee model (`referee` route) answers one binary question per proposal: quote the passage the trigger refers to, then BEARS or UNRELATED on whether it bears on *this specific statement*. A verbatim quote plus BEARS applies the change; anything else rejects it with reasoning attached. The check deliberately stops at relevance and never judges merit – merit varies between referees and would re-import cross-run variance; merit is charged for in the world instead (below). Covered by the opt-in eval suite in `tests/evals/statement-relevance/`.
- **Tier transitions:** Downgrades (`identity` → `commitment` → `position`) require grounds at the *current* tier – de-committing has a cost just as reversing does. Upgrades need no trigger (staking yourself is self-binding, paid later) but must appear in the actor's actions.
- **Persistence:** Every turn writes the full ledger plus a changelog of all proposals with verdicts to `turn-XX/2-actors/<actor_id>-statements.md`. A diff between consecutive turns is empty unless a change was accepted, so erosion is visible in the artifacts rather than hidden in narrative.
- **World pricing:** Accepted changes ride into the Game Master step with the actor's actions (`last_actions` already carries the whole response). The GM template instructs it to treat a changed commitment- or identity-tier statement as a public event: narrate it, let other actors react next turn, and price it in whatever metrics the scenario provides. This is where reversal cost lives – diegetically, not as a Python rule.
- **Resume and branch:** Ledgers are restored from the last completed turn's `<actor_id>-statements.md` files, exactly like notepad and rules, and the actor's own last response from `<actor_id>.md` alongside them. The ledger is the durable substrate: anything a scenario needs an actor to hold across a resume or a branch is safer as a statement than as prose the actor restates each turn.
- **Prompt contract:** The default templates make *reviewing* mandatory but *changing* optional: task 2 instructs the actor to check each statement against what happened and what it plans, adjust stale positions, name triggers for staked reversals – or write `No statement changes.` after checking. Frequency norms ("in most turns you change nothing") were removed after they produced fully frozen ledgers across two scenarios of different character; quantity norms are avoided entirely because they read as quotas.

### Declared Persistent State: the Store (`store.py`, `orchestrator.py`)

The statement ledger solves custody for one kind of state. Scenarios need it for others – a measure portfolio, an alliance, a permanent change to the world – and until this existed they got it the way the two failed designs did: the actor re-emitted the state every turn and an entry survived only if the model remembered to write it again.

That was measured rather than assumed. Over the 150-run europe-2032 statistics batch, 4.5% of proposed measures never reached the portfolio at all with no reason given, and 0.6% of turn-to-turn transitions lost an entry with no stated cause; adding the deferrals that were explained once and never revisited, 6.4% of proposals never became measures. Because the metric rules charge political capital per measure in flight, a measure that dropped out silently *stopped costing anything*, so a run that lost one read as better-resourced than it was. Full measurement and design record: `docs/proposals/persistent-state-custody.md`.

The generalisation is not "check the ledger". It is **custody of declared persistent state**: each scenario declares what persists, and the framework guarantees it.

- **Declaration.** A `store:` block in `scenario.yaml`, one entry per table, each column declaring an `owner` and a `type`. Absent in every scenario that predates the mechanism, and absent means nothing changes anywhere.
- **Provenance per column.** `actor` (written under `## Store changes` in an actor's output; a judgement), `world` (written under `## Store changes` in the Game Master response; a standing condition), `system` (stamped by the framework), `derived` (computed). This is the load-bearing part: with `started_turn` owned by the system there is no entry that reaches it, so "copied forward, unchanged" stops being a rule the model obeys by remembering. An unknown column in an entry is a rejection, never an addition.
- **Types few, forgiving on write, strict in store.** `text`, `integer`, `number`, `turn`, `enum`. Values are normalised on the way in – lowercased, stripped of backticks and asterisks, a turn read out of `finishes on turn 7` – because models write `Large`, `` `large` `` and `**large**` for the same thing. What will not normalise is rejected loudly into the turn's changelog. Same move `structured_outputs` makes folding YAML booleans to canonical strings at load time.
- **Derivation is lookup only.** A `map` from another column's value, or a `when_reached` / `else` comparison against the current turn. One step deep, no expressions, no joins. A map over an enum must cover every value. When a scenario wants more than that, the thing it wants is judgement, and judgement belongs to the LLM.
- **Python assigns ids.** Records are addressed as `M1`, `M2` – a per-table prefix, unique across the declared tables – and the id is rendered beside every row. Names are not keys: `scripts/check_portfolio_drift.py` needs a stopword list and a fuzzy word matcher because the Game Master paraphrases measure names between turns, and a command addressed by name does not parse at all.
- **Writes go under one declared header, as JSON.** `## Store changes` in the writer's output, holding one `{"store": [...]}` block with `add` / `update` / `delete` entries. One malformed entry rejects that entry while the rest apply; an absent section is a fault, not a declaration of no change. The JSON form replaced a hand-rolled markdown grammar whose bugs cost three separate fixes; values stay forgiving on write and strict in store. Three reasons the writes are not inline: a turn can be re-run up to `constitutional_enforcement.max_attempts` times, and a scattered write mutates state partially on a partial re-emission; a missing *section* is detectable where a missing inline entry never was; and free-floating syntax means any quoted string containing the pattern writes to state. The section is required every turn, saying `No changes.` (or `{"store": []}`) when there is none, exactly as statements require `No statement changes.`
- **A turn is one transaction.** `Store.begin_turn` restores the pre-turn snapshot before applying, so a turn executed twice replaces its own previous application rather than appending to it. The actor step opens the transaction; the Game Master step's world writes join it without reopening. Individual entries are still accepted or rejected one at a time, as statement proposals are – an all-or-nothing turn would discard good entries because of one typo.
- **Required reports re-ask, not only warn.** `reporting_required`, per table or per column, unifies the two custody models already in the codebase: statements and measures are silence-means-persistence; metrics are silence-means-omission-fault. Those are two settings of one dial. Set, the writer must report the value every turn and an omission is a fault -- and it re-asks once with a targeted prompt, records the outcome in the turn's changelog whether or not the repair worked, and writes carried-forward values explicitly. A flag that only warned would leave the turn's records incomplete. One re-ask mechanism serves two triggers: a required report that is absent, and a declared write block that is absent.
- **Ranges clamp-and-record by default.** `{min: 0, max: 100}`, or `range: [0, 100]`, on a numeric column. An out-of-bounds value clamps into range with a trace in the changelog; `on_out_of_range: error` rejects instead, for columns where a miss means the writer is broken rather than approximate. A silent clamp is the quiet wrongness this project usually refuses; a clamp that leaves a trace is not.
- **`adjust` submits the change, not the new value.** `{"op": "update", ..., "adjust": -9}` moves the table's single numeric writer-owned column by the delta, in Python rather than in the model's head. The artifact records prior value, adjustment, and result, because a wrong delta compounds forever where a wrong absolute value self-corrects next turn. Both forms stay available: some values are set rather than adjusted.
- **Metrics as a world table, behind an adapter.** A scenario may declare a world-scoped `metrics` table holding one record per metric -- the record id is the metric id -- with its levels in a single numeric world-owned column. The loader seeds it from the starting values; the Game Master step writes it with the store's write form (`adjust` where the rules state deltas, field sets where they set levels, a legacy levels map accepted entry by entry so format-fix repairs still land); `scenario.metrics` syncs from the records behind its unchanged interface. Everything downstream -- gates, termination conditions, prompts, analysis, the committed run artifacts -- reads metrics exactly as before, which is what contains the change. The judgement stays with the LLM: `metric-rules.md` reads store values into prose the model still judges. europe-2032 has not migrated: its runs are not comparable across the move, and the migration waits on the before-and-after arithmetic measurement the proposal calls for.
- **Reads render before the model sees them.** `metric-rules.md` was always injected as raw text and never rendered; it is now rendered through the `SandboxedEnvironment` already used for every other template, with a `store` object in scope. That inherits the sandbox, Jinja's filters and the existing undefined-variable behaviour, and keeps a second interpolation syntax out of the design. A scenario with no store, or a rules file with no `{{`, is returned untouched.
- **The query surface is one selector plus reducers.** `store.rows('measures', status='running')` renders the markdown table; `store.rows('measures', ['cost_per_turn'], status='running').sum` yields a number, and `.count` / `.min` / `.max` / `.mean` work the same way. Column selection narrows the rendered table -- the charge selects `['id', 'name', 'cost_per_turn']` while "finishing this turn" keeps the wide row the Game Master prices from. One equality filter, no joins, no arithmetic between reducers. A reducer other than `count` needs exactly one selected column, which the validator enforces. Every extension past that is individually reasonable and collectively a query language with its own bugs, and a wrong aggregate looks exactly as authoritative as a right one. An empty `mean`, `min` or `max` renders `(none)` rather than `0`: these values are read as prose, and an authoritative-looking zero where there is no answer is worse than a visible gap.
- **Itemised rows beside every total.** `design-notes.md` records that the portfolio charge binds *because* "the total cannot be known without summing it". Handing over a pre-computed number alone risks the Game Master ceasing to attend to the portfolio at all, so the rules render the rows and the sum together, and the validator warns when a template aggregates over a table it never renders rows for.
- **Records as data.** `store.records('measures', status='running')` returns the same rows as `rows` does, as plain records a template can loop over. It exists because a rendered table is a string: prose of any length does not fit its cells, and a scenario could not lay out its own state. It adds no query power – same single filter, same scope – so what is made of the records is written in the scenario's prompts, not here. A `verbatim` text column keeps wording exactly as written, where the default strips decoration.
- **Two narrow readers beside the selector.** `store.info('table', 'record')` renders one record's info-file section (titles match record ids case-insensitively; a record with no section reads as empty, since runtime-added records legitimately have none). Sections load from disk at load time and never persist into artifacts; references validate like every other `store.…` call, and the record may be a loop variable (it cannot be checked before rendering). `read_table_history(run_dir, table, record_id?, column?, turns?)` replays persisted snapshots for analysis (it feeds the analysis prompt's declared-state section), preferring the world file and otherwise the last file in config actor order.
- **Which step sees which.** The **metrics** step, which *applies* the rules, gets them rendered. The **rules** step, which *edits* them, gets the source – hand it totals and it writes those totals back as the rule, and the expression is gone for good. The validator warns when a scenario pairs store expressions with live rule evolution for exactly that reason.
- **Validation reaches references, not only the schema.** An undefined Jinja variable renders as empty text, so a mistyped column would silently zero an arithmetic term and the rule would stop applying with nothing recording it. `validate_store` checks every `store.…` call in `metric-rules.md` and in the scenario's prompt overrides against the declared schema, and unknown tables, unknown columns, unknown operations and second filters are errors. Declared table and column names are also accepted as identifiers when prose in `metric-rules.md` names them, and Jinja expressions are stripped before that file is scanned for metric references – the two namespaces are each checked by the validator that owns them.
- **Persistence.** `turn-XX/2-actors/<actor_id>-store.md` is the readable artifact – every table plus this turn's changelog, written whether or not anything changed, so a diff between consecutive turns is empty unless a command was applied. `<actor_id>-store.json` beside it is the authoritative state that resume reads back, the same division as `4-metrics.json` beside `4-world-state.md`. The resolved schema is recorded in the run's `config.json`: a schema change is a physics change, and two batches under different schemas are not comparable.
- **Resume and branch.** Resume restores the records from the last completed turn. A branch inherits **by value**: `create_branch` copies the turn directories wholesale, so the child's records are its own from the first turn it executes and nothing it does can reach back into the parent.
- **Scope.** `scope: actor` tables are written by actors; `scope: world` tables belong to the run, are written by the Game Master step, and are read by every step. The boundary is enforced, not requested, with one deliberate asymmetry: the Game Master may move records (`update` with stated grounds) on actor tables where the scenario gives it scheduling moves -- it alone sees the whole turn -- but never add or remove there, while actors cannot touch world tables at all. World writes land in the same turn transaction the actor step opened, and persist in `turn-XX/4-world-store.md` (readable changelog) beside `turn-XX/4-world-store.json` (the freshest snapshot -- actor files were written before the Game Master step ran, so `resume` prefers it when present).
- **Seeds, not talk.** A table may declare `initial:` records the run starts with, applied at turn 0 through the same path as any turn's writes. An inherited portfolio never depends on a writer talking it into existence on turn 1.
- **Self-test.** `python -m scenario_lab.store --self-test` checks the mechanism against its own contract, in the pattern `story/check_tree.py` uses.

**What this does not fix.** Custody protects what got into the store. It does nothing about a measure the actor describes in prose and never writes a command for – the never-entered failure, and the larger half of the measured defect. That needs a hook that can *re-ask*, in the pattern of the metrics repair at `orchestrator.py`, and it is not built. The absent section is at least detectable now: it is printed as a warning and recorded as a fault in the turn's artifact. Nor does anything here see an unresolved deferral, where a proposal was correctly deferred with a stated reason and never revisited; that needs tracking of open proposals across turns, a third mechanism.

**Statements have not moved in, deliberately.** They are the same shape and this section's design invites it, but they carry semantics a generic store would flatten – the tier system, the gated relevance check, world pricing of an accepted change. Moving them needs per-table mutation policy first. Statements are the one piece of persistent state in this system that demonstrably does not drift, and rebuilding a working mechanism for architectural tidiness is how it gets lost. The name reflects that: this is the *store*, and "ledger" stays with statements until the two are actually one thing.

### Starting-State Draws (`loader.py`, `--initial-state`)

By default a scenario has exactly one starting world: the values declared in `metrics.md`. Runs then differ only in their event dice. Some questions instead hinge on uncertainty in the *starting* world, where the interesting variation is present before turn 1 (for example an election result that is still unknown, where small shifts change which coalitions are arithmetically possible at all).

- **Mechanism:** `run`, `describe`, and `batch-run` accept a JSON file of starting-state overrides. `load_scenario(path, initial_state=...)` applies it immediately after loading, before any turn executes.
- **File format:** A JSON object with three optional keys: `metrics` (metric id to number), `context` (markdown appended to `background/context.md` and to the initial world state), and `notes` (free text for provenance). Unknown top-level keys are rejected.
- **Strictness:** Unknown metric ids and out-of-bounds values are hard errors, not clamped. A draw that misses in either way indicates a broken generator, and silently repairing it would bias the batch while hiding the cause.
- **Batches:** `batch-run --initial-states <dir>` assigns one distinct draw per job in sorted order. Too few draws for the number of jobs is an error rather than a cycle, because reusing draws would silently narrow the distribution the batch reports on.
- **Provenance:** The applied draw is recorded in the run's `config.json` under `initial_state`, so results can be traced back to the world they started from. `branch` inherits it with the rest of the parent config.
- **Data, not code:** Scenario Lab *reads* the draw as data and never executes generator code. Producing the draws is a deliberate, separate step owned by the user; a scenario may ship a generator script in its own directory, but nothing in the loading path runs it. See Security Architecture below for why this boundary matters.

### Termination Conditions (`orchestrator.py`, `scenario.yaml`)

Some scenarios have a definite finish – a government forms, a deadline passes, a war ends. Without a stopping rule the loop runs every turn to `max_turns` regardless, which spends money simulating a world whose answer is already settled and invites the model to contradict its own resolution.

- **Declaration:** an optional `termination` block in `scenario.yaml`, each entry with an `id`, a `when` expression, and an optional `description`.
- **Evaluation:** after each completed turn, in Python, against current metric values and the number of the turn just completed (`turn`). Deliberately *not* an LLM judgement: whether a run is over must be reproducible from the artifacts.
- **Safety:** `when` is evaluated by the same sandboxed AST evaluator as event probability formulas (`validator.eval_boolean_expression`), so it is no more powerful than a probability formula. Comparisons and boolean operators were already supported.
- **Robustness:** a condition that cannot be evaluated warns once per turn and is treated as unmet, so a bad expression cannot silently end every run at turn 1.
- **Validation:** `validate` rejects conditions referencing unknown metrics and warns when a condition is already true at the scenario's starting values.
- **Persistence:** the triggering condition is written to `summary.json` under `termination` as soon as it fires, so an interrupted run still records why it stopped.
- **Ordering:** conditions are checked in declaration order and the first match wins.

### The Turn Loop (`orchestrator.py`)
Each turn executes the following steps in order, grouped into three phases
(`PHASES = ("events", "actors", "world")` in `orchestrator.py`). Every phase
persists before the next starts and records itself in `summary.json` under
`phases: {"<turn>": phase}`; `run_turn(turn, from_phase=...)` reloads a
skipped phase's inputs from the turn's artifacts (events list, actor
responses plus ledgers and store records) instead of rerunning its LLM calls,
so `resume` continues an interrupted turn mid-turn. Phase detection reads the
artifacts, not the record: the actors phase counts as complete only when
every actor (per the run's own `config.json`) has both its response and its
statements file, since actor files land one by one and the statements files
are written after the last answer. Reloading the events phase also replays
the persisted evaluations into emerging-development tracking and re-enters
each triggered event into the run history, which the interrupted turn never
persisted. Reloading the actors phase restores store records from the
per-actor files in actor order (last present wins -- each holds the cumulative
state); it never touches `4-world-store.json`, which is post-world state that
the rerun would otherwise apply twice. Merging the world phase's prompts
(rules, metrics, referee, summary) into fewer calls is explicitly deferred:
grouping changes where a run can stop and continue, merging changes run
quality.

1. **Events Step**:
  * **Input:** World state (history + current), current metrics, list of potential events.
  * **LLM Task:** Determine which events meet their conditions and calculate their probabilities.
  * **Python Action:** Parse JSON response, roll the seeded dice for each candidate, and determine triggered events. If parsing fails, the orchestrator retries once with a dedicated “format-fix” prompt to coerce valid JSON before giving up for the turn.
  * **Structured Outputs:** Controlled by `llm.structured_outputs` (`auto` | `true` | `false`, default `auto`). When active, the events call uses the provider's native structured-output capability (`complete_structured` with the schema in `schemas.py`), which skips text parsing and the format-fix retry entirely. In `auto` mode, an unsupported model triggers a one-line info message, a silent fallback to the legacy parse path, and a per-run flag so structured output is not retried every turn. In `true` mode, lack of support is a hard error. The schema mirrors exactly what the prompt template asks for (objects with `id` and `probability`) – prompt semantics are unchanged.
  * **Parse-Failure Marker:** If the legacy path exhausts the format-fix retry and the turn proceeds with zero events, the orchestrator records `[{"parse_failure": true, "triggered": false}]` in `1-event-evaluations.json` and prints a warning, so a parse failure cannot be mistaken for "no events this turn".
  * **Persistence:** Writes both `1-events.json` (triggered events only, legacy shape) and `1-event-evaluations.json` (full per-candidate record: probability, roll, triggered, skipped reasons, force/suppress flags) at the same incremental point.
  * **Determinism:** Dice rolls come from a stable RNG derived from the run seed (`random.Random(f"{seed}:{turn}:{event_id}")`), not from a global unseeded generator.
  * **Overrides:** If `event_overrides` names this turn, forced events trigger regardless of condition, gate, roll, one-shot status and whether they were listed; suppressed events never trigger (see Event Forcing and Suppression).
  * **Emergent Events:** When `emergent_events.enabled` is true, the prompt additionally invites up to `max_per_turn` novel exogenous proposals (`"emergent": true` plus a `description`). Python validates the shape, caps the probability at `max_probability`, rolls the same seeded dice, and records the proposal with `"emergent": true` in `1-event-evaluations.json`. Ids are normalized to start with `emergent_` (recorded as `id_normalized_from` if changed). When structured outputs are active, an extended item schema (adding required `emergent` and `description` fields) is used so both listed and emergent entries validate strictly.
  * **Probability Sampling:** When `llm.probability_samples > 1`, the candidate list is elicited that many times and per-event probabilities are aggregated (mean with absent-as-zero over valid samples) before the single dice roll. Per-sample values are persisted in the evaluation record. The elicitations run concurrently (bounded thread pool, one worker per sample) since they are independent identical prompts; results are consumed in submission order and then sorted by canonical form, so the recorded per-sample arrays stay deterministic regardless of thread scheduling. I/O recording (cost tracking, transcripts) is replayed on the main thread because the recording wrapper buffers on the calling thread's thread-local storage.

2. **Actors Step**:
   * **Input:** World state (history + current), metrics, triggered events, and the actor's own statement ledger.
   * **LLM Task:** For *each* actor, review its statements against the turn's developments, optionally propose statement changes, and describe actions for the turn.
   * **Parallelization:** Actor prompts are independent and are executed in parallel with bounded concurrency. Each worker carries its buffered I/O transcript back for replay on the main thread (thread-locals do not cross threads), so `--log-llm-io` records every actor call exactly like every other step.
   * **Statement Processing:** After all actor outputs return, `_process_statement_changes` parses proposals, applies the structural check and the gated relevance check, updates ledgers, and persists `<actor_id>-statements.md` per actor – before the rules step runs, so accepted changes reach the GM with the actions.
   * **Store Processing:** Immediately afterwards, and for the same reason, `_process_store_changes` applies the turn's `## Store changes` commands to the declared store and persists `<actor_id>-store.md` and `<actor_id>-store.json`. The turn is one transaction (see *Declared Persistent State* above). A scenario that declares no `store:` block skips this entirely. An actor that wrote no section at all has nothing applied and the fault is printed and recorded – silence is not a declaration of no change.

3. **Rules Step**:
  * **Input:** World state, triggered events, all actor actions, current rules (with version number).
  * **LLM Task:** Review and update the list of Metric Rules with:
    - Incremented version number (v1 → v2 → v3...)
    - Complete changelog documenting all Added/Modified/Removed rules
    - Motivation for each change (grounded in simulation state)
    - Expected impact on future metrics
    - Or an explicit no-op changelog entry when the prior rules still hold
  * **Freeze Handling:** If `turn <= rule_evolution.freeze_until_turn`, the orchestrator skips the rules LLM call entirely, writes a versioned carry-forward rules file with `No material rule changes.`, and records metadata indicating that the step was skipped due to freeze policy.
  * **Sanity Check:** Optional validation step to check for:
    - Complete and accurate changelog
    - Internal consistency (no contradictory rules)
    - Grounding in narrative/metrics/events
    - Compliance with scenario rule-evolution policy (for example frozen early turns or too many rule changes)
  * **Parser Tolerance:** The Python parser remains formatting-oriented, but tolerates common LLM presentation noise such as an outer fenced Markdown code block and parenthetical annotations after changelog rule names (for example, "`rule_name` (rule 2)").
  * **No-op Parsing:** The parser also accepts changelog sections that explicitly say `No material rule changes.` and treats them as valid carry-forward updates rather than malformed changelogs.
  * **Length Handling:** If rules output is truncated (`finish_reason=length`) or missing complete rules content, the orchestrator retries once with a concise-output instruction set to recover a complete `## Rules` section.
  * **Policy Handling:** Outside frozen turns, if the rules output violates configured rule-evolution guardrails, the orchestrator retries once with stricter instructions. If it still fails, the orchestrator carries the previous rules forward in a new versioned wrapper instead of accepting a broad rewrite that the scenario disallows.

4. **Metrics Step**:
  * **Input:** Current metric values, world state, triggered events, actor actions, updated rules.
  * **Why the current values are in the prompt:** the events and actor steps have always rendered `metrics_json`; the metrics step, whose whole job is to produce the next values, did not, and had to recover the old ones from the previous turn's narrative prose. Where a rule asks the Game Master to reason from a metric's current level – a threshold, a decay, an accounting line that starts from last turn's figure – that made the arithmetic depend on how legibly the narrative happened to restate the number. Nothing errored when it did not.
  * **LLM Task:**
    * Determine success of actor actions.
    * Calculate new metric values.
    * Write a narrative summary of the turn.
    * Update the "Notepad" (persistent and secret game master notes).
  * **Realism Guidance:** The default prompt instructs the Game Master to avoid consensus bias: most turns should include at least one meaningful setback or friction point, actor conflicts should show up in outcomes, and a turn where every actor succeeds cleanly should prompt reassessment. This counters the LLM tendency toward smooth cooperative narratives that understate real-world friction.
  * **Output Parsing:** Requires verbatim headers (`## Metrics`, `## Narrative`, `## Notepad`) for reliable parsing.
  * **Failure Handling:** If the metrics response cannot be parsed, the orchestrator retries once with a "format-fix" prompt to enforce the required headers/JSON. If it still fails, previous metric values are kept for that turn.

5. **Constitutional Referee Step (Optional)**:
  * **Condition:** Only runs if scenario has a `constitution.md` file.
  * **Input:** Constitution constraints, proposed metrics updates, narrative explaining the changes.
  * **LLM Task:** Review the metrics update against constitutional constraints and validate that:
    - Economic constraints are respected (budgets, resources)
    - Regulatory timelines are realistic (legislation, agreements)
    - Organizational changes are feasible (capacity growth, hiring)
    - Physical constraints are honored (compute, infrastructure)
  * **Output:** Either "APPROVED" or "VIOLATIONS: [list of issues]"
  * **Parser Tolerance:** The parser accepts those responses even when the whole referee output is wrapped in a single outer fenced Markdown code block.
  * **Retry Logic:** If violations are found, the orchestrator makes one additional LLM correction pass:
    - The referee first returns structured violations
    - A dedicated correction prompt asks the LLM to minimally revise the metrics and narrative so they comply
    - The referee then validates the revised output once more
    - If the revised output still violates the constitution or cannot be parsed, the orchestrator follows the scenario's configured fallback policy: either continue with the latest proposal or keep the previous state
  * **Model:** Uses dedicated `referee` model (default: `openrouter:meta/muse-spark-1.3-contributor`, like every other task) for cost-effective validation.
  * **Metadata:** Saves detailed validation results to `5-constitutional-check.json` including:
    - Status (approved, violations_found, max_attempts_reached, parse_error)
    - Number of iterations
    - List of violations found per iteration
    - Final action taken
  * **Cost:** Minimal - uses fast, cheap model with short max_tokens (1000).

6. **Summarization Step**:
  * **Input:** Current `historical_summary` and the new `narrative` from Metrics Step.
  * **LLM Task:** Condense the new narrative and append it to the historical summary, keeping the total length manageable.
  * **Purpose:** Prevent context window explosion over long simulations.

### Prompt Engineering (`prompts.py` & Templates)
- **Jinja2 Templates:** All prompts – system and user alike – are rendered through a `SandboxedEnvironment` (SSTI protection, since scenario-supplied templates are untrusted). Templates live in `scenarios/{name}/system-prompts/` and `scenarios/{name}/user-prompts/`, defaulting to `templates/system-prompts/` and `templates/user-prompts/` when absent.
- **Overrides replace, never merge:** a scenario override fully replaces the default template for that prompt type (or, named `actor_<id>.md`, for that one actor). An actor-prompt override must therefore contain the entire system prompt including the statement-tier norms; several scenarios silently lost the statement contract this way before their stale pre-statement overrides were removed or rebuilt self-contained.
- **User prompt context:** `turn`, `time_period`, `metrics_json`, `world_state`, `historical_summary`, `notepad`, `background_context`, `output_language`, and individual metric variables (`metric_X`). Built by `_get_common_context`.
- **`background_context` and the fixed facts:** `background/context.md` seeds `world_state.narrative`, which the Game Master overwrites at the end of turn 1, so anything a scenario fixes at the start – an election result, a treaty, a map – would otherwise vanish after one turn. `background_context` keeps it available, with two rules that stop it saying the same thing twice. It is **empty in turn 1**, where `world_state` already *is* the context verbatim and rendering both put the entire opening description into the prompt a second time. From turn 2 it renders `background/fixed-facts.md` if the scenario has one, and the full context if not. `fixed-facts.md` is optional and is the compact standing restatement of the opening; scenarios without the file keep the previous behaviour from turn 2 on. A scenario that wants neither can drop the whole block from its own prompt overrides, as `europe-2032` does: its opening description is dated news rather than standing physics, and a block asserting that it outranks the narrative is wrong by the end of a long run. The trade is real — structural facts decay out of the rolling summary because nothing happens to them, so anything that must survive six years belongs in the metric rules or the event catalogue instead.
- **System prompt context:** a deliberately smaller set, since system prompts are built without a turn: `scenario_name`, `scenario_description`, `actors_list`, `metrics_list`, `constitution`, `output_language`, `actor_id`, `actor_name`, `actor_description`, `actor_short_description`, and `metric_X`. Built by `_get_system_prompt_context`. `actor_id` is what lets an actor system prompt branch on which actor it is speaking for.
- **Output Language:** The `output_language` setting injects instructions into templates to control the language of the LLM's response (e.g., "Please write your response in Swedish").
- **Provenance recording (`_render`, `provenance_for`):** every prompt render records which template file was used and where each interpolated value came from, as character spans into the rendered text. Recorded during assembly rather than inferred from the finished text, and keyed by a hash of the rendered prompt so a parallel multi-actor turn cannot mix two prompts up. `orchestrator._persist_llm_io` writes it into the `--log-llm-io` transcripts, and `scripts/render_signoff.py` turns it into the sign-off documents. The variable-to-source map is `PromptBuilder.VARIABLE_SOURCES`, with the turn-dependent entries (`world_state`, `background_context`) resolved by `_variable_sources`; a new context variable worth tracing belongs in that map.
- **Validation:** `validate_prompt_overrides` parses every scenario override, erroring on invalid Jinja syntax and warning on variables the render context does not supply. This matters because Jinja renders an undefined variable as empty text rather than raising, so a typo or a wrong-context variable silently degrades the prompt while the file still looks correct.

**History (2026-08):** System prompts were previously not Jinja-rendered. They went through a plain string replace that handled five placeholders, all written without inner spaces (`{{actor_name}}`). A scenario override authored as a Jinja template therefore reached the model as raw template source with *every* conditional branch present simultaneously. This was found in `ai-safety-race`, whose `system-prompts/actor.md` branches on `actor_id`: because the US branch came first, every model tested played the US for both actors, and China's safety metric never moved. Nothing errored, and the affected runs looked superficially valid. The constitutional-referee prompts had always been Jinja-rendered, so the fix aligned the remaining paths with that precedent and with this document, which already specified Jinja for all prompts.

### LLM Providers and Routing (`providers/`, `router.py`)

**Call bounding and failure diagnosis (2026-08):** Three failure modes were found while evaluating candidate models, all of which destroyed or stalled runs without saying why.

- **Wall-clock deadline per call.** `OpenRouterProvider` streams the response body and checks elapsed time against a single deadline (`llm.call_timeout_seconds`, default 300s), raising `LLMCallTimeoutError`. httpx's timeout applies per read operation, so a trickling provider resets it forever; calls were observed blocking 11-23 minutes at near-zero CPU on an open socket. Streaming was chosen over a watchdog thread because it bounds the call without leaving an orphaned thread behind when the deadline fires. The deadline is a per-call parameter: the router passes the value resolved for the route being attempted (model floors from `llm.model_limits`), so one route in a fallback list may run a 1800s budget while another keeps 300s. `AnthropicProvider` applies the same per-call timeout to its SDK requests.
- **Reasoning-budget exhaustion.** A reasoning model that fills its whole token budget with reasoning returns empty content beside a populated `reasoning` field. This now raises `LLMReasoningBudgetError` with the finish reason and token count. It is an `LLMError`, so `FallbackRouter` moves to the next route instead of making three identical retries that are guaranteed to fail the same way.
- **Transient failures are retried; rejections are not.** `LLMTransientError` covers transport-level failures (connection errors, read timeouts, wall-clock deadline overruns) where the request never received a verdict. `FallbackRouter` retries these on the same route with exponential backoff before falling through. Errors meaning the request itself was unacceptable – a rejected model, an exhausted reasoning budget – still move straight to the next route, since repeating them unchanged cannot succeed. Before this, provider timeouts were raised as plain `LLMError` and classified as non-retryable, so one slow response ended an entire run for the many scenarios configuring a single route; it killed a 10-turn qwen3-235b run at turn 3.
- **Provider errors are surfaced, not discarded.** When a payload carries no `choices` or no content, OpenRouter's own `error` object is included in the raised message. Previously the reason (rate limited, no capacity) was dropped and the user saw only "did not include choices".

**ModelRoute:** Every model reference in configuration is a `ModelRoute(provider, model)` dataclass. YAML syntax is `"provider:model"`, for example `"openrouter:qwen/qwen3-235b-a22b-2507"` or `"anthropic:claude-sonnet-4-6"`. String literals without a provider prefix are rejected at load time.

**Provider abstraction (`providers/`):** Each backend is an `LLMProvider` subclass with a `complete(system, user, *, model, temperature, max_tokens)` method:

- `OpenRouterProvider` – HTTP via `httpx`, reads `OPENROUTER_API_KEY`. The system prompt is sent as content blocks with an Anthropic-style `cache_control` breakpoint (stable across turns, so it caches); OpenRouter honors these on supporting routes and translates them for others, while non-caching routes ignore the hint. The run's dice seed doubles as OpenRouter's `session_id`, pinning sticky routing to one provider endpoint so the cache stays warm (`OPENROUTER_SESSION_ID` overrides). `prompt_tokens_details.cached_tokens` is folded into usage as `cache_read_input_tokens` (priced at the shared 0.1x read multiplier – exact for Anthropic-served models, approximate elsewhere).
- `AnthropicProvider` – official `anthropic` SDK, reads `ANTHROPIC_API_KEY`. System prompts are sent as cache-controlled blocks (ephemeral prompt caching) by default, since a task's system prompt is stable across turns while the user prompt changes; cache write/read tokens are priced with their 1.25x/0.1x multipliers in `cost.py`. Caching can be disabled via the provider constructor (`enable_prompt_caching=False`). Gateway routing follows the Claude Code convention: `ANTHROPIC_BASE_URL` plus `ANTHROPIC_AUTH_TOKEN` (Bearer) instead of the API key; `ANTHROPIC_API_KEY` must be unset or it shadows the gateway route.
- `OpenAICompatibleProvider` (`openai`) – HTTP via `httpx` against any OpenAI chat-completions dialect, endpoint from `OPENAI_BASE_URL` (default `https://api.openai.com/v1`), key from `OPENAI_API_KEY`. Covers OpenAI keys, local servers (Ollama at `http://localhost:11434/v1`, LM Studio, vLLM – any non-empty key such as `ollama`), and OAuth-to-OpenAI proxy bridges.
- `OpenCodeProvider` (`opencode`) – routes each call through an OpenCode server (`opencode serve` API): one fresh session per call, system prompt via the `system` field, `agent: "plan"` with `tools: {}` so the model answers instead of acting. Route model ids are opencode model ids (`opencode:<providerID>/<modelID>`, as listed by `opencode models`), giving access to everything authenticated in OpenCode without managing each auth flow natively. Spawns its own server in an isolated temp working directory by default (so project files do not leak into simulation context); `OPENCODE_SERVER_URL` attaches to a running server instead. Per-call `temperature`/`max_tokens` are owned by the OpenCode model configuration and ignored. Sessions are deleted after each call.
- `CodexProvider` (`codex`) – native ChatGPT-subscription backend (`chatgpt.com/backend-api/codex`) using the Codex CLI credential store (`~/.codex/auth.json`), so calls bill to the subscription, not API credits. Routes are Codex model ids (`codex:gpt-5.6-sol`). The backend requires SSE streaming with `store: false` and rejects `temperature`/`max_tokens`, which are accepted-but-ignored like the opencode provider. On a 401 the provider refreshes OAuth tokens and retries once, writing the new tokens back to the auth file. This is deliberately not the OpenAI Platform API, where ChatGPT OAuth tokens always fail.

New providers can be registered without changing orchestrator code.

**Structured outputs:** Providers additionally expose `complete_structured(system, user, *, model, temperature, max_tokens, schema, schema_name)` for schema-constrained completions (currently used by the events step only). `schema` is the JSON schema of the expected *array*; the returned `LLMResponse` carries the parsed payload in `structured_data` and a JSON serialization in `content` (so transcript logging keeps working unchanged).

- `OpenRouterProvider` sends `response_format: {"type": "json_schema", "json_schema": {..., "strict": true}}`. Models that reject it (any 4xx other than 429, or non-JSON content) raise `LLMUnsupportedStructuredError`.
- `OpenAICompatibleProvider` does the same; local models that reject `response_format` raise `LLMUnsupportedStructuredError` so the legacy parse path is used.
- `AnthropicProvider` implements it as a forced tool call (`tools` + `tool_choice: {"type": "tool", "name": ...}`) whose `input_schema` wraps the array under an `events` object property; the tool-use input is unwrapped back to the array, so both providers return the same shape.
- `OpenCodeProvider` does not implement structured output at all (the server message API has no schema mode).
- The `LLMProvider` base class default raises `LLMUnsupportedStructuredError`, so new providers get graceful fallback for free.
- `FallbackRouter.complete_structured` threads the call through routes like `complete`, except that `LLMUnsupportedStructuredError` propagates immediately (no route fallback) – the caller decides whether to fall back to text parsing (`auto`) or fail hard (`true`). Token usage and cost accounting work identically for structured calls.

**ProviderRegistry:** One instance per run. Lazily creates built-in providers on first access so that a run using only OpenRouter never touches `ANTHROPIC_API_KEY`. Custom providers can be registered explicitly before the run starts. The orchestrator (and the analysis/synthesis entry points) own their registries and close them on shutdown — providers holding subprocesses or servers (notably `opencode serve`) would otherwise leak past the run.

**FallbackRouter (`router.py`):** Wraps an ordered list of `ModelRoute`s and one `ProviderRegistry`. On each call it tries routes left-to-right, resolving limits for the route it is about to try (via the config's bound `limits_resolver`, so model floors apply per attempt; without a resolver, providers keep their own defaults):

- Rate limits (`LLMRateLimitError`): up to three retries with exponential backoff on the same route.
- Non-retryable errors (`LLMError`): move to the next route immediately.
- Malformed responses (`ValueError`): up to three retries, then move on.
- After all routes are exhausted: raises `LLMError` with the list of attempted routes.

**LLM shared types (`llm.py`):** `LLMResponse`, `LLMError`, `LLMRateLimitError`, `LLMParseError`, `LLMUnsupportedStructuredError`, and `MockLLMClient` (used by the test suite). `LLMResponse.get_usage()` extracts a `TokenUsage` object from the raw response, with `provider` set to the originating backend.

**Pricing (`pricing/`):**

- `pricing/openrouter.py` – `OpenRouterPricingCache`: fetches from OpenRouter's model catalog, caches locally in `.scenario-lab-cache/openrouter-pricing.json`, falls back to the bundled seed in `data/openrouter_pricing_seed.json`.
- `pricing/anthropic.py` – `AnthropicPricingCache`: fetches from LiteLLM's model catalog (filters `litellm_provider == "anthropic"`), caches in `.scenario-lab-cache/anthropic-pricing.json`, falls back to the bundled seed in `data/anthropic_pricing_seed.json`.
- `pricing/__init__.py` exposes `get_pricing_for(route: ModelRoute)` which dispatches to the correct cache based on `route.provider`.

### Persistence (`output.py`)
- **Incremental Writing:** Results are saved to disk *immediately* after each step of the turn loop.
- **Event Evaluations:** `1-event-evaluations.json` is written incrementally at the same point as `1-events.json` and captures the full per-candidate provenance for the turn.
- **LLM I/O Transcripts:** When `logging.llm_io` is enabled, every LLM call is written at call time to `turn-XX/llm-io/NN-<task>.md` (task name, model, system/user prompts, raw response, token counts, cost). `NN` is a per-turn sequence number and task names are sanitized for filenames (for example `events:format_fix` becomes `events-format_fix`). This is implemented as a thin recording wrapper around the per-task LLM clients in the orchestrator, so logging is not scattered across call sites.
- **Structure:** Each run gets a timestamped directory. If a timestamp collides, the writer appends a numeric suffix (for example `run-20260304-102254-01`) instead of reusing the same directory. Each turn gets a subdirectory.
- **Crash Resilience:** If the simulation crashes, all progress up to the last successful step is preserved.
- **Resumption:** The directory structure and `summary.json` support resuming crashed runs or extending completed runs.

### Batch Execution (`cli.py`)
- **CLI Command:** `python -m scenario_lab.cli batch-run <target...> [options]`
- **Target Types:** Accepts scenario directories and variant YAML files. With `--variants`, a scenario directory expands to all YAML files in its `variants/` directory.
- **Repeat Runs:** `--repeat N` runs each resolved target N times, which supports Monte Carlo-style repeated runs of the same scenario without repeating the path manually.
- **Starting-State Draws:** `--initial-states <dir>` assigns one distinct JSON draw per job, so a batch can explore a distribution of starting worlds rather than only a distribution of event outcomes.
- **Execution Model:** Batch jobs run as separate child processes that invoke the normal `run` command. This keeps each simulation isolated while preserving the same orchestration and persistence behavior as single runs.
- **Live Status:** In interactive terminals, batch commands stream child output into an inline dashboard that shows one row per job, including current turn, current activity, and the latest warning.
- **Concurrency Control:** Uses bounded parallelism via `--max-concurrency` rather than launching every job at once.
- **Logging:** Each batch job writes its stdout/stderr to a per-job log file under the owning scenario's `runs/batch-logs/` directory.
- **Model Checks:** Batch jobs bypass interactive model preflight prompts so unattended runs do not block on TTY input.
- **Event Overrides:** `--force-event EVENT_ID@TURN` / `--suppress-event EVENT_ID@TURN` are validated against every distinct target before any job starts, then forwarded unchanged to each child `run`.
- **Batch Resume:** `python -m scenario_lab.cli batch-resume <target...> [options]` resumes multiple runs with the same bounded-concurrency/process-isolation model. Scenario directories and `runs/` directories expand to incomplete `run-*` directories automatically; explicit run directories are resumed directly.

### Run Analysis (`analysis.py`)
- **CLI Command:** `python -m scenario_lab.cli analyze <run-dir> [options]`
- **Purpose:** Generates a post-run analysis report from persisted artifacts in a completed run directory.
- **Inputs:** Reads the run snapshot (`config.json`, `summary.json`, optional `costs.json`) plus per-turn artifacts such as triggered events, actor outputs, metric rules, metrics, world-state narrative, referee results, notepad, and historical summary.
- **Event Timeline:** Builds a turn-stamped record of every event that fired from the per-turn `1-events.json` artifacts rather than from `summary.json`'s `occurred_events`. Runs saved before repeatable events entered that record hold only the one-shot ones, so reading the artifacts is both complete and backward-compatible, and the turn stamps are what make a precursor and its escalation legible as a pair.
- **Scenario Context:** Also reloads the owning scenario definition so the analysis step sees the intended metrics, events, actors, initial metric rules, and optional constitution.
- **Prompting:** Uses the same template override pattern as simulation prompts, with default templates under `templates/system-prompts/analysis.md` and `templates/user-prompts/analysis.md`, and optional scenario overrides under `system-prompts/analysis.md` and `user-prompts/analysis.md`.
- **Context Handling:** Attempts to include rich turn-level artifacts directly; if the prompt would become too large, long artifact sections are truncated into a more condensed context before the final analysis call.
- **Output:** Saves `analysis.md` by default, or `analysis.json` with `--json`. `--no-save` leaves the report unsaved and prints only a short top-line summary to stdout.

### Actor Sampling (`actor_sampling.py`)

- **Purpose:** Draw one actor's choice repeatedly against a single fixed situation, giving the distribution of what an actor would do rather than the consequences of what it did.
- **Why not branching:** The turn pipeline settles the world before the actor speaks – `_run_events_step` runs first, and its LLM call proposes emergent events even when catalogue events are pinned with `--force-event`. N branches therefore present N slightly different situations, confounding actor variation with world variation. Sampling builds the actor prompt once and sends it N times, so conditions are identical by construction and verifiable from the persisted prompt.
- **Situation (turn N >= 2):** State is restored via `load_run_state(run_dir, from_turn=N-1)` and combined with turn N's recorded `1-events.json`, reproducing the prompt that turn's actor actually saw. `--events-from` substitutes another run's events for the same turn.
- **Situation (turn 1):** The opening move acts on the scenario's initial state, which no recorded turn expresses, so `load_opening_state` loads the scenario fresh. The target may therefore be a scenario directory or variant YAML as well as a run, letting an actor's opening choice be sampled before any run exists. Sampling turn 1 of a run reloads that run's `scenario_source` and reapplies the `initial_state` draw recorded in its `config.json`, so the sampled world matches the one the run began in; `--initial-state` supplies a draw for a scenario target. Events are optional on turn 1 and required after it: an authored world before anything has happened is a legitimate situation, whereas a later turn without recorded events is missing data.
- **Fidelity:** Prompts and model routing come from a real `Orchestrator` instance (`prompt_builder`, `client_for_actor`), so sampled choices are the choices a simulated turn would have produced. Cost is recorded through the same `CostTracker` path under the task name `actor-sample:<actor_id>`.
- **Outputs:** `turn-NN/actor-samples/` (or `<scenario>/actor-samples/<name>-turn-NN/` for a scenario target) holds `prompt-system.md`, `prompt-user.md`, `sample-NN.md` per draw, and `index.json` with model, temperature, triggered event ids, per-sample tokens and cost, and a `prompt_hash` digest of the shared prompt. Samples are written as they land, preserving incremental persistence.

### Resume & Branching (`resume.py`)

**Module:** `scenario_lab/resume.py` provides core functionality for loading and manipulating run state.

**Key Functions:**
- `detect_last_turn(run_dir)`: Finds the highest completed turn by validating turn directory structure.
- `validate_run_directory(run_dir)`: Checks for required files (`config.json`, `summary.json`, turn directories).
- `get_scenario_path_from_run(run_dir)`: Navigates from run directory to scenario directory.
- `load_run_state(run_dir, from_turn, state_modifications)`: Loads complete scenario state from disk, with optional modifications.
- `load_initial_scenario(run_dir)`: Rebuilds the scenario as it stood before turn 1 (scenario source plus the `initial_state` recorded in `config.json`), for a turn-1 resume or a branch inside turn 1.
- `detect_last_phase(run_dir, turn)`, `next_phase(phase)`: Mid-turn progress detection. A turn is complete only when its `6-historical-summary.md` exists, which the world phase writes last (after the constitutional referee), on turn 1 as on every other turn.
- `create_branch(parent_run_dir, from_turn, output_base, state_modifications, config_overrides, from_phase)`: Creates a new branched run; `from_phase` branches inside `from_turn`.

**Resume Implementation:**
- **CLI Command:** `python -m scenario_lab.cli resume <run_dir> [options]`
- **Options:**
  * `--from-turn N`: Resume after turn N, the last complete turn (default: auto-detect). A turn interrupted between phases continues mid-turn automatically; a turn-1 crash rebuilds the starting world with `load_initial_scenario`, including any `--initial-state` draw recorded in `config.json`
  * `--turns N`: Total turns to run (overrides config)
  * `--model X`: Override all LLM models
  * `--override key=value`: Override any config value
  * `--log-llm-io`: Write per-call LLM transcripts under `turn-XX/llm-io/`
- **Scenario Source:** Resume and branch reload the scenario from the run's recorded `scenario_source` (see Run-time Config Fields), not from the run's directory, so variant runs keep their own actors and resource patches.
- **Event Overrides:** Resume (and therefore `batch-resume`) restores `event_overrides` from `config.json`, so a forced or suppressed event in a turn not yet executed still applies. A turn whose events phase already finished keeps the events it recorded.
- **Seed Handling:** Resume reads `random_seed` from the saved `config.json` so dice rolls stay reproducible. Legacy runs without a seed get a fresh one generated and written back into `config.json`.
- **Behavior:**
  * Loads state from the specified turn (metrics, narrative, rules, notepad, historical summary, occurred events)
  * Continues execution in the *same* run directory (no duplication)
  * Updates `summary.json` with `resumed_at` and `resumed_from_turn` metadata
  * Useful for: crashed runs, extending completed scenarios, switching to better/cheaper models
- **State Loading:**
  * Reads `turn-XX/4-metrics.json` to restore metric values
  * Reads `turn-XX/4-world-state.md` to restore narrative
  * Reads `turn-XX/3-metric-rules.md` to restore rules
  * Reads `turn-XX/2-actors/<actor_id>.md` to restore each actor's `last_actions` – the response the actor prompt renders back as "Your previous response", and the only substrate for state an actor carries forward in prose rather than in its statement ledger, such as a measure portfolio or a standing commitment. Without it a resumed or branched run handed the actor an empty block and that state was lost at the seam, with nothing recording the loss. A missing file leaves the field empty rather than failing
  * Reads `turn-XX/5-notepad.md` to restore game master notes
  * Reads `turn-XX/6-historical-summary.md` to restore turn history
   * Reads `summary.json` to restore the occurred-events record, the turn-stamped `event_log`, and emerging developments. The suppression flag `Event.occurred` is re-derived rather than restored from the record, so repeatable events in it are not treated as spent; both `event_log` and the occurred set truncate at the load point, so a one-shot event that fired later in the parent can fire in the branch (legacy summaries without a log keep the full set, having no stamps to truncate by). The child run lands beside its parent, keeping subfolder batches together.

**Branch Implementation:**
- **CLI Command:** `python -m scenario_lab.cli branch <run_dir> --from-turn N [options]`
- **Options:**
  * `--from-turn N`: **Required** - Turn number to branch from
  * `--from-phase events|actors`: Branch *inside* turn N, after that phase. The child copies turns 1..N-1 whole and, for turn N, only the artifacts of the phases up to and including the named one (`1-*` for events; `1-*` and `2-*` for actors, including `2-negotiations/`); later-phase files and `llm-io/` stay behind so phase detection cannot mistake stale files for finished work. Requires that the parent reached that phase. The child's `summary.json` records `phases[N] = <phase>` and `metadata.branch_phase`, and the run continues turn N from the next phase using the same reload path as a mid-turn `resume`. State modifications apply to the world before turn N (the end of turn N-1), so they cannot be used when branching inside turn 1, and `--force-event`/`--suppress-event` are rejected because the events phase is kept. `--from-phase world` is the same as omitting the flag.
  * `--modify-metric id=value`: Modify metric value(s) for "what-if" scenarios (repeatable)
  * `--modify-narrative "text"`: Replace narrative text
  * `--model X`: Override all LLM models
  * `--override key=value`: Override any config value
  * `--turns N`: Total turns to run from branch point
  * `--seed INT`: Override the dice RNG seed (default: keep the parent run's seed)
  * `--force-event EVENT_ID[@TURN]` / `--suppress-event EVENT_ID[@TURN]`: Repeatable counterfactual controls. A bare id applies to the first turn executed in the branch (the original behaviour); `@TURN` names any turn the branch runs. Validated as for `run` (see Event Forcing and Suppression). The overrides are recorded in the new run's `config.json` as `event_overrides` and reflected in `1-event-evaluations.json`. The parent's recorded `event_overrides` are not inherited: the child's config states only what the child was asked to do.
  * `--log-llm-io`: Write per-call LLM transcripts under `turn-XX/llm-io/`
- **Behavior:**
  * Creates a *new* timestamped run directory (same-second collisions get a numeric suffix, so concurrent branch creation is safe)
  * Copies turn directories 1 through N from parent run (with `--from-phase`: 1 through N-1, plus turn N's kept phases)
  * Loads state from turn N and applies modifications
  * Continues execution from turn N+1 in new directory
  * Useful for: "what-if" experiments, sensitivity analysis, model comparison
- **Metadata Tracking:**
  * `config.json` includes: `parent_run`, `branch_turn`, `branch_phase` (mid-turn branches), `branch_created_at`, `state_modifications`, `config_overrides`
  * `summary.json` includes: `metadata` object with parent run reference, branch point, and all modifications
  * Preserves full lineage for analysis and reproducibility
- **State Modifications:**
  * Metrics: Modified values are clamped to min/max bounds with warnings
  * Narrative: Completely replaces the world state narrative
  * Notepad: Replaces game master notes
  * Rules: Replaces metric rules markdown
  * Persistence: Modified branch-point state is written back to copied turn files and reflected in `summary.json` immediately

**Orchestrator Integration:**
- `run_simulation()` now accepts `start_turn` parameter (default: 1)
- Turn loop iterates from `start_turn` to `max_turns` instead of 1 to `max_turns`
- No other orchestrator changes needed - pre-loaded scenario state works seamlessly

**File Structure for Resume/Branch:**
```
run-YYYYMMDD-HHMMSS/
├── config.json                   # Contains metadata for branched runs
├── summary.json                  # Contains resume/branch metadata
└── turn-XX/                      # Validated for completeness before loading
    ├── 1-events.json
    ├── 1-event-evaluations.json # Full per-candidate event record (optional for legacy runs)
    ├── llm-io/                  # Per-call LLM transcripts (only when llm_io logging is on)
    ├── 2-actors/*.md
    ├── 2-actors/<actor_id>-statements.md  # Full statement ledger + proposal changelog
    ├── 3-metric-rules.md         # Versioned rules with changelog
    ├── 3-metric-rules-metadata.json  # Rules version and changelog metadata
    ├── 4-metrics.json            # Source of truth for metric values
    ├── 4-world-state.md          # Source of truth for narrative
    ├── 5-constitutional-check.json   # Constitutional validation results (if constitution exists)
    ├── 5-notepad.md              # Source of truth for GM notes
    └── 6-historical-summary.md   # Source of truth for history
```

**Metric Rules Format:**
Each `3-metric-rules.md` file includes:
- Version number in header (e.g., "# Metric Rules v3 (Turn 4)")
- Changelog section documenting all changes from previous version
- Full set of current rules

**Constitutional Validation Metadata:**
The `5-constitutional-check.json` file (when present) includes:
- Status: approved, violations_found, max_attempts_reached, or parse_error
- Iterations: Number of validation attempts
- Violations found: List of violations per iteration with details
- Final action: Whether metrics were accepted or corrected

**Future Extensions:**
- Batch branch: Create multiple branches from a batch of runs
- Parallel execution for resume/branch operations

### Live Workshop Mode (`live.py`)

**Purpose:** Let a facilitator run a scenario as a live workshop game. Human teams (one per actor) deliberate off-computer and pick from a short menu of LLM-generated options each turn, instead of the LLM playing the actors. Built for a ~90-minute format: 3–4 turns, one computer, printed handouts.

**Loop:** `live-menu` then `live-resolve`, repeated per turn – or the `live` launcher, which asks which live-ready scenario (skipped when one exists) and resume-or-new (skipped when no previous games exist), then prepares the menus. Re-running `live` on a game with ready menus enters the picks and resolves on the spot, so a whole workshop runs on the one command. Live-ready means the scenario.yaml declares a `workshop:` block.

- `live-menu <scenario|run> --turn N` ensures turn N's events are rolled first (same seeded dice as a simulated turn, persisted to `1-events.json` + `1-event-evaluations.json`), then generates one menu of at most `max_options` (default 6) per actor and writes printable handouts under `turn-NN/live/`: `briefing.md` (world summary, metrics, triggered events), `menu-<actor_id>.md` per team, and machine-readable `menu.json` for shorthand resolution. On a scenario target (turn 1 only) it creates a new `runs/live-YYYYMMDD-HHMMSS/` run; re-running it reuses the recorded events and overwrites the menus.
- Teams deliberate and each team chooses exactly one option. `live-resolve <run> --turn N` collects the picks through an interactive picker (option headers per team, details on paper; free text as escape hatch; `back` revisits the previous team, final summary with per-team redo; `--actor-action actor=pick` flags cover scripting and non-interactive use), wraps each pick into a minimal valid actor document (picked text verbatim as `## Actions`, plus no-op statement/store sections so downstream parsers record no faults), saves it as `2-actors/<actor_id>.md`, and runs the standard rules → metrics → referee → summary chain with identical persistence. It then generates the next turn's menus immediately with the recorded menu settings (`--no-auto-menu` opts out), so the facilitator's next step is printing handouts rather than running another command. No menus generate past `max_turns` or after a termination condition fires.
- The leader ends the workshop at any turn; the run stays an ordinary run (`resume` continues it with LLM actors, `check-run-integrity` validates it, `branch` forks what-if counterfactuals from it).
- **Mixed player modes:** `--llm-actors a,b` on `live-menu`/`live-resolve`/`live` leaves those actors to the model (no menu, no handout, no pick). Resolve generates their actions through `Orchestrator.generate_actor_action` -- the same call a simulated turn uses -- so a model-played actor answers exactly as it would off-stage. The choice is recorded in `menu.json` (`llm_actors`), so resolve defaults to it and chained next menus keep the mode without new flags; a pick for a model-played actor is an error.

**Audience tuning:** an optional `workshop:` block in scenario.yaml (`audience`, `tone`) renders as `workshop_guidance` into the menu-generation and turn-narrative prompts, so generated wording fits the room. Free-text presentation metadata, empty by default; strict on unknown keys at load time, inherited by variants, recorded in the run's config.json. The workshop leader picks the voice herself; there is deliberately no leader-facing notes file.

**Architecture fit:** Menus are LLM judgments (new `live_menu` templates under `templates/`, scenario-overridable like every other prompt); Python owns orchestration, pick resolution, and persistence only. Human outputs enter the pipeline as `actor_outputs` between the actor and rules steps, so no downstream code changes. Incremental persistence and deterministic event dice hold; because each command is its own process, every invocation merges its costs into the run's `costs.json` instead of overwriting it.

**Menu strategies:** `direct` (default, one call per actor – fastest for a live game) or `sample-distill` (draw several actor samples against the fixed situation, then distill them into a menu – more faithful, slower and pricier). No default "do nothing" option is appended; restraint appears only when the model generates it as a genuine move.

**Deliberate non-goals:** human picks never edit statement ledgers or store tables (both wrapped as no-ops), so scenarios with a `store:` block resolve correctly but teams cannot author store writes on paper. For live play, storeless scenarios are recommended.

**Facilitator UI (`facilitator.py`):** stdlib-only localhost server with a single self-contained page, covering the same loop without a terminal (setup wizard, per-team picks, confirm-and-resolve, print stylesheets). Every action delegates to `live.py`; long LLM calls run as background jobs with per-run locks against double-submit. Same artifacts, so CLI and UI interoperate on one run.

(ECHO 2026-12-08) **Facilitator and admin tools (`admin.py`, `/admin`):** a facilitator can add an event to a live game – a listed one, or a new one with a headline and description, marked `injected` in `1-events.json` and passed to every prompt like an emergent event but under its own headline. For the turn the teams are deciding on it is written into that turn's events (options and news optionally regenerated); for a later turn it waits in `live-injects.json` and `ensure_turn_events` merges it after the dice roll. Undo moves a resolved turn's resolution (and the next turn's prepared files) to `undone/<time>/` and trims `summary.json` back, so the turn is pending again with its recorded events and menus; replay copies a run up to a turn and does the same on the copy. Both rely on the existing rule that a turn's state is rebuilt from the previous turn's files. Dry runs play a live game with random stand-in picks through the ordinary prepare/resolve path; the debrief reads `summary.json` histories and `1-events.json` of simulated runs (no model calls); batches start `batch-run` as a subprocess. None of this moves world logic into Python: added events are content for the Game Master, not rules.

### Validation (`validator.py`)

**Purpose:** Catch errors before expensive LLM calls by validating scenario structure, references, and configuration.

**Key Validation Functions:**

1. **Metric Reference Validation** (`validate_metric_references`):
   - Checks that all metric references in actor descriptions, event conditions, event probabilities, and metric rules point to existing metrics
   - Prevents runtime failures from undefined metric references

2. **Event Probability Validation** (`validate_event_probabilities`):
   - Validates that probability formulas are valid mathematical expressions
   - Uses a **secure AST-based evaluator** that prevents code injection attacks
   - Only allows safe operations: arithmetic (+, -, *, /, //, %, **), comparisons (<, >, ==, etc.), min/max functions, and metric variable references
   - Rejects dangerous operations: imports, attribute access, arbitrary function calls, assignments, control flow
   - Verifies formulas evaluate to valid range [0, 1] with sample data
   - Handles both static probabilities (e.g., "10 procent per runda") and dynamic formulas (e.g., "unemployment / 100")
   - **Security:** Uses `SafeExpressionEvaluator` class that parses expressions into Abstract Syntax Trees (AST) and validates each operation before execution, eliminating the security risks of Python's `eval()` function

3. **Model Hygiene Checks** (`model_audit.py` + `validate_scenario` warnings):
   - Applies local heuristic warnings to configured LLM model names before expensive runs
   - Flags clearly legacy model families (for example GPT-3.5 / Claude 2 style names)
   - Flags dated snapshot models older than a configured age threshold (currently 180 days)
   - Reads optional repository policy from `model-policy.yaml` to make hygiene rules editable without code changes
   - Policy supports:
     - `max_snapshot_age_days`: override the snapshot age threshold
     - `allowed_patterns`: optional regex allowlist; if non-empty, models outside it are warned
     - `blocked_patterns`: regex denylist; matching models are warned
   - Static validation remains local and deterministic; optional run-time replacement suggestions may query OpenRouter's model catalog for current pricing and capability metadata
   - Replacement selection prefers models that are both newer and cheaper than the current one when such candidates exist, while preserving modality compatibility

3. **LLM Configuration Validation** (`validate_llm_config`):
   - Validates model strings follow OpenRouter format
   - Ensures temperature is in valid range [0, 2]
   - Checks max_tokens is reasonable (> 100, < 100000)
   - Validates all task-specific model configurations (events, actors, rules, metrics, summary)
   - Bounds per-model entries in `llm.model_limits` like their global counterparts (`max_tokens` ≥ 100; `call_timeout_seconds` in [10, 3600]) and warns when an entry's key matches no route configured on any task, since such limits would silently never apply

4. **Actor Reference Validation** (`validate_actor_references`):
   - Ensures all actors in scenario.yaml have corresponding files
   - Detects orphaned actor files

5. **Date and Time Scale Validation** (`validate_time_config`):
   - Validates start_date is in correct format (YYYY-MM-DD, YYYY-MM, or YYYY)
   - Checks time_scale is parseable (days/weeks/months/years)
   - Ensures max_turns doesn't exceed reasonable limits

6. **Model Route Validation** (`is_valid_model_route`, used by `validate_llm_config`):
   - Validates each configured entry as a `ModelRoute`, covering single models, fallback lists, and per-actor dicts
   - Provider-aware: `vendor/model` is required for `openrouter`, while other providers (Anthropic ids like `claude-sonnet-4-6`) only need a non-empty model
   - **Why it matters:** the previous check predated the `ModelRoute` migration and compared raw strings. Single models matched neither branch and were silently unvalidated; every fallback list failed regardless of contents, which read as a scenario error rather than a validator bug.

7. **Prompt Override Validation** (`validate_prompt_overrides`):
   - Parses every `system-prompts/` and `user-prompts/` override as Jinja; invalid syntax is an error
   - Warns when an override references a variable the render context does not supply, checked against the union of contexts across all actors
   - **Why it matters:** Jinja renders undefined variables as empty text instead of raising, so a misspelled or wrong-context variable produces a silently degraded prompt. This check exists because exactly that failure went undetected across multiple model evaluations (see the prompt-engineering history note above).

8. **Research Question Validation** (`validate_research_questions`):
   - Checks that every metric and event id named by a declared research question actually exists in the scenario (error)
   - Enforces unique question ids and non-empty question text
   - Warns when a question names neither metrics nor events, since synthesis can then only answer it qualitatively
   - **Why it matters:** This is the check that catches a question the scenario cannot answer *before* runs are spent on it. Without it, `synthesize` would produce a confident but ungrounded answer.

**Integration:**
- `validate_scenario(scenario_path)`: Runs all validation checks and returns `ValidationResult` with errors and warnings
- CLI command: `python -m scenario_lab.cli validate scenarios/sweden-ai-2030`
- Auto-validation: `--validate` flag on run command to validate before executing

**Value:**
- **Cost Savings:** Catch errors before LLM API calls
- **Developer Experience:** Fast feedback on scenario design
- **Reliability:** Fewer runtime failures
- **Documentation:** Validation errors help users understand requirements

### Cost Tracking (`cost.py`, `output.py`)

**Purpose:** Track token usage and estimate costs to help users budget and optimize LLM API spending.

**Token Usage Tracking:**
- `TokenUsage` dataclass stores `prompt_tokens`, `completion_tokens`, `total_tokens`, `model`, and `provider`. Anthropic responses also populate `cache_creation_input_tokens` and `cache_read_input_tokens`.
- Token counts are extracted from every LLM response via `LLMResponse.get_usage()`.
- The orchestrator converts token usage into `CostDetails` and records them in `CostTracker`.
- Cost estimation dispatches to the correct pricing cache based on `usage.provider`.

**Pricing Caches:**
- OpenRouter: seed in `scenario_lab/data/openrouter_pricing_seed.json`, runtime cache in `.scenario-lab-cache/openrouter-pricing.json`, refreshed from OpenRouter's model catalog.
- Anthropic: seed in `scenario_lab/data/anthropic_pricing_seed.json`, runtime cache in `.scenario-lab-cache/anthropic-pricing.json`, refreshed from LiteLLM's model catalog.
- Both caches refresh automatically when a model is missing or the snapshot is stale; each falls back to its bundled seed if a refresh fails.

**Cost Reporting:**
- Saved to `costs.json` in run directory with detailed breakdown.
- Tracks costs by turn, by task (events, actors, rules, metrics, summary), and by model.
- Includes total tokens, total cost, and averages.

**CLI Commands:**
- `estimate`: Pre-run cost estimation based on scenario configuration.
- `costs`: Display cost report for completed runs with optional `--detailed` breakdown.
- `refresh-pricing`: Refresh pricing caches; `--provider {openrouter,anthropic}` scopes to one provider.

**Value:**
- Budget control and planning
- Model selection guidance (cost vs. quality trade-offs)
- Optimization of expensive steps
- Transparency in API spending

### Progress Tracking (`progress.py`)

**Purpose:** Provide real-time feedback during long-running simulations to improve user experience.

**ProgressTracker Class:**
- Tracks current turn, step, and timing information
- Displays turn headers with ETA estimates
- Updates step status (in_progress, completed)
- Records turn completion times for ETA calculation

**Features:**
- Turn-level progress with numbered headers
- Step-by-step status updates (Events, Actors, Rules, Metrics)
- Estimated time remaining based on average turn duration
- Cost information during execution (if tracking enabled)

**CLI Options:**
- Default: Progress tracking enabled
- `--no-progress`: Disable for cleaner logs
- `--quiet`: Minimal output mode

**Display Format:**
```
============================================================
TURN 3/10
Estimated time remaining: 14.5 minutes
Cost so far: $0.15 | Projected total: $0.50
============================================================
  [Events] ✓ Complete
  [Actors] Processing...
```

**Value:**
- User feedback for long operations (2-5 minutes per turn)
- Debugging aid to identify slow steps
- Progress monitoring for batch runs

### CLI (`cli.py`)
- **Entry Point:** `python -m scenario_lab.cli`.
- **Commands:** `run`, `batch-run`, `batch-resume`, `resume`, `branch`, `validate`, `describe`, `audit-models`, `costs`, `estimate`, `refresh-pricing`, `calibrate`, `ensemble`, `model-sensitivity`, `causal-impact`, `compare-runs`, `check-run-integrity`, `check-regressions`, `compare-distributions`, `quality-check`, `analyze`
- **Overrides:** Supports `--override key=value` to modify configuration at runtime (e.g., `--override output_language=Spanish`).
- **Validation:** Supports `--validate` flag to validate scenarios before running
- **Model Preflight:** `run` performs model hygiene checks by default and can be bypassed with `--skip-model-checks`
- **Progress:** Supports `--no-progress` and `--quiet` flags for output control

### Run Cohorts (`cohorts.py`)

**Purpose:** Let `ensemble` and `synthesize` keep conditions apart within one run population – report per condition, and stop a variant's runs from silently contaminating the base scenario's ensemble. Variant runs land in the base scenario's `runs/` because `resolve_output_base()` walks a variant YAML up to the directory containing `metrics.md`, and discovery has no filter; cohorts make that metadata readable instead of invisible.

**Derivation from persisted metadata only.** A run's cohort value for a key is read from its `config.json`; nothing new is written at run time, so all past runs are cohort-ready without re-running. Key resolution order:

1. `scenario` – the scenario name (`config.json` `name`)
2. `actors` – sorted actor ids joined with ","
3. any `key=value` pair recorded in `initial_state.notes` (for example `arm=fast`, parsed from `"arm=fast; draw=018; ..."`), which lets scenarios define their own axes
4. `initial_state` – the draw's *directory* name taken from `initial_state.source`
5. `draw` – the notes pair if present, else the draw file stem
6. `subdir` – the output subfolder from `config.json` (`--output-subdir`), so batches stay apart even when an in-place scenario update leaves name and actors unchanged

A run with no value for the requested key is excluded by filters and grouped under `(unknown)` when grouping.

**CLI surface on `ensemble`, `synthesize` and `calibrate`:**
- `--filter KEY=VALUE` (repeatable, AND semantics) restricts the population; exclusion counts are reported rather than silent. Recency (`--max-runs`) is applied before filtering, newest-first by the timestamp in the run name (modification time only for names without one), so `--max-runs 10 --filter subdir=arm-a` means the arm's share of the ten newest runs overall, not the ten newest of the arm.
- `--group-by KEY` facets the analysis per cohort (ensemble, synthesize).

**Default behaviour with neither flag is pooled and unchanged**, but when a population mixes scenario identities (name + actors), ensemble reports state it explicitly and point at `--filter`, so contamination is visible even when pooled.

### Ensemble Analysis (`ensemble.py`)
- **CLI Command:** `python -m scenario_lab.cli ensemble <scenario-dir> [options]`
- **Purpose:** Analyzes all completed runs of a scenario as an ensemble without making any API calls.
- **Inputs:** Reads `config.json`, `summary.json`, `costs.json`, and per-turn `4-metrics.json`, `1-events.json`, and `1-event-evaluations.json` (optional, absent in legacy runs) from every completed run directory.
- **Cohorts:** Supports `--filter` and `--group-by` (see Run Cohorts above). When grouping, the pooled sections cover the whole filtered population and an additional **Cohort Comparison** section reports per-cohort final-metric means and event occurrence rates side by side, plus caveats for cohorts with fewer than 3 runs and for runs missing the grouping key. The comparison is descriptive only; sensitivity labeling remains `model-sensitivity`'s job.
- **Report Sections:** Run overview (N, status mix, turn counts, cost); per-metric trajectories (mean/min/max/p10/p50/p90 per turn, with per-turn N reflecting runs that ended early); event statistics (overall occurrence rate, per-turn occurrence counts, mean evaluated probability vs realized frequency when evaluation data is available); divergence detection (metric × turn with the largest IQR jump, event associations via mean-split); narrative diversity (pairwise lexical Jaccard similarity of each run's final historical summary – a cheap local check for storyline monoculture behind diverging metrics, with a caveat raised when mean similarity ≥ 0.5); automatic caveats for small N and mixed model configs.
- **Output:** Markdown to stdout, or `--output file.md` for file output; `--json` emits the raw data structure.

### Cross-Run Synthesis (`synthesis.py`)
- **CLI Command:** `python -m scenario_lab.cli synthesize <scenario-dir> [options]`
- **Purpose:** Joins the two halves of batch analysis. `analysis.py` reads one run in depth but knows nothing of the others; `ensemble.py` counts across all runs but reads none of them. Synthesis makes one LLM call over every run's structured analysis, grounded in the ensemble statistics, to answer "what does this world tend to do".
- **Per-run analysis pass:** For each completed run, reuses `analysis.json` when present and readable, otherwise calls `generate_run_analysis(..., json_output=True)` to create it. Because a completed run is immutable, a readable cached analysis is always still valid for it; `--refresh-analyses` forces regeneration. Missing analyses are generated in parallel (`--max-concurrency`, default 4). A run whose analysis fails is recorded as a failure and excluded from the prompt rather than aborting the command, and the exclusion is stated in the prompt and the CLI output.
- **Division of labor:** Python discovers runs, generates/caches per-run analyses, computes the ensemble statistics, condenses context, and counts. The LLM does the judging. No world rules live in this module.
- **Prompting:** Default templates at `templates/system-prompts/synthesis.md` and `templates/user-prompts/synthesis.md`. The system prompt establishes that ensemble statistics are authoritative for anything countable while per-run analyses are individual readings to be attributed to their runs, and requires that recurring narrative shapes or implausible event rates be reported as possible simulation artifacts rather than findings about the world.
- **Research questions:** When the scenario declares `research_questions` (see `loader.parse_research_questions`), they are rendered into the prompt and answered explicitly, each with a frequency, the conditions the answer depends on, and evidencing run names – before any undeclared findings. With none declared, the prompt states that the framing is the model's own.
- **Context Handling:** Three densities (`full`, `condensed`, `minimal`) chosen by the same fit-to-window loop as `analysis.py`. Density controls which analysis sections are included per run (full: summary, turning points, event analysis, actor patterns, caveats; minimal: summary only), their truncation limits, and whether ensemble metric trajectories are sent whole or trimmed to first/middle/last turn per metric. Event statistics, divergence, and narrative diversity are always sent whole – they are the countable evidence.
- **Grouped synthesis (N calls + stitching pass):** With `--group-by`, Python partitions the filtered runs into cohorts and runs the standard pipeline once per cohort (per-run analyses are cached on disk and reused across cohorts, so they are paid for once). Each cohort's synthesis is saved under `<scenario>/syntheses/<key>_<value>.md|.json`. A final stitching call then receives all cohort syntheses plus Python-computed per-cohort statistics (authoritative for countables) via default templates at `templates/system-prompts/cohort-comparison.md` and `templates/user-prompts/cohort-comparison.md`, and produces one comparative report saved to the usual destination (`synthesis.md` / `synthesis.json` or `--output`). The stitched prompt degrades gracefully: if it does not fit the window, each cohort report is truncated progressively until it does. This shape was chosen over a single faceted mega-call deliberately: it keeps every cohort's synthesis at full density regardless of group count, at the cost of N+1 calls, and the stitcher compares full per-cohort readings rather than squeezed fragments of one shared context. `--dry-run` reports the per-cohort run counts and the N+1 call shape before anything is spent.
- **Output:** Saves `synthesis.md` in the scenario directory by default, or `synthesis.json` with `--json`; `--output` overrides the path and `--no-save` prints without saving. `--dry-run` reports which runs would need a new analysis and makes no API calls.
- **Cost shape:** One analysis call per uncached run, plus exactly one synthesis call (or, with `--group-by`, one synthesis call per cohort plus exactly one comparison call). A repeat `synthesize` over the same runs costs one call (or N+1 when grouped).

### Model Sensitivity Analysis (`model_sensitivity.py`)
- **CLI Command:** `python -m scenario_lab.cli model-sensitivity <scenario-dir> [options]`
- **Purpose:** Groups completed runs by their LLM configuration and compares outcomes across groups. Helps distinguish scenario stochasticity from model-driven variation.
- **Grouping:** Runs are grouped by the sorted set of task→model assignments from each run's `config.json` `llm` block. Runs with identical model configs form one group.
- **Report Sections:** Groups found with N and model(s); per-metric final-value distributions per group (mean/min/max/p10/p90); event occurrence rates per group; a robustness summary labeling metrics/events as sensitive (groups disagree) or robust (groups agree), using a 20% observed-range threshold for metrics and a 0.30 rate-difference threshold for events; caveats for single-group and small sample sizes.
- **Single-group behavior:** If all runs use the same model, the report states clearly that sensitivity cannot be assessed and points at `variants/` + `batch-run` as the workflow to create multiple groups.
- **Output:** Same `--json` / `--output` options as `ensemble`.

### Scenario Overview (`describe.py`)
- **CLI Command:** `python -m scenario_lab.cli describe <scenario-dir> [options]`
- **Purpose:** Renders any scenario definition as a compact one-page markdown overview: identity and time frame, actors with goals, metrics with start values/ranges/reference-point count, events with conditions and probabilities, metric-rule count, constitution presence, LLM configuration (per-task routes, probability sampling, emergent-events policy, rule-evolution guardrails), custom prompt overrides, and directory contents (background files, variants, completed runs).
- **Role in authoring:** This is the "show what was created at a glance" step of the scenario-creation workflow (see `.claude/skills/create-scenario/`): after drafting or editing scenario files, `describe` gives the human a reviewable summary without reading every file. It reads only the scenario definition – no API calls.
- **Output:** Markdown to stdout, `--output file.md`, or `--json` for the raw structure.

### Causal Impact Analysis (`causal.py`)
- **CLI Command:** `python -m scenario_lab.cli causal-impact <scenario-or-run-dir> --event EVENT_ID [options]`
- **Purpose:** Estimates a specific event's causal effect on final metrics by running matched batches of forced and suppressed branches and comparing the outcome distributions. This upgrades the ensemble's descriptive event associations into branch-point counterfactuals.
- **Workflow:** Picks a baseline parent run (latest completed run without `event_overrides`, or an explicit run directory), plans `--repeats` seed-matched pairs per event (one forced + one suppressed branch sharing the same dice seed, so all *other* events roll identically within a pair), executes them as `branch` child processes through the shared batch executor, then analyzes the resulting groups.
- **Analysis:** Groups completed branch runs by inspecting `event_overrides` in their `config.json` (no extra bookkeeping files). Reports per-metric forced/suppressed means, the mean effect (forced − suppressed), and seed-paired mean effects where pairs exist, plus caveats about small N, unpaired runs, and world-model reliability.
- **Options:** `--repeats` (default 5), `--from-turn` (default 1; overrides apply to the following turn), `--turns`, `--max-concurrency`, `--seed`, `--report-only` (analyze existing branches without running new ones), `--dry-run` (print planned branch commands), `--json`, `--output`.
- **Cost:** Each pair costs two branch runs. Without `--event`, the command lists available events and exits, pointing at `ensemble` divergence associations for candidate selection.

## 4. Evaluation & Testing
- **Unit Tests:** Standard pytest suite for Python logic.
- **LLM Evals:** Specialized suite in `tests/evals/llm-event-conditions/` to benchmark LLM performance on logic, math, and hallucination prevention.
- **Statement Relevance Evals:** Opt-in live-LLM suite in `tests/evals/statement-relevance/` (`pytest -m integration`) exercising the relevance referee on fixed cases: real triggers accepted (including slow pressure), invented ones rejected, laundered ones (real quote, wrong statement) rejected.
- **Security Tests:** Comprehensive security test suite in `tests/test_security.py` covering path traversal, template injection, and code execution prevention.

## 5. Security Architecture

Scenario Lab implements defense-in-depth security measures to protect against common vulnerabilities:

### Template Security
- **Sandboxed Jinja2 Environment:** All user-provided templates (custom system/user prompts) are rendered using Jinja2's `SandboxedEnvironment`.
- **Protection Against SSTI:** The sandbox prevents Server-Side Template Injection attacks by blocking access to dangerous attributes (`__class__`, `__mro__`, `__bases__`) and preventing code execution.
- **Implementation:** `prompts.py` creates a sandboxed environment in `__init__` and uses `jinja_env.from_string()` for all template rendering.

### Path Security
- **Base Scenario Validation:** The `base` field in `scenario.yaml` is validated to prevent path traversal attacks. Base scenarios must be within the scenarios directory structure.
- **Actor ID Validation:** (Pending - Issue #3) Actor IDs should be validated to prevent path traversal in output file creation.
- **Implementation:** `loader.py` uses `Path.relative_to()` to ensure base paths don't escape allowed directories.

### Input Security
- **Safe YAML Loading:** Uses `yaml.safe_load()` instead of `yaml.load()` to prevent arbitrary object deserialization.
- **Data-Only Starting States:** Starting-state draws are parsed with `json.loads` and validated field by field. Scenario files cannot declare a script for Scenario Lab to execute, and the loading path never runs generator code. This preserves the same guarantee as the sandboxed template environment and the AST-based probability evaluator: content inside a scenario directory is data to be read, never code to be run.
- **AST-Based Expression Evaluation:** Event probability formulas are evaluated using a safe AST-based evaluator, not `eval()`. Only allows basic arithmetic operations and metric variable references.
- **API Key Handling:** API keys are only loaded from environment variables, never hardcoded or logged.

### Security Testing
- **15+ Security Tests:** Comprehensive test coverage in `tests/test_security.py`:
  - Path traversal prevention (3 tests)
  - Template injection prevention (6 tests)
  - Code execution prevention
  - File access prevention
- **Continuous Validation:** All security tests run as part of the standard test suite.

### Fixed Vulnerabilities
See [SECURITY_AUDIT.md](../SECURITY_AUDIT.md) for detailed audit results and fixes:
- ✅ Path Traversal in Base Scenario Loading (Fixed 2025-12-07)
- ✅ Jinja2 Template Injection (Fixed 2025-12-08)

## 6. Extension Guidelines
- **Update This Document first:** This document must be the ground truth and reflect how the project should work. Before adding or changing substantial functionality, it should be described here.
- **New Features:** Must not break the "Pure LLM" philosophy. Avoid adding game logic to Python.
- **Prompts:** Modify templates, not Python code, whenever possible.
- **No backwards Compatibility:** As the project is still in an early phase, there is no need for backwards compatibility. Old scenarios (e.g., `sweden-ai-2030`) and other files are either updated or deleted when changing data models.
- **Language:** Both code and scenarios should be written in English. Code comments, documentation, scenario files (YAML, Markdown), and all technical content should use English for consistency and broader accessibility.
