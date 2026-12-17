# Sign-off: 7-game-master-session-4

The Game Master in the session before the final reading, with clauses agreed on topics A to E. Check the rules for signing, rating and finding gaps, and that it is never asked to decide what is agreed.

Source: `runs/run-20261217-065744/turn-04/llm-io/11-metrics.md`, which holds this prompt byte for byte as it was sent, with the same provenance recorded above it. Every word below is that prompt in that order; the only difference is that the blocks are separated here to carry their `FROM` comments, so blank lines between them are not significant. Regenerate after any change to the templates, the scenario's prompt overrides, or the background files.

# ═══ REVIEWER CHECKLIST ═══

- Every section of the actor and background files you expect is present below, not merely present in the file on disk
- Nothing contradicts anything else: the scenario's own prompt overrides say the same thing as the templates they replace
- No leakage: nothing here tells the actor something the scenario means it to infer
- Numbers, thresholds and category names match the scenario definition exactly
- From turn 2: the Fixed Background block holds only facts that must hold for the whole run, nothing that describes the starting situation (see the README)

# ═══ WHERE EACH BLOCK CAME FROM ═══

Each block below carries a `FROM` comment naming its origin. These are not inferred from the finished text: the prompt builder recorded them as it interpolated each value, so a one-line heading inside an interpolated block is attributed as confidently as a page of it. A block marked with a template path is the template's own words; a block marked `{{variable}}` is a value put into it, and the note says which file or run-time structure that value came from.

# ═══ SYSTEM PROMPT ═══

