---
name: create-scenario
description: >
  Guided pipeline for creating a new Scenario Lab scenario from incomplete
  descriptions and source material (files, URLs, notes). Automates ingest,
  extraction, drafting, validation, and smoke testing, with explicit human
  checkpoints for decisions only the user can make. Triggers: "create a
  scenario", "build a scenario from", "new scenario based on", "skapa ett
  scenario", "bygg ett scenario utifrån", "gör om X till ett scenario".
---

# Create Scenario: From Source Material to Validated Draft

You are building a Scenario Lab scenario. Your job is to automate everything
that can be automated, ask the user only what you genuinely cannot decide or
find, and show what you created in a reviewable form at each checkpoint.

Contracts and process background (read before drafting, do not duplicate here):

- `docs/SCENARIO_TECHNICAL_REFERENCE.md` – file formats and validation contract
- `docs/SCENARIO_CREATION_WITH_AGENT.md` – process rationale and interview gate
- `scenarios/sweden-ai-2030/` – reference example of a complete scenario

If the user is starting from a question or a topic rather than from source
material they already have, run the `frame-scenario` skill first. It settles
the research question and builds the information bank this skill drafts from.

## Ask-When-Needed Rules

Apply these throughout all phases:

- **Ask** when the answer materially shapes the scenario AND cannot be found
  in the source material: the central question, time frame, metric selection,
  which uncertainties matter, success criteria.
- **Default and log** when a reasonable choice exists: naming details, metric
  ranges with obvious bounds, event probability first-guesses, model choices
  (default to cheap models for drafts). Record every such assumption in
  `<scenario>/design-notes.md` under an "Assumptions" heading.
- **Never silently invent** facts about the real world that the source
  material contradicts or does not support. Flag weak spots in design-notes.
- Batch questions: at most one focused round of questions per checkpoint,
  not a drip of single questions.

## Phase 1: Ingest

0. Check for a `frame-scenario` handoff: `<scenario>/research-question.md`
   and `<scenario>/source-material/INDEX.md`. If both exist, read them first
   – the question, frame, and known gaps are already settled, and the index
   tells you what each file covers and how far to trust it.
1. Identify inputs: user description, files in `<scenario>/source-material/`,
   and any URLs the user provided (fetch them; save extracted text summaries
   to `source-material/` so the scenario is reproducible without the link).
2. Read everything. Build a working picture of: the system being simulated,
   candidate actors and their incentives, quantitative dimensions the material
   tracks or implies, key uncertainties and turning points, time frame.
3. Note explicitly what the material does NOT answer.

## Phase 2: Framing Checkpoint (required – do not draft before this)

**Skip this phase if `research-question.md` exists and records an approved
question.** The framing decisions were made there; re-asking them wastes the
user's attention and invites drift from what they approved. Instead, confirm
in one line that you are drafting to that frame, and raise anything in the
material that contradicts it. If nothing contradicts it, go straight to
Phase 3.

Otherwise, present to the user, concisely:

- **The central question** the scenario should explore (your proposal, 1-2
  sentences). This drives every other choice.
- **Proposed frame:** time scale and horizon, 3-6 metrics with rough ranges,
  3-6 actors, the main uncertainties to make endogenous (events) vs. fixed
  background assumptions.
- **Your open questions** – only the ones matching the ask-when-needed rules.

For "alternative futures from an existing narrative" tasks, the default
approach is: model the *starting state and driving forces* from the source
material, then let simulation runs explore where the world can go – do not
hard-code the source narrative's own timeline as the expected outcome. The
narrative's turning points become candidate *events* with probabilities, not
scripted certainties.

Wait for answers/approval before Phase 3.

## Phase 3: Draft

Where the source material carries provenance tags (`[user]`, `[source: …]`,
`[model]`, `[assumption]`), let them govern how firmly you commit: tagged
`[model]` or `[assumption]` claims belong in `design-notes.md` under
Assumptions, not asserted as fact in `background/context.md`. Carry the
"Known Gaps" section of `source-material/INDEX.md` into design-notes too.

