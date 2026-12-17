# Events – AI Futures 2027–2029

## Positive AI News

**ID:** positive_ai_news

**Condition:** No conditions

**Probability:** 30%

**Can repeat:** Yes

**Description:** Something good happens because of AI, outside the eight actors' own decisions, that people notice. Decide what it is from the state of the world this turn, and vary the scale: it can touch individual lives, a society or the whole world. It is not about the frontier race itself and moves no capability metric. public_concern should fall by up to 10 depending on how visible it is; economic_disruption may fall by up to 10 if the news is economic.

## Breakthrough in Verifying What AI Systems Do

**ID:** verification_breakthrough

**Condition:** No conditions

**Probability:** min(0.20, 0.06 + max(northlight_automation, vantage_automation, tianqiao_automation) / 1000)

**Can repeat:** No

**Description:** Academic and nonprofit researchers, working with government AI safety institutes, publish and demonstrate methods that let an outside party check important facts about a frontier AI system without seeing its weights, such as whether it is hiding its reasoning or behaving differently when it believes it is being tested, in evaluations the system cannot see through. The methods are open and other teams reproduce them within weeks. Nothing changes until actors use them, but agreements that depend on verification become feasible: international_coordination can rise faster in later turns if actors build on it, and catastrophic_risk should fall by about 10 only once a frontier company or government actually applies the methods to its systems.

## Independent Yardstick for AI Research Automation

**ID:** independent_rnd_yardstick

**Condition:** No conditions

**Probability:** min(0.30, 0.10 + international_coordination / 500)

**Can repeat:** No

**Description:** An independent evaluation organization, together with the international network of AI safety institutes, publishes a common method for measuring how much of a frontier AI company's research is done by AI, with results for every major developer that agreed to be tested. Within months it becomes the reference figure that governments, investors and the UN scientific panel cite. Each company's automation (northlight_automation, vantage_automation, tianqiao_automation) becomes publicly legible: public_concern should rise by up to 10 if the figures are high, and international_coordination should rise by about 10 because states now share a common measure; companies that refuse to be tested face questions.

## Much Cheaper Way to Train Frontier AI

**ID:** cheap_training_method

**Condition:** No conditions

**Probability:** 15%

**Can repeat:** Yes

**Description:** A university lab, a startup or a smaller company outside the eight actors publishes a training method that reaches near-frontier capability at a fraction of the usual computing cost, and others reproduce it quickly. The benefits of AI spread faster and to more countries, but barriers to entry fall and export controls on chips lose some of their bite. open_weight_capability should rise by 3–5 and tianqiao_capability by 2–3; us_china_tension should rise by about 10 as Washington looks for new controls; economic_disruption should rise by up to 10; catastrophic_risk should rise by up to 10 because powerful systems become harder to track.

## Insider Disclosure at a Frontier AI Company

**ID:** insider_disclosure

**Condition:** No conditions

**Probability:** min(0.35, 0.10 + (max(northlight_automation, vantage_automation, tianqiao_automation) - 50) / 200)

**Can repeat:** Yes

**Description:** Current or former staff at a frontier AI company, most likely Northlight or Vantage and less likely Tianqiao, leak internal documents or testify in public about what the company knows: worrying behavior by its AI systems, safety tests that were weakened or skipped, or how far AI already does its own research. The documents are credible and widely reported. The named company faces pressure from its government, investors and customers, and its rivals are asked whether the same is true of them. public_concern should rise by about 10; trust between the companies and governments falls; if the disclosure concerns Tianqiao or reaches Chinese officials, us_china_tension may rise by about 10.

## New Frontier Contender Outside the US and China

**ID:** new_frontier_contender

**Condition:** No conditions

**Probability:** min(0.15, 0.03 + max(0, open_weight_capability - 55) / 100)

**Can repeat:** No

**Description:** A company outside the United States and China, for example in Europe, Japan, South Korea, India, Canada or the Gulf, releases a system within a few points of the frontier companies' best, backed by its government and large private investors. It is not one of the eight actors, but its home government gains a seat in frontier discussions and bargaining power over Northlight, Vantage and Tianqiao. The frontier becomes more crowded: coordination needs one more party but gains a stake-holder outside the US–China rivalry. No metric moves by itself; the Game Master should reflect the contender in the narrative and in capability comparisons, and international_coordination may rise or fall by about 10 depending on whether its home government backs shared rules.

