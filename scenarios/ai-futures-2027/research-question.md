# Research Question (TANDEM 2026-12-03)

Two questions, agreed with Johan in principle on 2026-12-03; wording not yet approved.

1. `rq_pivotal_moments`: Which events and actor decisions most change how the rest of a run unfolds, and in which direction?
2. `rq_low_risk_paths`: Which events and actor decisions lead to outcomes with low risk of global catastrophe by the end of 2029?

## Why These Questions

A demo for Leah (AI Safety Connect) of what many runs of one scenario can show. The scenario mimics the world in early 2027 and has no built-in direction; outcomes emerge and the batch is analyzed for what drives them. Both questions ask what drives outcomes rather than which outcomes occur, which is what a batch of runs is good at showing. Afterwards, the outcomes can also be compared with the three worlds in AISC's theory of change.

"Events and actor decisions" is deliberate: many pivotal moments are choices by actors (an export ban, a pause, an open-weight release), not external events from `events.md`.

## Outcome Measures

- `catastrophic_risk` (0–100, judged by the Game Master each turn): the risk of a global catastrophe within the next few years, given the state of the world. It measures danger, not public worry, and can be high while nothing visible has happened.
- `global_catastrophe` (0 or 1): set when a global catastrophe has happened. A value of 1 ends the run.
- A global catastrophe is an event the world would need several years to recover from: a major loss of control over AI systems, a hot conflict between superpowers, an extreme and unchecked concentration of power, an engineered pandemic or something of that scale. A pandemic on the scale of COVID-19 is a borderline case.
- Together they separate runs that ended with low risk from runs that were merely lucky.

## Frame

- Start: 2027-01, mirroring the current situation
- Time scale: 6 months per turn
- Horizon: 3 years, 6 turns, or earlier if a global catastrophe ends the run
- Actors: `us-government`, `china`, `eu`, `india`, `uae`, `northlight`, `vantage`, `tianqiao` (see the actor files)
- Metrics: one capability level per company plus the best open-weight capability, the share of AI research done by AI at each of the three companies, international coordination, economic disruption, public concern, US–China tension, catastrophic risk, global catastrophe. All on 0–100 except global catastrophe (0 or 1)
- Turning points to model as events: not yet drafted

## Criteria Check

- Simulable: pass – runs can end in coordination, rivalry or catastrophe.
- Bounded in time: pass – 2027 to 2029.
- Paced: pass – half-year steps fit model releases, budget cycles and summits.
- Populated: weak – eight actors is more than the recommended 3–6. Accepted because the demo should mimic a crowded world; cost and coherence need checking in the smoke test.
- Measurable: weak – thirteen metrics, and the key one (`catastrophic_risk`) rests on the Game Master's judgment. Accepted; its reference points and rules need particular care.
- Genuinely uncertain: pass.
- Open, not leading: pass – neither question presumes which events or decisions matter.

## Out of Scope

- Whether specific technical milestones are achievable; capability growth is modeled, not argued.
- Military use of AI, beyond its effect on US–China tension and catastrophic risk.
- Domestic politics in detail.

## Approved

Not yet.