Draft in this order (each file informs the next):

1. `background/context.md` – world state at start, grounded in source material.
   Only turn 1 sees it; from turn 2 the Game Master's narrative replaces it.
   Put the starting situation here: dated facts, who leads by how much,
   recent decisions.
2. `background/fixed-facts.md` – the short list of facts that must hold for
   the whole run, written as facts, not narration. Always write it when the
   context contains anything meant to change: without this file, the whole
   of `context.md` is re-sent from turn 2 as fixed background that outranks
   the narrative, so a starting gap or a recent decision becomes permanent.
   Nothing in it may contradict `context.md`.
3. `metrics.md` – with reference points for interpretability (format: see
   technical reference; reference points make GM updates much better)
4. `background/actors/<id>.md` – one per actor: incentives, resources,
   behavioral tendencies; conflicting interests between actors are essential.
   The actor's prompts carry this file in every turn, so describe what stays
   true about the actor, not its starting situation (that goes in
   `context.md`). Goals go under `### Statements` as
   `` - `id` (position|commitment|identity): text `` – see the technical
   reference for the format and `docs/ARCHITECTURE.md` for what the tiers
   mean. Write the long description as plain paragraphs: any other `##` or
   `###` heading cuts the text below it out of every prompt. Keep authoring
   notes out of the file; everything in it reaches a prompt.
5. `events.md` – exogenous uncertainties; conditions + probabilities; prefer
   `can_repeat: false` for structural shifts. Where a Metaculus, Manifold or
   Polymarket question tracks the same outcome, record the anchor on the event
   (`**Market:**` URL, `**Retrieved:**` date, `**Market probability:**`
   figure; `python -m scenario_lab.cli market-fetch <url>` prints Manifold and
   Polymarket figures ready to paste, Metaculus is read off the page). The
   anchor is a silent property for you as the builder: it is never shown to the
   Game Master. Use it to inform the probability you write, remembering that
   market odds are unconditional and dated while the event is conditional and
   per-turn. The pointer is also what lets the `update-scenario` skill
   re-check it later.
6. `metric-rules.md` – starting "physics"; few, clear, quantitative. See
   **Writing metric-rules.md** below for the form; it is the file that most
   often reads well and works badly.
7. `scenario.yaml` – config; the framework defaults already give you
   `openrouter:meta/muse-spark-1.3-contributor` with `reasoning_effort: minimal`
   and `max_tokens: 3000` on every task, so omit `llm` unless a task needs
   otherwise. Also consider `rule_evolution.freeze_until_turn: 2`,
   and consider `emergent_events.enabled: true` (the purpose is exploring
   unknown futures) and `llm.probability_samples: 3` for better probabilities.
   Include a `research_questions:` block: copy the entry proposed in
   `research-question.md` if there is one, otherwise derive it from the
   framing checkpoint. Name the metrics and events that bear on each question
   – `validate` checks they exist, and `synthesize` uses them to answer the
   question with evidence rather than impressions. A scenario with no declared
   questions can still be synthesized, but only generically.
8. `constitution.md` – only if the domain has hard plausibility constraints
9. `design-notes.md` – central question, key design decisions, assumptions,
   weak spots, ideas deliberately left out

## Writing metric-rules.md

The Game Master reads this file every turn and asks one question of it: *what
does each metric become now?* Organise it to answer that question.

**One rule per metric, in metric order.** Gather everything that moves a metric
under that metric's own heading, rather than grouping rules by theme. A theme
grouping reads better and works worse: it scatters the terms that decide one
number across several rules, and the Game Master then applies some of them and
forgets the rest. Cross-cutting mechanics that belong to no single metric go in
a separate section at the end – standing world conditions, portfolio
bookkeeping, how incidents are judged.

