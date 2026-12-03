# Prompt sign-off

Generated from `run-20261203-221054`. These documents exist because a scenario file that never reaches a prompt changes nothing, and nothing else in the pipeline will tell you which ones those are.

Read them once when the scenario is built, and again after any change to the templates, the scenario's prompt overrides, or the background files. Sign off by saying so in the scenario's design notes, with the date.

## Documents

- [actor-turn-1](actor-turn-1.md) – `sign-off/actor-turn-1.md`
- [actor-turn-2](actor-turn-2.md) – `sign-off/actor-turn-2.md`
- [game-master-turn-2](game-master-turn-2.md) – `sign-off/game-master-turn-2.md`
- [events-turn-2](events-turn-2.md) – `sign-off/events-turn-2.md`

## Fixed background (turn 2 onward)

From turn 2, every prompt carries `background/fixed-facts.md` as fixed background that outranks the narrative. Check that each line must hold for the whole run, and that nothing describes the starting situation:

```markdown
- The scenario starts in January 2027. Each turn is six months.
- Northlight and Vantage are US frontier AI companies; Tianqiao is a Chinese frontier AI company. Other companies exist but are not at the frontier.
- Northlight, Vantage and Tianqiao are fictional; the governments and institutions are real.
```

## Source coverage

Every heading in the scenario's background and definition files, and whether the text under it reached any of the prompts above. A **NO** is not automatically wrong, and there are three ordinary reasons for one. The heading may be documentation rather than instruction. Its content may reach the model through a different channel – an event's prose section is design rationale, while the operative text is the per-event `Condition:` and `Probability:` fields the events prompt renders from. Or it may belong to a mechanism that only becomes live in a later turn than the two sampled here, which these documents cannot show and whose absence proves nothing. What a **NO** must never be is unexamined: the failure this whole exercise exists to catch looks exactly like one of the three benign cases until you check.

| source file | heading | in a prompt |
|---|---|---|
| `background/actors/china.md` | Short description | yes |
| `background/actors/china.md` | Long description | **NO** |
| `background/actors/china.md` | Statements | **NO** |
| `background/actors/china.md` | Behavioral traits | **NO** |
| `background/actors/eu.md` | Short description | yes |
| `background/actors/eu.md` | Long description | **NO** |
| `background/actors/eu.md` | Statements | **NO** |
| `background/actors/eu.md` | Behavioral traits | **NO** |
| `background/actors/india.md` | Short description | yes |
| `background/actors/india.md` | Long description | **NO** |
| `background/actors/india.md` | Statements | **NO** |
| `background/actors/india.md` | Behavioral traits | **NO** |
| `background/actors/northlight.md` | Short description | yes |
| `background/actors/northlight.md` | Long description | **NO** |
| `background/actors/northlight.md` | Statements | **NO** |
| `background/actors/northlight.md` | Behavioral traits | **NO** |
| `background/actors/tianqiao.md` | Short description | yes |
| `background/actors/tianqiao.md` | Long description | **NO** |
| `background/actors/tianqiao.md` | Statements | **NO** |
| `background/actors/tianqiao.md` | Behavioral traits | **NO** |
| `background/actors/uae.md` | Short description | yes |
| `background/actors/uae.md` | Long description | yes |
| `background/actors/uae.md` | Statements | yes |
| `background/actors/uae.md` | Behavioral traits | yes |
| `background/actors/us-government.md` | Short description | yes |
| `background/actors/us-government.md` | Long description | yes |
| `background/actors/us-government.md` | Statements | yes |
| `background/actors/us-government.md` | Behavioral traits | yes |
| `background/actors/vantage.md` | Short description | yes |
| `background/actors/vantage.md` | Long description | **NO** |
| `background/actors/vantage.md` | Statements | **NO** |
| `background/actors/vantage.md` | Behavioral traits | **NO** |
| `background/context.md` | AI capabilities | yes |
| `background/context.md` | The frontier AI companies | yes |
| `background/context.md` | Governments and governance | yes |
| `background/context.md` | Economy and public | yes |
| `background/fixed-facts.md` | (top of file) | yes |
| `events.md` | Positive AI News | yes |
| `events.md` | Breakthrough in Verifying What AI Systems Do | yes |
| `events.md` | Independent Yardstick for AI Research Automation | yes |
| `events.md` | Much Cheaper Way to Train Frontier AI | yes |
| `events.md` | Insider Disclosure at a Frontier AI Company | yes |
| `events.md` | New Frontier Contender Outside the US and China | yes |
| `events.md` | UN Scientific Panel Annual Report | **NO** |
| `events.md` | US Presidential Election: White House Changes Party | yes |
| `events.md` | US Presidential Election: President's Party Holds the White House | yes |
| `events.md` | Negative AI News | yes |
| `events.md` | Sharp AI Market Correction | yes |
| `events.md` | AI-Enabled Cyberattack on Critical Infrastructure | yes |
| `events.md` | AI Warning Incident Outside the Frontier Companies | yes |
| `events.md` | Mass-Casualty Misuse Attempt with an Open-Weight Model | yes |
| `events.md` | Taiwan Strait Crisis | **NO** |
| `events.md` | Chip or Data Center Supply Shock | yes |
| `events.md` | New AI Architecture on the Scale of the Transformer | yes |
| `events.md` | Orbital Data Centers Become Practical | **NO** |
| `events.md` | Breakthrough in Reading and Correcting AI Goals | yes |
| `events.md` | Attack on AI Data Centers | yes |
| `events.md` | Researchers Walk Out over the Pace of AI | yes |
| `events.md` | Robots Become Broadly Useful | yes |
| `events.md` | Chinese AI Chips Approach Parity | **NO** |
| `events.md` | Chips That Can Prove What They Are Used For | yes |
| `events.md` | Reliable Removal of Dangerous Capabilities from Open Models | yes |
| `events.md` | Progress Hits an Unexpected Wall | yes |
| `events.md` | Frontier Model Weights Stolen by a Third State | yes |
| `events.md` | Power and Permitting Crunch Halts US Data Center Construction | yes |
| `events.md` | Court Orders Frontier Models Withdrawn or Retrained | yes |
| `events.md` | Collapse of a US Frontier AI Company | yes |
| `metric-rules.md` | Metric Rules v2 | **NO** |
| `metric-rules.md` | Rules | yes |
| `metric-rules.md` | Cross-cutting | yes |
| `metrics.md` | Metrics | **NO** |
| `metrics.md` | northlight_capability | yes |
| `metrics.md` | vantage_capability | yes |
| `metrics.md` | tianqiao_capability | yes |
| `metrics.md` | open_weight_capability | yes |
| `metrics.md` | northlight_automation | yes |
| `metrics.md` | vantage_automation | yes |
| `metrics.md` | tianqiao_automation | yes |
| `metrics.md` | international_coordination | yes |
| `metrics.md` | economic_disruption | yes |
| `metrics.md` | public_concern | yes |
| `metrics.md` | us_china_tension | yes |
| `metrics.md` | catastrophic_risk | yes |
| `metrics.md` | global_catastrophe | yes |
| `research-question.md` | Research Question (TANDEM 2026-12-03) | **NO** |
| `research-question.md` | Why These Questions | **NO** |
| `research-question.md` | Outcome Measures | **NO** |
| `research-question.md` | Frame | **NO** |
| `research-question.md` | Criteria Check | **NO** |
| `research-question.md` | Out of Scope | **NO** |
