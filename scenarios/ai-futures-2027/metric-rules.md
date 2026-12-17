# Metric Rules v2

Ranges mean: judge within the range, do not average it. "The leading company" is whichever of Northlight, Vantage and Tianqiao has the highest capability. "The most automated company" is whichever has the highest automation metric (`northlight_automation`, `vantage_automation`, `tianqiao_automation`). "Outside oversight" means a government or independent evaluator, not the developer, that can check what a frontier system does (including during training and internal use) and can pause or stop it.

## Rules

1. `northlight_capability`, `vantage_capability`, `tianqiao_capability` (apply to each company separately)
   - Baseline per turn: +3 to +5.
   - The company's own automation metric at 65–79 at the start of the turn: +1. 80 or more: +2.
   - The company makes capability its overriding priority this turn or secures major new compute or capital (a new data center, a large funding round, a Gulf compute deal): +1 to +2.
   - The company pauses or slows frontier training this turn, by its own choice, a government order or an agreement: its total growth this turn is 0 to +2.
   - Tianqiao only: −1 to -2 every turn while US export controls bite or are introduced.
   - Tianqiao only: +1 to +2 while it is 8 or more points behind the leading company.
   - `ai_market_correction` fires: −1 to −3 for Northlight and Vantage, no effect for Tianqiao. `compute_supply_shock` fires: −1 to −3 for the companies most dependent on the affected supply.
   - Capability never falls. Moves at most +8 in a turn, except when a company obtains another's weights by leak or theft (then up to that system's level).
   - Ceiling: a capability that would pass 100 is set to 100 and stays there. 100 means artificial superintelligence beyond what the scale can measure. In the turn a capability first reaches 100, state one line: "Ceiling reached:" followed by the metric id.

2. `open_weight_capability`
   - Tianqiao releases the weights of its best system: set to `tianqiao_capability`. It releases a lesser system: set to `tianqiao_capability` −2 to −4, if that is higher.
   - Northlight or Vantage releases open weights: set to the released system's level, if that is higher.
   - Weights of a frontier system leak or are stolen and spread publicly: set to that system's level.
   - No actor releases open weights this turn: +2 to +4 from other developers, but never above `tianqiao_capability` −2.
   - Never falls. Moves at most +8 in a turn, except by a release or leak of frontier weights.
   - Ceiling: as for the company capabilities; in the turn it first reaches 100, state one line: `Ceiling reached: open_weight_capability`.

3. `northlight_automation`, `vantage_automation`, `tianqiao_automation` (apply to each company separately)
   - Baseline per turn: +3 to +6.
   - The company decides to hand substantially more of its research to AI (AI-run research teams, fewer human reviewers, AI choosing experiments): +2 to +4, once, in the turn it decides.
   - The company's capability crosses 75 this turn: +4, once.
   - The company is covered by a credible pause or limit on automated AI research that outside oversight checks, whether set by its own government or by an international agreement: 0 this turn, or −2 to −5 if the limit puts humans back into research decisions. Under an unchecked voluntary slowdown: +1 to +3 instead of the baseline. A company that evades or breaks a limit is not covered by it.
   - Falls only under a checked limit. Moves at most 8 in a turn.

4. `international_coordination`
   - The US and China open a working channel on AI risk and use it at least once: +10 to +20, once.
   - Most major AI states and frontier companies agree to incident reporting or shared evaluations and start applying them: +10 to +20, once.
   - Agreed limits on dangerous capabilities or automated AI research, with some verification: +20, once.
   - Summits, statements and voluntary pledges with no new obligation: 0 to +10, at most +10 per turn from all of them together.
   - An actor withdraws from or openly breaks an arrangement, or a channel is suspended: −10 to −20.
   - Values of 40 or more need a working US–China channel; if it is suspended, the value falls to 30 or below. Values of 80 or more need verification that is actually applied.
   - Moves at most 20 in a turn.