**Every line is trigger → magnitude.** `` - `ai_capability` rose and no category
6 measure is in force: −1 to −2 ``. A reader should be able to decide whether a
line applies without interpreting it, and know what to add or subtract when it
does. Ranges are fine, and mean *judge within it, not average it* – say so once
at the top rather than in every rule.

**Cut rationale unless it changes what the reader does.** "That weakness is the
point" and "standing still has to cost something" tell the Game Master nothing
it can act on. A clause that resolves an ambiguity ("never past sentiment",
"absent an event that says otherwise") earns its place; a clause defending the
design does not. Rationale belongs in `design-notes.md`.

**Prefer one-off effects at a decidable moment over recurring conditional
ones.** A rule applied once, when a measure is proposed or an event fires, lands
far more reliably than one requiring the Game Master to re-derive each turn whether
some window is still open. In one scenario a per-turn discount keyed to recent
events was applied in 6 of 166 opportunities; the same effect paid once at
proposal was applied nearly every time. If a rule must recur, give it a required
line in the turn output so its absence is visible.

**Rules with no judgement in them are the ones to distrust.** Pure arithmetic –
"if A is below B, move A toward B" – is exactly what a language model is worst
at applying consistently, because there is nothing to reason about and nothing
to notice when it is skipped. Either give it a visible output line, or reconsider
whether the mechanic needs to exist.

**Variant patches bind by rule number.** `variants/*.rules.patch.md` replaces the
rule with that number wholesale, and numbers beyond the current maximum append.
Reordering or renumbering rules therefore breaks every variant silently – the
scenario still loads, and the arm overwrites the wrong rule. Renumber patches and
cross-references in the same commit, and check: rule numbers are also cited from
`events.md`, `constitution.md`, `scenario.yaml` and the prompt overrides.

## Constraint Language (applies to actor goals and scenario rules alike)

Precision comes from **scope, not from stacked conditions**. A goal, preference,
or constraint is precise when a model can rule on edge cases without
interpreting: it names what action, by whom, under what kind of arrangement it
covers. "Will not support any government containing V" reads precise but is
not – "containing" collapses cabinet membership, formal agreements, and
external voting support into one word, and two models read it in opposite
directions, flipping the headline result (see
`scenarios/swedish-government-formation-2026/design-notes.md`, "Open
Question"). The failure was invisible in the prose and only surfaced in
behavior.

The wrong fix is piling qualifiers into the sentence until it covers every
case – that recreates the Rule Economy failure mode inside a single
formulation, and reading errors scale with length. The right fix is a short
scope-explicit statement, with the remaining edge cases resolved as recorded
rulings in the constraint ledger (Phase 3b), not as extra clauses. Keep the
verbatim source quote next to the operational statement: paraphrase is where
ambiguity enters, because a summary word can silently widen or narrow scope.

## Phase 3b: Constraint Interrogation (the ledger)

The outcome distribution is usually more sensitive to how a handful of
constraints are worded than to anything the ensemble randomizes. Find those
formulations before spending run money – a few model calls here are cheap
against a batch of runs conditioned on a misreading.

1. **Enumerate** the load-bearing constraints and goals: every "rules out /
   demands / will not accept / must have" across actor files, context, and
   constitution.
2. **Generate edge cases** for each – 3-5 concrete situations the simulation
   could plausibly produce, sitting near the constraint's boundary (external
   support vs. cabinet seat, budget cooperation vs. formal agreement, a
   one-off vote vs. a standing arrangement).
3. **Interrogate in two independent tracks** – two different models, or two
   independently prompted passes: each rules on every edge case as the actor
   would, from the drafted text alone. Compare *rulings, not prose*: two
   drafts routinely agree on wording while diverging on interpretation.
4. **Divergence between tracks means the text underdetermines behavior.**
   Resolve it by researching what the real actor has actually said – never by
   picking the reading you find more plausible. Agreement is weaker evidence
   than it looks (both tracks can share a misreading), so spot-check rulings
   against the verbatim quotes.
