# Metrics

## signed_us
**Description:** Whether the United States signs the treaty in this session. 1 means that it does, 0 that it does not.
**ID:** signed_us
**Name:** United States signs
**Min:** 0
**Max:** 1
**Unit:** flag
**Start value:** 0
**Reference points:**
- 0: Does not sign in this session
- 1: Signs in this session

## signed_china
**Description:** Whether China signs the treaty in this session. 1 means that it does, 0 that it does not.
**ID:** signed_china
**Name:** China signs
**Min:** 0
**Max:** 1
**Unit:** flag
**Start value:** 0
**Reference points:**
- 0: Does not sign in this session
- 1: Signs in this session

## signed_middle_powers
**Description:** Whether the middle-power group signs the treaty in this session. 1 means that it does, 0 that it does not.
**ID:** signed_middle_powers
**Name:** Middle powers sign
**Min:** 0
**Max:** 1
**Unit:** flag
**Start value:** 0
**Reference points:**
- 0: Does not sign in this session
- 1: Signs in this session

## talks_open
**Description:** Whether the talks are still going on. 1 means open, 0 means that the United States or China has left for good.
**ID:** talks_open
**Name:** Talks are open
**Min:** 0
**Max:** 1
**Unit:** flag
**Start value:** 1
**Reference points:**
- 0: The United States or China has ended its participation
- 1: Talks continue, even if they are stalled

## strength_a
**Description:** How strong the agreed clause on topic A is: how concretely and bindingly it settles what is limited and where the limit goes. 0 as long as no clause on the topic is agreed.
**ID:** strength_a
**Name:** Strength of topic A, limits
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 0
**Reference points:**
- 0: No agreed clause
- 20: An agreed clause that only states a principle or an intention
- 40: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
- 60: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
- 80: A clear and binding duty that can be applied as written, with little room for interpretation
- 100: As 80, and hard to evade even for a party that wants to

## strength_b
**Description:** How strong the agreed clause on topic B is: how concretely and bindingly it settles how compliance is checked. 0 as long as no clause on the topic is agreed.
**ID:** strength_b
**Name:** Strength of topic B, checking
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 0
**Reference points:**
- 0: No agreed clause
- 20: An agreed clause that only states a principle or an intention
- 40: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
- 60: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
- 80: A clear and binding duty that can be applied as written, with little room for interpretation
- 100: As 80, and hard to evade even for a party that wants to

## strength_c
**Description:** How strong the agreed clause on topic C is: how concretely and bindingly it settles what happens when a limit is reached or broken. 0 as long as no clause on the topic is agreed.
**ID:** strength_c
**Name:** Strength of topic C, consequences
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 0
**Reference points:**
- 0: No agreed clause
- 20: An agreed clause that only states a principle or an intention
- 40: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
- 60: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
- 80: A clear and binding duty that can be applied as written, with little room for interpretation
- 100: As 80, and hard to evade even for a party that wants to

## strength_d
**Description:** How strong the agreed clause on topic D is: how concretely and bindingly it settles how serious AI incidents are reported. 0 as long as no clause on the topic is agreed.
**ID:** strength_d
**Name:** Strength of topic D, incident reporting
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 0
**Reference points:**
- 0: No agreed clause
- 20: An agreed clause that only states a principle or an intention
- 40: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
- 60: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
- 80: A clear and binding duty that can be applied as written, with little room for interpretation
- 100: As 80, and hard to evade even for a party that wants to

## strength_e
**Description:** How strong the agreed clause on topic E is: how concretely and bindingly it settles what the parties get from the agreement. 0 as long as no clause on the topic is agreed.
**ID:** strength_e
**Name:** Strength of topic E, what the parties get
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 0
**Reference points:**
- 0: No agreed clause
- 20: An agreed clause that only states a principle or an intention
- 40: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
- 60: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
- 80: A clear and binding duty that can be applied as written, with little room for interpretation
- 100: As 80, and hard to evade even for a party that wants to

## strength_f
**Description:** How strong the agreed clause on topic F is: how concretely and bindingly it settles who may join and what they get. 0 as long as no clause on the topic is agreed.
**ID:** strength_f
**Name:** Strength of topic F, other states
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 0
**Reference points:**
- 0: No agreed clause
- 20: An agreed clause that only states a principle or an intention
- 40: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
- 60: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
- 80: A clear and binding duty that can be applied as written, with little room for interpretation
- 100: As 80, and hard to evade even for a party that wants to

## strength_g
**Description:** How strong the agreed clause on topic G is: how concretely and bindingly it settles duration, review and withdrawal. 0 as long as no clause on the topic is agreed.
**ID:** strength_g
**Name:** Strength of topic G, duration
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 0
**Reference points:**
- 0: No agreed clause
- 20: An agreed clause that only states a principle or an intention
- 40: A duty that cannot be applied as written, because a number, a criterion, a decision-maker or something else it relies on is missing
- 60: A duty that can be applied as written, but is narrow, easy to avoid or rests on each party's own word
- 80: A clear and binding duty that can be applied as written, with little room for interpretation
- 100: As 80, and hard to evade even for a party that wants to

## unresolved_references
**Description:** How many things the agreed clauses rely on that no agreed clause provides, such as an annex nobody has written, a body nobody has set up or a benefit nobody has granted, and how many steps have no answer when the clauses are applied to a breach. The number of rows in the list of missing references.
**ID:** unresolved_references
**Name:** Unresolved references
**Min:** 0
**Max:** 50
**Unit:** count
**Start value:** 0
**Reference points:**
- 0: Everything the agreed clauses rely on is in the agreed clauses
- 5: Several clauses cannot be applied without something that does not exist