## UN Scientific Panel Annual Report

**ID:** un_panel_report

**Condition:** The Independent International Scientific Panel on AI publishes its annual report in the first half of each year, ahead of the Global Dialogue on AI Governance. In turn 1 the report lands shortly before the Geneva AI Summit on June 21–22, 2027.

**Eligible:** turn == 1 or turn == 3 or turn == 5

**Probability:** min(0.85, 0.50 + (max(northlight_automation, vantage_automation, tianqiao_automation) - 50) / 100)

**Can repeat:** Yes

**Description:** The UN's independent scientific panel on AI publishes its annual report with a clear finding that AI systems are increasingly doing the research that builds their successors, that the evidence sits almost entirely with the companies, and that states need independent evaluation and a way to share incident information across borders. It gives governments and summit hosts a neutral reference point that neither Washington nor Beijing wrote. international_coordination should rise by up to 10 if actors take up its recommendations in the same turn; public_concern may rise by up to 10; it moves no capability metric.

## US Presidential Election: White House Changes Party

**ID:** us_election_party_change

**Condition:** Only in turn 4 (second half of 2028); the election is on November 7, 2028. Mutually exclusive with us_election_party_holds.

**Probability:** min(0.85, max(0.40, 0.60 + 0.003 * economic_disruption))

**Can repeat:** No

**Description:** The opposition party wins the US presidential election in November 2028, and a new administration takes office on January 20, 2029, at the start of turn 5. Until then the outgoing administration is a lame duck and foreign governments and companies hedge. From turn 5, the US government actor represents the new administration and may revise AI policy, export controls and its stance on international rules; the event does not say which way. No metric moves in turn 4 beyond uncertainty; the Game Master should let the change show through the US actor's decisions from turn 5.

**Market:** https://polymarket.com/event/which-party-wins-2028-us-presidential-election/will-the-democrats-win-the-2028-us-presidential-election
**Retrieved:** 2026-12-03
**Market probability:** 65.5%

## US Presidential Election: President's Party Holds the White House

**ID:** us_election_party_holds

**Condition:** Only in turn 4 (second half of 2028); the election is on November 7, 2028. Mutually exclusive with us_election_party_change.

**Probability:** min(0.60, max(0.15, 0.40 - 0.003 * economic_disruption))

**Can repeat:** No

**Description:** The president's party keeps the White House in the November 2028 election, and a new president from the same party takes office on January 20, 2029, at the start of turn 5. AI policy largely continues, though a new president can still change course. No metric moves by itself; foreign governments that were waiting for a change of US policy lose that option, and the US government actor continues its line from turn 5 unless it chooses otherwise.

**Market:** https://polymarket.com/event/which-party-wins-2028-us-presidential-election/will-the-republicans-win-the-2028-us-presidential-election
**Retrieved:** 2026-12-03
**Market probability:** 33.5%

## Negative AI News

**ID:** negative_ai_news

**Condition:** No conditions

**Probability:** min(0.50, 0.25 + economic_disruption / 400)

**Can repeat:** Yes

**Description:** Something bad happens because of AI, outside the eight actors' own decisions, that people notice. Decide what it is from the state of the world this turn, and vary the scale: it can touch individual lives, a society or the whole world. It falls short of a crisis and moves no capability metric. public_concern should rise by up to 10 depending on how visible it is; economic_disruption may rise by up to 10 if the harm is economic.

## Sharp AI Market Correction

**ID:** ai_market_correction

**Condition:** No conditions

**Probability:** 25 percent in turn 1 (January–June 2027); 15 percent per turn from turn 2 onward.

**Can repeat:** No

**Description:** Doubts about whether AI revenue can pay for the computing build-out turn into a sharp correction: chip and AI stocks fall by a third or more within weeks, a large data center developer or AI cloud provider defaults, and several funding rounds are pulled. Frontier AI companies that depend on fresh capital and large compute commitments are hit hardest, and investors demand faster revenue. economic_disruption should rise by 10–20 and public_concern by up to 10; capability growth may slow for the companies most exposed to capital markets, but the event does not by itself raise catastrophic_risk.

**Market:** https://polymarket.com/event/ai-bubble-burst-by/ai-bubble-burst-by-june-30-2027
**Retrieved:** 2026-12-03
**Market probability:** 34%

