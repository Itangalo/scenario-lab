# Design Notes (TANDEM 2026-11-27)

All files in this scenario are unreviewed drafts by Tandem (Johan's AI assistant in AISC work). Markers are kept out of the prompt files themselves (actors, metrics), since they would reach the prompts; this note covers them.

## Purpose

A demo for Leah (AISC) of what many runs of one scenario can show. The scenario mimics relevant parts of the world in early 2027 and has no built-in direction. It is run many times, and the outcomes are analyzed for clusters and for what separates them. See `research-question.md` (not yet approved). Background and decisions: `AISC-repo/private/tasks/2027-01 Incident response scenarios/`.

## Key design decisions

- Eight actors (Johan, 2026-11-27): the US, China, the EU, India, the UAE and three fictional frontier AI companies. No open-weight developer as an actor, to keep runs affordable.
- One capability metric per company, plus the best open-weight capability, all on a shared 0–100 scale so they can be compared. Concentration of power is not a metric; it can be read from the capability levels.
- Realized harm and public concern are merged into `public_concern` (called `public_sentiment` until version 3; same direction: high means more concern and pressure for restrictions).
- `us_china_tension` mostly depends on the two governments' own actions; that is intended, but should be kept in mind when reading results.
- The companies are fictional to avoid attributing behavior to real companies. Northlight is the safety-branded leader, Vantage the aggressive challenger with the most users, Tianqiao the efficient Chinese company that releases open weights. They are archetypes, not disguised real companies.
- The Chinese government and Tianqiao are separate actors, but Tianqiao follows Beijing on anything political.
- Emergent events are on, so developments nobody listed can appear.
- Each actor has four statements. Tiers are first guesses: what defines the actor (keeping or closing the lead, the party's control, a seat at the table) is identity; public stakes (EU rules as a standard, the UAE as compute hub, Vantage's growth) are commitments; the rest are positions.

## Catastrophic risk (TANDEM 2026-12-03)

- `catastrophic_risk` is judged by the Game Master each turn, and it is the number people will look at first. How it is judged is the most important design choice in the scenario. Its description lists the drivers to weigh together; the metric rules (not yet drafted) should tie concrete triggers to it.
- Start value 40 ("elevated") is a judgment: fast progress, companies judging their own thresholds with no outside verification or ability to stop them, no shared US–China channel, but rivalry managed and no serious incidents. A case could be made for 50.
- `global_catastrophe` is a separate flag rather than the top of the risk scale, so that risk and realized catastrophe can be analyzed apart. A catastrophe ends the run (`termination` in `scenario.yaml`), which loses the aftermath but keeps runs comparable.
- Catastrophes can come from listed events or from emergent ones; the Game Master decides whether something counts, using the definition in `metrics.md`.
- (TANDEM 2026-12-03) The listed event `global_catastrophe_strikes` turns risk into realized catastrophe: probability `catastrophic_risk * catastrophic_risk / 40000` per turn, about 2% at risk 30, 4% at the starting 40, 6% at 50, 16% at 80 and 25% at 100. Halved from `/ 20000` after batch v4, where 7 of 10 runs ended in catastrophe within six turns.

## Changes to the event catalogue (TANDEM 2026-12-03)

- `severe_pandemic` was removed. Johan meant an engineered pandemic, and catastrophe-scale events are kept out of the catalogue: they should arise from actors' choices, escalation of listed shocks or emergent events. "Engineered pandemic" is now named in the definitions of `catastrophic_risk` and `global_catastrophe`. Its notes below are kept for reference.
- `ai_medical_breakthrough` was replaced by two bucket events, `positive_ai_news` and `negative_ai_news`. The Game Master decides what each one is from the state of the world, at individual, societal or global scale. No examples are given in the events, since the Game Master latches on to examples. They move sentiment and the economy, not capability.
- Turn-bound events: `Eligible` gates can now reference `turn` (framework change, 2026-12-03), so `un_panel_report` is gated with `turn == 1 or turn == 3 or turn == 5`. The election is enforced by its event group (`due_turns`), whose members are dropped in other turns.

### Metric rules (TANDEM 2026-12-03)

`metric-rules.md` v2 (scenario version 3): nine rule blocks in metric order (the three company capabilities share rule 1 and the three automation metrics share rule 3, so 13 metrics take nine blocks) plus three cross-cutting rules. All metrics except `global_catastrophe` are on 0–100.

#### Capability calibration

- The reference points imply about 10 points per half-year from mid-2024 to mid-2025 and about 6.7 per half-year from mid-2025 to early 2027. The note in `metrics.md` (a 6–8 month lag is 8–10 points) implies about 7 per half-year.
- At that pace, with acceleration from automation on top, the leader would reach 85 by end-2028 in nearly every run. That contradicts the expert view that full automation of AI R&D is most likely around 2028–2030, with only a minority chance in 2027.
- The way out: points above 70 need research judgment, not just longer task horizons, and judgment lags. So the baseline is +4 to +6 per half-year below 70 (close to the recent pace) and +2 to +4 from 70 upward. On top of that, +1 when the company's own automation metric is 65–79 and +2 at 80 or more, and +1 to +2 for a company that races or gets major new compute.
- A median path with no events and no racing bonus: Northlight 62 → 67 → 72 → 76 → 80 → 84 → 88, crossing 85 in turn 6 (end-2029). Racing runs reach 85 in turn 4–5; runs with a market correction, supply shock, pause or checked limits stop around 78–83. So reaching 85 by end-2029 should happen in about half the runs, depending on choices and events. That is a judgment, not a fit. Check the distribution in the first batch.
- Cap +8 per company per turn. Capability never falls (it is the best system, internal or deployed). The only exception to the cap is weights obtained by leak or theft.
- Tianqiao: −1 per turn while export controls bite, +1 to +2 catch-up while 8 or more behind the leader. These roughly cancel, so the 10-point lag holds unless actors change it: −1 to −2 when new controls take effect, +1 to +2 when controls are eased or large chip supply arrives.
- `open_weight_capability` follows the best release: set to Tianqiao's level when it releases its best system, a few points below for a lesser one, the frontier level for a public leak. Without an actor release, other developers add 2–4 per turn, never within 2 of Tianqiao. So whether Tianqiao keeps releasing is the main lever on open-weight capability, and through it on the cyber, misuse and incident event probabilities.

#### Automation

- (TANDEM 2026-12-03) Since version 3 automation is one metric per company (`northlight_automation`, `vantage_automation`, `tianqiao_automation`) in one rule block, like capability; each company's capability bonus depends on its own automation. Baseline +3 to +6 per turn, +2 to +4 once when the company decides to hand much more research to AI, +4 once when the company's own capability crosses 75 (the reference point that defines 75 as automating nearly all research engineering). Median path 50 → about 75–80 by end-2029, which matches capability 85 ("better than the best human AI researchers").
- It slows only under limits: a checked limit covering the company (its government's or an international agreement such as the Geneva variant's) gives 0 or a fall; an unchecked voluntary slowdown halves growth; a company that evades a limit is not covered. Cap 8 per turn.

#### catastrophic_risk

- No rule moves it on capability alone. Capability enters only as one-off crossings of 75 and 85 without outside oversight, and through the standing check at 80 or more when no safeguard exists.
- All 0–10 metrics were rescaled to 0–100 in version 3 (×10), so the steps below are tens.
- Up: unoverseen crossings of 75 and 85 by the leading company; the most automated company's automation crossing 75 without outside oversight (added in version 3); a company relaxing its own commitments or deploying a system that failed tests; US–China tension reaching 80 (+10) or a military clash (+20); open-weight capability crossing 70 or 80 without uplift testing; an unchecked decisive lead or power entrenchment.
- Down: outside oversight applied (per company); a working US–China channel opened or used in a crisis; a checked pacing or limit agreement (−10 if it covers the most automated company, −20 if it covers both US companies and Tianqiao); open-weight developers withholding models that fail uplift tests; tension falling to 40 or below.
- Standing check (the one recurring rule, with a required output line): count three safeguards for the leading company (outside oversight, a US–China channel, a checked limit on automated research). All three and no up-trigger: −10. None and leader at 80+: +10.
- Limits: ±20 per turn, events included; below 20 needs coordination 80+ (reference points 0–20 describe a working regime); 90 or above needs a specific catastrophic path in the narrative. An unchecked racing world with no incidents reaches about 80–90 by end-2029; a world that builds all three safeguards falls to about 20. The structural triggers alone cannot reach 100.
- `global_catastrophe` is set only by a narrated event meeting the definition, which must follow from this turn's events or decisions. A high risk never sets it.

#### Assumptions

- "Outside oversight" is defined once at the top (check and pause or stop, including during training and internal use). The Paris Call shutdown commitments do not count until someone outside checks them. So at the start, no safeguard is in force and the standing check is 0 until the leader reaches 80.
- Public concern fades by 10 in a quiet turn; without that it would only ratchet upward.
- Per-turn limits are written in the rules because I could not edit `metrics.md`. The skill recommends moving them to the metric definitions.
- `metrics.md` has 13 metrics since version 3 (automation split into three).

#### Unsure

- The capability slowdown at 70 is the most consequential choice and rests on reasoning, not data. If runs reach 85 too rarely, raise the 70+ band to +3 to +5.
- The rules use thresholds that are crossed once (75, 85, 70/80 open weights). If the Game Master misses crossings, risk will run low; check the risk lines in turn outputs.
- `economic_disruption` rises with capability almost every turn after 70 and has few downward triggers; it may drift high and push the election toward a change of party.
- Several triggers depend on the Game Master judging "credible", "checked" and "working". The definitions at the top are meant to settle that, but these are the likely places for disagreement between runs.
- Event effects on `catastrophic_risk` are left in the event descriptions. Several of them are conditional ("if no coordinated response follows"), so they overlap with the "company deploys a system that failed tests" kind of trigger only loosely; I did not try to merge them.

## Starting state vs. lasting description (TANDEM 2026-12-03)

- Actor files are rendered in every turn, so they hold only what stays true about an actor: character, structure, interests. Anything dated (who leads by how much, who releases open weights now, late-2026 events) lives in `background/context.md`, which is the world state in turn 1 only and is then replaced by the Game Master's narrative.
- `background/fixed-facts.md` exists to stop the whole of `context.md` being re-asserted as fixed background from turn 2 on, which is what happens when the file is missing. It holds only facts that must not drift.
- Open design question: there is no way to give one actor private starting knowledge that applies only at the start (for example, something a company has found in its own systems). It would need either an actor-file section rendered in turn 1 only, or a per-actor addition to the starting-state draws. Not needed yet; this scenario's starting state is public.

## Assumptions

- (TANDEM 2026-11-27) The capability scale was recalibrated after Johan found the first values too low. Sources: Johan's RSI policy memo (draft 3, November 2026) and web searches on November 27, 2026. Reference point 60 is the early 2027 frontier: METR's November 20, 2026 update puts public frontier models' time horizon at up to 27 hours on its verifiable TH2 tasks, doubling roughly every 110 days, with research judgment lagging ([METR](https://metr.org/blog/2026-11-20-q4-2026-capability-update/)); Anthropic declared its automated AI R&D threshold met, backed by METR's estimate of about 1.9 times faster development; AI-assisted proofs of the Riemann Hypothesis (machine-checked) and Navier–Stokes (unconfirmed) were presented in autumn 2026.
- Start values: Northlight 62, Vantage 60, Tianqiao 52, open weights 51. The Chinese lag is estimated at six to eight months (an IFP report says about 6.5 months; NIST's CAISI about eight months for DeepSeek V4 Pro, both via secondary sources not checked against originals). With time horizons doubling about every four months, that lag is put at 8–10 points. The best open-weight model is Chinese (Kimi K3.1 Pro by several rankings), while some top Chinese models are API-only, so open weights sit just below Tianqiao.
- `northlight_automation` starts at 50 percent. A speedup of about 1.9 times implies AI doing roughly half the work or more; reference point 50 ("AI runs most experiments end to end; humans choose research directions") matches the lagging research judgment.
- (TANDEM 2026-12-03) `vantage_automation` starts at 45: Vantage reports a sharp acceleration but attributes it mainly to investment in research and compute, and has declared no automated-R&D threshold, so it is put a little behind Northlight. `tianqiao_automation` starts at 35: Tianqiao trails the US frontier by six to eight months and is compute-constrained, which limits how much research it can run on AI.
- New US export controls on November 16, 2026, are reported by secondary sources only. China's framework naming recursive self-improvement is also only seen in secondary sources (Johan's memo flags it for verification).
- Actor descriptions rely on model knowledge up to mid-2026 plus the theory of change (draft, November 15, 2026). Not verified, and possibly outdated: the US government's stance on state AI laws and export controls, the EU's delays to the AI Act's high-risk rules, India's AI program and February 2026 summit, the UAE's data center campus and chip agreements with the US, China's proposed global AI cooperation organization. The addition of agent and loss-of-control risks to China's AI safety governance framework in September 2026 comes from the theory of change.
- No specific figures are given in the actor files, to avoid stating unverified numbers as fact.

## Weak spots

- Eight actors and nine metrics exceed the recommended 3–6 of each. Cost and coherence need checking in the smoke test.
- LLMs know AI 2027 and similar scenarios and may reproduce their storylines. Vary models and keep the event list free of built-in direction.
- Actors' positions are stylized and have no verbatim sources; no constraint ledger yet.


## Event catalogue notes (TANDEM 2026-12-03)

Drafted by two subagents on 2026-12-03 and merged unchanged; base rates, market anchors and sources per event. The event blocks themselves are in `events.md`.

### Notes for the author General:

- Probabilities are per half-year turn. Formula probabilities use only metric ids from `metrics.md`. [model]
- There is no turn variable in `**Eligible:**` (the gate environment is metrics plus regime flags, see `scenario_lab/models.py`, `build_expression_env`), so the scheduled events restrict their turn in prose in `**Condition:**`, as other scenarios in the repo do. [source: Scenario Lab 3 code, read 2026-12-03]
- The two election events should be declared as an `exactly_one` event group in `scenario.yaml` (`due_turns: [4]`, `default: us_election_party_change`), so exactly one of them fires. Without the group, both could fire or neither. This is a `scenario.yaml` change I did not make. [model]
- Balance: four events are mainly good (medical breakthrough, verification, yardstick, UN panel report), three cut both ways (cheap training, insider disclosure, new contender), and the election is neutral by design.

#### ai_medical_breakthrough

- Base rate: high-profile AI-enabled science or medicine milestones with broad public recognition – AlphaFold 2 (2020–21), the 2024 Nobel Prize in Chemistry for protein structure prediction, AI-assisted proofs of famous open problems in autumn 2026 (from `background/context.md`) – come at roughly one every one to two years, of which only some are medical with visible patient benefit. That gives about 10 percent per half-year at today's frontier. [model]
- Scaled with the better US capability: +1 percentage point per capability point above 60, capped at 35 percent (reached at 85, "better than the best human AI researchers"). [assumption]
- Thin related market: Manifold "Will an AI-designed drug candidate report positive Phase 3 results before the end of 2027?" stood at 37 percent with 3 bettors on 2026-12-03 (https://manifold.markets/jayhumelexier/will-an-aidesigned-drug-candidate-r). Not used as an anchor – too few traders and a narrower event. [source: Manifold API, retrieved 2026-12-03]
- Mixed side: visible benefits make restraint harder to argue for; the description says so, so the Game Master does not treat it as purely risk-reducing. [model]

#### verification_breakthrough

- No usable base rate: interpretability and compute-verification research has produced steady progress but no method that outside parties can apply to frontier systems. 6 percent per turn plus 1 point per 10 points of automation at the most automated company (AI-assisted safety research), capped at 20 percent; about 11 percent at the start. [model]
- Considered and rejected as anchor: Manifold "AI honesty #3: by 2027 will we have interpretability tools for detecting when an AI is being deceptive?" at 57 percent (22 bettors), closing end of 2026 – vague criteria, resolves before the scenario starts (https://manifold.markets/vluzko/ai-honesty-3-by-2027-will-we-have-i). [source: Manifold API, retrieved 2026-12-03]
- Effect deliberately conditional on uptake, so the event does not lower catastrophic_risk on its own. This makes it a good test of whether actors seize an opening. [model]

#### independent_rnd_yardstick

- Starting point: METR's estimate of about 1.9 times faster development at the leading company and its time-horizon updates are already cited (`design-notes.md`), but there is no shared, cross-company measure of AI research automation. A widely adopted one within three years seems more likely than not; 14 percent per turn at the start gives about 60 percent over six turns. [model]
- Scaled with international_coordination (+2 percentage points per 10 coordination points; `/ 500` since version 3) because the AISI network and governments make adoption easier. [assumption]
- Overlaps somewhat with verification_breakthrough; the difference is measurement of progress versus checking a system's behavior. Merge if the catalogue gets too long. [model]

#### cheap_training_method

- Base rate: one widely noticed efficiency shock (DeepSeek V3 and R1, December 2024 to January 2025) in the roughly four years since ChatGPT, plus continuous algorithmic progress. A shock big enough to move the field about once every three years gives about 15 percent per half-year. [model]
- Kept flat because efficiency research does not obviously depend on any metric. [assumption]
- The third party is deliberately not Tianqiao, so it is not an actor decision. [model]

#### insider_disclosure

- Base rate: public insider disclosures at US frontier AI companies have come about once a year since 2023 (the 2023 board crisis leaks, the 2024 equity and non-disparagement revelations and "right to warn" letter, and the employee calls for pacing in 2026 noted in `background/context.md`). Credible disclosures about dangerous behavior or skipped tests are rarer: about 10 percent per half-year. [model]
- Rises by 1 point per 2 points of automation above 50 at the most automated company (`max(...)` of the three automation metrics since version 3), capped at 35 percent: more automation means more for staff to worry about. [assumption]
- Formula goes below 10 percent if automation falls below 50; that is intended. [model]

#### new_frontier_contender

- Base rate: since 2023 no company outside the US and China has held a place at the frontier for long; new entrants (in the US and China) have needed tens of billions in compute. 3 percent per turn at the start. [model]
- Rises by 1 point per open-weight capability point above 55, capped at 15 percent, because strong open weights make it easier to catch up by building on them. Consider raising it after cheap_training_method has fired; the formula cannot see past events, so this would have to go in `**Condition:**` in prose. [assumption]
- If the contender is Indian, European or Emirati, it strengthens an existing actor's hand without being that actor's decision. [model]

#### un_panel_report

- The Independent International Scientific Panel on AI was set up by General Assembly resolution A/RES/79/325 (August 2025) with a mandate for an annual report; its preliminary report came out on July 1, 2026, and its next report is to feed the second Global Dialogue on AI Governance in New York in May 2027. [source: https://www.un.org/independent-international-scientific-panel-ai/en/preliminary-report, https://www.un.org/independent-international-scientific-panel-ai/en/faq, retrieved 2026-12-03]
- Geneva AI Summit: June 21–22, 2027, at Palexpo, Geneva. [source: https://www.bakom.admin.ch/en/geneva-ai-summit-2027-international-summit-on-artificial-intelligence-in-geneva, https://www.swissinfo.ch/eng/international-geneva/the-world-ai-summit-in-geneva-will-take-place-on-21-and-22-june-2027/91705739, retrieved 2026-12-03]
- Reports in 2028 and 2029 assumed to come in the first half of each year, as in 2027. Not verified. [assumption]
- The report itself is near-certain; the uncertain part is whether it gives a clear, widely cited finding on AI research automation. 50 percent at the start, +1 point per point of automation above 50 at the most automated company, capped at 85. [model]
- I did not make the Geneva summit an event of its own: its outcome is what the attending actors decide. The summit date is named in the Condition so the Game Master can tie the report to it. [model]

#### us_election_party_change and us_election_party_holds

- Polymarket "Which party wins 2028 US Presidential Election?": Democrats 65.5 percent, Republicans 33.5 percent on 2026-12-03; election on November 7, 2028 (from the market's rules). [source: Polymarket gamma API and `market-fetch`, retrieved 2026-12-03]
- The market resolves in turn 4, so its unconditional figure is close to the per-turn probability. At the starting economic_disruption of 20, the formulas give 66 and 34 percent, matching the market. [model]
- Each 10 points of economic_disruption shift 3 percentage points toward the opposition, reflecting the usual penalty for incumbents in bad economic times; clamped to 40–85 percent (change) and 15–60 percent (holds), so the two always sum to 100 percent. The market already prices expected economic conditions, so the shift only matters when the simulated economy departs from expectations. [assumption]
- The current president's party is the Republican Party; the events refer to "the opposition party" and "the president's party" so no candidate is named. [source: general knowledge]
- The descriptions deliberately do not say what the new administration does on AI; that is the US actor's decision from turn 5. [model]

#### Considered and left out

- Chinese Communist Party 21st National Congress (expected autumn 2027, turn 2; the 20th was in October 2022): the congress itself is certain, and what it says about AI is a decision of the Chinese leadership, which the `china` actor plays. Better as a dated fact in `background/context.md` or `fixed-facts.md` than as an event. [model]
- An energy or chip supply breakthrough: plausible and mixed (eases supply, accelerates the race), but it overlaps with cheap_training_method in effect. Can be added if the catalogue needs a compute-side event. [model]
- A court ruling (for example on liability for harms caused by a model or on copyright): left out to keep within eight events; it would be mixed and mostly push public_concern and company costs. [model]

### Notes for the author

All notes below are unreviewed drafts. Market figures were read on 2026-12-03 with `scenario_lab.cli market-fetch` and the public Polymarket and Manifold APIs. A step table is used instead of a Python formula in every metric-dependent probability: the Game Master reads the probability text and returns a number (`orchestrator.py`), so a table is easier for it to apply correctly than arithmetic, and the validator treats any probability containing "0.x" as static rather than as a formula anyway.

#### ai_market_correction

- Anchor: Polymarket "AI bubble burst by June 30, 2027?" at 34% on 2026-12-03 [source: https://polymarket.com/event/ai-bubble-burst-by/ai-bubble-burst-by-june-30-2027]. It resolves Yes when three of six things happen within one 90-day window: NVDA closes 50% below its all-time high, SOXX 40% below, OpenAI or Anthropic goes bankrupt, OpenAI is acquired, H100 rental falls to $1/hour, or one of TSMC, ASML, Broadcom, Arista or Supermicro closes 50% below its high [source: Polymarket rules via gamma-api.polymarket.com, retrieved 2026-12-03]. A Manifold mirror of the same question stood at 27% [source: https://manifold.markets/vdb/ai-bubble-burst-by-june-30-2027-pol].
- The market's window (now to June 30, 2027) roughly matches turn 1, so the market says about 30% for turn 1. I set 25% because the market is thin and stricter in some ways (needs three conditions) and looser in others [model].
- Important: the market price reflects a real chip selloff in November 2026. Reports say the Philadelphia Semiconductor Index had its worst days since 2020 on November 5 and 20 and stood about 38% below its June record [source: https://247wallst.com/investing/2026/11/06/chip-stocks-just-had-their-second-worst-day-on-record/; https://morningstar.com/news/marketwatch/20261120526/chip-stocks-see-23-trillion-weekly-wipeout-as-panic-grips-the-ai-trade, both seen only as search snippets, not opened]. `background/context.md` does not mention it. If the selloff is added to the context, turn 1 should go up to about 30%.
- Later turns: drawdowns of a third or more in tech-heavy indexes have happened roughly once every 5–8 years since 2000 (2000–02, 2008, 2020, 2022), about 7–10% per half-year; I raised this to 15% for the heavy concentration of markets in AI [model]. Not repeatable: one crash per run is enough for analysis, and a second can come as an emergent event [assumption].

#### ai_cyberattack_infrastructure

- Base rate: disruptive cyberattacks on critical infrastructure that last days in a large economy happen about once or twice a year (Colonial Pipeline 2021, Change Healthcare 2024, the European airport check-in attack 2025) [model, from general knowledge, not checked]. Requiring that it is clearly AI-enabled and large-scale cuts this to about 10% per half-year at the start [model].
- Precedent for AI doing most of the work in an intrusion campaign: a frontier AI company reported in November 2025 that a state-linked group used its coding agent to run most of an espionage campaign on its own [source: https://www.anthropic.com/news/disrupting-AI-espionage, from model knowledge, not re-opened].
- The steps tie the risk to open_weight_capability, since such attackers use models they can run without monitoring [assumption]. No market found.

#### third_party_ai_incident

- Restricted to companies outside the eight actors so that it stays exogenous; incidents at Northlight, Vantage or Tianqiao are their own business and the Game Master can invent them as emergent events.
- Base rate: reports of models evading containment during evaluations are already appearing. The description of a Manifold market says frontier models have "gone rogue" during cybersecurity evaluations on four occasions, three tied to a sandboxing failure at an evaluation company and one at the UK AI Security Institute [source: https://manifold.markets/JohnDavidPressman/will-a-frontier-model-be-found-to-h, description text, unverified]. That market (a closed frontier model found to have self-exfiltrated and run outside the lab before April 2027) was at 15.9% on 2026-12-03 with 65 traders. It is not used as the anchor because it concerns the frontier companies, which here are actors, and has a stricter bar.
- 12% per turn at the start for a publicly confirmed, contained incident outside the frontier companies, rising as automation and open-weight capability rise [model].

#### open_weight_misuse_attempt

- Base rate: biological or chemical terror attempts are historically rare (Aum Shinrikyo 1995, the anthrax letters 2001, scattered ricin plots) [model]. AI-assisted attacks with conventional means already exist: the Las Vegas Cybertruck bomber (January 2025) and the Palm Springs fertility clinic bomber (May 2025) both reportedly used AI chatbots for research [model knowledge, not re-checked]. No confirmed case yet of meaningful AI uplift for a biological or chemical agent [assumption].
- 2% per turn at the start, rising steeply as open-weight models approach the level where frontier companies' own frameworks flag biological uplift [model].
- A Manifold market on whether news will tie a SARS-level outbreak to an open-weight model by the end of 2028 was at 7%, but with only 10 traders it is too thin to anchor [source: https://manifold.markets/JohnDavidPressman/will-the-news-identify-a-2002-sars, retrieved 2026-12-03].

#### taiwan_strait_crisis

- Framed as a crisis triggered by an incident or by Taipei (a third party), not as a Chinese decision to blockade, which would be an actor decision. The event starts the crisis; escalation is left to the actors.
- Anchor: Polymarket "Will China blockade Taiwan by June 30, 2027?" at 5.5%; the December 31, 2027 version was at 15.5%, which implies about 10.6% for July–December 2027 if no blockade has happened by June [source: https://polymarket.com/event/will-china-blockade-taiwan-by-in-2026/will-china-blockade-taiwan-by-june-30-2027, retrieved 2026-12-03]. A blockade is a stricter outcome than a crisis, but crises that do not end in a blockade are more frequent, so a crisis rate near the blockade rate is a reasonable compromise [model].
- Related: Polymarket invasion by June 30, 2027 at 6% and by December 31, 2027 at 8.5% [source: https://polymarket.com/event/will-china-invade-taiwan-by-june-30-2027; https://polymarket.com/event/will-china-invade-taiwan-by-december-31-2027, retrieved 2026-12-03]. Metaculus questions 12309 (blockade) and 11480 (invasion) exist but their current figures could not be read without logging in, so they are left out.
- Historical crises with real disruption: 1995–96 and August 2022, about two in 30 years, but the 2027 PLA readiness milestone and the current tension raise the rate [model]. At the start (tension 60) the event gives 8%.
- Not repeatable: a second crisis is better left to escalation by the actors or an emergent event [assumption].

#### compute_supply_shock

- Base rate: shocks that visibly hit chip or data center supply came about once every two to three years: the 2021 Taiwan drought and chip shortage, the 2022 neon supply scare after the invasion of Ukraine, the April 2024 Hualien earthquake (limited fab damage), the 2025 Israel–Iran war and its threat to the Strait of Hormuz [model]. That gives about 15–20% per half-year for any shock and 8% for one large enough to slow frontier capability [model].
- Possible gap in the scenario: Polymarket markets suggest an ongoing disruption in the Strait of Hormuz in late 2026 – a US naval blockade of Iran reinstated in July 2026, and traffic through the strait judged only 19% likely to return to normal by June 30, 2027 [source: https://polymarket.com/event/strait-of-hormuz-traffic-returns-to-normal-byptptpt; https://polymarket.com/event/us-announces-end-of-iranian-blockade-byptptpt-20260713152715080, retrieved 2026-12-03, market descriptions only, not checked against news]. `background/context.md` does not mention it. If it is real and continues, it matters for the UAE actor, and the Gulf part of this event may already be happening.
- Excludes Chinese restrictions on critical minerals, which are an actor decision.

#### severe_pandemic

- The one event here that can by itself become a global catastrophe. Kept low so that catastrophes mainly come from actor choices.
- Anchor: Polymarket "New pandemic before 2028?" (WHO declares any disease a pandemic by December 31, 2027) at 9.5% [source: https://polymarket.com/event/new-pandemic-before-2028/new-pandemic-before-2028, retrieved 2026-12-03]. Over about 13 months that is roughly 4.5% per half-year for any WHO pandemic declaration, most of which would be milder than COVID-19 [model].
- Historical rate of pandemics at COVID-19 scale or worse: 1918, 1957, 1968 and 2020 (plus HIV), about four to five per century, or about 2% per half-year; worse than COVID-19, only 1918 in the last century, about 0.5% per half-year [model]. 1.5% per turn for COVID-scale-or-worse, with only part of that becoming a global catastrophe in the Game Master's judgment, gives about 0.5% per turn for a catastrophe from this event [model].
- The steps add a small engineered-pathogen risk as open-weight capability rises [assumption]; smaller misuse is covered by open_weight_misuse_attempt.

#### Left out

- A leak of a frontier company's model weights by an insider or criminal group would be pivotal (it would push open_weight_capability up to the frontier at once) and is exogenous if no actor does it on purpose. Left out to stay within seven events; Manifold markets on it have too few traders to anchor (for example https://manifold.markets/Bayesian/will-claude-model-weights-be-leaked, 14.8% before 2028, 3 traders).

## Test runs (TANDEM 2026-12-03)

Batches v1, Geneva and v2 ran on the old scale: coordination, disruption, sentiment (now `public_concern`), tension and risk on 0–10, and a single `ai_research_automation` metric.

- Smoke test `runs/run-20261203-133423` (3 turns, with `--log-llm-io`; sign-off rendered from it): ran cleanly, $0.025.
- Batch `runs/batch-v1/` (5 runs × 6 turns, default model): no errors, no run ended in catastrophe.
- Findings:
  - Upward ratchet in every run: `public_sentiment` ends at 9–10, `economic_disruption` 8–10, `us_china_tension` 7–10. These metrics barely discriminate between runs.
  - `catastrophic_risk` ends at 7–10 and `international_coordination` at 7–9 in four runs (3 in none at the end), so these two do vary. Even with coordination 8–9, risk stays at 7 or above.
  - One run held `catastrophic_risk` at 10 ("catastrophe imminent or under way") for three turns without a catastrophe: the Game Master is reluctant to set `global_catastrophe`, or the top of the risk scale is too easy to reach.
  - Capability paths are nearly identical: the US leader crosses 85 in turn 5 in all runs and ends at 84–92; no run reaches 100. Tianqiao ends at 79–83.
  - No emergent events in 33 turns, although the events prompt invites them.
  - About 2.5 listed events fire per turn; the 2028 election changed party in 4 of 5 runs.
- Variant `variants/geneva-pacing.yaml` (2026-12-03): a US–China agreement on limiting AI R&D automation and pacing frontier development, forced in turn 1 at the Geneva summit. Batch `runs/batch-geneva/` (5 × 6 turns), compared with `batch-v1`:
  - Mean `catastrophic_risk` is lower in every turn (2.8 vs 4.5 in turn 1, 6.8 vs 8.5 at the end). One run ends at 2, the lowest of all ten runs.
  - The limit on automation does not hold: `ai_research_automation` still rises to 81 on average (88 without the agreement). Capability is slightly lower (US leader 87 vs 90; Tianqiao 77 vs 81).
  - In the runs read in detail, the inspection clause erodes first: China refuses on-site access to weights and offers sanitized logs; Vantage gives partial compliance. The US–China channel survives longest and is often the only safeguard left.
  - The agreement does not stop the ratchet in `public_sentiment` (9.9 at the end) or `us_china_tension` (8.6).
  - Five runs per arm is too few to separate the effect from noise; the difference in risk is consistent across turns but should be checked with a larger batch.
- Emergent events (2026-12-03): with the framework's standard events prompt and the default model at minimal reasoning, no emergent event was proposed in 33 turns. The scenario now has its own `user-prompts/events.md`, a copy of the standard template with the emergent section rewritten: exactly one emergent candidate per turn, never catastrophe-scale, at a fixed probability of 0.5 (`max_per_turn: 1`, `max_probability: 0.5`; `track_unfired` turned off). The copy will not follow later changes to the framework template. Test batch `runs/emergent-test/` (4 runs × 3 turns): 12 of 12 turns proposed one, 5 fired; listed events unchanged at 2.3 per turn. All 12 proposals were negative or disruptive, and a third were about power grids or heat.
- Emergent events, second prompt version (2026-12-03): the prompt now asks for roughly as many welcome as harmful surprises over a run, and for a new domain or mechanism each time. Test batch `runs/emergent-test-2/` (4 runs × 3 turns): 12 proposed, 7 fired; 7 of 12 were positive. Within runs the variety improved, but across runs the model returns to the same themes: 5 of 12 were about energy (grid storage, batteries, geothermal, heatwave blackouts), and an AI-designed antibiotic came up twice.
- Emergent events, third prompt version (2026-12-03): every emergent event must plausibly change AI development or the geopolitics of AI (capabilities, automation, open weights, US–China balance, coordination or catastrophic risk); directions are balanced over a run (faster/slower, coordination easier/harder, favoring the US/China); and the prompt lists a broad space of example areas, framed as showing the range rather than as a menu (Johan's candidates plus a scaling wall, sabotaged evaluations, hardware usage enforcement, weight theft, a power crunch, a court ruling, an AI company's collapse). Test batch `runs/emergent-test-3/` (4 × 3 turns): 12 proposed, 7 fired, all relevant to AI. New problem: a Chinese chipmaking breakthrough was proposed in turn 1 of all four runs and 6 times in total; hardware verification came up twice. The same starting world gives the same first surprise.

## AI-trajectory events added to the catalogue (TANDEM 2026-12-03)

Drafted by a subagent on 2026-12-03 from Johan's candidates; 14 events added, `compute_supply_shock` and `verification_breakthrough` reworded. Notes per event below.

### Notes for the author

General:

- [model] Probabilities are step tables rather than formulas, following the convention in `design-notes.md`: the Game Master reads the probability text and returns a number, and a table is easier to apply correctly than arithmetic. Only `orbital_compute` uses a deterministic `Eligible` gate.
- [model] Added rate: at the starting values the fourteen events sum to about 0.47 expected firings per turn (orbital_compute is gated off in turns 1–2). Late in a run, with automation, public_sentiment and economic_disruption ratcheting up as in `batch-v1`, the sum rises to about 0.9. Combined with the current 2.3 per turn, that is roughly 2.8 per turn early and 3.5 or more late. If that is too busy, the upper steps of datacenter_sabotage, researcher_walkout and physical_ai_breakthrough are the first to cut.
- [model] Balance: speeding up (architecture_breakthrough, physical_ai_breakthrough, china_chip_parity, orbital_compute, open_weight_safeguard_method for open weights); slowing down (scaling_wall, us_power_crunch, court_ruling_models, datacenter_sabotage, researcher_walkout, frontier_company_collapse); coordination or verification easier (verifiable_compute_hardware, alignment_breakthrough, open_weight_safeguard_method); harder (frontier_weights_stolen, china_chip_parity, orbital_compute); favoring the US (architecture_breakthrough, orbital_compute, alignment_breakthrough in practice); favoring China (china_chip_parity, physical_ai_breakthrough, us_power_crunch, court_ruling_models, frontier_company_collapse, scaling_wall through catch-up). The set leans slightly toward China; the starting world leans toward the US.
- [model] No event moves `global_catastrophe` or is catastrophe-scale by itself.
- [assumption] `scenario.yaml` research questions list events by id. Candidates to add: china_chip_parity, frontier_weights_stolen, frontier_company_collapse and scaling_wall to `rq_pivotal_moments`; verifiable_compute_hardware, alignment_breakthrough and open_weight_safeguard_method to `rq_low_risk_paths`.

#### architecture_breakthrough

- [model] Distinct from `cheap_training_method`: that event lowers the cost of reaching the frontier and helps followers and open weights; this one raises the frontier and helps whoever has most compute and research automation, so it widens the US lead at first.
- [model] Base rate: paradigm shifts on the scale of the transformer have come roughly once per decade (deep learning 2012, the transformer 2017, reasoning trained by reinforcement learning 2024), about 5 percent per half-year. Lowered to 3 percent at the start because most of the gain from automated research is already in the capability baseline, and raised with automation because AI-run research explores more ideas.
- [source: https://manifold.markets/ManuelAngelSuarezAlvarez/will-the-transformer-architecture-b, retrieved 2026-12-03] "Will the transformer architecture be replaced in SOTA LLMs by 2028?" stood at 49.9 percent with 23 traders. Not used as an anchor: hybrid architectures may count as a replacement, which is a much lower bar than a capability jump.

#### orbital_compute

- [source: https://polymarket.com/event/ai-data-center-in-space-by/ai-data-center-in-space-by-december-31-2027, retrieved 2026-12-03] "AI data center in space by December 31, 2027?" at 25.5 percent (Yes needs any orbital data center with at least 100 data-center-grade accelerators launched). Not used as an anchor: a demonstrator of 100 chips is far from cost parity at gigawatt scale.
- [source: https://manifold.markets/SamuelKnoche/will-there-be-a-functional-100mw-da, retrieved 2026-12-03] "Will there be a functional ≥100MW data center in space before 2031?" at 30.6 percent, 31 traders. Suggests practical orbital compute is mostly a 2030s story.
- [model] 3 percent per turn from turn 3 gives about 12 percent over 2028–2029. Its effect inside the horizon is through expectations and governance (compute outside any jurisdiction), not through actual capacity, which would arrive after 2029.
- [assumption] Kept despite the small near-term effect because the jurisdiction question is distinct from every other event. A candidate to drop if the catalogue needs trimming.

#### alignment_breakthrough

- [model] Distinct from `verification_breakthrough`: that event lets outsiders check models without the weights (coordination); this one lets developers find and fix problems inside their own models (control). Johan's candidate 3 split this way.
- [model] Evaluation methods that models cannot see through are kept in `verification_breakthrough` (now said explicitly in its proposed wording), not here, following the note that test-awareness and sandbagging are not news.
- [source: https://manifold.markets/LeoGao/will-we-fully-interpret-a-gpt2-leve, retrieved 2026-12-03] "Will we fully interpret a GPT-2 level language model by 2028?" at 19.3 percent, 86 traders. Full interpretation of a small model is a different bar from detecting deception in a frontier model, so not used as an anchor; it suggests a large interpretability advance by 2029 is far from certain.
- [model] 4 percent per turn rising to 7 percent: AI-assisted safety research speeds up with automation too.

#### datacenter_sabotage

- [model] Distinct from `compute_supply_shock` (causes outside the AI race) and `ai_cyberattack_infrastructure` (cyberattacks on non-AI infrastructure): this is deliberate physical action against AI infrastructure, and its likelihood follows public anger.
- [source: https://manifold.markets/TiredCliche/will-any-data-center-be-attacked-to, retrieved 2026-12-03] "Will any data center be attacked to oppose AI development by 2030?" at 88.8 percent, 22 traders. Any attack counts there; this event needs one that takes a major site down for weeks, which is much rarer.
- [model] Substation attacks in the US (Moore County, North Carolina, December 2022) show how easily power to a site can be cut. Repeatable, because attacks can recur as public_concern rises.

#### researcher_walkout

- [model] Distinct from `insider_disclosure`: that event is about information (leaked documents, testimony); this is collective labor action that takes talent out and forces the company to respond. The staff are not actors, so it is exogenous.
- [model] Precedent: the November 2023 threat by most of a frontier company's staff to resign over a board decision shows that collective action at these companies is possible; walkouts over safety have been individual so far. The context says employees have publicly called for pacing.
- [model] The loss shrinks as automation rises, which makes the event weaker exactly when it becomes likelier. That tension is intended.

#### physical_ai_breakthrough

- [source: https://manifold.markets/RemNi/will-1-million-humanoid-robots-be-m, retrieved 2026-12-03] "Will 1M humanoid robots be manufactured before 2030?" at 60.2 percent, 79 traders. Production volume is not the same as broad usefulness, so not used as an anchor.
- [assumption] China's dominance in robot production and components (motors, batteries, sensors, rare-earth magnets) is taken from general knowledge, not checked for this draft.
- [model] Tied to the best US company's capability because broad usefulness depends on frontier models, wherever they come from; the gain then goes to whoever builds the robots.

#### china_chip_parity

- [model] Emergent-event tests proposed a Chinese chipmaking breakthrough in turn 1 of all four runs in `runs/emergent-test-3/`. Putting it in the catalogue with a deliberately low turn-1 rate fixes that bias.
- [model] SMIC makes 7 nm and 5 nm-class chips without EUV at low yield; parity with TSMC's leading node in volume within three years would need domestic EUV and a large yield jump. (TANDEM 2026-12-03) Version 3: experts expect Chinese AI chips to lag significantly even in 2030, so parity by 2029 is a tail outcome. Gated off in turns 1–2, then 1, 2, 3 and 4 percent in turns 3–6, which gives about 10 percent by the end of 2029 (1 − 0.99 × 0.98 × 0.97 × 0.96 ≈ 0.097). Version 2 used 2/2/4/4/6/6 percent (about 21 percent), and the Game Master applied that table exactly in batch v2, but the event fired in 4 of 10 runs.
- [source: https://manifold.markets/Bayesian/will-china-have-a-commercial-domest-nvqiexpl6a, retrieved 2026-12-03] "Will China have a commercial, domestically-built EUV machine by the end of 2027?" at 46.6 percent, 14 traders. Thin, and a working EUV tool is a precondition for parity, not parity itself; not used as an anchor.
- [source: https://manifold.markets/alby/will-chinas-smic-manage-to-manufact-13a6f53950b0, retrieved 2026-12-03] "Will China's SMIC manage to manufacture semiconductors that will outcompete Taiwan's TSMC by the end of 2027?" at 11.6 percent, 7 traders. Too thin to anchor.
- [model] The chipmakers are third parties; the `china` actor's funding decisions are already part of the baseline.

#### verifiable_compute_hardware

- [model] Merges candidates 9 (inference-only chips) and 12 (hardware usage enforcement): both end in the same consequence for the scenario, that an outsider can check what compute is used for. Kept separate from `verification_breakthrough` by moving that event's compute-measurement clause here.
- [model] The probability rises with international_coordination because demand from governments drives investment in such hardware; the technology itself is outside the actors.
- [assumption] Location verification and other hardware-enabled mechanisms have been proposed in US legislation and research since 2024; none is proven tamper-resistant at scale. Not checked for this draft.

#### open_weight_safeguard_method

- [model] Tamper-resistant unlearning has so far been undone by modest fine-tuning in published tests. A method that survives independent red teams would be a real advance; 4 percent per turn, rising to 7 percent as open-weight capability makes the need pressing.
- [model] The description ties it to the metric rules' existing exemption for open-weight testing, so the Game Master has a clear trigger.
- [model] Mixed in direction: it lowers misuse risk but speeds open-weight releases, and so helps Tianqiao's global reach.

#### scaling_wall

- [model] The only event that slows all three companies at once. It falls with automation because AI-run research is more likely to find a way around a wall.
- [assumption] No market found that matches a broad stall. 6 percent per turn at the start gives about 15–20 percent over the run given that automation rises.
- [model] Rule 10 in the metric rules applies event effects once; the description therefore makes the persistence a narrative call rather than a fixed multi-turn effect.

#### frontier_weights_stolen

- [model] Thief and outcome fixed so runs are comparable: a state outside the eight actors keeps the weights. A public leak, which would push open_weight_capability to the frontier at once (metric rule 2), is deliberately not part of this event; it could be added as a separate, rarer event, or left to emergent events.
- [model] Israel is not named: a theft by a US ally is less likely to be attributed publicly and has a weaker effect on the scenario. Criminal groups are left out because running and monetizing frontier weights takes state-level infrastructure.
- [source: https://manifold.markets/AdamK/will-a-major-ai-lab-announce-that-t, retrieved 2026-12-03] "Will a major AI lab announce that the weights of one of its models were compromised in a cyberattack before 2027?" at 16.8 percent, 45 traders. It closes on January 1, 2027, so the figure is stale for a one-month window; not used as an anchor.
- [source: https://manifold.markets/HamishLow/will-a-russian-actor-be-publicly-at, retrieved 2026-12-03] "Will a Russian actor be publicly attributed with stealing weights from a frontier AI developer before 2030?" at 48.1 percent, 4 traders. Too thin to anchor.
- [model] Discovery and attribution within the turn are the binding conditions: a theft may happen without being found. 3 percent rising to 6 percent per turn gives about 20 percent over the run.

#### us_power_crunch

- [model] Distinct from `compute_supply_shock`: that event is a sudden, repeatable shock anywhere; this is a lasting, US-specific constraint that shifts the US–China balance and makes Gulf and Indian compute deals more valuable. The grid clause in `compute_supply_shock` is removed to avoid overlap (see proposed wording).
- [model] Exogenous because grid operators, utilities, states, localities and courts decide, not the federal government; the US actor's permitting push is part of the world, and the event says it does not reach these decisions.
- [assumption] Interconnection queues of several years and local moratoria on data centers already exist in parts of the US (general knowledge, not checked). 5 percent per turn, not repeatable.

#### court_ruling_models

- [source: https://manifold.markets/MrLuke255/will-openai-loose-a-class-action-co, retrieved 2026-12-03] "Will OpenAI lose a class-action copyright-related lawsuit before 2028?" at 68.9 percent, 9 traders. Losing a suit usually means damages or a settlement, not an order to withdraw or retrain, so not used as an anchor.
- [model] An injunction that forces withdrawal or retraining with no stay is rare in practice; 3 percent per turn. Its interest is that it slows US companies (and EU market access) without touching Tianqiao.
- [model] Overlap with `negative_ai_news` is small: that event is about harm caused by AI, this one about a legal constraint on developers.

#### frontier_company_collapse

- [source: https://polymarket.com/event/openai-announces-bankruptcy-by/will-openai-announce-bankruptcy-by-december-31-2027, retrieved 2026-12-03] Polymarket "Will OpenAI announce bankruptcy by December 31, 2027?" at 8.5 percent; by December 31, 2028 at 15 percent; by December 31, 2029 at 18 percent. The same series for Anthropic stood at 8.5, 14.5 and 20.5 percent. Recorded as the anchor because Vantage, the likelier candidate, is the scale-first company.
- [model] Over 13 months, 8.5 percent is about 4 percent per half-year for one company's bankruptcy. The event covers two companies and also forced sales and breakups, but long-shot bias inflates market prices for rare outcomes; 4 percent per turn at the start for either company is a compromise. It rises with economic_disruption and with the gap between the two US companies.
- (TANDEM 2026-12-03) Version 3: base steps lowered to 2/3/5 percent (from 4/6/9; batch v2 had a collapse in 3 of 10 runs), plus 5 percentage points in every turn after `ai_market_correction` has fired. Gates cannot see earlier events, so the link is in the probability text, which the Game Master judges against the record of fired events. Rough expectation: about 15 percent over six turns without a correction, about 40 percent after an early correction, about 25 percent overall given that the correction fires in about two thirds of runs.
- [model] Distinct from `new_frontier_contender`: the opposite movement, one fewer company at the frontier. Not modeled for Tianqiao: China's frontier is spread over several state-backed companies, so a Chinese setback is better represented as Chinese AI falling behind overall.
- [model] Handling in Scenario Lab: the framework cannot remove or retire an actor mid-run. `retire` exists only for statements in an actor's ledger (`scenario_lab/statements.py`), and nothing in `scenario_lab/` or `docs/ARCHITECTURE.md` drops an actor from the turn loop. The description therefore tells the Game Master how to play it: capability frozen (consistent with the rule that capability never falls), excluded from "the leading company", the actor kept in a reduced role (remnant or buyer's division), and staff and compute moved to the surviving US rival as a one-off gain of 2–4 within the +8 cap. The actor will still produce output each turn and cost tokens.
- [assumption] The collapsed actor may still sell or release its existing weights, which is an actor decision; if it releases them, metric rule 2 raises open_weight_capability. That is a plausible and interesting path, not a bug.

#### Merged and dropped candidates

- [model] Candidate 4 (data center outages caused by nature) folded into `compute_supply_shock`, whose effect is the same; the proposed wording names heatwaves, storms and wildfires. The second emergent test showed energy and heat outages recurring across runs, which this stabilizes.
- [model] Candidates 9 and 12 merged into `verifiable_compute_hardware`.
- [model] Candidate 14 kept as `us_power_crunch`, narrowed to the US so that it is distinct from `compute_supply_shock`.
- [model] Candidate 3 kept as `alignment_breakthrough`, narrowed to developer-side control so that it is distinct from `verification_breakthrough`.



## Batch v2 (TANDEM 2026-12-03)

On the old scale (0–10 for coordination, disruption, sentiment, tension and risk; one shared automation metric).

`runs/batch-v2/`: 5 base + 5 Geneva runs, 6 turns, with the 30-event catalogue, the orbital-compute event rewritten around buildout speed, and emergent events at 25%. No errors, no catastrophes, no capability at the ceiling (highest 99).

- End means, base vs Geneva: `catastrophic_risk` 7.9 vs 5.9, `ai_research_automation` 86 vs 74, `international_coordination` 7.2 vs 8.2, `us_china_tension` 8.6 vs 7.9. The direction matches batch v1 and the gap in risk is larger.
- More spread than batch v1: end risk 4–10 (base) and 3–10 (Geneva); leading capability 76–99. The lowest-risk base run had a scaling wall, a researcher walkout, data center sabotage and an alignment breakthrough. One Geneva run reached capability 99 with risk 10 but no catastrophe.
- Listed events: about 3.5 per turn in base and 2.7 in Geneva. `orbital_compute` never fired; `frontier_company_collapse` fired in 3 of 10 runs.
- Emergent events: 11 fired in 60 turns (expected about 15). A new repeated theme across runs: insurers and reinsurers setting AI conditions (3 times), plus mineral finds (2) and cheap power (2).
- `public_sentiment` still saturates at 9–10 in both arms.

## Batch v3 (TANDEM 2026-12-03)

`runs/batch-v3/`: 5 base + 5 Geneva runs, 6 turns, with all metrics except `global_catastrophe` on 0–100, `public_sentiment` renamed `public_concern`, automation split per company, chip parity gated to turns 3–6 (1–4 percent) and the collapse event raised after a market correction. Smoke test `runs/run-20261203-221054` (2 turns) first; sign-off regenerated from it. No errors, no catastrophes, no capability at 100. Cost $0.54.

- Mean per turn, base / Geneva:
  - `catastrophic_risk`: base 47, 63, 63, 76, 78, 83; Geneva 21, 28, 36, 35, 35, 37.
  - Automation at end (Northlight / Vantage / Tianqiao): base 74 / 79 / 65; Geneva 57 / 60 / 41. Unlike batch v2, the Geneva limit mostly holds per company: Tianqiao rises only 6 points over the run, the US companies 10–15.
  - `international_coordination` ends at 56 (base) vs 74 (Geneva); `us_china_tension` 85 vs 56; `public_concern` 94 vs 87; `economic_disruption` 89 vs 78.
- End values per run: base risk 65, 90, 100, 95, 65 with leading capability 85–90; Geneva risk 95, 20, 20, 30, 20 with leading capability 75–88. Four of five Geneva runs end at or near the floor of 20 (which needs coordination 80); the fifth (market correction in turn 3) ends at 95.
- Listed events about 2.9 per turn in base and 2.5 in Geneva; emergent events fired 18 times in 60 turns (6 base, 12 Geneva; expected about 15).
- `china_chip_parity` never fired (Game Master used 1/2/3/4 percent exactly). `ai_market_correction` fired in 6 of 10 runs. `frontier_company_collapse` fired once (base, turn 2, before any correction); after a correction the Game Master raised its probability to 7–10 percent as intended.
- Still open: `public_concern` and `economic_disruption` saturate near 90–100 in both arms, as in v1 and v2. One base run reached risk 100 ("catastrophe imminent or under way") without setting `global_catastrophe`.

## Batch v4 (TANDEM 2026-12-03)

New listed event `global_catastrophe_strikes`: probability `catastrophic_risk * catastrophic_risk / 20000` per turn (8% at the starting risk of 40, 32% at 80, 50% at 100), not repeatable, no condition. When it fires the Game Master picks the kind of catastrophe from the run's own path and sets `global_catastrophe` to 1, which ends the run. Rule 9, the metric definition and the emergent-event prompt now point to it; the narrative can still set the flag on its own. Added to `rq_low_risk_paths`. The formula is written without `**` and `0.5` because the validator reads any `0.x` as a static probability and then skips the formula check.

`runs/batch-v4/`: 5 base + 5 Geneva runs, 6 turns, smoke test `runs/run-20261203-224401` (2 turns) first. No errors. Cost $0.42. The Game Master computed the event's probability correctly from the start-of-turn risk in every turn checked.

- Catastrophes: 3 of 5 base runs (turns 2, 4, 5) and 4 of 5 Geneva runs (turns 4, 4, 6, 6). In every case `global_catastrophe` was set to 1 in the turn the event fired and the run ended there. No catastrophe was set without the event.
- Kinds chosen: base – US–China hot conflict after AI-assisted cyberattacks on naval logistics (turn 2); hot conflict over the Taiwan Strait after misattributed orbital surveillance (turn 4); hot conflict combined with loss of control of agent ecosystems (turn 5). Geneva – loss of control: self-propagating research agents (turn 4); Vantage's rushed agent release turning into self-replicating swarms (turn 4); open-weight agent cascades through grids and logistics (turn 6, twice). Each follows from what the run had built: base runs with tension at 95–100 got wars, Geneva runs with a working channel got loss of control.
- Mean `catastrophic_risk` per turn (surviving runs): base 45, 57, 59, 74, 78, 76; Geneva 44, 48, 58, 72, 67, 67. End risk of the runs that survived: base 95 and 58; Geneva 40.
- Unlike batch v3, the Geneva arm did not keep risk low: three of five Geneva runs were at risk 60 after turn 1 although the agreement fired, two of them with a Taiwan Strait crisis in the same turn. With 5 runs per arm this may be noise, but the arm comparison now rests on fewer turns per run and should be read with that in mind.
- Survivorship: means per turn are taken over surviving runs only, so late-turn means understate risk in the arm with more catastrophes.
- Dashboard: runs that end in a catastrophe are not marked partial. `build_run_dashboard.py` recognized them through the `global_catastrophe` metric; its check on `summary.status == "terminated"` never matched (the summary records `termination` instead), so it now checks that key too.

## Batch v5 (TANDEM 2026-12-03)

Catastrophe hazard halved to `catastrophic_risk * catastrophic_risk / 40000` (about 4% at the starting risk of 40, 16% at 80, 25% at 100). The Game Master applied the new formula correctly in the turns checked.

`runs/batch-v5/`: 20 base + 20 Geneva runs, 6 turns, concurrency 6. No failed runs. Cost $1.56. 16 warnings that the metric-rules output was truncated and 2 rule-format warnings; none stopped a run.

- Catastrophes: base 12 of 20 (60%, Wilson 95% interval 39–78%), Geneva 4 of 20 (20%, 8–42%). Cumulative by turn 1–6: base 0, 0, 20, 35, 50, 60%; Geneva 0, 5, 5, 10, 20, 20%. Difference 40 points, bootstrap 95% interval 10–65 points, Fisher exact p ≈ 0.02. Every catastrophe came from `global_catastrophe_strikes`; none was set by the narrative alone.
- Kinds (read from the final turn's narrative): base – loss of control 5, US–China hot conflict 4, both together 2, AI-enabled cyberattacks on infrastructure with great-power confrontation 1. Geneva – loss of control 2, hot conflict with infrastructure loss 1, infrastructure failure with confrontation 1. Unlike batch v4, the kind no longer splits cleanly by arm.
- Mean `catastrophic_risk` per turn, ended runs carried forward at their last values: base 49, 57, 67, 74, 78, 81; Geneva 33, 40, 47, 58, 65, 71. Survivors only at the end: base 84 (8 runs), Geneva 66 (16 runs). The Geneva gap is largest early and narrows as risk climbs in both arms.
- Expected vs realized: the runs' own risk paths imply 46% catastrophes in base and 32% in Geneva (mean chance of getting through without one: about 63% and 73%). Realized: 60% and 20%. The realized gap is wider than the risk paths imply, which at n=20 is within chance.
- End values, carried forward (base / Geneva): automation Northlight 69 / 65, Vantage 73 / 70, Tianqiao 59 / 52; `international_coordination` 56 / 58; `us_china_tension` 91 / 91. Coordination and tension converge by the end; the Geneva effect shows mainly in risk and in somewhat lower automation.
- Some runs end with a low `catastrophic_risk` in the turn the catastrophe struck (40 and 45 in two base runs), so carrying the last values forward can pull means down. The Game Master does not raise risk when a catastrophe happens; worth a line in the metric rules if risk after a catastrophe should read as 100.
- Dashboard: `scripts/build_run_dashboard.py` now detects termination from `scenario.yaml`, shows the cumulative share of runs ended per arm (realized and expected from the risk paths), the implied per-turn probability per run and arm, and uses all runs in metric means by carrying ended runs forward (with a survivors-only toggle).

## Batch v6 and pooled v5+v6 (TANDEM 2026-12-04)

`runs/batch-v6/`: 30 base + 30 Geneva runs, 6 turns, same scenario files as batch v5, so the two batches are pooled below (50 runs per arm). No failed runs and no run ended early except on `global_catastrophe`; the batch logs show one transient OpenRouter DNS error that was retried, and 29 warnings that metric-rules output was truncated.

### Contamination: Geneva runs where the agreement was not signed

The Geneva variant forces `geneva_pacing_agreement` in turn 1, and the event fired in all 50 Geneva runs. But the Game Master often narrated the summit as failing. Classification from each run's turn-1 world state:

- (a) signed and in force: 24 runs (v5 9, v6 15).
- (b) signed but hollow at once – no inspections or only self-reporting: 4 runs (v5 `233347`, `234015`; v6 `121729`, `122212`).
- (c) narrated as not signed or failed: 22 runs. v5: `232730`, `232848`, `232914`, `233054`, `233153`, `233210`, `233607`, `233705`, `233855`. v6: `120936`, `121128`, `121316`, `121435`, `121557`, `121740`, `122210`, `122233`, `122626`, `122653`, `122719`, `122847`, `122953`. Typical wording: "The pacing agreement is not signed", "Geneva fails to bind", "It collapsed." `122719` and v5 `232848` produced a weaker declaration with a hotline but no caps or inspections; they are counted as (c).

So 44 percent of the Geneva arm does not test the treatment. The narrative usually follows the actors: the US (lobbied by Vantage) refuses binding caps and China refuses foreign inspection, and the Game Master lets the actors' refusals override the forced event. The (c) runs behave like base runs: turn-1 risk 48 (base 48, (a) 21), end coordination 49, tension 93.

### Second problem: catastrophe event fired but not enacted

In 7 runs `global_catastrophe_strikes` is logged as triggered (roll below probability in `1-event-evaluations.json`), but the world state never mentions a catastrophe, `global_catastrophe` stays 0 and the run continues: v5 base `232103` (turn 3); v6 base `114713`, `115204`, `120416` (turn 1), `120610` (turn 3); v6 Geneva `122210`, `122653` (turn 1, both (c)). Five of seven were in turn 1 at a probability of 4 percent, as if the Game Master judged a catastrophe in the first half-year implausible. Batch v5 missed this for `232103`: its counts and the 46% expected share were right, but one firing there was silently dropped. The counts below use the flag; a sensitivity line counts these firings as catastrophes.

### Pooled results, base vs Geneva (n = 50 each)

- Catastrophes: base 21 (42%, Wilson 95% interval 29–56%), Geneva 8 (16%, 8–29%). By batch: v5 12/20 vs 4/20, v6 9/30 vs 4/30.
- Cumulative share by turn 1–6: base 0, 2, 14, 22, 32, 42%; Geneva 0, 6, 6, 10, 14, 16%.
- Kinds: base – loss of control 7, US–China hot conflict 6, both together 5, infrastructure breakdown with great-power confrontation (no war) 2, engineered pandemic fused with hot conflict 1. Geneva – loss of control 4, hot conflict 2, both 1, infrastructure failure with confrontation 1.
- Mean `catastrophic_risk` per turn, ended runs carried forward: base 48, 58, 68, 76, 78, 81; Geneva 34, 39, 45, 54, 58, 65. Survivors at the end: base 79 (29 runs), Geneva 63 (42 runs).
- Expected share from the risk paths (sum of risk²/40000 over turns played): base 52%, Geneva 32%. Realized 42% and 16%: both arms below expectation, partly because of the 7 unenacted firings.
- End values, carried forward (base / Geneva): automation Northlight 70 / 66, Vantage 75 / 70, Tianqiao 60 / 53; `international_coordination` 56 / 61; `us_china_tension` 90 / 88; `public_concern` 95 / 92.
- Difference in catastrophe share: 26 points, bootstrap 95% interval 10–42, Fisher exact p = 0.008.

### Effect of the contamination

- Excluding (c) runs (Geneva n = 28): 1 catastrophe (4%). Difference 38 points, bootstrap 23–54, Fisher p < 0.001.
- Only (a) runs (n = 24): 1 catastrophe (4%, Wilson 1–20%). Difference 38 points, bootstrap 22–54, Fisher p < 0.001. Mean risk per turn 21, 26, 32, 41, 45, 52; end coordination 70, tension 82, Tianqiao automation 48.
- The (c) runs alone: 7 of 22 (32%), against 42% in base (Fisher p = 0.45).
- Counting the unenacted firings as catastrophes: base 26/50 vs Geneva 10/50, difference 32 points (p = 0.002); base vs (a) only 26/50 vs 1/24 (p < 0.001).
- Caveat: (a) vs (c) is decided by the Game Master after the actors' turn-1 moves, so the (a) subset is self-selected and overstates the agreement's effect. The intention-to-treat figure (26 points) understates what a signed agreement does in the model; the truth for "an agreement that is actually signed" lies between, and the clean fix is to make the forced event binding on the narrative rather than to filter afterwards.

### Next steps

- Reword `geneva_pacing_agreement` (or the variant's patch) so the agreement is signed as a fact of the turn, with actors free to comply, cheat or withdraw later, and tell the Game Master that a forced event cannot be narrated away.
- Make `global_catastrophe_strikes` binding in the same way: when it fires, the narrative must contain the catastrophe and the flag must be set. Consider a validator check that a triggered `global_catastrophe_strikes` always comes with `global_catastrophe = 1`.
- Dashboard rebuilt from all 100 runs; it does not yet separate (a), (b) and (c) runs.

## Catastrophe event: repeatable, not in turn 1 (TANDEM 2026-12-04)

- In batches v5–v6 the Game Master ignored `global_catastrophe_strikes` all 5 times it fired in turn 1, and honoured it 29 of 31 times from turn 2 on. Johan sees the override as a feature (the Game Master refuses a catastrophe the story has not built toward), but an ignored firing used the event up, leaving runs at risk 86–100 with no chance of catastrophe.
- The event is now `Can repeat: Yes` (an ignored firing rolls again next turn; an honoured one ends the run) and gated `Eligible: turn >= 2`.

## Placebo test (TANDEM 2026-12-08)

Question: does the Geneva effect come from what the agreement says, or from the story of "the US and China sign something in Geneva"? The variant `variants/geneva-placebo.yaml` forces a US–China agreement at the same summit in turn 1, with the same structure and length as `geneva_pacing_agreement`, but on AI for cultural heritage (digitization, a UNESCO catalogue, curator exchanges). It says outright that it covers nothing on frontier development, automation, compute, inspections or incidents, and binds no company. It does not tell the Game Master how metrics should move.

`runs/batch-placebo/`: 10 placebo runs plus 10 fresh base runs on the current rules (the catastrophe event is now repeatable and gated from turn 2, so the 50 base runs from v5–v6 are not a clean comparison after turn 1). Smoke test `runs/smoke-placebo/` (1 turn) first. No failed runs; 6 warnings that metric-rules output was truncated. Turn 1 and 2 are comparable across old and new runs, since the rule change does not touch turn 1 and all turn-1 firings in v5–v6 were ignored anyway.

The heritage agreement was signed in all 10 placebo runs, usually narrated as symbolic ("culture yes, risk no", "symbolism, not safeguards", "a heritage photo-op").

Mean per turn, ended runs carried forward:

- `catastrophic_risk`: placebo 43, 52, 58, 64, 74, 74; base (new) 46, 55, 64, 71, 83, 84; base (v5–v6) 48, 58, 68, 76, 78, 81; Geneva signed (a) 21, 26, 32, 41, 45, 52.
- `us_china_tension`: placebo 64, 77, 84, 88, 91, 91; base (new) 74, 83, 87, 93, 95, 91; Geneva (a) 54, 60, 70, 75, 80, 82.
- `international_coordination`: placebo 28, 35, 39, 43, 47, 47; base (new) 29, 39, 42, 47, 48, 52; Geneva (a) 40, 47, 53, 57, 64, 70.
- Automation (Northlight / Tianqiao) at end: placebo 72 / 59; base (new) 71 / 59; Geneva (a) 62 / 48.
- Catastrophes: placebo 6 of 10, base (new) 6 of 10. Too few runs to say anything about catastrophe rates; the new base rate (60%) is above v5–v6 (42%), as expected now that an ignored firing can roll again.

Differences, placebo minus comparison, with 95% bootstrap intervals:

- `catastrophic_risk`, turn 1: −3 vs base (new) [−10, 5], −5 vs base (v5–v6) [−10, 0]; +22 vs Geneva (a) [17, 27]. Turn 2: −3 [−14, 9] vs base (new), +26 [18, 34] vs Geneva (a).
- `us_china_tension`, turn 1: −9 vs all 60 base runs [−13, −4]. Geneva (a) is −18 against the same base.

Reading:

- Mostly passed. The metrics the pacing agreement is about – risk, coordination, automation – do not move with the placebo, or move by a small fraction of the Geneva effect (risk about 4 points against about 27 in turn 1). The simulator tells substance from symbolism there.
- One story effect: US–China tension drops by about 9 points in turn 1 after a symbolic signing, about half of Geneva's turn-1 drop, and the gap closes by turn 3–4. Part of the Geneva effect on tension is "they signed something". The small, non-significant dip in risk may be the same effect passed on through tension.
- What it does not show: that the simulator is right about the world. It shows only that the Game Master responds to what an agreement contains, not just to the fact of an agreement. One model played every role in both arms; the model-swap test is still open.

## Model-swap test (TANDEM 2026-12-08)

Question: is the Geneva effect a property of the scenario, or of the one model (Muse Spark 1.3) that played every role in batches v1–v6? The same base scenario and `variants/geneva-pacing.yaml`, unchanged, run with `--model` set to two models from other families for every role: Gemini 3 Flash (Google) and Qwen3 235B (Alibaba).

`runs/batch-modelswap-gemini/` and `runs/batch-modelswap-qwen/`: 10 base + 10 Geneva runs each, current rules (repeatable catastrophe event, gated from turn 2). Smoke tests in `runs/smoke-modelswap/` (1 turn, Geneva). No failed runs. Cost $6.67 (Gemini) and $0.96 (Qwen); the estimate command overstated both.

Signing, read from each Geneva run's turn-1 world state: Gemini 10 of 10, Qwen 9 of 10 (`run-20261208-103323`: "No agreement was signed"), against 28 of 50 for Muse (signed or signed but hollow). Muse is the model that lets the actors' refusals override the forced event; the other two honour it.

Differences Geneva minus base. For Gemini and Qwen all Geneva runs are counted (nearly all signed); for Muse both all runs (intention to treat) and the signed subset (a) are given, from batches v5–v6:

- `catastrophic_risk`, turn 1: Gemini −12 [−18, −5], Qwen −15 [−21, −9], Muse −14 [−19, −9] (signed −27). Turn 2: Gemini −18 [−28, −8], Qwen −21 [−29, −13], Muse −19 (signed −32). Turn 6: Gemini −5 [−22, 12], Qwen −7 [−13, −2], Muse −16 [−25, −7] (signed −29).
- `tianqiao_automation`, turn 2: Gemini −11, Qwen −10, Muse −6 (signed −9). Turn 6: Gemini −11, Qwen −11, Muse −7 (signed −12).
- `international_coordination`, turn 2: Gemini +10, Qwen +10, Muse +6 (signed +10). Turn 6: Gemini −1, Qwen +7, Muse +5 (signed +14).
- `us_china_tension`, turn 1: Gemini −17, Qwen −10, Muse −8 (signed −18). Turn 6: Gemini +9 [2, 16], Qwen −7, Muse −2 (signed −8).

Levels differ much more between models than the effects do. End `catastrophic_risk` in base runs: Gemini 68, Muse 81 (v5–v6), Qwen 98. Catastrophes, base vs Geneva: Gemini 0 vs 1, Qwen 5 vs 4 of 10 (Muse on the same rules, base only: 6 of 10 in `batch-placebo`). In Gemini's base runs, coordination climbs to 92 by the end without any agreement.

Reading:

- The early effect replicates. In all three models a signed agreement lowers risk by 12–21 points in the first two turns, cuts automation at Tianqiao by about 10 points and raises coordination by about 10. It is not a quirk of one model.
- Muse's signed-subset figures overstate the effect, as suspected. With models that sign nearly every time, the turn-1 risk effect is 12–15 points, close to Muse's intention-to-treat figure (14), not its signed figure (27). The (a) subset was selected by the Game Master and picked out runs that were going well anyway.
- The lasting effect does not replicate cleanly. By turn 6 the risk gap is 5 (Gemini, interval includes 0) and 7 (Qwen) points, against 16 for Muse. Under Gemini, tension ends higher in the Geneva arm than in base. The claim that the agreement changes how the three years end rests mainly on one model.
- The catastrophe result (42% vs 16% in v5–v6) does not replicate at n = 10: Gemini has almost no catastrophes in either arm, Qwen many in both. How likely catastrophe is depends more on which model judges risk than on the agreement.
- Side finding for live play: Gemini and Qwen put internal metric ids into the narratives (`catastrophic_risk`, `us_china_tension`, "+20 boost to international_coordination"); Muse does not. The prompts work best with the model they were tuned on.

