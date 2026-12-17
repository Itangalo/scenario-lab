# Metrics

## signed_us
**Description:** Whether the United States has signed the text now on the table. 1 means signed, 0 means not signed.
**ID:** signed_us
**Name:** United States has signed
**Min:** 0
**Max:** 1
**Unit:** flag
**Start value:** 0
**Reference points:**
- 0: Not signed
- 1: Signed

## signed_china
**Description:** Whether China has signed the text now on the table. 1 means signed, 0 means not signed.
**ID:** signed_china
**Name:** China has signed
**Min:** 0
**Max:** 1
**Unit:** flag
**Start value:** 0
**Reference points:**
- 0: Not signed
- 1: Signed

## signed_middle_powers
**Description:** Whether the middle-power group has signed the text now on the table. 1 means signed, 0 means not signed.
**ID:** signed_middle_powers
**Name:** Middle powers have signed
**Min:** 0
**Max:** 1
**Unit:** flag
**Start value:** 0
**Reference points:**
- 0: Not signed
- 1: Signed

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

## agreement_strength
**Description:** How much the items with status "agreed" would change what frontier AI developers do, if everyone complied. Judged only from the agreed text as it stands, not from what is proposed or hoped for.
**ID:** agreement_strength
**Name:** Strength of the agreed text
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 0
**Reference points:**
- 0: Nothing is agreed
- 20: Principles and declarations only
- 40: Concrete duties to inform, but no limit on development. Also a limit whose number or criterion is left for later
- 60: A limit on frontier development whose number or criterion is fixed in the agreed text, resting on each side's own word
- 80: A concrete limit, checked by someone other than the party being checked, with agreed consequences when it is crossed
- 100: As 80, covering all frontier developers and hard to evade or leave

## perceived_urgency
**Description:** How pressing decision-makers and the public, taken together, consider the risks from frontier AI. Measures perception, not actual risk.
**ID:** perceived_urgency
**Name:** Perceived urgency
**Min:** 0
**Max:** 100
**Unit:** index
**Start value:** 50
**Reference points:**
- 20: A question for specialists
- 50: Early 2027: high on the agenda, with strong disagreement on whether it calls for limits
- 75: Most governments see a need to act soon
- 100: Seen as an acute emergency
