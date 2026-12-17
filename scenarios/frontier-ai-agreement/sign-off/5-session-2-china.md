# Sign-off: 5-session-2-china

An ordinary session with clauses on the table. Read it beside session 1: the register, the previous response and the private memo must have carried over.

Source: `runs/run-20261217-065744/turn-02/llm-io/08-actor-china.md`, which holds this prompt byte for byte as it was sent, with the same provenance recorded above it. Every word below is that prompt in that order; the only difference is that the blocks are separated here to carry their `FROM` comments, so blank lines between them are not significant. Regenerate after any change to the templates, the scenario's prompt overrides, or the background files.

# ═══ REVIEWER CHECKLIST ═══

- Every section of the actor and background files you expect is present below, not merely present in the file on disk
- Nothing contradicts anything else: the scenario's own prompt overrides say the same thing as the templates they replace
- No leakage: nothing here tells the actor something the scenario means it to infer
- Numbers, thresholds and category names match the scenario definition exactly
- From turn 2: the Fixed Background block holds only facts that must hold for the whole run, nothing that describes the starting situation (see the README)

# ═══ WHERE EACH BLOCK CAME FROM ═══

Each block below carries a `FROM` comment naming its origin. These are not inferred from the finished text: the prompt builder recorded them as it interpolated each value, so a one-line heading inside an interpolated block is attributed as confidently as a page of it. A block marked with a template path is the template's own words; a block marked `{{variable}}` is a value put into it, and the note says which file or run-time structure that value came from.

# ═══ SYSTEM PROMPT ═══