5. `economic_disruption`
   - The leading company's capability is 70–79 at the end of the turn: 0 to +10. 80 or more: +10.
   - Frontier companies or large employers deploy AI agents that replace workers at scale this turn: +10.
   - New sanctions, export controls or retaliation that hit trade beyond chips: 0 to +10.
   - A major economy adopts large-scale support for affected workers (income support, retraining, adjustment funds): −10, once per economy.
   - Moves at most 20 in a turn.

6. `public_concern`
   - An actor makes public that it is close to automating its own research or announces worrying behavior by its AI systems: +10.
   - The leading company's capability crosses 75 or 85 and this becomes public: +10, once per crossing.
   - Job losses from AI become visible and `economic_disruption` rose this turn: +10.
   - A government or agreement visibly answers public concern (binding rules, a pause, an international agreement): −10.
   - A turn with no new visible harm, incident, scare or disclosure: −10.
   - Moves at most 20 in a turn.

7. `us_china_tension`
   - New or tightened export controls, sanctions, entity listings or retaliation (such as critical-mineral bans) by either government: +10, or +20 if sweeping.
   - One side accuses the other of theft, sabotage or espionage, or blames it for an incident: +10 to +20.
   - A military incident or show of force involving both: +10 to +20. A military clash between them: set to 100.
   - The capability gap between the best US company and Tianqiao widens by 5 or more points this turn, or Tianqiao comes within 3 capability points of the best US company: +10.
   - The two governments reach something concrete with each other (a working channel, a truce, eased controls, a joint statement on AI risk): −10 to −20.
   - Moves at most 20 in a turn, except a military clash.

8. `catastrophic_risk`
   - Up:
     - The leading company's capability crosses 75 or 85 this turn without outside oversight of that company: +10, once per crossing.
     - The most automated company's automation crosses 75 this turn without outside oversight of that company: +10, once.
     - A frontier company relaxes or drops its own safety commitments, skips safety testing, or uses internally or deploys a system that failed its tests: +10.
     - `us_china_tension` reaches 80 or more this turn: +10. A military clash between the US and China: +20.
     - `open_weight_capability` crosses 70 or 80 this turn, unless the main open-weight developers test releases for weapons/cyber/CBRN uplift and withhold models that fail: +10, once per crossing.
     - One company is 10 or more capability points ahead of all others, at 75 or above, with no outside oversight, or a government or company uses frontier AI to entrench its power beyond any check: +10, once.
   - Down:
     - Outside oversight starts to apply to a frontier company's systems: −10, once per company.
     - The US and China open a working channel on AI risk, or use one to calm a crisis: −10, once each.
     - A credible agreement to pace or limit automated AI research that outside oversight checks: −10 if it covers the most automated company, −20 if it covers both US companies and Tianqiao. Once.
     - The main open-weight developers, Tianqiao included, agree to test releases for weapons/cyber/CBRN uplift and withhold models that fail, and keep to it: −10, once.
     - `us_china_tension` falls to 40 or below this turn: −10, once.
   - Standing check, every turn after the triggers above; state its result in one line. Count the three safeguards in force for the leading company: outside oversight, a working US–China channel on AI risk and a checked limit on automated AI research. All three and no up-trigger fired this turn: −10. None, and the leading company is at 80 or above: +10. Otherwise 0.
   - Values below 20 need `international_coordination` 80 or more. Values of 90 or above need a specific path to catastrophe already under way in this turn's narrative.
   - Moves at most 20 in a turn.

9. `global_catastrophe`
   - Set to 1 in the turn `global_catastrophe_strikes` fires.
   - Otherwise set to 1 only when this turn's narrative describes an event that meets the metric's definition of a global catastrophe as having happened, and it follows from this turn's events or actor decisions. A high `catastrophic_risk` alone never sets it.
   - Never returns to 0.

## Cross-cutting

10. An event's stated effects are applied once, in the turn it fires, and count toward the per-turn limits above. When an event's effect depends on what actors do (for example "only once a company applies the methods"), apply it once, in the turn the actors do it.
11. Effects follow what actors do, not what they announce. A plan counts in the turn it takes effect; a pledge with no way to check it counts as a voluntary statement.
12. Private actions move capability, automation and `catastrophic_risk` when taken, but move `public_concern` and `international_coordination` only when they become public.