5. **Write `<scenario>/constraint-ledger.md`**: one entry per constraint –
   the operational statement, the verbatim source quote with provenance tag,
   the edge-case rulings, and each ruling marked **settled by source**,
   **settled by research**, or **open**.
6. **"Open" is a finding, not a failure.** An edge case with no real-world
   answer (the actor genuinely has not decided) is live uncertainty: model it
   as an event or a branch dimension of the ensemble, and report results
   conditional on it. Never silently condition the whole ensemble on one
   reading of an open ruling.
7. **Fold settled rulings back** into the actor files and context so no
   downstream model has to interpret the original formulation again.

## Rule Economy (check at every iteration)

Rules and constraints accumulate. Each one is added to stop a specific drift you
just watched happen, which makes every individual addition feel justified — and
the set as a whole grows past what a model can apply consistently. The failure
mode then changes character: early runs fail because nothing drives the process,
later runs fail because the model *misreads* a rule. Reading errors scale with
how much there is to read.

Watch for these signatures, and treat any of them as a sign to consolidate
rather than extend:

- **A rule that exists to counteract another rule.** "Metric X is capped at 50"
  plus "except when Y, in which case the cap does not apply" is one idea written
  as two rules. Replace both with a single statement of what the metric *means*,
  and let the exception fall out of it.
- **A clarification added because a rule was misapplied.** If you find yourself
  writing "note that this does not mean...", the original rule was pointing at
  the wrong thing.
- **Unresolved violations rising.** When `max_attempts_reached` starts appearing,
  the model cannot satisfy the set even when told exactly what is wrong. That is
  over-constraint or mutual conflict, not carelessness.
- **A rule that never fires.** If no run ever violates it and no narrative ever
  cites it, it is dead text taking up attention.

Two structural habits prevent most of this:

1. **Separate invariants from modelling choices.** Invariants are facts of the
   world — arithmetic, law, physics. They are short, they never conflict, and
   they almost never need revision. Modelling choices are your decisions about
   how a metric should behave. Both may live in `constitution.md`, but the
   accretion happens entirely in the second group, so audit it separately and
   hold it to a much smaller budget.
2. **Put mechanical limits on the metric, not in prose.** A per-turn rate limit,
   a floor, a ceiling — these belong in `metrics.md` as properties of the metric
   where they apply uniformly, not as a numbered constraint that covers whichever
   metrics you happened to be thinking about. A constraint written for one metric
   silently leaves its neighbours unbounded.

When a constraint set passes roughly a dozen entries, stop and ask what single
underlying statement three of them are approximating. It is usually there.

## Phase 4: Review Checkpoint

1. Run `python -m scenario_lab.cli validate scenarios/<name>` – fix errors.
2. Run `python -m scenario_lab.cli describe scenarios/<name>` and show the
   output to the user (this is the at-a-glance overview).
3. Present the full `events.md` as an events sign-off document: every event
   with its condition, probability framing, and market anchor where one
   exists. The user approves the catalogue the same way they approve the
   constraint ledger – it is the scenario's uncertainty inventory, and the
   `update-scenario` skill will diff against exactly this version later.
4. Run `python -m scenario_lab.cli estimate scenarios/<name>` and report cost.
5. Summarize the assumptions from design-notes.md.
6. Present `constraint-ledger.md`, leading with the open rulings and how each
   will be handled (event, branch dimension, or explicit limitation). The
   ledger – not the prose files – is the reviewable artifact: it is where a
   domain expert can say "no, that actor has never said that" at the
   granularity where errors flip results. When the scenario is used for real
   decisions, expert sign-off on the ledger is the gate before any runs are
   paid for.

Wait for approval before spending API money in Phase 5.

## Phase 5: Smoke Test and Iterate