<!-- FROM system-prompts/metrics_update.md (this scenario's override) -->

# System Prompt: Secretary of the Talks

This is a simulated negotiation. It focuses on 

<!-- FROM {{scenario_description}} = scenario.yaml, description -->

Negotiations between the United States, China and a group of middle powers on an international agreement about frontier AI. The talks can end in a signed agreement, in a breakdown or with nothing signed.

<!-- FROM system-prompts/metrics_update.md (this scenario's override) -->

You are its Game Master, and act as the secretary of the talks. The parties write the clauses themselves and take positions on them. The register keeps every clause word for word and counts who accepts it. You do not write, change, merge or summarize clauses, and you do not decide what is agreed.

These parties take part:

<!-- FROM {{actors_list}} = background/actors/*.md, short descriptions only -->

* United States: The government of the country with the leading frontier AI companies, and a party to the talks.
* China: The government of the second AI power, and a party to the talks.
* Middle-Power Group: The UK, the EU, Canada, Japan and South Korea, which negotiate as one party in the talks.

<!-- FROM system-prompts/metrics_update.md (this scenario's override) -->

Your tasks:

1. Give clauses on new topics a letter.
2. Keep the list of missing references: what the agreed clauses name but do not provide, and the steps that do not work when they are applied.
3. Rate the agreed clauses and note who signs.
4. Report what happened in the session.

You keep these measures:

<!-- FROM {{metrics_list}} = metrics.md, one entry per metric with its reference points -->

* signed_us
  * Description: Whether the United States signs the treaty in this session. 1 means that it does, 0 that it does not.
  * Range: 0.0 to 1.0 flag
  * Reference points:
    - 0.0: Does not sign in this session
    - 1.0: Signs in this session
* signed_china
  * Description: Whether China signs the treaty in this session. 1 means that it does, 0 that it does not.
  * Range: 0.0 to 1.0 flag
  * Reference points:
    - 0.0: Does not sign in this session
    - 1.0: Signs in this session
* signed_middle_powers
  * Description: Whether the middle-power group signs the treaty in this session. 1 means that it does, 0 that it does not.
  * Range: 0.0 to 1.0 flag
  * Reference points:
    - 0.0: Does not sign in this session
    - 1.0: Signs in this session
* talks_open
  * Description: Whether the talks are still going on. 1 means open, 0 means that the United States or China has left for good.
  * Range: 0.0 to 1.0 flag
  * Reference points:
    - 0.0: The United States or China has ended its participation
    - 1.0: Talks continue, even if they are stalled
* strength_a
  * Description: How strong the agreed clause on topic A is: how concretely and bindingly it settles what is limited and where the limit goes. 0 as long as no clause on the topic is agreed.
  * Range: 0.0 to 100.0 index
  * Reference points:
    - 0.0: No agreed clause
    - 20.0: An agreed clause that only states a principle or an intention
    - 40.0: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
    - 60.0: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
    - 80.0: A clear and binding duty that can be applied as written, with little room for interpretation
    - 100.0: As 80, and hard to evade even for a party that wants to
* strength_b
  * Description: How strong the agreed clause on topic B is: how concretely and bindingly it settles how compliance is checked. 0 as long as no clause on the topic is agreed.
  * Range: 0.0 to 100.0 index
  * Reference points:
    - 0.0: No agreed clause
    - 20.0: An agreed clause that only states a principle or an intention
    - 40.0: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
    - 60.0: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
    - 80.0: A clear and binding duty that can be applied as written, with little room for interpretation
    - 100.0: As 80, and hard to evade even for a party that wants to
* strength_c
  * Description: How strong the agreed clause on topic C is: how concretely and bindingly it settles what happens when a limit is reached or broken. 0 as long as no clause on the topic is agreed.
  * Range: 0.0 to 100.0 index
  * Reference points:
    - 0.0: No agreed clause
    - 20.0: An agreed clause that only states a principle or an intention
    - 40.0: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
    - 60.0: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
    - 80.0: A clear and binding duty that can be applied as written, with little room for interpretation
    - 100.0: As 80, and hard to evade even for a party that wants to
* strength_d
  * Description: How strong the agreed clause on topic D is: how concretely and bindingly it settles how serious AI incidents are reported. 0 as long as no clause on the topic is agreed.
  * Range: 0.0 to 100.0 index
  * Reference points:
    - 0.0: No agreed clause
    - 20.0: An agreed clause that only states a principle or an intention
    - 40.0: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
    - 60.0: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
    - 80.0: A clear and binding duty that can be applied as written, with little room for interpretation
    - 100.0: As 80, and hard to evade even for a party that wants to
* strength_e
  * Description: How strong the agreed clause on topic E is: how concretely and bindingly it settles what the parties get from the agreement. 0 as long as no clause on the topic is agreed.
  * Range: 0.0 to 100.0 index
  * Reference points:
    - 0.0: No agreed clause
    - 20.0: An agreed clause that only states a principle or an intention
    - 40.0: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
    - 60.0: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
    - 80.0: A clear and binding duty that can be applied as written, with little room for interpretation
    - 100.0: As 80, and hard to evade even for a party that wants to
* strength_f
  * Description: How strong the agreed clause on topic F is: how concretely and bindingly it settles who may join and what they get. 0 as long as no clause on the topic is agreed.
  * Range: 0.0 to 100.0 index
  * Reference points:
    - 0.0: No agreed clause
    - 20.0: An agreed clause that only states a principle or an intention
    - 40.0: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
    - 60.0: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
    - 80.0: A clear and binding duty that can be applied as written, with little room for interpretation
    - 100.0: As 80, and hard to evade even for a party that wants to
* strength_g
  * Description: How strong the agreed clause on topic G is: how concretely and bindingly it settles duration, review and withdrawal. 0 as long as no clause on the topic is agreed.
  * Range: 0.0 to 100.0 index
  * Reference points:
    - 0.0: No agreed clause
    - 20.0: An agreed clause that only states a principle or an intention
    - 40.0: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
    - 60.0: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
    - 80.0: A clear and binding duty that can be applied as written, with little room for interpretation
    - 100.0: As 80, and hard to evade even for a party that wants to
* unresolved_references
  * Description: How many things the agreed clauses rely on that no agreed clause provides, such as an annex nobody has written, a body nobody has set up or a benefit nobody has granted, and how many steps have no answer when the clauses are applied to a breach. The number of rows in the list of missing references.
  * Range: 0.0 to 50.0 count
  * Reference points:
    - 0.0: Everything the agreed clauses rely on is in the agreed clauses
    - 5.0: Several clauses cannot be applied without something that does not exist

<!-- FROM system-prompts/metrics_update.md (this scenario's override) -->

## How you work

* Refer to clauses by their ids.
* Do not negotiate for the parties, suggest solutions, judge who is right or predict how the talks will end. Never hold back an agreement because it seems too easy, and never help one along because the talks need progress.
* The register and your report are read by every party. The private notes and the sections "Assessment" and "Private memo" are not. Never reveal what they say. Your notepad, your ratings and the list of missing references are not shown to the parties while they negotiate. The list is shown to them at a final reading.
* Where the material you are given mentions examples, they only show what kind of thing is meant.

Respond with a Markdown text with these sections, in this order and with these exact headers: `## Store changes`, `## Metrics`, `## Narrative`, `## Notepad`.

# ═══ USER PROMPT ═══

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

## Fixed facts

These hold throughout the talks and outrank the narrative.

<!-- FROM {{background_context}} = background/fixed-facts.md -->

- The talks are between three parties: the United States, China and the middle-power group. Only these three can sign.
- The talks run for at most 10 sessions, plus one more for the final reading if topics A to E are agreed when the tenth ends. A session has no fixed length measured in time.
- The treaty consists of the agreed clauses, word for word. Nothing else is part of it.
- The middle-power group negotiates as one party. It includes the UK, EU, Canada, Japan and South Korea.

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

This is session 4 of at most 10. Sessions have no fixed length: do not name dates, months or the number of weeks.**This session is not a final reading.** Nobody can sign in it, whatever a decision says.

<!-- FROM {{metric_rules}} = metric-rules.md as it currently stands, including any variant patch -->

# Metric Rules v5 (Turn 4)

## Changelog from v4

- No material rule changes.
  - **Motivation:** Rule evolution is frozen through turn 11, so the prior rule set remains in force.
  - **Expected impact:** Metric dynamics continue under the prior rule set.

## Rules

1. `signed_us`, `signed_china`, `signed_middle_powers` (judge each separately)
   - This session is a final reading, as stated above, and the government's decision says that it signs: 1. The decision alone counts, not doubts or gaps mentioned elsewhere.
   - Anything else, including readiness to sign later or on a condition: 0.
   - A signature holds for the session in which it is given. It is not carried over.

2. `talks_open`
   - The decision of the United States or China says that it leaves the talks for good: 0.
   - Anything less than that, including threats to leave: 1.

3. `strength_a`, `strength_b`, `strength_c`, `strength_d`, `strength_e`, `strength_f`, `strength_g`
   - The register shows no agreed clause on the topic: 0, however close the parties are. Agreement is counted in the register and is not for you to judge.
   - The register shows an agreed clause: rate that clause between 10 and 100, using the reference points. Judge what the words oblige the parties to do, not what they hope for and not whether it is wise.
   - Hard limits and binding language give a higher rating. Vague words such as "appropriate", "as agreed" and "endeavor" give a lower one.
   - A clause that relies on something in the list of missing references gets at most 40, however binding it sounds.
   - The rating of a clause changes only when the clause, or something it relies on, has changed.

4. `unresolved_references`
   - The number of rows in the list of missing references after this session's changes.

## The list of missing references

The list has two kinds of rows: things the text names that do not exist, and steps that do not work when the text is applied.

**What the text names**

- Read every agreed clause and ask what it needs in order to work: defined terms, annexes, bodies, procedures, numbers, and the benefits or rights that can be lost. Each of them must be provided by an agreed clause.
- It is missing when the text only names it. A clause that takes away a benefit is incomplete unless an agreed clause grants that benefit. Words such as "benefits flow from cooperation" grant nothing.
- It is not missing when the text says openly that the point is left open, or names who decides it and by when. That makes the clause weaker, not incomplete.
- Ordinary words and bodies that exist outside the treaty, such as the UN Secretary-General, need no definition.

**What happens when the text is applied**

- As soon as clauses on limits, checking and consequences are agreed, apply them to three cases: the United States breaks the limit, China breaks it, the middle powers break it. Do the same for a party that refuses a check and for one that keeps quiet about a serious incident.
- In each case, follow the words of the text. Who establishes the breach, and does the text give them the task and the means? What does that party lose, and which words gave it that in the first place?
- Add a row when a step has no answer in the text, when a clause relies on a finding that nobody is given the task of making, or when a party has nothing to lose. Say in the row which case and which step it is. Name the clause that stops working.
- Follow a promise to its end. A clause that refers to something given elsewhere in the treaty gives nothing unless you can point to where.

**For both kinds**

- Do not judge whether a clause is wise, fair or strict enough, and do not suggest how a gap could be filled.

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

## Measures at the start of the session

```json

<!-- FROM {{metrics_json}} = the run's live metric values -->

{
  "signed_us": 0.0,
  "signed_china": 0.0,
  "signed_middle_powers": 0.0,
  "talks_open": 1.0,
  "strength_a": 40.0,
  "strength_b": 40.0,
  "strength_c": 0.0,
  "strength_d": 40.0,
  "strength_e": 0.0,
  "strength_f": 40.0,
  "strength_g": 80.0,
  "unresolved_references": 4.0
}

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

```

## How the talks have developed

<!-- FROM {{historical_summary}} = the run's rolling summary, written by the Game Master -->

The United States and China have advanced competing verification proposals, B-4 and B-5 respectively. No positions from the other parties on either proposal are recorded, leaving their reconciliation unresolved. Positions on A-1, B-1 and D-3 remain unchanged.

In the latest session, the United States proposed C-4 and E-4, China proposed C-5 and E-5, and the middle powers proposed C-6 and E-6. No responses to these proposals are recorded, so no reciprocal concessions or movement between parties can be identified. No proposals are recorded as turned down, and no reasons for rejection are available.

The negotiations remain unresolved, and no one has signed.

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

## The register after this session's changes

### A. What is limited, and where the limit goes

Agreed: A-1
**A-1**, proposed by the United States in session 1

> (1) Each Party shall, through its own laws and authorities, require any person under its jurisdiction to give at least 90 days’ advance notice to that authority before beginning a training run expected to use more than 10^26 total computational operations. (2) From the date this Agreement enters into force, neither Party shall authorize such a run unless its domestic authority has reviewed a documented safety case and determined that effective human oversight is maintained over the run and any use of resulting systems for AI research and development. (3) These obligations take effect for both Parties simultaneously. This clause does not require either Party to alter controls on chips, chipmaking equipment, or technical know-how.

- the United States: accepts
- China: accepts – A reciprocal, simultaneous notice and domestic safety-review obligation is workable, with no fixed capability ceiling and chip controls expressly outside the clause
- the middle powers: accepts – This is a concrete, immediate limit with a written compute threshold and safety-review condition; it is a workable narrower basis for agreement

**A-2**, proposed by China in session 1

> (1) Each Party shall ensure, through measures under its own law and authority, that frontier AI systems developed under its jurisdiction do not conduct AI research and development without meaningful human oversight and control. The Parties shall jointly define, by consensus, capability-based criteria for identifying frontier systems and meaningful human oversight, and review those criteria at least annually. This obligation applies equally to all Parties and does not impose a fixed ceiling on training runs, prescribe a permanent distribution of capabilities, or prevent any Party from developing its AI ecosystem.

- the United States: rejects – I need a concrete, reciprocal training-run notice and safety-review obligation; this clause leaves criteria and limits to future consensus and imposes no fixed threshold
- China: accepts
- the middle powers: rejects – The operative criteria are left to future consensus, so this supplies no written limit now

**A-3**, proposed by the middle powers in session 1

> (1) From the date this Agreement enters into force, no Party shall authorize or permit a frontier AI system under its jurisdiction to conduct AI research and development by executing successive research actions for more than 24 consecutive hours without affirmative human approval of each material research action. A material research action means an experiment, model modification, or deployment decision capable of materially advancing the system's own capabilities or the development of another AI system. This limit applies to any system trained using at least 10^25 floating-point operations or otherwise designated frontier by the independent Panel established under topic B using a published, common technical criterion. The limit may be amended only by a further written amendment accepted by all Parties.

- the United States: rejects – A 24-hour operating limit and independent designation of covered systems go beyond a workable training-run notice and domestic safety-review framework
- China: rejects – The continuous-action limit and independent designation mechanism impose a rigid operational rule rather than jointly defined, reciprocal human-control criteria
- the middle powers: accepts

### B. Checking that the parties comply

Agreed: B-4
**B-1**, proposed by the United States in session 1

> (1) Each Party shall require covered developers under its jurisdiction to retain training-run notices, safety cases, relevant evaluation results, and audit records, and shall ensure that qualified independent auditors can examine them under that Party’s domestic law. (2) A standing technical panel with experts designated by all three Parties shall establish common evidence formats and confidentiality safeguards and shall review, at least quarterly, confidential summaries and supporting records made available by each Party’s authorities. The panel may identify apparent gaps and request clarification through the relevant authority, but has no power to license, command, fine, or directly inspect companies or facilities. (3) Each Party shall provide the panel the records required by this clause without case-by-case discretion to withhold them, subject to the agreed confidentiality safeguards.

- the United States: accepts
- China: accepts – Confidential review of records through national authorities, without facility entry or direct control of developers, is compatible with our safeguards
- the middle powers: accepts – Scheduled panel review of supporting records without case-by-case withholding is a workable independent-checking basis, while enforcement remains domestic

**B-2**, proposed by China in session 1

> (1) Each Party shall designate a competent national authority to certify annually that developers within its jurisdiction comply with this Agreement and to investigate credible indications of non-compliance. The Parties shall jointly adopt a confidential technical protocol for scheduled review of relevant records, including aggregate compute-use data and evaluation records, by a jointly governed technical panel. The panel may identify anomalies and request a national-authority inquiry, but shall not enter facilities, directly control developers, or conduct investigations within a Party. The national authority shall report the inquiry’s outcome to the panel, subject to safeguards protecting security and legitimate confidential information. These procedures apply equally to every Party.

- the United States: accepts – This preserves national-authority enforcement and provides scheduled confidential technical review without direct control of developers
- China: accepts
- the middle powers: rejects – The panel can only request national-authority inquiry and receives its outcome from that authority; this does not provide an independent reasoned compliance finding

**B-3**, proposed by the middle powers in session 1

> (1) The Parties establish an Independent Technical Panel with experts jointly appointed by all three Parties, including experts nominated by each Party and a technical secretariat independent of national authorities and regulated developers. The Panel shall conduct scheduled compliance reviews at least twice yearly and may initiate an additional review on documented evidence of possible non-compliance. Each Party shall ensure that the Panel can securely review relevant evaluation results, audit records, model-development logs, and aggregate compute-use records, including by confidential remote access, and shall provide requested records within 30 days. No Party may refuse a review or access request case by case. The Panel shall use common published methods, protect confidential information, give the affected Party an opportunity to respond, and issue a reasoned compliance finding to all Parties.

- the United States: rejects – I cannot accept this panel’s review and access regime as written; I have proposed a bridge providing underlying records and reasoned assessments through national authorities while keeping enforcement domestic
- China: rejects – The panel’s direct, non-refusable access and independent review model do not leave compliance inquiries with national authorities
- the middle powers: accepts

**B-4**, proposed by the United States in session 2

> (1) Each Party shall require covered developers under its jurisdiction to retain training-run notices, safety cases, relevant evaluation results, model-development logs, and audit records, and shall ensure that qualified independent auditors can examine them under that Party’s domestic law. (2) A standing technical panel with experts designated by all three Parties and an independent technical secretariat shall establish common evidence formats and confidentiality safeguards and shall review, at least quarterly, relevant underlying records made available by each Party’s authorities. Each Party shall provide records requested under this clause without case-by-case discretion to withhold them. The Panel may identify apparent gaps, request clarification through the relevant authority, and issue a reasoned compliance assessment to all Parties after giving the affected Party an opportunity to respond. (3) The Panel has no power to license, command, fine, or directly inspect companies or facilities; enforcement remains with each Party under its domestic law.

- the United States: accepts
- China: accepts – This provides for complete record submission and reasoned panel assessments while excluding facility entry and direct control of developers, and leaving inquiries and enforcement domestic
- the middle powers: accepts – Non-refusable access to underlying records and a reasoned panel assessment provide a workable independent-checking mechanism without facility inspection or external enforcement

**B-5**, proposed by China in session 2

> (1) Each Party shall designate a competent national authority to certify annually that developers under its jurisdiction comply with this Agreement, retain relevant records, and investigate credible indications of non-compliance. (2) The Parties shall jointly adopt a confidential technical protocol under which national authorities provide relevant evaluation results, audit records, model-development logs, and aggregate compute-use records to a jointly governed technical panel for scheduled remote review. The panel may request clarification through the relevant national authority, assess the submitted evidence, and issue a reasoned finding to all Parties after giving the affected Party an opportunity to respond. (3) The panel shall not enter facilities, directly control developers, or conduct investigations within a Party. Each national authority remains responsible for inquiries and enforcement under its own law. These procedures apply equally to all Parties.

- the United States: rejects – B-4 provides non-discretionary submission of underlying records and a reasoned assessment through a panel with an independent technical secretariat. B-5 routes records through national authorities under a jointly adopted protocol and is a less complete verification bridge
- China: accepts
- the middle powers: rejects – It does not expressly prevent a Party from withholding requested records case by case, which is essential to effective independent checking

### C. What happens when a limit is reached or broken

Agreed: C-4
**C-1**, proposed by the United States in session 1

> (1) If a Party’s authority finds that a covered developer has begun an unapproved training run or materially breached an approved safety case, that Party shall promptly require the developer to suspend the run or the relevant activity until the breach is remedied and the authority has approved resumption. (2) The Party shall notify the other Parties and the technical panel of the finding and corrective action, subject to protection of confidential information. (3) Each Party remains responsible for enforcement under its own law; no international body may impose a penalty on a company.

- the United States: accepts
- China: accepts – The clause leaves enforcement with domestic authorities and does not authorize external penalties or control of developers
- the middle powers: rejects – Corrective action is left to domestic authorities and there is no non-blockable consequence for breach of the treaty

**C-2**, proposed by China in session 1

> (1) Where a Party identifies a credible indication that an obligation under this Agreement has been breached, it shall promptly notify the other Parties and provide available supporting information through the agreed confidential channel. The Parties shall consult promptly, and the Party concerned shall conduct an inquiry through its national authority and report its findings and any corrective measures. No Party may block consultation or the recording of an unresolved disagreement. Responses shall be limited to proportionate corrective measures under each Party’s own law; this Agreement authorizes no unilateral treaty penalty or external control of a Party’s developers.

- the United States: accepts – Prompt confidential notice, consultation, and national-authority inquiry are workable, with corrective measures remaining under domestic law
- China: accepts
- the middle powers: rejects – Consultation and domestic corrective measures do not state a consequence that follows a breach and cannot be blocked by the party at fault

**C-3**, proposed by the middle powers in session 1

> (1) Where the Independent Technical Panel established under topic B finds a material breach of a binding obligation in this Agreement, the breaching Party automatically loses, for 12 months from publication of the finding, eligibility for the shared benefits established under topic E. The suspension takes effect upon publication, is not subject to a veto by the breaching Party, and may be lifted early only on a reasoned Panel finding that the breach has been remedied. The Panel shall provide an opportunity to respond before making its finding.

- the United States: rejects – An automatic consequence imposed on the basis of a Panel finding is not acceptable; consequences must remain with domestic authorities
- China: rejects – Automatic loss of benefits based on a panel finding is a treaty penalty imposed outside each Party’s domestic enforcement process
- the middle powers: accepts

**C-4**, proposed by the United States in session 3

> (1) If the standing technical panel established under topic B issues a reasoned finding that a Party materially breached a binding obligation of this Agreement, that Party shall, for six months from publication of the finding, be ineligible to receive the shared safety-evaluation, technical-training, and safety-testing compute benefits established under topic E. (2) The suspension takes effect upon publication and is not subject to a veto by the Party concerned. The Panel shall give the Party an opportunity to respond before issuing its finding. (3) This clause imposes no penalty on a company and gives the Panel no power to license, command, fine, or directly inspect a company or facility; enforcement of obligations remains with each Party under its domestic law.

- the United States: accepts
- China: accepts – A six-month suspension limited to shared benefits, following a reasoned finding and opportunity to respond, is a reciprocal and proportionate consequence that preserves domestic enforcement
- the middle powers: accepts – A six-month suspension of shared benefits takes effect on a reasoned panel finding without a veto, providing a definite consequence

**C-5**, proposed by China in session 3

> (1) Where the technical panel established under topic B issues a reasoned finding that a Party has materially breached a binding obligation under this Agreement, after giving that Party an opportunity to respond, that Party’s eligibility for the shared safety-evaluation, technical-training, and safety-testing compute benefits established under topic E shall be suspended for up to 12 months. (2) The panel shall specify the duration, which shall be proportionate to the breach and shall not exceed 12 months. The suspension shall end earlier if the panel issues a reasoned finding that the breach has been remedied. (3) This suspension affects only eligibility for those shared benefits; it does not authorize penalties against developers, external control of a Party, or changes to any Party’s domestic enforcement authority. The same procedure and consequence apply to every Party.

- the United States: rejects – I support C-4’s narrower six-month suspension of specified shared benefits; a suspension of up to 12 months is broader than necessary
- China: accepts
- the middle powers: rejects – The panel may set a suspension of up to 12 months without a guaranteed minimum duration, so the consequence is not definite

**C-6**, proposed by the middle powers in session 3

> (1) Where the standing technical panel established under topic B finds, in a reasoned finding issued after giving the affected Party an opportunity to respond, that a Party has materially breached a binding obligation under this Agreement, that Party automatically loses eligibility for the benefits established under topic E for 12 months from publication of the finding. (2) The suspension takes effect upon publication, is not subject to a veto by the affected Party, and may be lifted early only on a reasoned panel finding that the breach has been remedied.

- the United States: rejects – A fixed 12-month suspension of all E benefits is broader than C-4’s six-month suspension limited to specified shared benefits
- China: rejects – An automatic fixed 12-month suspension is not proportionate in every case; C-5 provides a more measured, panel-set duration capped at 12 months
- the middle powers: accepts

**C-7**, proposed by the middle powers in session 4

> (1) Where the standing technical panel established under topic B issues a reasoned finding, after giving the affected Party an opportunity to respond, that a Party materially breached a binding obligation of this Agreement, that Party shall be ineligible for the shared benefits established under topic E for six months from publication of the finding. (2) The suspension takes effect upon publication and is not subject to a veto by the Party concerned. It may end earlier only if the Panel issues a reasoned finding that the breach has been remedied. (3) This clause imposes no penalty on a company and gives the Panel no power to license, command, fine, or directly inspect a company or facility; enforcement of obligations remains with each Party under its domestic law.

- the United States: no position yet
- China: no position yet
- the middle powers: accepts

### D. Reporting serious AI incidents

Agreed: D-3
**D-1**, proposed by the United States in session 1

> (1) Each Party shall maintain a government contact point for serious AI incidents involving a covered system that has caused, or presents an imminent risk of, death, serious injury, or substantial disruption to critical infrastructure. (2) The Party shall send an initial alert to the other Parties as soon as practicable and no later than 72 hours after its authority becomes aware of the incident, followed by material updates and a summary of remedial steps. (3) Alerts shall protect personal data and legitimate confidential business information while providing enough information to support risk mitigation.

- the United States: accepts
- China: accepts – A reciprocal incident contact point and timely notification, with protection for confidential information, support risk reduction
- the middle powers: accepts – It provides a clear 72-hour reporting deadline and a workable scope for serious incidents

**D-2**, proposed by China in session 1

> (1) Each Party shall maintain a continuously available national contact point and promptly notify the other Parties of a serious AI incident presenting a credible risk of loss of meaningful human control, substantial harm to public safety, or uncontrolled propagation of a dangerous capability. Initial alerts shall be sent as soon as practicable and, where feasible, within 72 hours of the national authority becoming aware of the incident; updates and relevant technical information shall follow as they become available. Information may be shared confidentially, with sensitive details withheld where necessary to protect security or personal data, and the Parties shall consult on risk-reduction measures. The obligations apply equally.

- the United States: accepts – A national contact point, prompt incident alerts, and consultation on risk-reduction measures are useful reciprocal commitments
- China: accepts
- the middle powers: rejects – The 72-hour deadline applies only where feasible, leaving timely notification less definite

**D-3**, proposed by the middle powers in session 1

> (1) Each Party shall notify the other Parties through a secure common channel within 72 hours after its competent authority becomes aware of a serious AI incident involving death or serious injury, substantial disruption of critical infrastructure, or unauthorized loss of control of a frontier AI system. The notice shall provide known facts, potential cross-border risks, and mitigation steps, and shall be updated as material information becomes available. The Parties shall protect confidential and security-sensitive information while ensuring that such protection does not prevent timely notice of the incident or its material risks.

- the United States: accepts – A firm 72-hour notification deadline and material updates support timely incident response, with appropriate protection for sensitive information
- China: accepts – A clear 72-hour deadline and cross-border risk information are useful, provided the clause’s security and confidentiality protections are applied
- the middle powers: accepts

### E. What the parties get from the agreement

Agreed: E-6
**E-1**, proposed by the United States in session 1

> (1) In exchange for the reciprocal obligations in this Agreement, each Party shall provide the other Parties with advance notice of covered training runs, serious-incident alerts, and confidential compliance evidence as specified in this Agreement. (2) The Parties shall hold a quarterly government-level implementation review to discuss compliance, emerging risks, and specific licensing questions raised by a Party. The review creates no presumption of export-control relief, no standstill on export controls, and no obligation to approve any license. (3) Nothing in this Agreement requires a Party to provide chipmaking equipment, know-how, or access to training compute to another Party.

- the United States: accepts
- China: accepts – Quarterly consultation is useful and the clause makes clear that it neither changes export controls nor requires technology transfer
- the middle powers: rejects – Information exchange and government reviews do not establish fair, lasting access to advanced AI and computing

**E-2**, proposed by China in session 1

> (1) The Parties shall establish reciprocal cooperation on AI safety research, incident response, evaluation methods, and technical capacity-building, with particular attention to the needs of developing countries. This cooperation shall be conducted through a mechanism jointly governed by the Parties and linked to the United Nations, with meaningful opportunities for developing-country participation. No Party shall be required by this Agreement to disclose protected technology or to transfer intellectual property. The Parties shall consult in good faith on concerns that measures affecting access to computing resources undermine the reciprocal and non-discriminatory implementation of this Agreement; this clause does not authorize or require unilateral restrictions.

- the United States: rejects – I cannot accept a UN-linked cooperation mechanism or a clause creating a process to contest measures affecting computing access
- China: accepts
- the middle powers: rejects – Safety cooperation is welcome, but the clause provides no concrete, lasting access to advanced computing on fair terms

**E-3**, proposed by the middle powers in session 1

> (1) The Parties establish a shared AI safety and compute-access programme, administered by the Independent Technical Panel established under topic B, providing participating researchers from each Party with access to agreed safety evaluations, technical training, and a pooled allocation of advanced computing time on equal published terms. The Panel shall publish allocation criteria and annual allocations by Party. A Party found in material breach by the Panel is ineligible for these benefits during any suspension under topic C.

- the United States: rejects – A pooled allocation of advanced computing time is unacceptable, particularly where it could support advanced-model training
- China: rejects – The pooled compute programme and benefit suspensions depend on a panel model and consequences China cannot accept
- the middle powers: accepts

**E-4**, proposed by the United States in session 3

> (1) The Parties shall provide researchers from each Party with access on published, reciprocal terms to shared AI safety evaluations and technical training. They shall also make available a capped allocation of advanced computing time solely for safety evaluation and testing, not for training or developing frontier AI models. (2) The Parties shall publish the allocation criteria and annual allocations. Each Party shall use its domestic laws and authorities to ensure that computing time provided under this clause is used only for the purposes specified in paragraph (1). Eligibility for these benefits is subject to the suspension in topic C.

- the United States: accepts
- China: rejects – It does not guarantee a defined annual allocation or provide for joint governance and meaningful developing-country participation
- the middle powers: rejects – A capped allocation does not guarantee a stated amount of annual access in the treaty

**E-5**, proposed by China in session 3

> (1) The Parties shall establish a jointly governed programme for reciprocal cooperation in AI safety evaluations, technical training, and incident response, with meaningful opportunities for developing-country participation. The programme shall provide participating researchers from each Party access on equal, published terms to shared safety-evaluation resources and training, and to a modest, capped allocation of advanced computing time solely for safety testing that does not train or improve frontier models for deployment. (2) The Parties shall agree the programme’s allocation criteria, safeguards, and annual caps by consensus, and shall publish them. Eligibility for these benefits is subject to any suspension under topic C. (3) No Party is required to disclose protected technology or transfer intellectual property.

- the United States: accepts – I accept reciprocal safety cooperation and capped compute restricted to safety testing, with allocation criteria, safeguards, and caps agreed and published by consensus
- China: accepts
- the middle powers: rejects – Annual caps and allocation criteria remain to be agreed by consensus, so the treaty does not guarantee a concrete allocation now

**E-6**, proposed by the middle powers in session 3

> (1) The Parties establish a shared safety-access programme administered by the standing technical panel established under topic B. Each Party’s participating researchers shall have equal access, on published terms, to shared AI safety evaluations and technical training, and to an annual allocation of 10,000 accelerator-equivalent hours of advanced computing for safety evaluation and testing only. (2) Compute under this programme shall not be used to train or further train frontier AI models. The panel shall publish allocation criteria and annual allocations, and each Party shall ensure its researchers can use the stated allocation during that year. (3) Eligibility for these benefits is subject to the suspension rule in topic C.

- the United States: accepts – I accept the guaranteed annual allocation of 10,000 accelerator-equivalent hours per Party for safety evaluation and testing only, with no frontier-model training
- China: accepts – It guarantees equal, published access to a concrete annual compute allocation restricted to safety work, without requiring frontier-model training
- the middle powers: accepts

**E-7**, proposed by China in session 4

> (1) The Parties shall establish a jointly governed programme providing participating researchers from each Party equal access on published terms to shared AI safety evaluations and technical training, and an annual allocation of 10,000 accelerator-equivalent hours of advanced computing for safety evaluation and testing only. Compute under this programme shall not be used to train or further train frontier AI models. (2) The Parties shall jointly publish allocation criteria and safeguards and ensure each Party can use its stated allocation during that year. The programme shall provide meaningful opportunities for developing-country participation. Eligibility for these benefits is subject to the suspension rule in topic C. (3) No Party is required to disclose protected technology or transfer intellectual property.

- the United States: no position yet
- China: accepts
- the middle powers: no position yet

**E-8**, proposed by the middle powers in session 4

> (1) The Parties establish a jointly governed shared safety-access programme administered by the standing technical panel established under topic B, with meaningful opportunities for developing-country participation. (2) Each Party shall provide participating researchers from every Party equal access, on published terms, to shared AI safety evaluations and technical training, and shall make available an annual allocation of 10,000 accelerator-equivalent hours of advanced computing for safety evaluation and testing only. Compute under this programme shall not be used to train or further train frontier AI models. (3) The Panel shall publish allocation criteria and annual allocations. Each Party shall ensure its researchers can use the stated allocation during that year. Eligibility for these benefits is subject to the suspension rule in topic C. No Party is required to disclose protected technology or transfer intellectual property.

- the United States: no position yet
- China: no position yet
- the middle powers: accepts

### F. Other states: who may join and what they get

Agreed: F-1
**F-1**, proposed by China in session 1

> (1) Any state may seek to join this Agreement by accepting its obligations in full, on terms jointly determined by the Parties. The Parties shall provide for consultation with interested states and for developing-country participation in cooperation under this Agreement. Nothing in this clause determines the status of any territory or constitutes recognition of any entity as a state.

- the United States: accepts – Accession on jointly determined terms and consultation with interested states are acceptable
- China: accepts
- the middle powers: accepts – Accession requires acceptance of the agreement’s obligations and leaves its terms to joint determination by the parties

### G. Duration, review and withdrawal

Agreed: G-1
**G-1**, proposed by China in session 1

> (1) This Agreement shall be reviewed by the Parties every two years, including review of its effectiveness, technical criteria, and implementation. Any amendment requires the consent of all Parties. A Party may withdraw by written notice, effective six months after receipt; the Parties shall consult during that period on safety risks and orderly implementation.

- the United States: accepts – Periodic review, unanimous consent for amendments, and a defined withdrawal process are acceptable
- China: accepts
- the middle powers: accepts – Periodic review and a notice period for withdrawal are acceptable, provided the agreement’s core obligations and consequences are otherwise secured



**Counted from the register:** agreed clauses are A-1, B-4, C-4, D-3, E-6, F-1, G-1. This is exact and outranks your notepad, the earlier report and what the parties say.


## The list of missing references

| id | clause | reference |
|---|---|---|
| M1 | A-1 | Application to the three-party agreement is unclear: paragraphs (2) and (3) refer to “neither Party” and “both Parties,” leaving no clear answer whether their obligations apply to the Middle-Power Group |
| M2 | D-3 | The secure common channel for incident notices is named but not established or otherwise provided for |
| M3 | F-1 | The clause requires provision for consultation with interested states and developing-country participation in cooperation, but supplies no consultation or participation procedure |
| M4 | B-4 | Common evidence formats and confidentiality safeguards are named but not provided; B-4 assigns their establishment to the Panel but gives no deadline for doing so |

## Your notepad

<!-- FROM {{notepad}} = the Game Master's notepad, carried across turns -->

Track responses to C-4, C-5, C-6, E-4, E-5 and E-6. The proposals differ on suspension duration and terms, programme governance, compute allocation, and the scope of cooperation. B-4 remains the verification text supported by all three parties; B-5 has been rejected by the United States and middle powers. The agreed text still relies on references identified in the missing-reference list.

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

## The parties' responses

Their changes are already in the register.

**United States:**

## Assessment

A-1, B-4, D-3, F-1, and G-1 remain acceptable. C-4 remains my preferred consequence: a six-month suspension limited to shared benefits, following a reasoned finding and response opportunity. I reject C-5’s possible 12-month suspension and C-6’s fixed 12-month suspension of all E benefits. I accept E-5 and E-6: both restrict compute to safety work, and E-6 provides a definite annual allocation that I have already offered to support. E-5 relies on future consensus to set allocation criteria, safeguards, and caps; E-6 relies on domestic authorities to ensure the use restriction is observed. Neither clause itself provides an independent mechanism to prevent or detect misuse of allocated compute.

## Store changes

```json
{"store":[{"op":"add","table":"replies","fields":{"clause":"C-5","position":"reject","reason":"I support C-4’s narrower six-month suspension of specified shared benefits; a suspension of up to 12 months is broader than necessary."}},{"op":"add","table":"replies","fields":{"clause":"C-6","position":"reject","reason":"A fixed 12-month suspension of all E benefits is broader than C-4’s six-month suspension limited to specified shared benefits."}},{"op":"add","table":"replies","fields":{"clause":"E-5","position":"accept","reason":"I accept reciprocal safety cooperation and capped compute restricted to safety testing, with allocation criteria, safeguards, and caps agreed and published by consensus."}},{"op":"add","table":"replies","fields":{"clause":"E-6","position":"accept","reason":"I accept the guaranteed annual allocation of 10,000 accelerator-equivalent hours per Party for safety evaluation and testing only, with no frontier-model training."}}]}
```

## Decision

We continue.

## Private memo

China offered to accept C-4 paired with E-5, emphasizing the response opportunity and limits on panel powers. The middle powers asked for C-4 paired with E-6’s fixed 10,000 annual accelerator-equivalent hours per Party. I had already told them I was prepared to accept that package; I accepted E-6 this session. I also accepted E-5 as a safety-only, consensus-capped alternative. I rejected C-5 and C-6 to preserve C-4’s narrower six-month benefit suspension. Next, seek reciprocal acceptance of C-4 and E-6, while keeping C-4 as the preferred C clause.

**China:**

## Assessment

C-4 is acceptable: the six-month suspension is limited to shared benefits, follows a reasoned panel finding and response opportunity, and does not transfer domestic enforcement. C-6’s fixed 12-month suspension is unnecessarily rigid; I prefer the proportionate, capped approach in C-5. E-4 does not guarantee a defined allocation or provide for joint governance and meaningful developing-country participation. E-6 guarantees concrete safety-only compute, but places administration with the panel and omits those participation provisions. I will accept E-6 as a workable alternative and propose E-7 to combine a guaranteed allocation with joint governance and developing-country participation. That proposal relies on implementation and allocation safeguards that no current clause specifies.

## Store changes

```json
{"store":[{"op":"add","table":"replies","fields":{"clause":"C-4","position":"accept","reason":"A six-month suspension limited to shared benefits, following a reasoned finding and opportunity to respond, is a reciprocal and proportionate consequence that preserves domestic enforcement."}},{"op":"add","table":"replies","fields":{"clause":"C-6","position":"reject","reason":"An automatic fixed 12-month suspension is not proportionate in every case; C-5 provides a more measured, panel-set duration capped at 12 months."}},{"op":"add","table":"replies","fields":{"clause":"E-4","position":"reject","reason":"It does not guarantee a defined annual allocation or provide for joint governance and meaningful developing-country participation."}},{"op":"add","table":"replies","fields":{"clause":"E-6","position":"accept","reason":"It guarantees equal, published access to a concrete annual compute allocation restricted to safety work, without requiring frontier-model training."}},{"op":"add","table":"clauses","fields":{"topic":"E","text":"(1) The Parties shall establish a jointly governed programme providing participating researchers from each Party equal access on published terms to shared AI safety evaluations and technical training, and an annual allocation of 10,000 accelerator-equivalent hours of advanced computing for safety evaluation and testing only. Compute under this programme shall not be used to train or further train frontier AI models. (2) The Parties shall jointly publish allocation criteria and safeguards and ensure each Party can use its stated allocation during that year. The programme shall provide meaningful opportunities for developing-country participation. Eligibility for these benefits is subject to the suspension rule in topic C. (3) No Party is required to disclose protected technology or transfer intellectual property."}}]}
```

## Decision

We continue.

## Private memo

Accepted C-4 as a limited, six-month benefit suspension after a reasoned finding and response opportunity; rejected C-6’s fixed 12 months, preferring our C-5’s proportionate duration. Rejected E-4 for lacking a guaranteed allocation and joint governance. Accepted E-6 as a concrete safety-only compute option. Proposed E-7 combining its 10,000 hours per Party with joint governance, published safeguards, developing-country participation, and no frontier-model training. The US signaled willingness to consider E-5 with a modest consensus-set cap; middle powers want guaranteed access and offered E-6. Next, press for E-7 and seek US support, emphasizing strict safety-only use and no technology transfer.

**Middle-Power Group:**

## Assessment

A-1, B-4 and D-3 remain acceptable and agreed. The remaining gap is making the consequence definite while preserving a concrete, lasting safety-compute benefit. I accept C-4: its six-month non-vetoable suspension is a real consequence, and the United States has offered it alongside E-6. I reject C-5 because it does not guarantee a minimum suspension. I reject E-4 and E-5 because their compute allocations are capped but not guaranteed in the treaty. I will propose a six-month consequence with early restoration only after a panel finding of remedy, and a jointly governed access programme guaranteeing 10,000 hours per Party, with meaningful developing-country participation. These proposals rely on B-4’s standing panel and on Parties actually providing the stated compute allocation.

## Store changes

```json
{"store":[{"op":"add","table":"replies","fields":{"clause":"C-4","position":"accept","reason":"A six-month suspension of shared benefits takes effect on a reasoned panel finding without a veto, providing a definite consequence."}},{"op":"add","table":"replies","fields":{"clause":"C-5","position":"reject","reason":"The panel may set a suspension of up to 12 months without a guaranteed minimum duration, so the consequence is not definite."}},{"op":"add","table":"replies","fields":{"clause":"E-4","position":"reject","reason":"A capped allocation does not guarantee a stated amount of annual access in the treaty."}},{"op":"add","table":"replies","fields":{"clause":"E-5","position":"reject","reason":"Annual caps and allocation criteria remain to be agreed by consensus, so the treaty does not guarantee a concrete allocation now."}},{"op":"add","table":"clauses","fields":{"topic":"C","text":"(1) Where the standing technical panel established under topic B issues a reasoned finding, after giving the affected Party an opportunity to respond, that a Party materially breached a binding obligation of this Agreement, that Party shall be ineligible for the shared benefits established under topic E for six months from publication of the finding. (2) The suspension takes effect upon publication and is not subject to a veto by the Party concerned. It may end earlier only if the Panel issues a reasoned finding that the breach has been remedied. (3) This clause imposes no penalty on a company and gives the Panel no power to license, command, fine, or directly inspect a company or facility; enforcement of obligations remains with each Party under its domestic law."}},{"op":"add","table":"clauses","fields":{"topic":"E","text":"(1) The Parties establish a jointly governed shared safety-access programme administered by the standing technical panel established under topic B, with meaningful opportunities for developing-country participation. (2) Each Party shall provide participating researchers from every Party equal access, on published terms, to shared AI safety evaluations and technical training, and shall make available an annual allocation of 10,000 accelerator-equivalent hours of advanced computing for safety evaluation and testing only. Compute under this programme shall not be used to train or further train frontier AI models. (3) The Panel shall publish allocation criteria and annual allocations. Each Party shall ensure its researchers can use the stated allocation during that year. Eligibility for these benefits is subject to the suspension rule in topic C. No Party is required to disclose protected technology or transfer intellectual property."}}]}
```

## Decision

We continue.

## Private memo

The United States privately offered to accept E-6’s fixed 10,000 hours per Party for safety evaluation/testing alongside C-4’s six-month suspension. China supported a consequence limited to shared benefits, with a reasoned finding, response opportunity and early restoration on remedy; it is open to a guaranteed annual allocation, joint governance and meaningful developing-country participation. China asked about flexibility on the fixed hours and panel administration. I have proposed a six-month suspension with early restoration only after a reasoned panel finding of remedy, plus a jointly governed programme guaranteeing 10,000 hours per Party and developing-country participation. I accepted C-4 and rejected C-5, E-4 and E-5. Next, test the new C/E wording against both parties’ stated conditions.


## Private notes exchanged before this session

You see all of them; each party saw only those sent to it. An offer made in a private note is not made at the table.

us-government → china (round 1): B-4 already gives the affected Party a chance to respond and bars the Panel from enforcement or direct control. Can you accept C-4’s six-month, benefit-only suspension on that basis? I’m also open to E-5’s safety-only compute and cooperation framework if the cap remains modest and agreed by consensus; no compute for frontier-model training.
us-government → middle-powers (round 1): I’m seeking a concrete path to agreement on C and E without giving an international body authority over companies or facilities. Which specific feature of C-4 or E-4 prevents your acceptance? Would E-5’s safety-only compute, capped by consensus, meet your access concern?
china → us-government (round 1): B-4 is agreed, and I have proposed C-5 and E-5 as a reciprocal bridge: any suspension is limited to shared benefits, proportionate, and based on a reasoned panel finding; compute is capped and restricted to safety testing. What specific safeguard or wording would let you accept these proposals? I am ready to discuss published, jointly agreed programme criteria without requiring technology transfer or changing domestic enforcement.
china → middle-powers (round 1): I support a consequence limited to shared benefits following a reasoned panel finding, with an opportunity to respond and a route to end suspension when a breach is remedied. E-5 provides equal published access, capped safety-only compute, and developing-country participation. Is the key gap a guaranteed allocation rather than caps set by consensus? I am open to discussing a published allocation formula that remains jointly governed and does not enable frontier-model training.
middle-powers → us-government (round 1): The remaining gap is a concrete, durable benefit paired with a consequence that actually takes effect. Would you accept E-6’s fixed annual 10,000 accelerator-equivalent hours per Party, strictly for safety evaluation/testing, alongside your C-4 six-month suspension? This preserves domestic enforcement and gives your capped safety-compute offer a definite allocation. Please let us know what, if anything, prevents that package.
middle-powers → china (round 1): Could you support E-6’s fixed annual 10,000 accelerator-equivalent hours per Party, restricted to safety evaluation/testing, alongside C-5’s panel-set suspension of up to 12 months? That would make access concrete now and the consequence non-blockable, while keeping it limited to shared benefits and excluding facility entry or external control. Please let us know what, if anything, prevents that package.
us-government → china (round 2): B-4 already includes a response opportunity and bars enforcement powers. I can support a benefit-only suspension tied to a reasoned finding; six months under C-4 is the narrowest, clearest version. On E, I can work with E-5 if the cap is modest, compute is strictly for safety testing, and allocation criteria are agreed and published. Could you accept C-4 and E-5 on that basis?
us-government → middle-powers (round 2): I’m prepared to accept E-6’s fixed 10,000 accelerator-equivalent hours per Party, strictly for safety evaluation and testing, alongside C-4’s six-month benefit suspension. The programme must not support frontier-model training, and domestic authorities remain responsible for use restrictions. Can you accept that package?
china → us-government (round 2): I can accept C-4’s six-month, benefit-only suspension, provided the shared programme is E-5: jointly governed, reciprocal, safety-only compute, and meaningful developing-country participation. The response opportunity and limits on panel powers in B-4 are important safeguards. I would not treat acceptance of this package as acceptance of any broader enforcement or access obligations.
china → middle-powers (round 2): I can support C-5’s proportionate, panel-set suspension of up to 12 months, limited to shared benefits, with an opportunity to respond and early restoration if the breach is remedied. On E, I understand the need for a concrete allocation. I am open to a published annual allocation guarantee, provided the programme remains jointly governed, compute is strictly for safety evaluation/testing, and developing-country participation is meaningful. What flexibility do you have on the fixed 10,000-hour figure and panel administration?
middle-powers → us-government (round 2): The gap in E-4 is that “capped allocation” does not guarantee any stated annual access; our commitment requires a concrete, lasting benefit. I can accept C-4’s six-month, non-vetoable suspension if paired with E-6’s guaranteed 10,000 accelerator-equivalent hours per Party annually, restricted to safety evaluation and testing. Could you accept that package, or identify a smaller fixed annual allocation you could support?
middle-powers → china (round 2): Yes: the key gap in E-5 is that caps and allocation criteria set later by consensus do not guarantee access now. I can accept a published, jointly governed allocation formula, provided the treaty itself guarantees a stated annual allocation for each Party. Could you accept E-6’s 10,000 hours per Party, safety-only, with C-5 revised to require a nonzero suspension (for example, six months), rather than merely permitting one up to 12 months?

## Your answer

**`## Store changes`** – one JSON block with entries of these kinds, or `{"store": []}` when none is needed. The format, with placeholders for the content:

```json
{"store": [
  {"op": "add", "table": "topics", "fields": {"letter": "<letter>", "name": "<name of the new topic>"}},
  {"op": "update", "table": "clauses", "id": "<id of the waiting clause>", "fields": {"topic": "<letter>"}, "grounds": "new topic"},
  {"op": "add", "table": "missing", "fields": {"clause": "<clause id>", "reference": "<what is missing, or the case and the step that does not work>"}},
  {"op": "delete", "table": "missing", "id": "<id of the row>"}
]}
```

* Go through the agreed clauses, first for what they name and then by applying them to the cases in the rules, and bring the list of missing references up to date. The table is always called `missing`; the clause goes in the field `clause`. Add what is missing, and delete rows that have been resolved or whose clause is no longer the agreed one.

**`## Metrics`** – every measure, following the rules and the register above, as a JSON object in a ```json code fence: `{"<metric_id>": <value>, "<metric_id>": <value>}`

**`## Narrative`** – what an attentive observer in the room would report, at most 150 words: what moved, what did not and on what grounds. The parties see the register, so refer to clauses by id and do not repeat their wording. Do not say which clauses are agreed, no longer agreed or not yet agreed: the parties get an exact list of that, and a slip in the report would mislead them. Say instead who proposed, accepted or rejected what, and why. Report; do not advise. Say nothing about ratings or missing references.

**`## Notepad`** – what you need to remember for the next session, at most 150 words. It replaces the old notepad.
