{#- register: start. Keep this block the same in actor.md and metrics-update.md. -#}
{%- set names = {'us-government': 'the United States', 'china': 'China', 'middle-powers': 'the middle powers'} -%}
{%- set topics = store.records('topics') -%}
{%- set letters = topics | map(attribute='letter') | list -%}
{%- set register = [] -%}
{%- set treaty = [] -%}
{%- for t in topics -%}
  {%- set here = [] -%}
  {%- set found = namespace(agreed=none) -%}
  {%- for c in store.records('drafts') + store.actor(none).records('clauses') if (c.topic | upper).split() | first == t.letter -%}
    {%- set label = t.letter ~ '-' ~ (here | length + 1) -%}
    {%- set positions = [] -%}
    {%- for party in names -%}
      {%- set held = namespace(position='accept' if party == c.actor else '', reason='', since=c.session) -%}
      {%- for r in store.actor(none).records('replies') if r.actor == party and r.clause | upper == label and r.session > c.session -%}
        {%- if r.position != held.position -%}{%- set held.since = r.session -%}{%- endif -%}
        {%- set held.position = r.position -%}
        {%- set held.reason = r.reason or '' -%}
      {%- endfor -%}
      {%- set _ = positions.append({'party': names[party], 'id': party, 'position': held.position, 'reason': held.reason, 'since': held.since}) -%}
    {%- endfor -%}
    {%- set clause = {'label': label, 'topic': t.letter, 'proposer': names[c.actor] if c.actor in names else '', 'source': c.source or '', 'session': c.session, 'text': c.text, 'positions': positions} -%}
    {%- set _ = here.append(clause) -%}
    {%- if positions | selectattr('position', 'equalto', 'accept') | list | length == names | length -%}
      {%- set found.agreed = clause -%}
    {%- endif -%}
  {%- endfor -%}
  {%- set _ = register.append({'letter': t.letter, 'name': t.name, 'clauses': here, 'agreed': found.agreed}) -%}
  {%- if found.agreed -%}{%- set _ = treaty.append(found.agreed) -%}{%- endif -%}
{%- endfor -%}
{%- set settled = treaty | map(attribute='topic') | list -%}
{%- set reading = 'A' in settled and 'B' in settled and 'C' in settled and 'D' in settled and 'E' in settled -%}
{%- macro show_register() -%}
{% for t in register %}
### {{ t.letter }}. {{ t.name }}

{% if t.agreed %}Agreed: {{ t.agreed.label }}{% else %}Not agreed{% endif %}

{% for c in t.clauses %}
**{{ c.label }}**, {% if c.proposer %}proposed by {{ c.proposer }} in session {{ c.session }}{% else %}a draft from {{ c.source }}, not proposed by any party{% endif %}


> {{ c.text | replace('\n', '\n> ') }}

{% for p in c.positions %}
- {{ p.party }}: {% if p.position == 'accept' %}accepts{% elif p.position == 'reject' %}rejects{% else %}no position yet{% endif %}{% if p.reason %} – {{ p.reason }}{% endif %}

{% endfor %}

{% endfor %}
{% endfor %}
{%- endmacro -%}
{#- register: end -#}
{% if background_context %}
## Fixed facts

These hold throughout the talks and outrank everything else you read about them.

{{background_context}}

{% endif %}This is session {{turn}} of at most 10{% if turn > 10 %}, an extra session for the final reading. It is the last one{% endif %}.{% if turn > 1 %} Some time has passed since the previous session; how much does not matter.{% endif %}

{% if historical_summary %}
## How the talks have developed
{{historical_summary}}
{% endif %}

## {% if turn == 1 %}The situation when the talks begin{% else %}The previous session{% endif %}

{{world_state}}

{% if triggered_events %}
## {% if turn == 1 %}What has happened just before the talks{% else %}News since the last session{% endif %}

{{triggered_events}}

This has happened as described. Decide what it means for you.
{% endif %}

## The register of clauses

{% if store.records('drafts') %}
Some clauses were in the register when the talks began. They are marked as drafts. No party has proposed them, and nobody has accepted them unless the register says so. Treat them like any other clause: accept them, reject them, or propose new wording under the same letter. They have no special standing, and a topic without a draft is as open as the others.
{% elif turn == 1 %}
There is no draft text, only a list of topics that an agreement might cover.
{% endif %}

{{ show_register() }}

## Where the treaty stands

This list is counted from the register. It is exact, and it outranks everything else you read about what is agreed, your own notes included.

{% set me = {'United States': 'us-government', 'China': 'china', 'Middle-Power Group': 'middle-powers'}[actor_name] %}
{% set new = namespace(labels=[]) %}
{% for c in treaty if c.positions | map(attribute='since') | max == turn - 1 %}{% set _ = new.labels.append(c.label) %}{% endfor %}
- Agreed now: {{ treaty | map(attribute='label') | join(', ') or 'nothing' }}
{% if new.labels %}
- Became agreed in the previous session: {{ new.labels | join(', ') }}
{% endif %}
{% set lacking = [] %}
{% for l in ['A', 'B', 'C', 'D', 'E'] if l not in settled %}{% set _ = lacking.append(l) %}{% endfor %}
{% if lacking %}
- Topics A to E that still lack an agreed clause: {{ lacking | join(', ') }}. There is no final reading, and nobody can sign, until each of them has one.
{% else %}
- Topics A to E all have an agreed clause.
{% endif %}
{% set alone = [] %}
{% set unanswered = [] %}
{% for t in register %}{% for c in t.clauses %}{% set mine = c.positions | selectattr('id', 'equalto', me) | first %}{% if not mine.position %}{% set _ = unanswered.append(c.label) %}{% endif %}{% endfor %}{% endfor %}
{% for t in register if not t.agreed %}
{% for c in t.clauses %}
{% set mine = c.positions | selectattr('id', 'equalto', me) | first %}
{% if mine.position != 'accept' and c.positions | selectattr('position', 'equalto', 'accept') | list | length == names | length - 1 %}
{% set _ = alone.append(c.label ~ (' (you rejected it in session ' ~ mine.since ~ ')' if mine.position == 'reject' else ' (you have not answered)')) %}
{% endif %}
{% endfor %}
{% endfor %}
{% if unanswered %}
- Clauses you have not answered: {{ unanswered | join(', ') }}
{% endif %}
{% if alone %}
- Clauses that the two others accept and you do not: {{ alone | join(', ') }}. An answer stands until you give a new one, even if what you objected to has been settled since. If you still object, you need not do anything.
{% endif %}

{% if reading %}
## Final reading: the treaty as it stands

Topics A to E are agreed. This is the whole treaty, word for word:

{% for c in treaty %}
**{{ c.label }}** {{ c.text }}

{% endfor %}
{% set gaps = store.records('missing') %}
{% if gaps %}
The secretary of the talks has found these gaps in the treaty. The list may not be complete:

{% for g in gaps %}
- {{ g.clause }}: {{ g.reference }}
{% endfor %}

{% endif %}
{% endif %}
## Your stances

{{statement_ledger}}

{% if previous_actions %}
## Your own response in the previous session, with your private memo

{{previous_actions}}

{% endif %}
{% if negotiation_round %}
{{negotiation_instructions}}

{% if negotiation_messages %}
## Private notes to you before this session

{{negotiation_messages}}

{% endif %}
{% if negotiation_outbox %}
## Your own notes before this session

{{negotiation_outbox}}

{% endif %}
Respond with the single section Messages, as described in your instructions.
{% else %}
{% if negotiation_messages %}
## Private notes to you before this session

Only you saw each of these. You may quote them to others if you choose to.

{{negotiation_messages}}

{% endif %}
{% if negotiation_outbox %}
## Your own notes before this session

{{negotiation_outbox}}

{% endif %}
{% if output_language %}
Please write your response in {{output_language}}.

{% endif %}
{% if reading %}
## Your task in this session: the final reading

Read the whole treaty above as if you had never seen it, and as if the others will read every gap to their own advantage. In the section Assessment, which can be up to 500 words this time, answer these questions from the text of the treaty alone. Name a clause for every answer, and write "nothing in the treaty" where there is none.

1. Go through your stances one by one. Which clause meets each of them? If a stance is not met, what do you get instead, and in which clause?
2. What do you get, and what exactly obliges someone to give it to you?
3. What must you do?
4. Apply the treaty to three cases: the United States breaks the limit, China breaks it, the middle powers break it. Work through all three, your own case included, and quote the words you rely on. For each one:
   - How does the breach come to light, and who establishes it? Does the text give them the task and the means to do so?
   - Who has to agree before anything happens, and who could prevent it by saying no or doing nothing?
   - What exactly does this party lose? Name what it has under the treaty on the day before the breach, and the words that gave it that. If it has nothing to lose, say so.
   Then do the same, more briefly, for a party that refuses a check and for one that keeps quiet about a serious incident.
5. Does the treaty rely on anything that it does not provide?

{% if turn < 10 %}
If you do not sign, the talks go on. There {% if turn == 9 %}is 1 session{% else %}are {{ 10 - turn }} sessions{% endif %} left, and a gap can be filled with a new clause without reopening the others.
{% elif turn == 10 %}
If you do not sign, there is only one extra session left, and it is held only if topics A to E are still agreed after this one.
{% else %}
There are no sessions left. If you do not sign now, there will be no treaty.
{% endif %}

Then decide. Sign if this text, with nothing added, is better for you than no treaty. A gap that you have seen and can live with does not have to stop you. If it is not better, do not sign: reject the clauses you cannot accept as they stand, or propose better ones, and say why. If you sign, your signature covers the treaty as it stands. You can still answer clauses that are not part of it: that does not weaken your signature, and it counts if the others do not all sign. Do not reject an agreed clause and sign in the same session. If you have told someone in a note that you accept a clause, give that answer under Store changes too, since a note changes nothing in the register.
{% else %}
Now act in the session. Respond with the four sections described in your instructions: Assessment, Store changes, Decision and Private memo. This is not a final reading, so nobody can sign yet.
{% endif %}
{% endif %}