1. Run a short cheap simulation:
   `python -m scenario_lab.cli run scenarios/<name> --turns 3`
2. Read the run artifacts (narratives, metrics, event evaluations, rules
   changelog) and assess against the checklist below. Do not just check that
   it ran – check that it behaves.
3. Fix issues (prompts and scenario files first, per repo rules), rerun,
   then present findings + the trajectory to the user.

Smoke-test quality checklist:

- Metrics move plausibly and within intended dynamics (not stuck, not wild)
- Events trigger at sane rates; evaluated probabilities look calibrated
- Actors act in character and in conflict where interests conflict
- Narrative contains friction/setbacks, not smooth consensus
- Rules changelog is grounded, not rewriting physics every turn
- Nothing in the run contradicts source material or the constitution
- Facts from the starting context that were meant to change do change: in turn 2
  and later, the fixed-background block holds `fixed-facts.md`, not the
  dated opening
- The rule set is still small enough to be applied consistently — see Rule
  Economy above, and check the constitutional-check artifacts for unresolved
  violations, which are the earliest sign that it is not

## Phase 5b: Prompt Sign-Off (required – a scenario is not done without it)

`validate` checks that files exist and parse. It does not check that their
contents reach a prompt, and nothing else does either. A scenario file that
never reaches a prompt changes nothing while looking exactly like a file that
does. This has already cost two thirty-run batches in `europe-2032`, where
`load_actor` silently dropped 2,619 tokens of actor background – the measure
categories, the rule that the actor cannot see which trajectory it is in – and
the scenario went on behaving plausibly because a prompt override happened to
duplicate the same instructions.

Generate the sign-off documents and read them:

```
python -m scenario_lab.cli run scenarios/<name> --turns 2 --log-llm-io
python scripts/render_signoff.py scenarios/<name>/runs/run-YYYYMMDD-HHMMSS
```

Two turns, not one: turn 1 shows what the actor is told about itself, turn 2
shows what survives into the next turn. Ledgers that reset, portfolios the
actor cannot see and world state that never arrives are invisible in turn 1.

This writes `scenarios/<name>/sign-off/` with the actor's turn-1 and turn-2
prompts, the Game Master (metrics) prompt, the events prompt, and a README
carrying a source coverage table – every heading in the scenario's background
and definition files, and whether the text under it reached any prompt. Each
block of each prompt carries a `FROM` comment naming its origin, recorded by the
prompt builder as it interpolated each value rather than inferred afterwards: a
template path means the template's own words, and `{{variable}}` names the file
or run-time structure the value came from.

What you must do with them, and must not skip:

1. Read each prompt against the file it should have come from, section by
   section. Do not skim for the file name; look for its actual content.
2. Account for every `NO` in the coverage table out loud. Some are fine –
   documentation files, headings read by steps not sampled – but an unexplained
   `NO` is the bug this phase exists to catch.
3. Check that the scenario's own `user-prompts/` overrides and the templates
   they replace do not contradict each other.
4. Check for leakage: nothing in a prompt should tell an actor something the
   scenario intends it to infer.

Report what you found to the user and let them sign off. Note the date in
`design-notes.md`. Regenerate after any later change to `templates/`, to the
scenario's `user-prompts/`, or to its background files. Scenarios with several
actors want one actor sign-off each – add them to `SIGNOFF_TASKS` in the script.

## Phase 6: Handoff

Report to the user: what was built, the describe overview, smoke-test verdict,
the sign-off result including any unexplained coverage gaps, remaining weak
spots, and the recommended next step. That next step is
normally:

1. `batch-run scenarios/<name> --repeat 10` with cheap models
2. `synthesize scenarios/<name> --dry-run` to see the cost shape
3. `synthesize scenarios/<name>` for the answer, which will address the
   declared research questions explicitly

`ensemble` remains useful alongside it for the raw distributions, and costs
nothing. Update design-notes.md to match the final state.