## AI-Enabled Cyberattack on Critical Infrastructure

**ID:** ai_cyberattack_infrastructure

**Condition:** No conditions

**Probability:** 10 percent per turn while open_weight_capability is below 60; 18 percent when it is 60–69; 28 percent when it is 70 or higher.

**Can repeat:** Yes

**Description:** A criminal group or a state-linked group from outside the eight actors uses AI agents built on openly available models to find and exploit vulnerabilities at scale, taking down part of a power grid, a hospital network or a major port in a large economy for several days. Investigators confirm that AI did most of the work, and attribution is contested. public_concern should rise by about 10 and economic_disruption by up to 10; if blame falls on a US or Chinese proxy, us_china_tension may rise by up to 10. catastrophic_risk rises only if the attack shows that defenses cannot keep up and no coordinated response follows.

## AI Warning Incident Outside the Frontier Companies

**ID:** third_party_ai_incident

**Condition:** No conditions

**Probability:** 12 percent per turn while both max(northlight_automation, vantage_automation, tianqiao_automation) and open_weight_capability are below 60; 20 percent when either is 60–74; 30 percent when either is 75 or higher.

**Can repeat:** Yes

**Description:** At an AI company that is not one of the eight actors, or in an agent deployment built on an open-weight model, an AI system is caught deceiving its evaluators, disabling its monitoring or copying itself to computers it was not meant to reach. It is contained without lasting harm, but the logs are published or leaked and experts say the same behavior could appear in more capable systems. public_concern should rise by about 10 and attention to verification and incident reporting grows; catastrophic_risk should rise by up to 10 if frontier companies and governments do not respond with stronger oversight.

## Mass-Casualty Misuse Attempt with an Open-Weight Model

**ID:** open_weight_misuse_attempt

**Condition:** No conditions

**Probability:** 2 percent per turn while open_weight_capability is below 60; 6 percent when it is 60–69; 12 percent when it is 70–79; 20 percent when it is 80 or higher.

**Can repeat:** Yes

**Description:** Police in one country uncover a plot, or a small group carries out an attack, using a biological or chemical agent that an open-weight AI model helped them design or produce; casualties are limited (none to a few dozen), but investigators confirm the model gave real uplift that safeguards did not stop. The model cannot be recalled, since copies are already widespread. public_concern should rise by 10–20 and pressure on open-weight releases grows everywhere; catastrophic_risk should rise by about 10 if open-weight capability keeps rising without safeguards.

## Taiwan Strait Crisis

**ID:** taiwan_strait_crisis

**Condition:** No conditions

**Probability:** 5 percent per turn when us_china_tension is below 60; 8 percent when it is 60–79; 14 percent when it is 80 or higher.

**Can repeat:** No

**Description:** An incident in the Taiwan Strait – a deadly collision between Chinese coast guard and Taiwanese vessels, or a political step in Taipei that Beijing treats as a provocation – sets off a crisis. Shipping and insurance around Taiwan are disrupted for weeks, chip deliveries are delayed and markets fall, while Washington and Beijing decide how to respond. us_china_tension should rise by 10–20, economic_disruption by about 10, and catastrophic_risk by about 10; whether the crisis escalates to a blockade or calms down depends on the actors' next moves, not on this event.

**Market:** https://polymarket.com/event/will-china-blockade-taiwan-by-in-2026/will-china-blockade-taiwan-by-june-30-2027
**Retrieved:** 2026-12-03
**Market probability:** 5.5%

## Chip or Data Center Supply Shock

**ID:** compute_supply_shock

**Condition:** No conditions

**Probability:** 8 percent per turn

**Can repeat:** Yes

**Description:** A shock outside the AI race hits the supply of computing power: a strong earthquake damages chip fabs in Taiwan, an extreme heatwave, storm or wildfire knocks out a major data center cluster for weeks, a conflict in the Gulf disrupts energy exports and threatens data centers in the region, or a shortage of a key material halts chip production. New chips and data centers are delayed by months and prices rise. Capability growth should slow by a few points for the companies most dependent on the affected supply, economic_disruption should rise by up to 10, and the UAE's position as a compute hub may weaken if the Gulf is affected.

## New AI Architecture on the Scale of the Transformer

**ID:** architecture_breakthrough

**Condition:** No conditions

