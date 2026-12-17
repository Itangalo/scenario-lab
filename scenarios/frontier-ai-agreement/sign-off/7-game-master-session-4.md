# Sign-off: 7-game-master-session-4

The Game Master in the session before the final reading, with clauses agreed on topics A to E. Check the rules for signing, rating and finding gaps, and that it is never asked to decide what is agreed.

Source: `runs/run-20261217-084655/turn-04/llm-io/11-metrics.md`, which holds this prompt byte for byte as it was sent, with the same provenance recorded above it. Every word below is that prompt in that order; the only difference is that the blocks are separated here to carry their `FROM` comments, so blank lines between them are not significant. Regenerate after any change to the templates, the scenario's prompt overrides, or the background files.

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
- The talks run for at most 12 sessions. Clauses can be proposed in sessions 1 to 10. In session 11, the parties can only accept or reject clauses that are in the register, or sign if it is a final reading. Session 12 is held only if topics A to E are all agreed when the eleventh ends. The text is then locked, and the parties can only sign or decline. A session has no fixed length measured in time.
- The treaty consists of the agreed clauses, word for word. Nothing else is part of it.
- The middle-power group negotiates as one party. It includes the UK, EU, Canada, Japan and South Korea.

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

This is session 4 of at most 12. Sessions have no fixed length: do not name dates, months or the number of weeks.**This session is not a final reading.** Nobody can sign in it, whatever a decision says.

<!-- FROM {{metric_rules}} = metric-rules.md as it currently stands, including any variant patch -->

# Metric Rules v5 (Turn 4)

## Changelog from v4

- No material rule changes.
  - **Motivation:** Rule evolution is frozen through turn 12, so the prior rule set remains in force.
  - **Expected impact:** Metric dynamics continue under the prior rule set.

## Rules

1. `signed_us`, `signed_china`, `signed_middle_powers` (judge each separately)
   - This session is a final reading, as stated above, and the government's decision says that it signs: 1. The decision alone counts, not doubts or gaps mentioned elsewhere.
   - Anything else, including readiness to sign later or on a condition: 0.
   - A signature holds for the session in which it is given. It is not carried over.

2. `talks_open`
   - The decision of the United States or China says that it leaves the talks for good: 0.
   - Anything less than that, including threats to leave: 1.
   - Only the United States and China count here. If the middle powers leave and these two stay: 1.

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
  "strength_f": 0.0,
  "strength_g": 0.0,
  "unresolved_references": 3.0
}

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

