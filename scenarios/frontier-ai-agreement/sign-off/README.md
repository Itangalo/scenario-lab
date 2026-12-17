# Prompt sign-off

Generated from `run-20261217-084655`. These documents exist because a scenario file that never reaches a prompt changes nothing, and nothing else in the pipeline will tell you which ones those are.

Read them once when the scenario is built, and again after any change to the templates, the scenario's prompt overrides, or the background files. Sign off by saying so in the scenario's design notes, with the date.

## Documents

- [1-session-1-china](1-session-1-china.md) – `sign-off/1-session-1-china.md`
- [2-session-1-us-government](2-session-1-us-government.md) – `sign-off/2-session-1-us-government.md`
- [3-session-1-middle-powers](3-session-1-middle-powers.md) – `sign-off/3-session-1-middle-powers.md`
- [4-session-2-private-notes-china](4-session-2-private-notes-china.md) – `sign-off/4-session-2-private-notes-china.md`
- [5-session-2-china](5-session-2-china.md) – `sign-off/5-session-2-china.md`
- [6-final-reading-session-5-china](6-final-reading-session-5-china.md) – `sign-off/6-final-reading-session-5-china.md`
- [7-game-master-session-4](7-game-master-session-4.md) – `sign-off/7-game-master-session-4.md`
- [8-summary-session-2](8-summary-session-2.md) – `sign-off/8-summary-session-2.md`
- [9-events-session-2](9-events-session-2.md) – `sign-off/9-events-session-2.md`

## Fixed background (turn 2 onward)

From turn 2, every prompt carries `background/fixed-facts.md` as fixed background that outranks the narrative. Check that each line must hold for the whole run, and that nothing describes the starting situation:

```markdown
- The talks are between three parties: the United States, China and the middle-power group. Only these three can sign.
- The talks run for at most 12 sessions. Clauses can be proposed in sessions 1 to 10. In session 11, the parties can only accept or reject clauses that are in the register, or sign if it is a final reading. Session 12 is held only if topics A to E are all agreed when the eleventh ends. The text is then locked, and the parties can only sign or decline. A session has no fixed length measured in time.
- The treaty consists of the agreed clauses, word for word. Nothing else is part of it.
- The middle-power group negotiates as one party. It includes the UK, EU, Canada, Japan and South Korea.
```

## Source coverage

Every heading in the scenario's background and definition files, and whether the text under it reached any of the prompts above. A **NO** is not automatically wrong, and there are three ordinary reasons for one. The heading may be documentation rather than instruction. Its content may reach the model through a different channel – an event's prose section is design rationale, while the operative text is the per-event `Condition:` and `Probability:` fields the events prompt renders from. Or it may belong to a mechanism that only becomes live in a later turn than the two sampled here, which these documents cannot show and whose absence proves nothing. What a **NO** must never be is unexamined: the failure this whole exercise exists to catch looks exactly like one of the three benign cases until you check.

| source file | heading | in a prompt |
|---|---|---|
| `background/actors/china.md` | Short description | yes |
| `background/actors/china.md` | Long description | yes |
| `background/actors/china.md` | Statements | yes |
| `background/actors/china.md` | Behavioral traits | yes |
| `background/actors/middle-powers.md` | Short description | yes |
| `background/actors/middle-powers.md` | Long description | yes |
| `background/actors/middle-powers.md` | Statements | yes |
| `background/actors/middle-powers.md` | Behavioral traits | yes |
| `background/actors/us-government.md` | Short description | yes |
| `background/actors/us-government.md` | Long description | yes |
| `background/actors/us-government.md` | Statements | yes |
| `background/actors/us-government.md` | Behavioral traits | yes |
| `background/context.md` | (top of file) | yes |
| `background/fixed-facts.md` | (top of file) | yes |
| `metric-rules.md` | Rules | yes |
| `metric-rules.md` | The list of missing references | yes |
| `metrics.md` | signed_us | yes |
| `metrics.md` | signed_china | yes |
| `metrics.md` | signed_middle_powers | yes |
| `metrics.md` | talks_open | yes |
| `metrics.md` | strength_a | yes |
| `metrics.md` | strength_b | yes |
| `metrics.md` | strength_c | yes |
| `metrics.md` | strength_d | yes |
| `metrics.md` | strength_e | yes |
| `metrics.md` | strength_f | yes |
| `metrics.md` | strength_g | yes |
| `metrics.md` | unresolved_references | yes |
| `research-question.md` | Research Question (TANDEM 2026-12-16) | **NO** |
| `research-question.md` | Sub-questions | **NO** |
| `research-question.md` | Frame | **NO** |
| `research-question.md` | Weak spots | **NO** |
| `research-question.md` | Out of scope | **NO** |
| `research-question.md` | Approved | **NO** |