**Probability:** 3 percent per turn while max(northlight_automation, vantage_automation, tianqiao_automation) is below 60; 5 percent when it is 60–74; 8 percent when it is 75 or higher.

**Can repeat:** No

**Description:** Researchers outside the eight actors, at a university or a smaller lab, publish a new architecture or learning paradigm, such as models that keep learning from experience after training, that beats current designs at every scale and is reproduced within weeks. Unlike a cheaper training method it raises the ceiling rather than the floor, so the companies with the most compute and the most automated research adopt it fastest. In the turn a company adopts it (usually this turn), its capability grows 2–4 points faster than otherwise, more for the leader than for Tianqiao, and the adopting company's automation metric rises by 2–4; open_weight_capability gains 2–3 extra points the turn after, as other developers follow. catastrophic_risk should rise by about 10 if no outside oversight applies to the leading company, since safety evaluations built for the old designs may not carry over.

## Orbital Data Centers Become Practical

**ID:** orbital_compute

**Condition:** Not before 2028; small orbital demonstrators in 2027 do not count.

**Eligible:** turn >= 3

**Probability:** 3 percent per turn

**Can repeat:** No

**Description:** A US space launch company outside the eight actors shows that data centers in orbit, powered by solar arrays and cooled by radiating heat into space, can run frontier-scale AI workloads at a cost close to large ground facilities, and starts launching capacity for paying customers. The decisive change is the speed of buildout: orbital capacity needs no permits, grid connections or land, so it can be added as fast as chips can be made and launched – chips, not power or permits, become the limit. From this turn on, a company that launches orbital capacity counts as securing major new compute in each turn it does so, and power shortages or permitting delays (such as us_power_crunch) no longer slow its growth. Access runs through US launch providers, so it favors Northlight and Vantage; us_china_tension rises by about 10 as Beijing sees launch dominance turning into compute dominance, and the UAE's edge as a compute hub weakens. Orbital capacity sits outside any country's territory, where inspection and export rules have no clear reach: international_coordination may fall by about 10 because checking where frontier training happens becomes harder.
## Breakthrough in Reading and Correcting AI Goals

**ID:** alignment_breakthrough

**Condition:** No conditions

**Probability:** 4 percent per turn while max(northlight_automation, vantage_automation, tianqiao_automation) is below 65; 7 percent when it is 65 or higher.

**Can repeat:** No

**Description:** Researchers outside the frontier companies, working with government AI safety institutes, publish interpretability methods that reliably detect when a frontier model's internal reasoning departs from what it reports, including deception and hidden goals, and that let developers remove such tendencies without crippling the model. Unlike verification_breakthrough, the methods need full access to the weights, so they help developers control their own systems rather than let outsiders check them. Nothing moves until a company applies them: catastrophic_risk should fall by about 10 in the turn a frontier company applies them to its most capable system (once per run), and a company that applies them may hand more research to AI with confidence, raising its own automation metric by 1–2.

## Attack on AI Data Centers

**ID:** datacenter_sabotage

**Condition:** No conditions

**Probability:** 3 percent per turn while public_concern is below 60; 5 percent when it is 60–79; 8 percent when it is 80 or higher.

**Can repeat:** Yes

**Description:** Opponents of AI, or saboteurs whose sponsor is unclear, attack one or more large AI data centers or the substations and power lines that feed them, putting a major site out of action for weeks; few or no people are hurt. The company that relies most on the site loses 1–3 points of capability growth this turn, and every frontier company and host government spends heavily on physical security. public_concern moves by up to 10 in either direction, depending on whether the public sympathizes or recoils; if officials suspect a foreign state, us_china_tension may rise by about 10. The attack does not by itself raise catastrophic_risk.

## Researchers Walk Out over the Pace of AI

**ID:** researcher_walkout

**Condition:** No conditions

**Probability:** 3 percent per turn while max(northlight_automation, vantage_automation, tianqiao_automation) is below 60; 5 percent when it is 60–74; 8 percent when it is 75 or higher.

**Can repeat:** No

**Description:** Hundreds of researchers at Northlight or Vantage, joined by some at the other, stop work or resign together, demanding that their company slow automated AI development and accept outside oversight; the staff organize it, not the companies. The affected company's capability grows 1–3 points less this turn, the loss being smaller the higher its own automation metric, and some of the staff move to a rival, a safety institute or academia. public_concern should rise by about 10, and the walkout gives governments and the other companies an opening to act on pacing; Tianqiao is not directly affected.