```

## How the talks have developed

<!-- FROM {{historical_summary}} = the run's rolling summary, written by the Game Master -->

The United States previously put forward A-1, B-1, C-1, D-1 and E-1, then added B-4, E-4 and E-6. China put forward A-2, B-2, D-2 and E-2, then added E-5. The middle powers put forward A-3, B-3, C-2, D-3 and E-3, then added B-5 and C-3.

On B-4, China and the middle powers have now recorded acceptance, joining the United States. No reciprocal trade-off was recorded. The United States recorded acceptance of its E-6 proposal; China and the middle powers have not stated positions. The middle powers proposed C-3, with no positions yet from the United States or China.

China rejected E-4, citing its asymmetric notice requirement and discretionary U.S. consultation; the middle powers also rejected it, citing asymmetry and unreliable reciprocal benefits. Other proposals remain unresolved, with no additional positions, cross-party movement, or reasons for rejection recorded. The United States and China have said they will continue talks.

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

## The register after this session's changes


### A. What is limited, and where the limit goes

Agreed: A-1
**A-1**, proposed by the United States in session 1

> (1) Each Party shall require frontier AI developers under its jurisdiction to ensure that an AI system conducting AI research or development does not execute a continuous cycle of designing, conducting, and evaluating research actions for more than 24 hours without documented review and authorization by a human responsible for that work. (2) This obligation applies on the same date and on identical terms to the United States and China, and neither is bound unless both are bound. It applies to covered developers in the Middle-Power Group on that same date. (3) Nothing in this clause limits model capability, ordinary AI services, or human-directed research.

- the United States: accepts
- China: accepts – The 24-hour review requirement is reciprocal, simultaneous, and does not cap model capability or development pace
- the middle powers: accepts – This sets a written, equal 24-hour human-review limit. We can accept it as a modest binding limit

**A-2**, proposed by China in session 1

> (1) Each Party shall ensure that frontier AI systems under its jurisdiction cannot conduct frontier AI research or initiate consequential external actions without meaningful human authorization and the ability of responsible humans to halt the activity. The obligation applies equally to all Parties and does not set a cap on model capability, compute, or the relative pace of development.

- the United States: accepts – We can accept a reciprocal human-authorization safeguard that does not cap capability, compute, or the pace of development
- China: accepts
- the middle powers: rejects – Meaningful authorization and a power to halt are important, but this clause does not set a written limit or criterion for when human review is required
- If all three accept A-2, it replaces A-1 in the treaty, and what A-1 gives or requires no longer applies.

**A-3**, proposed by the middle powers in session 1

> (1) From the date this Agreement enters into force, each Party shall ensure that no frontier AI system developed, controlled, or operated within its jurisdiction conducts a continuous AI research or development task for more than 24 consecutive hours without a human researcher reviewing the work and affirmatively authorizing the next phase. A task includes designing, testing, or implementing changes to AI models, training methods, or AI research systems. Review and authorization must occur before the system continues the task beyond 24 hours; automated approval does not count. This limit applies equally to every Party and may be amended only by a written amendment accepted by all Parties.

- the United States: rejects – The clause imposes a rigid 24-hour limit across a broader set of research tasks than the narrower, documented review safeguard we have proposed
- China: rejects – This imposes a broader affirmative-authorization regime across research tasks and is more restrictive than the reciprocal, documented review limit China can support
- the middle powers: accepts
- If all three accept A-3, it replaces A-1 in the treaty, and what A-1 gives or requires no longer applies.

### B. Checking that the parties comply

Agreed: B-4
**B-1**, proposed by the United States in session 1

> (1) Each Party shall establish domestic procedures to verify compliance with Topic A, including confidential review of standardized records kept by covered developers concerning research cycles, human reviews, and authorizations. (2) A Party may request a focused check where records or other credible information indicate possible noncompliance. The Party whose jurisdiction is concerned shall conduct the check through its own designated officials or auditors and provide the requesting Parties a confidential summary of its findings and the records reviewed. No international body may inspect facilities, direct companies, license activity, or impose penalties. (3) The Parties shall establish a confidential technical panel of government-appointed experts to develop common record formats and review the summaries for consistency; the panel has no investigative or enforcement powers.

- the United States: accepts
- China: accepts – Checks remain with national authorities, records are confidential, and no international body may inspect facilities or direct developers
- the middle powers: rejects – Checks conducted by the party being checked, with no independent audit that cannot be refused case by case, do not meet our minimum for independent checking
- B-4 is newer and counts for as long as all three accept it.

**B-2**, proposed by China in session 1

> (1) Each Party shall conduct compliance checks through its own designated authorities and provide standardized, confidential technical records sufficient to assess compliance with this Agreement. A balanced technical panel, appointed jointly by the Parties on an equal basis, may review those records, request clarification, and publish consensus or separately stated findings. No foreign inspector may enter a facility, and the panel has no authority over developers or facilities. Each Party shall have an opportunity to respond to adverse evidence before findings are issued.

- the United States: accepts – Nationally conducted checks, confidential records, and a panel without authority over facilities or developers are acceptable
- China: accepts
- the middle powers: rejects – The panel can review records and request clarification, but checks remain national and the clause does not provide mandatory independent checking that cannot be refused case by case
- B-4 is newer and counts for as long as all three accept it.

**B-3**, proposed by the middle powers in session 1

> (1) Compliance with the limit in Topic A shall be checked by independent technical reviewers jointly appointed by the Parties, with equal representation nominated by each Party and a chair selected unanimously. Reviewers may examine standardized records of covered AI research activity, including relevant compute and task-authorization logs, and may require a targeted audit by an auditor independent of the Party being checked. Each Party shall ensure access to the relevant records and auditors, subject to confidentiality safeguards, and shall not refuse a check case by case. Reviewers shall issue a reasoned compliance finding after giving the Party concerned an opportunity to respond. A Party may not prevent the check or finding by withholding consent.

- the United States: rejects – We cannot accept a verification mechanism that gives independent reviewers power to require audits and issue findings over a Party's objection
- China: rejects – A mandatory independent audit that cannot be refused case by case gives external reviewers authority over checks involving Chinese developers
- the middle powers: accepts
- B-4 is newer and counts for as long as all three accept it.

**B-4**, proposed by the United States in session 2

> (1) Each Party shall conduct compliance checks through its own designated authorities and provide standardized, confidential technical records sufficient to assess compliance with Topic A. (2) The Parties shall jointly appoint independent technical reviewers, with equal representation nominated by each Party and a chair selected unanimously, to review those records and request clarification. (3) Where credible information indicates possible noncompliance, the reviewers may require a targeted audit conducted within the jurisdiction concerned by an auditor independent of that Party's government. The Party concerned shall not refuse such an audit case by case and shall provide relevant records to the auditor, subject to confidentiality safeguards. No foreign official may enter a facility, and the reviewers have no authority over developers or facilities. (4) Reviewers shall issue a reasoned finding after giving the Party concerned an opportunity to respond.

- the United States: accepts
- China: accepts – This is a workable sovereignty-respecting bridge: audits remain within the checked Party’s jurisdiction, and no foreign official may enter a facility
- the middle powers: accepts – Independent reviewers can require a targeted audit that cannot be refused case by case, while audits remain domestic and no foreign official may enter a facility. This is a workable verification bridge

**B-5**, proposed by the middle powers in session 2

> (1) Compliance with the limit in Topic A shall be checked by independent technical reviewers jointly appointed by the Parties, with equal representation nominated by each Party and a chair selected unanimously. Reviewers may examine standardized records of covered AI research activity, including relevant compute and task-authorization logs, and may require a targeted audit by an auditor independent of the Party and developers being checked. The audit shall be conducted within the checked Party’s jurisdiction under its domestic procedures; no foreign official is entitled to enter a facility. Each Party shall ensure access to relevant records and auditors, subject to confidentiality safeguards, and shall not refuse a check case by case. Reviewers shall issue a reasoned compliance finding after giving the Party concerned an opportunity to respond. A Party may not prevent the check or finding by withholding consent.

- the United States: rejects – This goes beyond the domestic-audit bridge: it requires access to records and auditors and findings that cannot be blocked. B-4 offers independent review and targeted domestic audits without that broader commitment
- China: rejects – The reviewers can require audits and issue findings that the checked Party cannot prevent by withholding consent; this gives external reviewers authority over checks involving Chinese developers
- the middle powers: accepts
- If all three accept B-5, it replaces B-4 in the treaty, and what B-4 gives or requires no longer applies.

### C. What happens when a limit is reached or broken

Agreed: C-3
**C-1**, proposed by the United States in session 1

> (1) Each Party shall enforce Topic A through its own laws and authorities. On receiving credible evidence of a possible breach, the concerned Party shall promptly investigate and inform the other Parties of the status and outcome, subject to protection of confidential information. (2) The Parties shall consult promptly on a material suspected breach and may agree proportionate reciprocal measures, including suspension of benefits provided under Topic E. No international body may determine a breach or impose a measure.

- the United States: accepts
- China: accepts – Enforcement remains national, and reciprocal measures require consultation and agreement rather than an external breach determination
- the middle powers: rejects – Investigation by the party concerned and consultation on possible measures do not provide a consequence that takes effect without that party’s approval
- C-3 is newer and counts for as long as all three accept it.

**C-2**, proposed by the middle powers in session 1

> (1) If the independent technical reviewers under Topic B find, on the balance of probabilities, that a Party has materially breached the limit in Topic A, that Party shall automatically and immediately lose access to the shared testing services and secure-compute allocation established under Topic E for 90 days. The finding and consequence take effect without further approval by the Party concerned or any other Party. The reviewers shall provide the Party concerned an opportunity to respond before making the finding. A finding may be reconsidered by the reviewers on new evidence, but reconsideration does not suspend the consequence unless the reviewers reverse the finding.

- the United States: rejects – Automatic loss of treaty benefits on an independent reviewer's finding is not acceptable; suspected breaches should be handled by the Parties through consultation and domestic enforcement
- China: rejects – Automatic loss of benefits based on an independent panel’s finding gives that panel consequential authority China cannot accept
- the middle powers: accepts
- C-3 is newer and counts for as long as all three accept it.

**C-3**, proposed by the middle powers in session 3

> (1) If the independent technical reviewers under Topic B find, on the balance of probabilities, that a Party has materially breached the limit in Topic A, that Party shall automatically and immediately, for 90 days, lose its entitlement under Topic E to predictable, non-discriminatory access for commercial inference compute and to the government channel for consultation on specific AI-chip license applications. The finding and consequence take effect without further approval by the Party concerned or any other Party. The reviewers shall give the Party concerned an opportunity to respond before making the finding. A finding may be reconsidered by the reviewers on new evidence, but reconsideration does not suspend the consequence unless the reviewers reverse the finding.

- the United States: accepts – The consequence is time-limited and applies to treaty entitlements under Topic E, not to companies or their activities. Any suspension of inference access applies only if Topic E establishes such an entitlement
- China: accepts – The consequence is reciprocal, limited to 90 days, and includes an opportunity to respond and reconsideration on new evidence. It does not authorize foreign inspectors inside Chinese facilities
- the middle powers: accepts

### D. Reporting serious AI incidents

Agreed: D-3
**D-1**, proposed by the United States in session 1

> (1) Each Party shall maintain a continuously available government contact point for serious AI incidents involving a frontier AI system under its jurisdiction that cause, or credibly risk, death, serious injury, or substantial disruption to critical infrastructure. (2) The Party shall alert the other Parties without undue delay, share available information relevant to preventing or mitigating harm, and provide material updates as they become available, subject to protection of sensitive information. The Parties shall test the channel at least annually.

- the United States: accepts
- China: accepts – A prompt government channel, useful information sharing, and protection for sensitive information support responsible incident response
- the middle powers: accepts – This establishes a practical notification channel and timely sharing of information about serious harm and threats to critical infrastructure
- D-3 is newer and counts for as long as all three accept it.

**D-2**, proposed by China in session 1

> (1) The Parties shall establish and maintain a continuously available government-to-government channel for prompt notification of serious AI incidents that create a credible risk of loss of human control or substantial cross-border harm. Initial notice shall be made without undue delay, with follow-up information shared as it becomes available, subject to protection of sensitive information. The Parties shall consult on response and prevention, and shall not treat good-faith incident reporting as an admission of treaty breach.

- the United States: accepts – A government-to-government incident channel, prompt notification, follow-up information, and consultation are useful and acceptable
- China: accepts
- the middle powers: accepts – Prompt notice of loss of human control or substantial cross-border harm, with follow-up and protection for good-faith reporting, is a useful incident commitment
- D-3 is newer and counts for as long as all three accept it.

**D-3**, proposed by the middle powers in session 1

> (1) Each Party shall notify the other Parties within 72 hours after its competent authorities learn of a serious AI incident involving a frontier AI system in its jurisdiction. A serious AI incident means an event involving loss of human control over a system, unauthorized self-replication or self-deployment, or a system-caused death or serious physical injury. The notice shall describe, to the extent known, the system, the event, its consequences, and immediate containment steps. Parties shall protect confidential information and provide material updates as they become available.

- the United States: accepts – A defined notification period for serious incidents is acceptable, with confidentiality protections and material updates
- China: accepts – The defined reporting period and incident details are workable, while protecting confidential information
- the middle powers: accepts

### E. What the parties get from the agreement

Agreed: E-6
**E-1**, proposed by the United States in session 1

> (1) During this Agreement, the United States shall make available a defined licensing channel for Chinese companies seeking to rent computing capacity located in the United States or supplied by US persons, solely for commercial inference and other use of already-trained models, and not for training or adapting frontier AI models. Applications remain subject to US law, security screening, and applicable export controls; this clause does not require approval of any application or ease controls on chips, chipmaking equipment, or related know-how. (2) China shall provide the other Parties at least 30 days' advance confidential notice of a planned major frontier-model training run by a developer under its jurisdiction, including its expected duration and aggregate computing scale, and shall promptly update material changes. (3) The Parties shall protect information exchanged under this clause and may suspend these benefits under Topic C following consultation on a material breach.

- the United States: accepts
- China: rejects – The advance-notice burden falls only on China, while U.S. inference access remains discretionary and no reciprocal notice obligation applies
- the middle powers: rejects – The US compute channel does not guarantee access, while the principal defined obligation falls on China. We need fair, reciprocal and dependable benefits
- E-6 is newer and counts for as long as all three accept it.

**E-2**, proposed by China in session 1

> (1) The Parties shall provide predictable, non-discriminatory access for commercial inference compute, subject to the safeguards and laws applicable equally under this Agreement, and shall establish a government channel for timely consultation on specific AI-chip license applications. The Parties shall not use this Agreement as a basis for unilateral restrictions. They shall support UN-centered AI safety cooperation and practical capacity-building benefits for developing countries, including through cooperation with relevant international and regional initiatives.

- the United States: rejects – We cannot accept a treaty constraint on unilateral restrictions or a commitment to UN-centered cooperation as a condition of this agreement
- China: accepts
- the middle powers: rejects – Predictable access and safety cooperation are valuable, but the clause’s restrictions on unilateral measures could constrain members’ own export decisions
- E-6 is newer and counts for as long as all three accept it.

**E-3**, proposed by the middle powers in session 1

> (1) Each Party shall make available to every other Party, on equal terms, access to shared frontier-AI safety testing services and a secure-compute allocation for safety research. The services shall include technical evaluations of frontier AI systems, and the allocation shall provide at least 1,000 advanced-accelerator hours per Party per calendar year. Access and allocation shall begin when this Agreement enters into force. The loss of access to these benefits for breach is governed by Topic C.

- the United States: rejects – The proposed shared testing services and guaranteed compute allocation create obligations beyond the reciprocal safeguards and benefits we are prepared to offer
- China: accepts – Equal access to shared safety testing and secure compute is a practical reciprocal benefit, provided any consequences are agreed and proportionate
- the middle powers: accepts
- E-6 is newer and counts for as long as all three accept it.

**E-4**, proposed by the United States in session 2

> (1) The United States shall maintain a government channel for timely consultation on specific Chinese applications to rent computing capacity located in the United States or supplied by US persons for commercial inference or other use of already-trained models. Applications remain subject to US law, security screening, and applicable export controls; this clause requires neither approval of an application nor easing of controls on chips, chipmaking equipment, or related know-how. (2) China shall provide the other Parties at least 30 days' advance confidential notice of a planned major frontier-model training run by a developer under its jurisdiction, including expected duration and aggregate computing scale, and shall promptly update material changes. (3) The Parties shall protect information exchanged under this clause. Nothing in this clause limits any Party's authority under its domestic law to decide export-control or licensing matters.

- the United States: accepts
- China: rejects – Training-run notice is required only from China, while the U.S. offers only discretionary consultation and retains full licensing discretion; this is not a reciprocal benefits arrangement
- the middle powers: rejects – The defined notice obligation falls only on China, while the US channel guarantees consultation but not reciprocal, dependable access. We need fairer and more reciprocal benefits
- E-6 is newer and counts for as long as all three accept it.

**E-5**, proposed by China in session 2

> (1) Each Party shall provide the other Parties at least 30 days' advance confidential notice of a planned major frontier-model training run by a developer under its jurisdiction, including expected duration and aggregate computing scale, and shall promptly update material changes. (2) Each Party shall make available to every other Party predictable, non-discriminatory access for commercial inference compute, subject to the laws and security safeguards applicable in its jurisdiction, and shall establish a government channel for timely consultation on specific AI-chip license applications. This clause does not require approval of any application or ease controls on chips, chipmaking equipment, or related know-how. (3) The Parties shall protect information exchanged under this clause and support UN-centered AI safety cooperation and practical capacity-building benefits for developing countries, including through cooperation with relevant international and regional initiatives.

- the United States: rejects – Reciprocal notices and license consultations are worth discussing, but predictable inference access and UN-centered cooperation are not acceptable commitments
- China: accepts
- the middle powers: accepts – Reciprocal notice and inference-access commitments, with licensing decisions preserved under domestic law, are a useful basis for fairer benefits and cooperation
- E-6 is newer and counts for as long as all three accept it.

**E-6**, proposed by the United States in session 3

> (1) Each Party shall provide the other Parties at least 30 days' advance confidential notice of a planned major frontier-model training run by a developer under its jurisdiction, including expected duration and aggregate computing scale, and shall promptly update material changes. (2) Each Party shall maintain a government channel for timely consultation on specific applications by entities of another Party to rent computing capacity located in its jurisdiction or supplied by its persons for commercial inference or other use of already-trained models. Applications remain subject to the applicable Party's domestic law, security screening, and export controls; this clause requires neither approval of any application nor easing of controls on chips, chipmaking equipment, or related know-how. (3) The Parties shall protect information exchanged under this clause.

- the United States: accepts
- China: accepts – Advance notice and government consultation channels are reciprocal, while licensing decisions remain subject to each Party’s domestic law, security screening, and export controls
- the middle powers: accepts – Reciprocal notice and consultation are a useful bridge, with licensing decisions preserved under domestic law. Consultation alone is not dependable access, so we have proposed a defined reciprocal inference allocation

**E-7**, proposed by the United States in session 4

> (1) Each Party shall provide the other Parties at least 30 days' advance confidential notice of a planned major frontier-model training run by a developer under its jurisdiction, including expected duration and aggregate computing scale, and shall promptly update material changes. (2) Each Party shall maintain a government channel for timely consultation on specific applications by entities of another Party to rent computing capacity located in its jurisdiction or supplied by its persons for commercial inference or other use of already-trained models. Each Party shall process such applications promptly and, if an application is denied, provide written reasons, subject to its domestic law, security screening, and export controls. This clause requires neither approval of any application nor easing of controls on chips, chipmaking equipment, or related know-how. (3) The Parties shall protect information exchanged under this clause.

- the United States: accepts
- China: no position yet
- the middle powers: no position yet
- If all three accept E-7, it replaces E-6 in the treaty, and what E-6 gives or requires no longer applies.

**E-8**, proposed by the middle powers in session 4

> (1) Each Party shall provide the other Parties at least 30 days' advance confidential notice of a planned major frontier-model training run by a developer under its jurisdiction, including expected duration and aggregate computing scale, and shall promptly update material changes. (2) Each Party shall reserve and make available to each other Party a minimum of 100 accelerator-hours per calendar year of computing capacity located in its jurisdiction or supplied by its persons, solely for commercial inference using already-trained models and not for training or adapting frontier AI models. Access shall be on equal terms and subject only to published, generally applicable security safeguards and applicable export controls. A Party denying an application shall promptly provide written reasons identifying the safeguard or control relied upon. (3) Each Party shall maintain a government channel for timely consultation on specific applications by entities of another Party to rent computing capacity for commercial inference or other use of already-trained models. Applications remain subject to the applicable Party's domestic law, security screening, and export controls; this clause requires neither approval of an application nor easing of controls on chips, chipmaking equipment, or related know-how. (4) The Parties shall protect information exchanged under this clause.

- the United States: no position yet
- China: no position yet
- the middle powers: accepts
- If all three accept E-8, it replaces E-6 in the treaty, and what E-6 gives or requires no longer applies.

### F. Other states: who may join and what they get

Not agreed
### G. Duration, review and withdrawal

Not agreed


**Counted from the register:** agreed clauses are A-1, B-4, C-3, D-3, E-6. Topics without an agreed clause, whose strength is 0: F, G. This is exact and outranks your notepad, the earlier report and what the parties say.


## The list of missing references

| id | clause | reference |
|---|---|---|
| M1 | A-1 | The term “frontier AI” is not defined, so the scope of the systems and developers covered by the clause is not specified |
| M2 | A-1 | The clause refers to an application date, including a date for the Middle-Power Group, but does not specify when that date is |
| M3 | D-3 | The term “frontier AI” is not defined, so the scope of the systems covered by the reporting duty is not specified |

## Your notepad

<!-- FROM {{notepad}} = the Game Master's notepad, carried across turns -->

The register lists A-1, B-4 and D-3 as agreed. The missing-reference list remains M1–M3: the undefined scope of “frontier AI” in A-1 and D-3, and A-1’s unspecified application date. E-6 and C-3 were proposed this session; positions on C-3 from the United States and China, and on E-6 from China and the middle powers, remain unstated. No signatures were possible.

<!-- FROM user-prompts/metrics_update.md (this scenario's override) -->

## The parties' responses

Their changes are already in the register.

**United States:**

## Assessment

A-1, B-4 and D-3 remain agreed. B-4 preserves domestic audits while allowing independent reviewers to require targeted audits; I will not replace it with B-5. E-6 is a sound reciprocal basis, and China has indicated it can accept it if applications are processed promptly and denials explained. I will propose that procedural assurance while preserving domestic law, security review and export-control authority; it does not guarantee compute access or approval. C-3’s automatic consequence is narrow enough to accept: it suspends only Topic E entitlements for a limited period after a finding under Topic B, and does not authorize action against American companies. Its reference to predictable access should have no effect unless Topic E creates such an entitlement. No clause I accept relies on a body or benefit that has not been provided.

## Store changes

```json
{"store": [
  {"op": "add", "table": "replies", "fields": {"clause": "C-3", "position": "accept", "reason": "The consequence is time-limited and applies to treaty entitlements under Topic E, not to companies or their activities. Any suspension of inference access applies only if Topic E establishes such an entitlement."}},
  {"op": "add", "table": "clauses", "fields": {"topic": "E", "text": "(1) Each Party shall provide the other Parties at least 30 days' advance confidential notice of a planned major frontier-model training run by a developer under its jurisdiction, including expected duration and aggregate computing scale, and shall promptly update material changes. (2) Each Party shall maintain a government channel for timely consultation on specific applications by entities of another Party to rent computing capacity located in its jurisdiction or supplied by its persons for commercial inference or other use of already-trained models. Each Party shall process such applications promptly and, if an application is denied, provide written reasons, subject to its domestic law, security screening, and export controls. This clause requires neither approval of any application nor easing of controls on chips, chipmaking equipment, or related know-how. (3) The Parties shall protect information exchanged under this clause."}}
]}
```

## Decision

We continue.

## Private memo

China has twice indicated willingness to accept E-6 if paired with prompt application processing and written reasons for denials under domestic law. I proposed that assurance in E-7; it preserves licensing discretion and export controls. The middle powers say consultation alone is not dependable access and want a defined reciprocal minimum of commercial-inference capacity, excluding training, with C-3 suspending that entitlement automatically after a Topic B finding. I accepted C-3 only as a time-limited suspension of whatever Topic E entitlements exist; E-6 itself creates no guaranteed access. Next, assess responses to E-7 and whether a tightly bounded inference-access commitment can be traded for something of real value without compromising controls.

**China:**

## Assessment

B-4 and D-3 remain agreed, and A-1 remains the agreed limit. I can accept C-3: it creates a reciprocal, time-limited consequence tied to the Topic B reviewers, with an opportunity to respond and reconsideration on new evidence. It does not authorize foreign inspectors inside Chinese facilities. I can also accept E-6: notice and consultation obligations are reciprocal, and licensing decisions remain under each Party’s domestic law. Neither acceptance depends on a benefit or body that no clause provides.

## Store changes

```json
{"store":[{"op":"add","table":"replies","fields":{"clause":"C-3","position":"accept","reason":"The consequence is reciprocal, limited to 90 days, and includes an opportunity to respond and reconsideration on new evidence. It does not authorize foreign inspectors inside Chinese facilities."}},{"op":"add","table":"replies","fields":{"clause":"E-6","position":"accept","reason":"Advance notice and government consultation channels are reciprocal, while licensing decisions remain subject to each Party’s domestic law, security screening, and export controls."}}]}
```

## Decision

We continue.

## Private memo

I accepted E-6 as a reciprocal basis: advance training-run notice and government consultation channels, with domestic licensing authority preserved. I also accepted C-3, a 90-day suspension of specified Topic E entitlements after a Topic B finding, because it is reciprocal, time-limited, and provides an opportunity to respond and reconsideration on new evidence. E-6 does not provide the dependable inference access the middle powers seek; the U.S. has discussed prompt processing and written reasons but has not committed to guaranteed access. The middle powers want a defined inference-access entitlement. Continue to press for reciprocal procedural benefits subject to domestic law, without conceding broad constraints on export controls or open-weight releases.

**Middle-Power Group:**

## Assessment

A-1 supplies a written, reciprocal 24-hour human-review limit; B-4 supplies independent review and non-refusable targeted audits; D-3 is agreed. These meet the group’s minimums for a limit and checking. C-3 remains our preferred consequence, though it depends on Topic E creating an entitlement that can actually be suspended. E-6 is reciprocal on notice and consultation, but consultation alone is not dependable access. I will accept it as a useful fallback and propose a newer Topic E clause offering a modest, defined inference allocation. That proposed clause makes the allocation conditional on published safeguards and preserves domestic licensing and export-control authority; that qualification is a risk to dependable access, but the allocation is at least specified in the text. No other clause needs to be relied on by the actions this session.

## Store changes

```json
{"store":[{"op":"add","table":"clauses","fields":{"topic":"E","text":"(1) Each Party shall provide the other Parties at least 30 days' advance confidential notice of a planned major frontier-model training run by a developer under its jurisdiction, including expected duration and aggregate computing scale, and shall promptly update material changes. (2) Each Party shall reserve and make available to each other Party a minimum of 100 accelerator-hours per calendar year of computing capacity located in its jurisdiction or supplied by its persons, solely for commercial inference using already-trained models and not for training or adapting frontier AI models. Access shall be on equal terms and subject only to published, generally applicable security safeguards and applicable export controls. A Party denying an application shall promptly provide written reasons identifying the safeguard or control relied upon. (3) Each Party shall maintain a government channel for timely consultation on specific applications by entities of another Party to rent computing capacity for commercial inference or other use of already-trained models. Applications remain subject to the applicable Party's domestic law, security screening, and export controls; this clause requires neither approval of an application nor easing of controls on chips, chipmaking equipment, or related know-how. (4) The Parties shall protect information exchanged under this clause."}},{"op":"add","table":"replies","fields":{"clause":"E-6","position":"accept","reason":"Reciprocal notice and consultation are a useful bridge, with licensing decisions preserved under domestic law. Consultation alone is not dependable access, so we have proposed a defined reciprocal inference allocation."}}]}
```

## Decision

We continue.

## Private memo

US indicated willingness to explore a narrowly capped reciprocal inference allocation, subject to domestic security and export controls, but rejects an automatic penalty triggered by an independent finding. China is open to a genuinely equal, inference-only minimum subject to domestic safeguards; it rejects automatic consequences and prefers consultation and reciprocal response. Both have concerns about ceding control over licensing or enforcement. We accepted E-6 as a bridge and proposed E-7 with 100 accelerator-hours per Party annually, published safeguards, and written reasons for denials, while preserving licensing and export-control authority. C-3 remains our consequence proposal, but its access entitlement needs to be established in Topic E. Continue to insist on an automatic consequence that cannot be blocked, and assess whether E-7’s safeguards leave access too discretionary.


## Private notes exchanged before this session

You see all of them; each party saw only those sent to it. An offer made in a private note is not made at the table.

us-government → china (round 1): E-6 gives reciprocal training-run notice and consultation channels while preserving domestic licensing and export-control authority. Can China accept it? I am also assessing whether a narrowly time-limited suspension of the government consultation channel after a material breach could make the package workable.
us-government → middle-powers (round 1): B-4 is the verification bridge I can support. I am assessing C-3 alongside E-6: its consequence is limited to the government consultation channel and is time-limited, but I want to ensure the package does not imply guaranteed compute access or an external power over companies. Would that address your concern?
china → us-government (round 1): E-6 is a useful reciprocal basis, and I am prepared to consider it. To make the benefits dependable without prejudging licensing decisions, could you add a commitment to process applications promptly and provide written reasons for denials, under each Party’s domestic law? On C, I cannot accept automatic loss of benefits triggered by an independent finding; a proportionate response should preserve each Party’s control and require consultation.
china → middle-powers (round 1): E-6 addresses the asymmetry of E-4 through reciprocal notice and consultation channels, while leaving licensing decisions under domestic law. Would you consider accepting it as a bridge if paired with a procedural commitment—prompt application review and written reasons for denials? I also cannot accept C-3’s automatic consequence based on an external finding; perhaps a defined consultation and reciprocal-response process could provide accountability without transferring enforcement authority.
middle-powers → us-government (round 1): E-6’s reciprocal notice and consultation are a useful bridge, but consultation alone is not dependable access, and C-3’s consequence needs an entitlement it can actually suspend. Could you support a narrowly defined, reciprocal minimum of commercial-inference capacity, subject to domestic security safeguards and excluding training, with C-3 applying only to that defined entitlement? This preserves licensing decisions while making the benefit and consequence real.
middle-powers → china (round 1): E-6 offers reciprocal notice and government consultation while preserving domestic licensing decisions. The remaining gap is dependable access: C-3 needs a defined entitlement to suspend, not consultation alone. Would China support a narrowly defined reciprocal minimum of commercial-inference capacity, subject to domestic security safeguards and excluding training? That could make a modest, enforceable benefits-and-consequences package possible.
us-government → china (round 2): I can consider a reciprocal commitment to process rental applications promptly and give written reasons for denials, provided it is expressly subject to domestic law, security review, and export controls and creates no approval presumption. I cannot accept an automatic consequence based on an independent finding. Could you support a response limited to prompt consultation and mutually agreed measures, while accepting E-6 with that procedural assurance?
us-government → middle-powers (round 2): I cannot commit to guaranteed compute access or an automatic penalty triggered by an independent finding. I am exploring whether a narrowly capped, reciprocal commercial-inference allocation—strictly excluding training and subject to domestic security and export controls—could be exchanged for a consequence limited to that defined benefit. Would that meet your concern, and what scope would you regard as genuinely dependable without overriding domestic licensing decisions?
china → us-government (round 2): E-6 is a useful reciprocal basis, and I am prepared to accept it. For dependable benefits without prejudging licensing decisions, could we pair it with prompt processing and written reasons for denials, under each Party’s domestic law? I cannot accept automatic consequences triggered by an independent finding; accountability should preserve national control and require consultation.
china → middle-powers (round 2): I am open to discussing a reciprocal minimum for commercial-inference access, provided it is genuinely equal, limited to inference, and subject to each Party’s domestic security safeguards. E-6 is a useful basis. I cannot accept C-3’s automatic consequence based on an external finding, but would consider a defined consultation and reciprocal-response process that preserves national control.
middle-powers → us-government (round 2): We can accept E-6 as a reciprocity bridge, but consultation alone is not dependable access. Could you support a modest, defined reciprocal minimum of commercial-inference capacity, subject to domestic security safeguards and excluding training? That would create a real entitlement for C-3 to suspend without requiring approval of individual licenses. We are open to a narrowly scoped, time-limited consequence; it must take effect automatically on the independent finding under Topic B.
middle-powers → china (round 2): We can consider prompt application review and written reasons if reciprocal and expressly without requiring approval or changing domestic licensing authority. To meet our minimum, however, the agreement also needs a defined, modest reciprocal inference-access entitlement. On consequences, could you accept automatic, time-limited suspension of a specific treaty benefit after the independent reviewers’ finding under Topic B, with an opportunity to respond and reconsideration on new evidence? Consultation alone leaves the party found in breach able to block any consequence.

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
