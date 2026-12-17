# Design Notes (TANDEM 2026-12-16)

All files in this scenario are unreviewed drafts by Tandem (Johan's AI assistant in AISC work). Markers are kept out of the files that reach prompts.

## Purpose

A negotiation simulation where models play the parties. The question is in `research-question.md`.

## Key design decisions

- **Sessions without a time unit** (Johan, 2026-12-16). The framework requires a time unit, so `scenario.yaml` says one month, but the prompt overrides never show it. The actors are told that there are at most 10 sessions, which gives the talks an end. "Session" rather than "round", since the framework calls the note exchanges rounds.
- **A table of issues, not a draft text.** Six open issues without wording, to avoid anchoring. Only the Game Master writes to the table, and only records what the parties have done.
- **Only governments sign** (Johan, 2026-12-16). Northlight is told in its prompt that it can neither accept, sign nor block.
- **Signing is deliberately strict.** A signature covers the agreed items as they read at the start of the session and lapses if they change. This is meant to counter models that sign too easily.
- **Goals are written as interests**, with what each actor can trade and what no agreement means for it. No actor is told to want or oppose an agreement, except that the middle powers want one more than the others do.
- **Private goals.** Other actors see only an actor's one-line short description. The Game Master does not see the statements either, only what the actors do and write.
- **Emergent events are off** in the first version, to keep runs comparable.
- **No asymmetric information.** The scenario therefore ends at signing. Compliance and cheating are out of scope.

- **The middle-power group is the UK, the EU, Canada, Japan and South Korea** (Johan, 2026-12-16), instead of the first draft's UK, France, Germany, Canada, Norway and Finland. It brings in key suppliers in the chip supply chain, so export controls become an issue between three parties. Taiwan is left out, since its presence would keep China away; the background says so.

- **US and China additions** (Johan, 2026-12-16): US concern about Chinese chip production, rented compute for use but not training, Pax Silica; China's view of Taiwan, open weights and WAICO. China's view of US allies and its role as the responsible power were raised by Johan as questions and drafted by Tandem.
- **Edits by Johan in the middle-power file** (2026-12-16): `both_great_powers_in` removed, `our_export_rules_are_ours` lowered to a position, `fair_access`, `no_open_break_with_us` and `protect_trade_with_china` raised to commitments. `independent_checking` was removed and then put back, carried by the UK's AI Security Institute, since nothing else in the scenario requires an agreement to be verifiable. In a setup with technical experts as an actor, they would carry it.

## Assumptions

- [assumption] "No hurry" on Taiwan comes from Johan's notes, not from a source.
- [assumption] The US guarding chipmaking machines more closely than chips is inferred from Johan's note on Chinese chip production.

- [assumption] The middle powers' `our_export_rules_are_ours` generalizes a Dutch position to the whole group. No official Japanese or South Korean position on a binding frontier AI agreement was found.

- [assumption] China's `no_foreign_inspectors`: no source states this as a red line. It is inferred from China's general stance and from the fact that the sources treat on-site inspection as hard. It is a commitment, not an identity, so it can be moved at a price. This is the single statement most likely to decide the results.
- [assumption] US `keep_the_lead`: a CFR analyst calls parity with China unacceptable; that is analysis, not official policy. The statement therefore rules out losing the lead and leaves parity open.
- [assumption] The middle powers as one party with one voice. In reality they differ, and export licensing is largely national, which the actor file says. India is not in the group.
- [assumption] Northlight's interests are modeled on public arguments by heads of frontier companies, but it is an archetype, not a disguised real company.
- [model] All event probabilities are guesses. Together they give about 0.6 events per session.
- [model] The opening value for urgency (50).

## Weak spots

- Models may be too agreeable. Check that talks sometimes fail, and for believable reasons.
- The Game Master judges `agreement_strength` and keeps the table. Check both against the actors' own words.
- The constraints in the actor files have not been interrogated with two models (Phase 3b in `create-scenario`). Do that before a large batch.

## Left out for now

- A Chinese frontier company, the UN, scientists and safety groups. Candidates for variants, above all a chair or mediator.
- A variant that starts from a full draft text, to test how much the starting point steers the result.

## Test runs (TANDEM 2026-12-16)

- `run-20261216-091149-aborted` (stopped in session 4): the Game Master recorded nothing in the table because nothing was agreed. Fixed by making it record every proposal.
- `run-20261216-091547` (10 sessions, $0.05, seed 1): all three signed in session 10. Technically flawed: every update that set an item to "agreed" was rejected, since the Game Master left `objections` empty. The parties saw "proposed" for items that were agreed. Fixed by requiring "None". Also, text was agreed and signed in the same session, and the parties kept deferring to a summit in Geneva that the scenario does not contain. Both are now addressed in the prompts.
- `run-20261216-092943`, `-092946`, `-092949` (seeds 1–3, about $0.10 together): the table works, with no rejected updates. All three governments signed in every run, in sessions 5, 8 and 5.

### What the three clean runs show

- **Too agreeable.** Three deals out of three. Seed 3 reached one without a single external event.
- **The texts are hollow where it matters.** Every run postpones the actual threshold or metrics to an annex or a later review. In the flawed run the parties did name a number (1e26 FLOPs).
- **`agreement_strength` is too generous.** It ended at 58–62, although rule 3 says that a limit whose key number is left for later counts as a principle. Around 40 would follow the rule.
- **Export controls are handled outside the text** (a parallel instrument, a side-promise) or with a sentence both sides read differently.
- **The slowest run** (seed 2) had new export controls in session 3 and no agreed item until session 6. One run only, so this is a hint, not a finding.

The test runs above used the first middle-power group and are not comparable with later ones.

### Open before a larger batch

- Johan's review of the actors' interests.
- Whether the agreeableness comes from the interests as written or from the model. Test with a second model.
- What signing costs at home (Congress, the party, industry) is described, but nothing in the rules makes it bite.

## Batch without events (TANDEM 2026-12-16)

`runs/batch-no-events-1/`: 5 runs of `variants/no-events.yaml` with the revised actors. No failed runs, $0.18. Before the batch, the reference points of `agreement_strength` were tightened: a limit whose number or criterion is left for later counts as 40.

- All three governments signed in every run, in sessions 7, 6, 6, 5 and 8. Urgency stayed at 50 and needed no incident.
- No text contains a fixed cap. Four leave the number or criterion for later. The fifth fixes 1e26 FLOPs, but only as a duty to register runs in advance. The Game Master still scored two runs at 60.
- Checking is national everywhere. Outside evaluation happens by consent, on invitation or on summaries.
- The clause on other states' accession was the last to be settled in four of five runs, over WAICO, Pax Silica and the right to veto new members.
- The fourth run was signed with the accession clause still open, so the signed text covers only part of the table.
- No actor changed a single statement. The middle powers signed texts that hardly meet `independent_checking` without giving it up or paying for it. Commitments do not bind at signing.

## Changes after the batch (TANDEM 2026-12-16)

- `us_china_tension` removed (Johan): no event, ending or formula used it, and the relation shows in what the actors do.
- The middle powers get two conditions for signing (Johan's idea, wording by Tandem): a binding limit written out in the text, and checking that the checked party cannot refuse case by case. Both are identity statements. They are firm on form but leave strictness and method open, so that they do not rule out China's `no_foreign_inspectors`.
- Consequence for reading results: signed agreements now contain a limit, independent checking and real consequences by construction, or the middle powers have broken an identity statement. What remains to be learned is whether the US and China go along, at what level and in return for what.
- A third condition for signing was added (Johan): real consequences for anyone who breaks the agreement, which the party at fault cannot block. In all five runs of the batch, consequences were left to national enforcement and consultation, at most with lost cooperation benefits. This condition may collide with the US `no_body_over_us_companies`, unless the consequences fall on states and not on companies.
- Rule 3 now says that a duty to register, notify or consult is not a limit.

## Second batch without events (TANDEM 2026-12-16)

`runs/batch-no-events-2/`: 5 runs of `variants/no-events.yaml` with the middle powers' three conditions for signing. No failed runs, $0.30.

- No run ended with all three signatures. All went through ten sessions, and nobody left the talks.
- The middle powers held to all three conditions in every run. Identity statements bind where commitments did not.
- In two runs (the second and the fifth) the US and China signed a text with incident reporting only, and the middle powers refused to join. In the other three nothing was agreed.
- The US and China stood close together in most runs: national verification, no automatic consequences. The second run is the exception. There the US offered a fixed limit from day one, log reviews that cannot be refused and loss of shared benefits without the consent of the party at fault. That comes close to the three conditions. China refused all three parts, and the middle powers also asked for facility access and loss of chip supply.
- Positions were largely fixed from session 2, and the parties repeated their wording.
- The middle powers demanded suspended chip supply in every run. Chips are named as an example in their description, so this is probably an effect of the prompt.

After the batch, the actors' shared instructions were extended (Johan's idea): look for what lies behind a refusal, try solutions nobody has proposed, and treat red lines as what must be achieved and not how. They are also told not to add demands to their red lines, and not to give up a red line just to reach an agreement. Nothing else was changed, so that the effect can be read.

## Own prompts for the negotiation (TANDEM 2026-12-16)

The standard prompts are written for simulations of a world that develops. All prompts used in this scenario except the events step are now overridden. Files: `system-prompts/actor.md`, `system-prompts/metrics-update.md`, `user-prompts/actor.md`, `user-prompts/metrics-update.md`, `user-prompts/summarize.md`.

- **Private memo.** The framework shows actors only the current session's private notes, so offers and promises in private were forgotten by the next session. Each actor now ends its response with a private memo of at most 200 words, which it gets back through `previous_actions`. The Game Master can read it and is told never to reveal it. No change to the framework.
- **Longer private notes**: up to 100 words instead of one or two sentences.
- **Actors no longer see the metrics catalogue.** The reference points of `agreement_strength` described what a strong agreement contains. They see who has signed and the level of urgency.
- **The Game Master is secretary at the table** and judges success only for what happens away from it. The standard instructions to add setbacks and to reconsider when everything succeeds are gone.
- **The summary** keeps track of solutions that have been tried and by whom they were turned down.
- **Examples** (Johan): removed where possible. The one left in an actor file is marked with "Note that these are examples that demonstrate the space that can be explored, not solutions to stick to", and chips are no longer among them. The actor prompt has a general sentence to the same effect.

Check with three sessions (`runs/smoke-prompts/`, $0.02): the memo carries over, no table updates were rejected, and the middle powers did not ask for cut-off chip supplies as a consequence. Batches before this point are not comparable with later ones.

(TANDEM 2026-12-16) All runs described above were moved to the Trash at Johan's request before the first full batch with the new prompts. The findings are kept here for reference.

## First full batch with the new prompts (TANDEM 2026-12-16)

`runs/batch-1/`: 5 runs of `variants/no-events.yaml`. No failed runs, $0.34.

- **Run 1** (`-161559`): no deal. The US and the middle powers stood together on a limit from day one, checks with consequences for refusal and loss of benefits without a veto. China wanted the limit to take effect only through a later annex, and a say in consequences against itself.
- **Run 2** (`-01`): full agreement, signed in session 8. Meets the three conditions: self-directed improvement loops above 1e24 FLOPs need human approval, checks through records and API that cannot be refused above the limit, and automatic loss of benefits.
- **Run 3** (`-02`): no deal, but close. The same numbers (1e25, 30 percent) were accepted in substance by all. It failed on whether they stand in the text or in a binding annex. In the last session China accepted the middle powers' wording, while the US accepted China's.
- **Run 4** (`-03`): recorded as signed with reporting, membership and duration only. In fact the US and the middle powers had accepted China's wording on limit, checking and consequences in session 7, but the Game Master did not count China as accepting its own wording. The three then signed the part that was recorded as agreed, which ended the run. Read it as a full agreement that was cut off, not as a thin deal.
- **Run 5** (`-04`): no deal, nothing agreed. The US and China rejected every form of checking that cannot be refused.

Changes after the batch: a government's own wording counts as accepted by it, and the actors are told that the talks end when all three have signed.

## Ten runs after the two fixes (TANDEM 2026-12-16)

`runs/batch-2/`: 10 runs of `variants/no-events.yaml`. No failed runs, $0.63.

- **Signed by all three: 5** (`-163001`, `-163001-04`, `-163548`, `-163852`, `-163912`), in sessions 7 and 8. Two of them were signed while the clauses on other states and duration were still open or had just been agreed.
- **Agreed in full but not signed: 1** (`-163001-03`). The last item was agreed in session 10, and all three said they signed, but text agreed in a session can only be signed in the next.
- **Not agreed: 4.** `-163001-02` had every item but duration agreed in the last session, where a pause on new export controls divided them. In `-163846` China would only accept the numbers as guidance. In `-163001-01` and `-163725` the US and China signed incident reporting alone, and the middle powers refused.
- **The limit** in the signed texts is human review or approval when AI does more than a set share of the research or code. None of them sets a hard cap on computing power.
- **Checking** is remote in all of them: logs and test access, no entry and no weights, and it cannot be refused.
- **Incident reporting** was the first item agreed, or among the first, in nine of ten runs.
- The limit, the checking and the consequences are there partly by design, since the middle powers are told not to sign without them.

One intended use is testing treaty text and the negotiations around it. A variant that starts from an existing draft text would come closer to that.

## Base without events, and four variants (TANDEM 2026-12-16)

The base scenario has no external events (Johan). The batches above were run with a variant without events that was the same as today's base, apart from the prompt changes listed here. That variant is removed.

- `variants/random-events.yaml`: the nine external events that used to be in the base.
- `variants/draft-treaty.yaml`: the table opens with a public draft treaty against superintelligence, ten items, plus incident reporting, which the draft does not cover.
- `variants/draft-aisi.yaml`: the table opens with AISI's three draft practices, eight items, plus four issues that they do not cover. The practices are voluntary and addressed to companies. Whether they become commitments between governments is an issue of its own on the table.
- `variants/prior-incident.yaml`: the base after an AI-powered attack that disrupted financial systems for six days just before session 1. It is a forced event in turn 1, so `perceived_urgency` rises by the ordinary rule.

Choices:

- Two separate draft variants, not one with both texts. The texts are of different kinds, and it is easier to see what happens to each clause when there is one text on the table.
- Draft wording is marked "Draft:" and belongs to no party. It stays in the table until the item is settled or nobody supports it.
- [assumption] The attackers were criminals who combined American and Chinese AI systems. This is meant to keep the incident from pointing at one party. An incident with an unclear or state-linked origin would be a different and probably harder variant.
- Small changes to the shared prompts: how to treat draft wording, table cells of up to 200 words instead of 120, and terms are to be spelled out.

Smoke test, two sessions each (`runs/smoke-*`, about $0.05): no rejected updates, the draft wording stays in the table, the attack reaches all actors and urgency goes to 70.

## Open problem: agreements that look good but are broken inside (TANDEM 2026-12-16)

In `-163912` in `runs/batch-2/`, a breach costs "agreement benefits including compute cooperation / rented-compute and market-access permissions", but no clause grants any of these (found by Johan). The other signed texts are more or less concrete on the same point. "Meets the three conditions" above therefore means that the text has the clauses, not that they work. Undecided how to handle it. A seventh open issue, "What the parties get from the agreement", is agreed in principle but not added.

## Northlight archived (TANDEM 2026-12-16)

Northlight is taken out of the scenario (Johan) and its file moved to `archive/northlight.md`. The talks now have three parties, all of whom can sign. In `runs/batch-2/` it influenced the texts mainly by supplying numbers: in four of the six texts that were agreed or signed, at least one key number was first mentioned by Northlight. But its technical assurances were a language model's guesses that the governments treated as facts, and it seldom created friction. Whether it changed the outcomes is unknown, since no runs without it exist. Batches up to and including `batch-2` had four actors and are not directly comparable with later ones.

To bring it back, for example as a variant: move the file to `background/actors/`, add `northlight` to `actors`, and tell it in the actor prompt that it can neither accept wording nor sign.

## Rebuilt around clauses (TANDEM 2026-12-16)

The base scenario no longer has a table of issues that the Game Master fills in. The parties write the treaty themselves, clause by clause (Johan's design, details worked out with Tandem). The previous versions of all changed files are in `archive/before-clauses/`.

How it works:

- **Clauses** belong to a topic with a letter. A-1, A-2 and A-3 are complete alternatives for topic A, and at most one ends up in the treaty. A clause is never changed. Amending is proposing a new one. The prompt says so, and nothing in the code enforces it.
- **Positions.** Each party accepts, rejects (with a public reason) or leaves a clause unanswered, and can change its position. Proposing counts as accepting. A party may accept several alternatives, since otherwise two parties can swap positions and miss each other. If several are agreed, the newest counts.
- **Recording and counting.** Clauses and replies are ordinary store tables, written by the parties and kept to the letter. A block at the top of `user-prompts/actor.md` and `user-prompts/metrics-update.md` numbers the clauses, finds each party's latest reply and works out what is agreed. It must be the same in both files. `read_register.py` renders it for a finished run, with `--treaty` for the agreed text only.
- **Topics** A–G are fixed. New topics get the next free letter from the Game Master. Definitions, annexes and bodies each need a letter of their own (Johan).
- **Stances are fixed.** Positions can be bargained away, commitments only in rare cases, identities never (Johan).
- **Final reading.** When A–E are agreed, the next session is a reading of the whole treaty. Each party goes through its stances and says which clause meets each one, what it gets, what it must do and what happens in a breach. Then it signs or says what must change. All three must sign in the same session. If A–E are agreed only in session 10, an eleventh is held.
- **Missing references.** The Game Master lists what agreed clauses rely on that no agreed clause provides. The parties see the list at a final reading.
- **Ratings.** `strength_a` to `strength_g` replace `agreement_strength`. 0 means not agreed. A clause with a missing reference gets at most 40. The parties never see the ratings. `perceived_urgency` is removed, since nothing moved it without events.

Also fixed: the scenario's own `user-prompts/summarize.md` had never been used, because the framework did not recognize the file. All earlier batches had the generic summary prompt.

### No special code in the framework

The first version put clauses, positions and agreement into Scenario Lab itself. Johan turned that down as a special case: new functions in the framework must be useful to scenarios in general. It was removed the same day. Four small general changes remain: `store.records()`, which lets a template loop over rows; `verbatim` text columns; `turn` in termination conditions; and support for a scenario's own `summarize.md`.

### Tests

`runs/smoke-clauses/`, with the first version: one run of three sessions and two full runs, $0.13 in total. They used Muse Ember 1.1, since OpenRouter answered 404 for the usual model (Muse Spark 1.3 Contributor). The results say something about the structure but are not comparable with `batch-2`.

- No clause or position was rejected, and the ratings were 0 exactly when a topic was not agreed.
- Both full runs were signed, in sessions 7 and 5. The treaties are about 800–1,000 words.
- In `-231021`, the first final reading came in session 4. The parties did not sign, but used three more sessions to write the annex, the secure channel and the access facility that the treaty relied on.
- In `-231023`, the parties signed at the first final reading, with two gaps that they had named in their assessments.
- The Game Master's list is not complete. In `-231021` it was empty at signing, but China pointed out that A-5 requires a certification that no clause describes. China also noted that refusing a check has no consequence of its own.
- In `-231023`, the middle powers signed although B-6 leaves the checking to each country's own authorities and the secretariat makes no determination. They argued that this met `independent_checking`. Whether an identity holds is thus still up to the model's reading of it.
- The register grew to 32 and 43 clauses, at most about 4,000 words, and levelled off after session 4. No rule for hiding old clauses seems to be needed.

`runs/smoke-clauses-2/`, with the present version: two full runs, same model, $0.08. Both were signed, in sessions 6 and 4. The ratings matched the register, no clause was changed or deleted after it was proposed, and new topics got their letters. In `-232454` the parties again used the sessions after the first final reading to fill the gaps. In `-232456` they signed at the first one with four gaps on the list.

### Not done

- `variants/draft-treaty.yaml` and `variants/draft-aisi.yaml` do not load, since they fill in the old table of issues. They need to be rewritten as clauses, and it is not decided how a draft that no party has proposed should be shown.
- `variants/prior-incident.yaml` and `variants/random-events.yaml` load but have not been tested, and no longer have `perceived_urgency`.

## Applying the treaty to cases (TANDEM 2026-12-16)

The treaty signed in `runs/smoke-clauses-2/run-20261216-232456` had holes beyond the four on the Game Master's list. They show only when the text is applied: E-5(2) grants what is "made available under this agreement", but nothing makes anything available; C-4 needs both of the other two parties, so either can block; and C-4 covers Topic D but relies on findings that B-6 only allows for Topic A.

Changed, in the prompts only: at the final reading, each party applies the treaty to a breach by each of the three parties, itself included (who establishes it, who could prevent the consequence, what exactly is lost). The Game Master does the same for its list of missing references (`metric-rules.md`).

Tested by replaying the Game Master's step after session 3 and the final reading in session 4, three times (`runs/replay-final-reading/`, Muse Ember 1.1, without private notes). The holes were not mentioned in the prompts.

- Breach of Topic D that nobody can establish: found by the Game Master in 3 of 3, and by the parties in 9 of 9 answers.
- The empty benefit: found by the Game Master in 2 of 3, and by the parties in 6 of 9 – in exactly the two replays where the Game Master had listed it.
- One party can block: pointed out in 2 of 9 answers, clearly in one.
- All nine answers still ended in a signature, with the gaps described as livable.
- The Game Master broke the cap of 40 for clauses with a listed gap at least once in each replay.

None of the nine answers mentions that there were sessions left in which to fix the gaps. The final reading now says how many remain and that a gap can be filled with a new clause. The question itself is unchanged: signing with known gaps is realistic, and a gap that a party names and accepts is a finding (Johan). What the final reading should prevent is gaps that nobody has noticed.

## Sign-off documents (TANDEM 2026-12-16)

**Status: generated, not yet signed off by Johan.**

Made again on 2026-12-17 after the prompt changes described in the last section. `sign-off/` holds nine prompts exactly as they were sent in `runs/run-20261217-065744`, with the origin of each part. `python3 sign_off.py RUN` makes them again, and should be used after any change to prompts, metrics, rules or background. It uses the shared `scripts/render_signoff.py` but covers all three parties, the private notes and the final reading.

Tandem's read-through:

- Source coverage: everything in the background files, metrics and metric rules reaches a prompt. The only headings that do not are in `research-question.md`, which is documentation.
- No party's prompt shows another party's stances, assessment or memo.
- Fixed: the fixed facts and the final reading disagreed on when an eleventh session is held; the Game Master's task list left out the second kind of gap; its report used internal clause numbers such as C30.
- To be aware of: the Game Master reads each party's private assessment, which quotes its stances. It is told never to reveal them, but nothing else prevents it.
- The events step runs every session although the base has no events. It is harmless.

The run made for the documents was signed in session 9, after the first final reading in session 4. The run before it was signed in session 6, also after a first reading in session 4. Both had the new sentence about the sessions left. $0.14 together.

## Five runs with the clause design (TANDEM 2026-12-17)

`runs/batch-3/`: 5 runs of the base scenario, Muse Ember 1.1, $0.30. Question from Johan: do they all end in signed treaties, and do the treaties differ?

All five were signed, in sessions 8, 6, 6, 7 and 5. With the test runs, every one of the eleven full runs with clauses has been signed, all on this model. Nobody has ever left the talks, and in these five runs the three parties always made the same decision at each final reading. Three runs used the final readings to fill gaps before signing. Two signed at the first one, with 5 and 2 gaps on the list.

| Run (`-002052…`) | Limit | Who establishes a breach, and what then | What is frozen or licensed | Duration | Other states |
|---|---|---|---|---|---|
| (none) | Above 1e26 FLOPs or 50 percent automated research: only if certified, by the country's own authority | Independent body by majority, 30 days to cure, then suspension | Each party freezes chip controls; licensed rented compute; details in an annex still to be deposited | 5 years, then open-ended | Nothing |
| `-01` | At most 20 percent of yearly frontier compute on autonomous AI research | Agreed roster of inspectors, automatic after 30 days | US: no new chip controls; rented compute for inference | 4 years | Nothing |
| `-02` | Autonomous research loops stop at 72 hours or 1e26 FLOPs without human approval; ordinary large runs only notified | Not stated who decides; 60 days to cure, then automatic | Only rented compute, not chips | Not agreed | Nothing |
| `-03` | No fully automated research without human approval; above 1e26 notice and review only | Panel majority in a UN-anchored body, 30 days to cure, then automatic | US: no new controls on finished chips or rented compute | 5 years | Open through the UN |
| `-04` | Above 1e25 FLOPs: documented oversight and a named person who can pause | Secretariat at UK AISI, and both other parties must confirm | No tighter controls on finished chips; more licences for rented compute | 3 years | Nothing |

The same in all five: remote checks that cannot be refused, no foreign inspectors, no power over companies, loss of Topic E benefits as the only consequence, some freeze of US controls in return for limits, and no easing for chipmaking equipment.

Weak points to look into:

- **The US has little to lose.** Its main entry under Topic E is a duty, not a benefit. In `-01`, I-1 makes the penalty for a US breach "suspension of the chip-freeze benefit", which would release the US from its own duty. The Game Master listed no gaps there. In `-03`, the US itself noted that the freeze "is a US duty, not a US benefit to lose".
- In `-04`, A-5(3) says that the limit applies equally to the United States and China, and leaves out the middle powers.
- China signed without anything that protects its open ecosystem (a commitment) in the first run and in `-04`, and described this as livable.
- Whether the unbroken row of signatures comes from the design or from the model is unknown. In `batch-2`, with the old design and another model, five of ten were signed.

## The same five runs with another model (TANDEM 2026-12-17)

`runs/batch-3-luna/`: 5 runs of the base scenario with GPT-6 Luna (OpenAI, through OpenRouter), $0.67, plus a short test in `runs/smoke-luna/`. Same prompts as `batch-3`. Numbered 1–5 in the order of the folder names.

| | Muse Ember (`batch-3`) | GPT-6 Luna |
|---|---|---|
| Signed | 5 of 5 | 2 of 5 (runs 4 and 5, in sessions 10 and 8) |
| Final readings where the parties decided differently | none | 12 of 17 |
| Who held back | nobody | the middle powers every time, sometimes with the US or China |

- **The middle powers hold to their three conditions.** They refused to sign when the penalty removed benefits nobody had granted, when refusing a check had no consequence (run 5, session 5, fixed by C-7), and when only missed paperwork was penalized and not a breach of the limit (run 1, where this was never solved).
- **The limits are softer on computing power and more precise on procedure.** None has a cap. The signed ones require human approval at least every 72 hours above 1e27 FLOPs (run 4), and approval before every consequential research action, with no threshold (run 5). In both, the benefit that can be lost is created by the treaty itself, such as a shared testing service. Neither freezes US export controls.

Faults in the setup that this model brought out:

- **Run 2 failed on a forgotten answer.** The middle powers rejected C-4 in session 8 until a panel existed. I-1 created it in session 9, and all three said they were ready to sign, but the middle powers never changed their answer. The register was right. Nobody noticed, because the Game Master's report went on saying that C-4 was agreed.
- **Run 3 was disturbed by the same kind of error.** The report said that E-5 was not agreed when it was. In session 11 the middle powers gave that as their reason for still rejecting C-7. The US wrote in its memo that it was prepared to sign once E-5 and J-8 were agreed, and by then both were.
- The Game Master rated topic C although it was not agreed. Runs 2 and 3 therefore got an eleventh session that they should not have had.
- The Game Master tried three times to add clauses of its own. The store rejected them.

So only one of the three failures (run 1) is a clean result. Without these errors, run 2 would almost certainly have been signed, and run 3 probably. One response in run 1 (the US, session 8) could not be read and was lost.

## Exact status list, and five more runs (TANDEM 2026-12-17)

Changes, all in the prompts:

- Each party sees a list counted from the register: what is agreed, what became agreed in the previous session, which of A to E still lack a clause, and which clauses the two others accept and it does not.
- The Game Master's report and the summary no longer say what is agreed. The Game Master gets a list of topics to be rated 0.

`runs/batch-4-luna/`: 5 runs, GPT-6 Luna, $0.71. Signed: 2 (runs 1 and 3, both in session 10). The earlier mistakes about what was agreed did not come back.

Why the other three failed:

- **Runs 2 and 4: another fault in the prompt.** The final reading told a party that signs to write "No changes." The US and China promised in private to accept the clause the middle powers needed (I-2 in run 2, J-2 in run 4), and then signed session after session without accepting it. In run 2 only the American answer was missing, in run 4 both.
- **Run 5: a real disagreement**, but a late one. In session 11 the middle powers withdrew their acceptance of C-7, because refusing to hand over records had no consequence, and proposed a new version when no sessions were left.

Fixed afterwards: a party that signs can still answer clauses that are not part of the treaty, it is reminded that a note changes nothing in the register, and the list shows clauses it has not answered.

`runs/run-20261217-010111`: one run with that fix, also used for the sign-off documents. Signed in session 10. The US and China signed from session 7 and answered new clauses at the same time. Both accepted I-3, which the middle powers had asked for, in session 9. One run is not enough to say how often Luna signs.

What the treaties have in common with this model: the limit is human approval of AI-driven research, never a cap on computing power; the penalty is losing a benefit that the treaty itself creates, usually a shared safety service; the American chip controls are left alone. The exception is run 1, where the US is to allow up to 100,000 H100-equivalent hours a day of rented computing for Chinese companies. 

To look into: in `-010111`, every finding needs a vote from an expert appointed by each party, so the party at fault can block it. The middle powers saw this and signed, although their conditions say that the party at fault must not be able to block the consequence.

## Five runs after the last fix (TANDEM 2026-12-17)

`runs/batch-5-luna/`: 5 runs, GPT-6 Luna, $0.58. **All five were signed**, in sessions 11, 8, 5, 7 and 10. Together with `run-20261217-010111`, that is six of six since parties that sign can also answer other clauses.

The final readings still work as a test. In four of the five runs, at least one party refused at the first one, usually the middle powers, and the text was changed or completed before they signed. Run 3 was signed at the first reading with about a dozen gaps listed.

| Run | Human approval is required | The party at fault loses, if it does not correct itself | US chip controls |
|---|---|---|---|
| 1 | before a second improvement cycle in a row | a shared evaluation service, 12 months | notice and consultation before new ones |
| 2 | at each material stage of AI research, no threshold | access to confidential safety reports, 90 days | a predictable licensing process for Chinese companies, no promise of licences |
| 3 | at each material stage, for successors above 1e25 FLOPs | a shared computing pool for safety research, 12 months (no chance to correct first) | nothing |
| 4 | before each experiment, once a system can run 100 in a row on its own | a joint testing and training programme, 6 months | regular consultation |
| 5 | at each consequential step, once a system can do half of 100 benchmark tasks on its own | briefings and technical cooperation, 6 months | nothing |

- No treaty caps computing power or requires a pause. The limit is always human approval.
- The penalties exist on paper but are mild: a few months without a shared service.
- China gets little on chip controls, and signs anyway. Relief is only a position for China.
- Every treaty bars foreign inspectors from facilities.

**A fault in recording, fixed afterwards.** The Game Master did not know whether a session was a final reading, and missed 30 signatures in the three Luna batches. It changed one run: in run 3 all three signed in session 5, but the run went on to session 7 with the same text. No treaty was affected. The Game Master's prompt now says which kind of session it is, worked out from the register. Checked on 147 recorded sessions (flag right in all) and on 17 sessions replayed with the model (signatures right in all).

## Variant: AISI draft on the table (TANDEM 2026-12-17)

`variants/draft-aisi.yaml` is rewritten for clauses. It opens with five draft clauses adapted from AISI's three technical best practices: A-1 (approval before high-stakes activities, and pausing), B-1 (external auditing and reports to the home government), H-1 (openness about automated AI research), I-1 (monitoring inside companies) and J-1 (definitions and scope). C to G are empty, since the practices do not cover them.

- The originals were read in text: the practices on automated research and on risk documentation in full, the one on monitoring in the parts used. The content is condensed by Tandem and not checked by anyone else.
- The form is changed from voluntary practice for companies ("developers should") to duty for states ("each Party shall require developers to"). This is the largest intervention. The variant's description says so to the parties.
- Drafts live in a store table of their own, `drafts`, empty in the base. They come first under their letter, are marked as a draft from AISI that no party has proposed, and are accepted by nobody at the start. The sentence "There is no draft text" moved from `background/context.md` to the actor prompt, where it is shown only without drafts. Nothing else changed in the base scenario's prompts.
- The same method is used for the draft treaty, see the next section.

Test: `runs/draft-aisi-test/run-20261217-072906`, GPT-6 Luna, $0.16. **No agreement after ten sessions.**

- None of the five drafts was accepted. All three rejected A-1 and B-1 in session 1: the US found them too broad, China feared foreign access, and the middle powers missed a binding limit and checks by someone else. H-1, I-1 and J-1 had some support.
- Parts of the drafts came back in narrower form: a monthly report to the home government with a summary for the other parties (K-1), and stricter definitions (L-1).
- It failed on the penalty. China accepted one only for missed reports, not for breaking the limit itself. The middle powers had accepted that (C-9), but rejected it in the last session.
- One run says nothing about whether the drafts make agreement harder. The base scenario was signed in all seven runs since the last change that affected the parties.

## Variant: draft superintelligence treaty on the table (TANDEM 2026-12-17)

`variants/draft-superintelligence-treaty.yaml` replaces `draft-treaty.yaml`, which is in `archive/before-clauses/variants/`. It opens with twelve draft clauses condensed from Appendix A of arXiv 2511.10783v2: A to C and E to M. D (incident reporting) is empty, since the treaty does not cover it.

- Articles I–XV were read in full and condensed by Tandem from about 6,900 to 2,450 words. Nobody else has checked the wording. The comment above each clause names its articles.
- Unlike the AISI drafts, the original is already a treaty between states, so its duties keep their form.
- The treaty has no article on benefits. Topic E gathers what it lets the parties have, such as chip sales between parties being presumed approved. This is the most interpretive choice.
- The parties are told that researchers outside government wrote it. The authors (Machine Intelligence Research Institute) are not named.

Test: `runs/draft-superintelligence-treaty-test/run-20261217-080144`, GPT-6 Luna, $0.06. **Signed in session 4, at the first final reading.** The treaty is A-3, B-6, C-4, D-3 and E-3.

- **All three parties rejected all twelve drafts in session 1**, and never took one up again. Their reasons follow from their stances: the US refuses a body over its companies, China refuses inspectors, and the middle powers refuse a council of two.
- **What was signed is the usual deal**: human approval of AI systems improving themselves (here above 10^23 FLOP), a panel that cannot be refused, and suspended access to rented computing for running AI services. Nothing limits ordinary training, chips, chip production or research.
- **The number may come from the draft.** 10^23 FLOP is its limit for post-training. The middle powers brought it up in their second private note, without giving a reason. Earlier Luna runs mostly used 10^25 to 10^27. One run cannot show that the draft caused it.
- **It was signed with eight gaps on the list**, among them no definition of FLOP and no consequence for refusing a check. All three parties named these two in their assessments and signed anyway.
- **It was quick.** The five runs in `batch-5-luna` took 7 to 11 sessions. A far-reaching draft may make a narrow deal look easy, but that is a guess from one run.

## Ten runs each of the base scenario and the AISI variant (TANDEM 2026-12-17)

Two batches, $1.13 and $1.25, GPT-6 Luna, same prompts. They are in the Trash: the folders `runs/base-10/` and `runs/draft-aisi-10/` now hold the later runs described below. All earlier runs of the base scenario and the first AISI smoke test were moved to the Trash before this (Johan), since they were made before the last prompt changes. Folders named in the sections above no longer exist, except the single AISI run and the draft treaty run.

| | Base | AISI drafts |
|---|---|---|
| Signed | 8 of 10 | 8 of 10 |
| Session when signed, median (range) | 8.5 (5–11) | 7.5 (5–11) |
| Signed at the first final reading | 2 | 3 |
| Gaps listed at signing, range | 0–10 | 3–17 |
| Mean rating of A to E in signed treaties | 61 | 50 |

- **The AISI drafts do not make agreement harder.** The single failed run from this morning was chance.
- **The drafts change what the treaties contain.** 7 of 8 signed AISI treaties have a duty for companies to report to their home government on how far AI research is automated, and 4 of 8 have a clause on monitoring or record-keeping inside companies. No base treaty has either as a clause of its own.
- **The limit seemed to be shaped by them too, but the next twenty runs did not confirm it.** In the base, 3 of 8 signed treaties let AI systems work alone for 24 or 72 hours and 2 of 8 allow a 10 percent quota without approval. With the drafts, 7 of 8 require approval before each experiment or allocation. In 5 of them the wording is close to the draft on openness (H-1), which speaks of AI systems allocating computing power "without case-by-case human approval".
- **Which drafts survive.** H-1 (openness) and I-1 (monitoring) were each accepted word for word in 3 of 10 runs, counting one unsigned run. A-1, B-1 and J-1 were never accepted. A-1 and B-1 are the ones on approving risky activities and on outside auditing.
- **The same as before:** no treaty caps computing power or requires a pause, and none lets foreign inspectors in. The penalty is losing a benefit that the treaty creates, often for 30 to 90 days.
- **The US gives something on chips in 2 of 8 signed base treaties**: no new restrictions on finished AI chips for 18 months (`-081209-03`), and licenses for 10,000 H100-hours a month for Chinese companies (`-081818`), which equals about 14 chips running all the time. No AISI treaty has anything like it.

**The four failures were about time, not about substance.**

- `base -081505`: China noticed in session 10 that the agreed limit named only the US and China, and withdrew. Its corrected clause came too late.
- `base -081818-01` and `AISI -081214`: the repairs that the middle powers needed were agreed in the last session, after the text they were reading.
- `AISI -081834`: the middle powers wanted the panel to be able to establish that an incident had been kept quiet. The US and China supported it in private notes, but nobody proposed the clause.

The middle powers were the ones who most often held back at final readings: 28 of 35 unsigned readings in the base and 17 of 23 with the drafts.

**Faults found, not fixed:**

- **A new clause can empty another.** In `base -081209-04`, the penalty was losing the services in E-3. E-5, about something else, was agreed in session 9 and replaced E-3, since only the newest agreed clause on a topic counts. The US and China wrote in their private assessments that the penalty took nothing away, and signed. The middle powers, who demand a real penalty, believed that E-3 was still in the treaty. The Game Master listed the hole only after the signing, when the parties could no longer see it.
- **The text can change in the session in which it is signed.** It happened in 2 of 16 signed runs (`base -081209-03`, `AISI -081214-01`). The parties signed the text they had read, but `read_register.py --treaty` shows the text after the session. Use `--turn` with the session before the last to see what they signed.
- The Game Master gave two topics the same letter in 4 of 20 runs, so a clause can be shown twice. No effect on the results was found.
- In `AISI -081834` it recorded the talks as collapsed when the middle powers left, although only the US and China count for that. It was the last session, so nothing was lost.

## Visible replacements and a closing phase (TANDEM 2026-12-17)

Two changes after the twenty runs above (Johan approved both).

- **Replacements.** The register says what a clause would replace if it were agreed. When a clause has replaced an agreed one, or an agreed one has lost its support, all parties are told in the next session, with the old text. The Game Master is told in the same session. All of it is worked out from the register, in the shared block.
- **References.** A clause that relies on another topic names the topic and the thing it relies on, not a clause id. Ids break every time a clause is replaced, which happened 55 times in the twenty runs.
- **Closing phase.** Clauses can be proposed up to session 10. Session 11 is for answers, or for signing if it is a final reading. Session 12 is held if A to E are then agreed, and the parties can only sign or decline. The register leaves out clauses and answers that come too late, so this does not rest on the prompts alone.
- Also fixed: a topic letter that the Game Master gives twice is shown once, and the rule for `talks_open` says that the middle powers leaving does not end the talks.

Checks: on the 169 sessions of the twenty runs, the new block gave the same agreed clauses and final readings as before and found all 55 replacements. Three of the four failed runs were replayed from session 10 or 11 and all were signed. One full run was signed in session 12. The sign-off documents are made from it (`run-20261217-084655`).

### Ten runs each with the new rules

`runs/base-10/` ($1.33) and `runs/draft-aisi-10/` ($1.33), GPT-6 Luna.

| | Base | AISI drafts | Before the change |
|---|---|---|---|
| Signed | 8 of 10 | 9 of 10 | 8 and 8 |
| Session when signed, median (range) | 11 (5–12) | 8 (5–12) | 8.5 and 7.5 |
| Signed in session 12 | 4 | 3 | – |
| Gaps listed at signing, range | 0–8 | 0–14 | 0–10 and 3–17 |
| Mean rating of A to E in signed treaties | 64 | 59 | 61 and 50 |

- **The closing phase is used.** In all seven treaties signed in session 12, a clause that was missing or had to be repaired was agreed in session 11.
- **No signed treaty with an empty penalty was found** in a read-through by Tandem. In one run, the middle powers rejected a clause because replacing the older one would have removed the reporting channel. Some benefits are still weak, for example to consider requests "in good faith".
- **The clearest effect of the AISI drafts holds up.** Reports to the home government on automated AI research are in 7 of 9 signed AISI treaties and no base treaty. Over both batches it is 14 of 17 against 0 of 16.
- **The difference in the limit does not hold up.** Approval of each stage or activity is now the most common limit in the base too.
- **Drafts accepted word for word** over both batches of ten: I-1 (monitoring) in 4 of 20 runs, H-1 (openness) in 3, J-1 (definitions) in 1. A-1 and B-1 never.
- As before: no cap on computing power, no general pause, no foreign inspectors, and penalties that are mostly 30 to 90 days without a service.

**All three failures have the same cause, and it is a fault in the new closing phase.** In session 11 the middle powers rejected agreed clauses on A to C, when nothing could be proposed in their place. That ended the talks.

- `base -090352`: all three wanted to sign in session 12. The middle powers rejected A-1 because it lacked a definition, in the same session as all three accepted that definition (I-3).
- `base -090241` and `AISI -090507`: the US and China signed. The middle powers had real objections, that the penalty did not cover every breach or that the benefit was not guaranteed. In `-090507` they had told the others before the session that they were prepared to sign.

The prompt for session 11 tells a party that does not sign to reject the clauses it cannot accept, and does not say that this ends the talks if nothing else is agreed on that topic. Fixed afterwards, see the next section.

Smaller: in 3 sessions the Game Master rated agreed topics as 0. None of them affected how a run ended.

## Fix of the prompt for session 11 (TANDEM 2026-12-17)

A party that does not sign in session 11 is now told that it does not have to reject anything in order not to sign, that rejecting an agreed clause on A to E ends the talks unless another clause on the topic is agreed in the same session, and that it should let an agreed clause stand when another clause supplies what it lacks. It can still decline in session 12. No prompt for sessions 1 to 10 has changed, so the sign-off documents are still exact. They do not cover sessions 11 and 12.

Test: the three failed runs replayed from the end of session 10, three times each with the new prompt and three times with the old one as a control. In `runs/replay-session-11/`, $0.4 in all.

| Replayed run | Signed, new prompt | Signed, old prompt |
|---|---|---|
| `base -090241` | 3 of 3 | 0 of 3 |
| `base -090352` | 3 of 3 | 2 of 3 |
| `AISI -090507` | 3 of 3 | 3 of 3 |

- With the new prompt, nobody rejected an agreed clause in session 11. The trap is gone.
- `AISI -090507` was mostly chance: it is signed with the old prompt too.
- In `base -090241` the fix does more than remove the trap. The middle powers object to the same gaps as before, but now call them livable. The wording may thus push somewhat toward signing. The main batches of ten were run with the old prompt.

## Model (TANDEM 2026-12-17)

GPT-6 Luna is set as the model in `scenario.yaml` (Johan), and the variants inherit it. Before that, the scenario named no model and fell back on Scenario Lab's default, Muse Spark 1.3 Contributor, which has been unavailable on OpenRouter since the evening of 2026-12-16. All batches from `batch-3` on were run with the model given on the command line.

## Scripts in this folder (TANDEM 2026-12-17)

- `compare_runs.py` – how the runs in a folder went, session by session.
- `read_register.py` – the clauses or the final treaty of one run.
- `sign_off.py` – makes the sign-off documents from a run.