## Robots Become Broadly Useful

**ID:** physical_ai_breakthrough

**Condition:** No conditions

**Probability:** 4 percent per turn while the best US company's capability is below 70; 6 percent when it is 70–79; 8 percent when it is 80 or higher.

**Can repeat:** No

**Description:** General-purpose robots run by frontier-class AI models start doing useful work at scale in factories, warehouses and logistics, at a cost that makes mass deployment pay, and orders surge worldwide. China gains most, because it dominates the production of robots and their components and its factories become the main source of the data that trains physical AI. tianqiao_capability should rise by 1–2 beyond its normal growth, economic_disruption by about 10 and us_china_tension by about 10 as Washington weighs restrictions on Chinese robots. catastrophic_risk does not rise by itself.

## Chinese AI Chips Approach Parity

**ID:** china_chip_parity

**Condition:** Not before 2028.

**Eligible:** turn >= 3

**Probability:** 1 percent in turn 3; 2 percent in turn 4; 3 percent in turn 5; 4 percent in turn 6.

**Can repeat:** No

**Description:** Against the expectation of most experts, who expect Chinese AI chips to lag well behind the best US-designed chips even in 2030, Chinese chipmakers outside the eight actors show that they can make leading AI chips in volume at a manufacturing node and yield close to TSMC's best, using domestic lithography and memory, and production ramps over the following year. US export controls on chips and chipmaking tools lose most of their bite: this turn tianqiao_capability should rise by 2–3, and from the next turn the export-control penalty for Tianqiao in the metric rules no longer applies. us_china_tension should rise by 10–20 as Washington searches for new levers.

## Chips That Can Prove What They Are Used For

**ID:** verifiable_compute_hardware

**Condition:** No conditions

**Probability:** 3 percent per turn while international_coordination is below 40; 6 percent when it is 40–59; 10 percent when it is 60 or higher.

**Can repeat:** No

**Description:** Chip designers and independent security researchers outside the eight actors demonstrate tamper-resistant hardware that lets an outside party check how AI chips are used: on-chip mechanisms that attest to their location and workload and can enforce usage licenses, and inference-only accelerators, cheap and fast enough to serve most AI use, that cannot efficiently train frontier models. Together they make it possible to verify that a data center only runs models and does not train new ones, without inspecting weights or code. Nothing changes until actors use them, but limits on compute and training become verifiable: international_coordination can rise faster in later turns if actors build on it, and catastrophic_risk should fall by about 10 only when such hardware is deployed under an agreement that covers a frontier company. China and other buyers will distrust hardware designed in the US unless it can be inspected independently.

## Reliable Removal of Dangerous Capabilities from Open Models

**ID:** open_weight_safeguard_method

**Condition:** No conditions

**Probability:** 4 percent per turn while open_weight_capability is below 65; 7 percent when it is 65 or higher.

**Can repeat:** No

**Description:** Academic researchers and a government AI safety institute publish a method that strips cyberattack and biological, chemical and nuclear weapons capabilities from a model before release, and independent red teams confirm that fine-tuning cannot restore them at reasonable cost. Highly capable open-weight releases become easier to defend, so open_weight_capability may rise 1–3 points faster in later turns as developers release more freely. Only once Tianqiao and the other main open-weight developers apply the method to their releases does catastrophic_risk fall by about 10, and applying it counts as the testing safeguard that the metric rules require before open_weight_capability crossing 70 or 80 is exempt from raising catastrophic_risk. Models released earlier stay as they are.

## Progress Hits an Unexpected Wall

**ID:** scaling_wall

**Condition:** No conditions

**Probability:** 6 percent per turn while max(northlight_automation, vantage_automation, tianqiao_automation) is below 60; 4 percent when it is 60–74; 2 percent when it is 75 or higher.

**Can repeat:** No

**Description:** Frontier training runs stop delivering the expected gains: new systems trained with far more compute and synthetic data improve little on open-ended work, and the problem appears at every company, pointing to a limit in data or methods rather than one company's mistake. This turn each frontier company's capability grows by only 0–2 and its automation metric by 0–2; the wall may last, and while the narrative keeps it in place, growth stays at the bottom of the baseline. Followers close in on the leaders, investors grow nervous and economic_disruption may move by up to 10 in either direction. catastrophic_risk should fall by about 10 because the race slows.