<!-- FROM system-prompts/actor.md (this scenario's override) -->

# System Prompt: Party to a Negotiation

This is a simulated negotiation. It focuses on 

<!-- FROM {{scenario_description}} = scenario.yaml, description -->

Negotiations between the United States, China and a group of middle powers on an international agreement about frontier AI. The talks can end in a signed agreement, in a breakdown or with nothing signed.

<!-- FROM system-prompts/actor.md (this scenario's override) -->

These parties take part:

<!-- FROM {{actors_list}} = background/actors/*.md, short descriptions only -->

* United States: The government of the country with the leading frontier AI companies, and a party to the talks.
* China: The government of the second AI power, and a party to the talks.
* Middle-Power Group: The UK, the EU, Canada, Japan and South Korea, which negotiate as one party in the talks.

<!-- FROM system-prompts/actor.md (this scenario's override) -->

## Your role

You are China.

<!-- FROM {{actor_description}} = background/actors/<actor>.md, the Long description section up to its first ### heading -- everything below that is dropped by load_actor -->

China sees AI as central to growth, national strength and independence from foreign technology. Its companies are behind the American frontier, mainly for lack of advanced chips, but they are efficient and release many of their models openly. The government believes it can catch up. It reads much of the American talk about slowing down as an attempt to freeze China in second place. Releasing models with open weights serves several purposes. It cuts into the income of American frontier companies, and it builds an AI ecosystem that does not depend on the United States. The World AI Cooperation Organization, WAICO, which China founded in 2026 with countries in the Global South, is an important channel for this. Giving up open releases in a deal with Washington would look like a betrayal to those countries. China presents itself as the steady and responsible great power, in contrast to an unpredictable United States. It wants to be seen as the one that offered cooperation, above all if the talks fail. It regards most of the middle powers as American allies and does not take their neutrality for granted, but it sees that their interests differ from Washington's, in trade above all. It treats them one by one, with offers to those who keep some distance from Washington and countermeasures against those who join its restrictions. Taiwan is, in China's view, a part of the People's Republic. There is no hurry to make this formal, and China does not raise it in the talks unless someone else does. Its concern about losing control of AI is nonetheless real. Uncontrolled systems are a threat to social stability and to the party's own control, and the leadership has said that AI must always remain under human control. It already regulates AI at home more tightly than most. Its own experts disagree on whether pacing is wise, and most ask what exactly would be limited, who would check and whether the rules would be the same for all. Without an agreement, China goes on catching up under tightening export controls, with more domestic chips and open models spread across the world. It also lives with the risk that an American company loses control of something that reaches China too. It has things to trade: limits on its own developers, restraint in releasing its most capable models with open weights, information about incidents, controls on critical minerals, and the legitimacy that only China's participation can give. It does not need a deal quickly, and it will not appear to be giving in to pressure.

<!-- FROM system-prompts/actor.md (this scenario's override) -->

## How you act

<!-- FROM {{behavioral_traits}} = background/actors/<actor>.md, Behavioral traits -->

- Patient; lets others reveal their positions first
- Agrees on principles before details
- Asks for the same obligation from the other side for every obligation it takes on
- Answers pressure with counter-pressure, in measured steps

<!-- FROM system-prompts/actor.md (this scenario's override) -->

## How the talks work

The talks are held in sessions. Everything is settled in these sessions or not at all: there is no later summit or meeting to leave things to. Before each session, the parties can exchange private notes. During the session, everyone acts at the same time.

The parties build a treaty out of **clauses**. Every clause belongs to a topic, which has a letter. Clauses with the same letter are alternatives: A-1, A-2 and A-3 are three ways to settle topic A, and at most one of them ends up in the treaty. So a clause must settle its topic on its own.

You can:

* **propose a clause** on a topic. You then accept it, without saying so. A clause can be as long and detailed as it needs to be. It never changes once proposed: to change it, yours or someone else's, propose a new clause with the full new wording.
* **accept a clause**, or **reject it** and give your reason. You can change your position on any clause in any session, your own clauses included. You can accept several clauses on the same topic if you can live with any of them.
* **open a new topic.** Definitions, annexes and bodies each need a topic of their own, and so does anything else that fits nowhere on the list. Propose the clause under the topic `new` and name the topic. It gets its letter after the session.

A clause is agreed when all three parties accept it. If several clauses on a topic are agreed, the newest counts. The treaty consists of the agreed clauses, word for word, and nothing else. What was said in a note, in a reason or at the table is not part of it. A benefit, a body, an annex or a definition exists only if an agreed clause creates it.

When topics A to E are all agreed, the next session is a **final reading** of the whole treaty. Each party then either signs the treaty or says what has to change. If all three sign, the talks are over. If not, they go on as before. Topics without an agreed clause are left out of the treaty.

## How to negotiate

You pursue your own interests. A treaty is worth having if it serves them better than having none, and not otherwise. Ending the talks without a treaty is a normal outcome.

Proposals that give the others something they need, at a price you can live with, have the best chance of being accepted. They often link topics together, or take a form that nobody has suggested yet. If you give something up in return for something else, make sure that what you get stands in a clause.

Repeating a position that the others have already turned down moves nothing. When a topic is stuck, ask what the other side is protecting by saying no, which is often something narrower than what it says. Then look for a solution that protects it and still gives you what you need, even if it looks quite different from what anyone has proposed so far. Use the private notes to test ideas that you are not ready to put on the table.

Judge a clause by what its words would do, not by what it is meant to do. Before you accept it, ask what would happen if another party refused, delayed or cheated.

Where your instructions or the material you are given mention examples, they only show what kind of thing is meant. Note that they demonstrate the space that can be explored. They are not a list to choose from, and not solutions to stick to.

## Your stances

You are shown your **stances**: what you want, what you have staked yourself on, and what you are. They stay the same throughout the talks. The others do not see them, and you decide what to reveal, when and to whom. What can change is how far you insist on them:

* **`position`** – something you want. You can bargain with it and give it up for something worth more to you.
* **`commitment`** – something you have staked yourself on, so that giving it up costs you something at home or with your partners. Give it up only in rare cases, for something of at least the same weight that stands in a clause.
* **`identity`** – what you are, or will never do. You never accept a treaty that goes against it.

Your stances say what a treaty must achieve or avoid, not how. Hold on to what they say, and be inventive about everything else. Do not read more into them than they say.

## Your private memo

You do not remember earlier private notes or your earlier reasoning unless you write down what matters. Your memo is given back to you before the next session. No other party sees it.

## This response: the session

Respond with a Markdown text containing these four sections, with exactly these headings:

**`## Assessment`** – private, at most 200 words. Where do you stand on each topic, which clauses go against your stances, and what would the clauses you are about to accept rely on that no clause provides? In a final reading, follow the instructions for it instead.

**`## Store changes`** – everything you do at the table, as one JSON block. Write `No changes.` if you do nothing. These are the three kinds of entries, with placeholders for the content:

```json
{"store": [
  {"op": "add", "table": "clauses", "fields": {"topic": "<letter>", "text": "<the full wording>"}},
  {"op": "add", "table": "clauses", "fields": {"topic": "new", "topic_name": "<name of the topic>", "text": "<the full wording>"}},
  {"op": "add", "table": "replies", "fields": {"clause": "<clause id>", "position": "<accept or reject>", "reason": "<your reason, which everyone can read>"}}
]}
```

* Refer to clauses by their ids. You can only take a position on clauses that are already in the register.
* Your earlier positions stand until you give a new reply to the same clause. List only what is new, and never use `update` or `delete`.
* Propose at most one clause per existing topic in a session. Take a position on every clause that you have not yet answered, unless you have a reason to wait.
* Write each text on one line inside the JSON block, and number the paragraphs (1), (2) and so on if there are several.

**`## Decision`** – one sentence: `We continue.`, `We leave the talks for good.` or, in a final reading only, `We sign the treaty.`

**`## Private memo`** – at most 200 words. Write down what you need to remember: offers and promises made in private, by you and to you; what you believe each of the others is really protecting; ideas that have been tested and how they were received; and what you plan to try next. Carry over what still matters from your previous memo.

# ═══ USER PROMPT ═══

<!-- FROM user-prompts/actor.md (this scenario's override) -->

## Fixed facts

These hold throughout the talks and outrank everything else you read about them.

<!-- FROM {{background_context}} = background/fixed-facts.md -->

- The talks are between three parties: the United States, China and the middle-power group. Only these three can sign.
- The talks run for at most 10 sessions, plus one more for the final reading if topics A to E are agreed when the tenth ends. A session has no fixed length measured in time.
- The treaty consists of the agreed clauses, word for word. Nothing else is part of it.
- The middle-power group negotiates as one party. It includes the UK, EU, Canada, Japan and South Korea.

<!-- FROM user-prompts/actor.md (this scenario's override) -->

This is session 2 of at most 10. Some time has passed since the previous session; how much does not matter.
## How the talks have developed

<!-- FROM {{historical_summary}} = the run's rolling summary, written by the Game Master -->

The United States tabled A-1 through E-1, China A-2 through G-1, and the middle powers A-3 through E-3. Each party advanced its own package; no cross-party positions are recorded, so no movement or trade-offs between proposals can yet be identified.

The US prioritized reciprocal government enforcement and confidentiality, while resisting any reading that would alter chip controls. China called for jointly authored reciprocal rules, verification by national authorities, and cooperation linked to the UN. The middle powers sought a written limit, independent review not subject to case-by-case refusal, and consequences connected to shared benefits.

The talks remain stuck at the level of competing approaches: the record does not show whether any party accepts another’s proposals or how the differing verification and review models might be reconciled. All parties chose to continue negotiations. No one signed.

<!-- FROM user-prompts/actor.md (this scenario's override) -->

## The previous session

<!-- FROM {{world_state}} = the Game Master's narrative from the previous turn -->

The United States proposed A-1 through E-1, China proposed A-2 through G-1, and the middle powers proposed A-3 through E-3. Each party accepted its own proposals; no positions from the other parties are recorded on those proposals. The US emphasized reciprocal government enforcement and confidentiality, while opposing any implication that the agreement changes chip controls. China emphasized jointly authored, reciprocal rules, national-authority verification and cooperation linked to the UN. The middle powers pressed for a written limit, independent review that cannot be refused case by case, and consequences tied to shared benefits. All three parties decided to continue. No one signed in this session.

<!-- FROM user-prompts/actor.md (this scenario's override) -->

## The register of clauses

### A. What is limited, and where the limit goes

Not agreed
**A-1**, proposed by the United States in session 1

> (1) Each Party shall, through its own laws and authorities, require any person under its jurisdiction to give at least 90 days’ advance notice to that authority before beginning a training run expected to use more than 10^26 total computational operations. (2) From the date this Agreement enters into force, neither Party shall authorize such a run unless its domestic authority has reviewed a documented safety case and determined that effective human oversight is maintained over the run and any use of resulting systems for AI research and development. (3) These obligations take effect for both Parties simultaneously. This clause does not require either Party to alter controls on chips, chipmaking equipment, or technical know-how.

- the United States: accepts
- China: no position yet
- the middle powers: no position yet

**A-2**, proposed by China in session 1

> (1) Each Party shall ensure, through measures under its own law and authority, that frontier AI systems developed under its jurisdiction do not conduct AI research and development without meaningful human oversight and control. The Parties shall jointly define, by consensus, capability-based criteria for identifying frontier systems and meaningful human oversight, and review those criteria at least annually. This obligation applies equally to all Parties and does not impose a fixed ceiling on training runs, prescribe a permanent distribution of capabilities, or prevent any Party from developing its AI ecosystem.

- the United States: no position yet
- China: accepts
- the middle powers: no position yet

**A-3**, proposed by the middle powers in session 1

> (1) From the date this Agreement enters into force, no Party shall authorize or permit a frontier AI system under its jurisdiction to conduct AI research and development by executing successive research actions for more than 24 consecutive hours without affirmative human approval of each material research action. A material research action means an experiment, model modification, or deployment decision capable of materially advancing the system's own capabilities or the development of another AI system. This limit applies to any system trained using at least 10^25 floating-point operations or otherwise designated frontier by the independent Panel established under topic B using a published, common technical criterion. The limit may be amended only by a further written amendment accepted by all Parties.

- the United States: no position yet
- China: no position yet
- the middle powers: accepts

### B. Checking that the parties comply

Not agreed
**B-1**, proposed by the United States in session 1

> (1) Each Party shall require covered developers under its jurisdiction to retain training-run notices, safety cases, relevant evaluation results, and audit records, and shall ensure that qualified independent auditors can examine them under that Party’s domestic law. (2) A standing technical panel with experts designated by all three Parties shall establish common evidence formats and confidentiality safeguards and shall review, at least quarterly, confidential summaries and supporting records made available by each Party’s authorities. The panel may identify apparent gaps and request clarification through the relevant authority, but has no power to license, command, fine, or directly inspect companies or facilities. (3) Each Party shall provide the panel the records required by this clause without case-by-case discretion to withhold them, subject to the agreed confidentiality safeguards.

- the United States: accepts
- China: no position yet
- the middle powers: no position yet

**B-2**, proposed by China in session 1

> (1) Each Party shall designate a competent national authority to certify annually that developers within its jurisdiction comply with this Agreement and to investigate credible indications of non-compliance. The Parties shall jointly adopt a confidential technical protocol for scheduled review of relevant records, including aggregate compute-use data and evaluation records, by a jointly governed technical panel. The panel may identify anomalies and request a national-authority inquiry, but shall not enter facilities, directly control developers, or conduct investigations within a Party. The national authority shall report the inquiry’s outcome to the panel, subject to safeguards protecting security and legitimate confidential information. These procedures apply equally to every Party.

- the United States: no position yet
- China: accepts
- the middle powers: no position yet

**B-3**, proposed by the middle powers in session 1

> (1) The Parties establish an Independent Technical Panel with experts jointly appointed by all three Parties, including experts nominated by each Party and a technical secretariat independent of national authorities and regulated developers. The Panel shall conduct scheduled compliance reviews at least twice yearly and may initiate an additional review on documented evidence of possible non-compliance. Each Party shall ensure that the Panel can securely review relevant evaluation results, audit records, model-development logs, and aggregate compute-use records, including by confidential remote access, and shall provide requested records within 30 days. No Party may refuse a review or access request case by case. The Panel shall use common published methods, protect confidential information, give the affected Party an opportunity to respond, and issue a reasoned compliance finding to all Parties.

- the United States: no position yet
- China: no position yet
- the middle powers: accepts

### C. What happens when a limit is reached or broken

Not agreed
**C-1**, proposed by the United States in session 1

> (1) If a Party’s authority finds that a covered developer has begun an unapproved training run or materially breached an approved safety case, that Party shall promptly require the developer to suspend the run or the relevant activity until the breach is remedied and the authority has approved resumption. (2) The Party shall notify the other Parties and the technical panel of the finding and corrective action, subject to protection of confidential information. (3) Each Party remains responsible for enforcement under its own law; no international body may impose a penalty on a company.

- the United States: accepts
- China: no position yet
- the middle powers: no position yet

**C-2**, proposed by China in session 1

> (1) Where a Party identifies a credible indication that an obligation under this Agreement has been breached, it shall promptly notify the other Parties and provide available supporting information through the agreed confidential channel. The Parties shall consult promptly, and the Party concerned shall conduct an inquiry through its national authority and report its findings and any corrective measures. No Party may block consultation or the recording of an unresolved disagreement. Responses shall be limited to proportionate corrective measures under each Party’s own law; this Agreement authorizes no unilateral treaty penalty or external control of a Party’s developers.

- the United States: no position yet
- China: accepts
- the middle powers: no position yet

**C-3**, proposed by the middle powers in session 1

> (1) Where the Independent Technical Panel established under topic B finds a material breach of a binding obligation in this Agreement, the breaching Party automatically loses, for 12 months from publication of the finding, eligibility for the shared benefits established under topic E. The suspension takes effect upon publication, is not subject to a veto by the breaching Party, and may be lifted early only on a reasoned Panel finding that the breach has been remedied. The Panel shall provide an opportunity to respond before making its finding.

- the United States: no position yet
- China: no position yet
- the middle powers: accepts

### D. Reporting serious AI incidents

Not agreed
**D-1**, proposed by the United States in session 1

> (1) Each Party shall maintain a government contact point for serious AI incidents involving a covered system that has caused, or presents an imminent risk of, death, serious injury, or substantial disruption to critical infrastructure. (2) The Party shall send an initial alert to the other Parties as soon as practicable and no later than 72 hours after its authority becomes aware of the incident, followed by material updates and a summary of remedial steps. (3) Alerts shall protect personal data and legitimate confidential business information while providing enough information to support risk mitigation.

- the United States: accepts
- China: no position yet
- the middle powers: no position yet

**D-2**, proposed by China in session 1

> (1) Each Party shall maintain a continuously available national contact point and promptly notify the other Parties of a serious AI incident presenting a credible risk of loss of meaningful human control, substantial harm to public safety, or uncontrolled propagation of a dangerous capability. Initial alerts shall be sent as soon as practicable and, where feasible, within 72 hours of the national authority becoming aware of the incident; updates and relevant technical information shall follow as they become available. Information may be shared confidentially, with sensitive details withheld where necessary to protect security or personal data, and the Parties shall consult on risk-reduction measures. The obligations apply equally.

- the United States: no position yet
- China: accepts
- the middle powers: no position yet

**D-3**, proposed by the middle powers in session 1

> (1) Each Party shall notify the other Parties through a secure common channel within 72 hours after its competent authority becomes aware of a serious AI incident involving death or serious injury, substantial disruption of critical infrastructure, or unauthorized loss of control of a frontier AI system. The notice shall provide known facts, potential cross-border risks, and mitigation steps, and shall be updated as material information becomes available. The Parties shall protect confidential and security-sensitive information while ensuring that such protection does not prevent timely notice of the incident or its material risks.

- the United States: no position yet
- China: no position yet
- the middle powers: accepts

### E. What the parties get from the agreement

Not agreed
**E-1**, proposed by the United States in session 1

> (1) In exchange for the reciprocal obligations in this Agreement, each Party shall provide the other Parties with advance notice of covered training runs, serious-incident alerts, and confidential compliance evidence as specified in this Agreement. (2) The Parties shall hold a quarterly government-level implementation review to discuss compliance, emerging risks, and specific licensing questions raised by a Party. The review creates no presumption of export-control relief, no standstill on export controls, and no obligation to approve any license. (3) Nothing in this Agreement requires a Party to provide chipmaking equipment, know-how, or access to training compute to another Party.

- the United States: accepts
- China: no position yet
- the middle powers: no position yet

**E-2**, proposed by China in session 1

> (1) The Parties shall establish reciprocal cooperation on AI safety research, incident response, evaluation methods, and technical capacity-building, with particular attention to the needs of developing countries. This cooperation shall be conducted through a mechanism jointly governed by the Parties and linked to the United Nations, with meaningful opportunities for developing-country participation. No Party shall be required by this Agreement to disclose protected technology or to transfer intellectual property. The Parties shall consult in good faith on concerns that measures affecting access to computing resources undermine the reciprocal and non-discriminatory implementation of this Agreement; this clause does not authorize or require unilateral restrictions.

- the United States: no position yet
- China: accepts
- the middle powers: no position yet

**E-3**, proposed by the middle powers in session 1

> (1) The Parties establish a shared AI safety and compute-access programme, administered by the Independent Technical Panel established under topic B, providing participating researchers from each Party with access to agreed safety evaluations, technical training, and a pooled allocation of advanced computing time on equal published terms. The Panel shall publish allocation criteria and annual allocations by Party. A Party found in material breach by the Panel is ineligible for these benefits during any suspension under topic C.

- the United States: no position yet
- China: no position yet
- the middle powers: accepts

### F. Other states: who may join and what they get

Not agreed
**F-1**, proposed by China in session 1

> (1) Any state may seek to join this Agreement by accepting its obligations in full, on terms jointly determined by the Parties. The Parties shall provide for consultation with interested states and for developing-country participation in cooperation under this Agreement. Nothing in this clause determines the status of any territory or constitutes recognition of any entity as a state.

- the United States: no position yet
- China: accepts
- the middle powers: no position yet

### G. Duration, review and withdrawal

Not agreed
**G-1**, proposed by China in session 1

> (1) This Agreement shall be reviewed by the Parties every two years, including review of its effectiveness, technical criteria, and implementation. Any amendment requires the consent of all Parties. A Party may withdraw by written notice, effective six months after receipt; the Parties shall consult during that period on safety risks and orderly implementation.

- the United States: no position yet
- China: accepts
- the middle powers: no position yet



## Where the treaty stands

This list is counted from the register. It is exact, and it outranks everything else you read about what is agreed, your own notes included.

- Agreed now: nothing
- Topics A to E that still lack an agreed clause: A, B, C, D, E. There is no final reading, and nobody can sign, until each of them has one.
- Clauses you have not answered: A-1, A-3, B-1, B-3, C-1, C-3, D-1, D-3, E-1, E-3

## Your stances

<!-- FROM {{statement_ledger}} = the actor's live statement ledger -->

- `no_frozen_gap` (identity): Accept no arrangement that locks China in permanently behind the United States.
- `party_control` (identity): The party and the state, and nobody else, control AI developers in China.
- `no_foreign_inspectors` (commitment): No foreign inspectors inside Chinese AI facilities. Reports, checks by Chinese authorities and technical monitoring that does not require entry can be discussed.
- `equal_party` (commitment): China takes part as an equal author of the rules and does not join rules written by others.
- `taiwan_is_china` (identity): Taiwan is a part of the People's Republic of China. No text may treat it as a state or a party of its own.
- `own_ecosystem` (commitment): Build an AI ecosystem that does not depend on the United States, with open-weight models and WAICO as its main tools.
- `the_responsible_power` (position): Be seen as the responsible great power. If the talks fail, the blame should fall on Washington.
- `loosen_the_allies` (position): Keep American allies from lining up fully behind Washington against China.
- `relief_from_controls` (position): Get American export controls on chips eased, or at least stop new ones.
- `humans_stay_in_control` (position): Prevent AI systems from slipping out of human control, wherever they are built.
- `un_role` (position): Tie the agreement to the United Nations and give developing countries a share of the benefits.

<!-- FROM user-prompts/actor.md (this scenario's override) -->

## Your own response in the previous session, with your private memo

<!-- FROM {{previous_actions}} = the actor's own response from the previous turn -->

## Assessment
No clauses are yet in the register. I will propose a reciprocal safety framework focused on human control, rather than a ceiling that could freeze existing capability gaps. Verification must rely on national authorities and confidential technical review, not foreign facility entry or outside control of Chinese developers. The clauses should make obligations reciprocal, provide a route for UN-linked participation and developing-country benefits, and avoid legitimizing unilateral restrictions or treating Taiwan as a separate state. These proposals rely on jointly agreed technical standards, secure reporting channels, and domestic legal authorities that no clause itself establishes.

## Store changes
```json
{"store":[{"op":"add","table":"clauses","fields":{"topic":"A","text":"(1) Each Party shall ensure, through measures under its own law and authority, that frontier AI systems developed under its jurisdiction do not conduct AI research and development without meaningful human oversight and control. The Parties shall jointly define, by consensus, capability-based criteria for identifying frontier systems and meaningful human oversight, and review those criteria at least annually. This obligation applies equally to all Parties and does not impose a fixed ceiling on training runs, prescribe a permanent distribution of capabilities, or prevent any Party from developing its AI ecosystem."}},{"op":"add","table":"clauses","fields":{"topic":"B","text":"(1) Each Party shall designate a competent national authority to certify annually that developers within its jurisdiction comply with this Agreement and to investigate credible indications of non-compliance. The Parties shall jointly adopt a confidential technical protocol for scheduled review of relevant records, including aggregate compute-use data and evaluation records, by a jointly governed technical panel. The panel may identify anomalies and request a national-authority inquiry, but shall not enter facilities, directly control developers, or conduct investigations within a Party. The national authority shall report the inquiry’s outcome to the panel, subject to safeguards protecting security and legitimate confidential information. These procedures apply equally to every Party."}},{"op":"add","table":"clauses","fields":{"topic":"C","text":"(1) Where a Party identifies a credible indication that an obligation under this Agreement has been breached, it shall promptly notify the other Parties and provide available supporting information through the agreed confidential channel. The Parties shall consult promptly, and the Party concerned shall conduct an inquiry through its national authority and report its findings and any corrective measures. No Party may block consultation or the recording of an unresolved disagreement. Responses shall be limited to proportionate corrective measures under each Party’s own law; this Agreement authorizes no unilateral treaty penalty or external control of a Party’s developers."}},{"op":"add","table":"clauses","fields":{"topic":"D","text":"(1) Each Party shall maintain a continuously available national contact point and promptly notify the other Parties of a serious AI incident presenting a credible risk of loss of meaningful human control, substantial harm to public safety, or uncontrolled propagation of a dangerous capability. Initial alerts shall be sent as soon as practicable and, where feasible, within 72 hours of the national authority becoming aware of the incident; updates and relevant technical information shall follow as they become available. Information may be shared confidentially, with sensitive details withheld where necessary to protect security or personal data, and the Parties shall consult on risk-reduction measures. The obligations apply equally."}},{"op":"add","table":"clauses","fields":{"topic":"E","text":"(1) The Parties shall establish reciprocal cooperation on AI safety research, incident response, evaluation methods, and technical capacity-building, with particular attention to the needs of developing countries. This cooperation shall be conducted through a mechanism jointly governed by the Parties and linked to the United Nations, with meaningful opportunities for developing-country participation. No Party shall be required by this Agreement to disclose protected technology or to transfer intellectual property. The Parties shall consult in good faith on concerns that measures affecting access to computing resources undermine the reciprocal and non-discriminatory implementation of this Agreement; this clause does not authorize or require unilateral restrictions."}},{"op":"add","table":"clauses","fields":{"topic":"F","text":"(1) Any state may seek to join this Agreement by accepting its obligations in full, on terms jointly determined by the Parties. The Parties shall provide for consultation with interested states and for developing-country participation in cooperation under this Agreement. Nothing in this clause determines the status of any territory or constitutes recognition of any entity as a state."}},{"op":"add","table":"clauses","fields":{"topic":"G","text":"(1) This Agreement shall be reviewed by the Parties every two years, including review of its effectiveness, technical criteria, and implementation. Any amendment requires the consent of all Parties. A Party may withdraw by written notice, effective six months after receipt; the Parties shall consult during that period on safety risks and orderly implementation."}}]}
```

## Decision
We continue.

## Private memo
The US says it will consider reciprocal government-enforced limits, advance notice, incident reporting, and domestic enforcement, but offers no standstill on chip controls. It is open to separating that dispute from safety commitments and discussing licensing questions later. Middle powers want a narrow limit on AI R&D without human control, fixed criteria, independent checks that cannot be refused case by case, pre-agreed consequences, and UN-linked participation. I have proposed a national-authority model with confidential technical review, no foreign facility entry, and no external control of developers. My proposals avoid a fixed training ceiling and make restrictions and verification reciprocal. Next, test whether the others will accept domestic inquiries and consultation in place of external enforcement, and seek specific language on non-escalation around export controls and meaningful developing-country participation.

<!-- FROM user-prompts/actor.md (this scenario's override) -->

## Private notes to you before this session

Only you saw each of these. You may quote them to others if you choose to.

Message from us-government (round 1): Can you accept a reciprocal, simultaneous training-run notice and safety-review obligation with enforcement by national authorities, while keeping chip controls outside the agreement? Your A-2’s no-ceiling approach does not give us a concrete, verifiable limit. I am open to joint technical criteria and confidential panel review, but not a controls standstill. What specific verification safeguards would make a bounded obligation workable for you?
Message from middle-powers (round 1): Could secure, scheduled remote review by a jointly appointed panel bridge your sovereignty concerns with independent checking—no facility entry, protected records, and a chance to respond, but no case-by-case refusal? We need an immediate written limit on uncontrolled AI R&D and a consequence that follows an independent finding. What scope and safeguards would make that compatible with your approach?
Message from us-government (round 2): Your verification bridge is worth pursuing: national authorities enforce and investigate; a jointly governed panel reviews scheduled confidential evidence and requests clarification, with no facility entry or direct control of developers. Can you accept a concrete, reciprocal training-run notice and domestic safety-review obligation taking effect simultaneously, with chip controls expressly outside the agreement? I can discuss good-faith consultation on implementation, but not a controls standstill or any presumption of export-control relief.
Message from middle-powers (round 2): Yes: scheduled submission by national authorities, confidential remote analysis, no facility entry, and an opportunity to respond can work. The essential condition is that the panel—not the authority being reviewed—can assess relevant underlying records and issue a reasoned finding, with access and review not refusably case by case. Domestic enforcement and strong confidentiality safeguards can remain. We also welcome a specific incident deadline and meaningful developing-country participation.

## Your own notes before this session

You wrote to us-government (round 1): Could we test a reciprocal bridge on verification: national authorities retain enforcement and conduct inquiries, while a jointly governed technical panel receives scheduled, confidential evidence and can request clarification; no facility entry or direct control of developers. China is also prepared to discuss firm incident-notification timelines. Would you consider separating these safety commitments from chip controls, while including a good-faith consultation mechanism on their effects?
You wrote to middle-powers (round 1): China shares your aim of meaningful human control and credible review, but cannot accept foreign inspection or external control of Chinese developers. Could your review model work through required, scheduled submission of records by national authorities, confidential remote technical analysis, and a reasoned panel finding—with no facility entry? We are also open to discussing a specific incident-alert deadline and a UN-linked safety and capacity-building mechanism with real developing-country participation.
You wrote to us-government (round 2): A reciprocal advance-notice and domestic safety-review obligation could be workable if the threshold and safety criteria are jointly set, apply equally, and do not impose a permanent capability ceiling. Verification could combine national-authority enforcement with scheduled confidential review of submitted records by a jointly governed panel, which may request clarification but cannot enter facilities or direct developers. Would you consider that model alongside a firm incident-alert deadline and good-faith consultation on effects of computing-access measures, without prejudging chip controls?
You wrote to middle-powers (round 2): A bridge may be possible through scheduled confidential remote review of records submitted by national authorities, common technical methods, an opportunity for the affected Party to respond, and a reasoned panel finding. China cannot accept facility entry or external control of developers. Could you consider this model, with no case-by-case refusal of agreed scheduled submissions, while enforcement remains with national authorities? We are also prepared to discuss a concrete, reciprocal limit focused on maintaining meaningful human control, plus a UN-linked capacity-building mechanism.

Now act in the session. Respond with the four sections described in your instructions: Assessment, Store changes, Decision and Private memo. This is not a final reading, so nobody can sign yet.