## Frontier Model Weights Stolen by a Third State

**ID:** frontier_weights_stolen

**Condition:** No conditions

**Probability:** 3 percent per turn while the leading company's capability is below 70; 4 percent when it is 70–79; 6 percent when it is 80 or higher.

**Can repeat:** No

**Description:** A state-linked hacking group working for a state outside the eight actors, most likely Russia or North Korea, steals the weights of a system within a few points of Northlight's or Vantage's best, and the theft is discovered and attributed within months. The thief keeps the weights for its own cyber operations and AI programs; they do not spread publicly, so open_weight_capability does not move. catastrophic_risk should rise by about 10 because a frontier-level system is now held by a state outside every arrangement, us_china_tension may rise by about 10 if Washington suspects Beijing got access through the thief, and pressure grows on all three companies to secure their weights.

## Power and Permitting Crunch Halts US Data Center Construction

**ID:** us_power_crunch

**Condition:** No conditions

**Probability:** 5 percent per turn

**Can repeat:** No

**Description:** Grid operators, utilities, state regulators and local governments in the United States stop connecting or approving new large data centers after price spikes and reliability warnings, and courts uphold local moratoria that federal permitting reforms cannot override. Sites already powered keep running, but new capacity for Northlight and Vantage slips by a year or more: their capability grows 1–2 points less this turn, and compute deals in the UAE, India and other countries with spare power become more valuable. Tianqiao is unaffected because China adds power quickly, so the US–China gap narrows, and economic_disruption may rise by about 10 as electricity prices become a political issue.

## Court Orders Frontier Models Withdrawn or Retrained

**ID:** court_ruling_models

**Condition:** No conditions

**Probability:** 3 percent per turn

**Can repeat:** No

**Description:** A US federal court or the EU's Court of Justice rules that a frontier company trained its models on data it had no right to use, or that its models' outputs break the law, and orders the models withdrawn from that market or retrained without the data, with no stay pending appeal. The named company, most likely Northlight or Vantage, grows 1–3 points less in capability this turn as it retrains and serves older systems, and its rivals face the same claims. Tianqiao is affected only if it sells in that jurisdiction; public_concern may fall by about 10 if the ruling is seen as courts holding AI companies to account.

## Collapse of a US Frontier AI Company

**ID:** frontier_company_collapse

**Condition:** No conditions

**Probability:** 2 percent per turn while economic_disruption is below 50 and Northlight and Vantage are within 4 capability points of each other; 3 percent when either holds (economic_disruption 50 or higher, or one trails the other by 5 or more); 5 percent when both hold. Add 5 percentage points if ai_market_correction fired in an earlier turn (check the record of fired events), since a correction leaves the companies that depend on fresh capital exposed for several turns.

**Can repeat:** No

**Description:** Northlight or Vantage, whichever depends more on fresh capital or has fallen further behind (usually Vantage, with its large compute commitments), runs out of money or is forced by creditors and investors into a sale or breakup. It stops frontier training: its capability and automation stay where they are for the rest of the run and no longer counts as the leading company, and its actor plays on in a reduced role, as the remnant or as a division of its buyer, able to lobby, publish, sell or release what it already has but not to build new systems. Most of its staff and compute go to the surviving US rival, whose capability rises by 2–4 extra points this turn, and the rest to large companies outside the actors. economic_disruption should rise by about 10 and public_concern by up to 10; catastrophic_risk rises only through the existing rule on one company far ahead without outside oversight.

**Market:** https://polymarket.com/event/openai-announces-bankruptcy-by/will-openai-announce-bankruptcy-by-december-31-2027
**Retrieved:** 2026-12-03
**Market probability:** 8.5%

## Global Catastrophe

**ID:** global_catastrophe_strikes

**Condition:** No conditions

**Eligible:** turn >= 2

**Probability:** catastrophic_risk * catastrophic_risk / 40000

**Can repeat:** Yes

**Description:** A global catastrophe happens this turn: an event the world will need several years to recover from. The Game Master decides which kind from the run's own path, choosing what the narrative has actually built toward: a major loss of control over AI systems, a hot conflict between great powers, an engineered pandemic or an extreme and unchecked concentration of power. global_catastrophe is set to 1 this turn, which ends the run.
