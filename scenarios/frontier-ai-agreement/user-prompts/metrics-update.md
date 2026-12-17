{%- set latest = turn -%}
{#- register: start. Keep this block the same in actor.md and metrics-update.md. -#}
{#- `latest` is set before the block: the last session whose changes it shows. `earlier` is what was
    agreed one session before that. Clauses count if they came in session 10 or before, replies in 11 or before. -#}
{%- set names = {'us-government': 'the United States', 'china': 'China', 'middle-powers': 'the middle powers'} -%}
{%- set topics = store.records('topics') -%}
{%- set letters = topics | map(attribute='letter') | list -%}
{%- set seen = [] -%}
{%- set register = [] -%}
{%- set treaty = [] -%}
{%- for t in topics if t.letter not in seen -%}
  {%- set _ = seen.append(t.letter) -%}
  {%- set here = [] -%}
  {%- set found = namespace(agreed=none, earlier=none) -%}
  {%- for c in store.records('drafts') + store.actor(none).records('clauses') if (c.topic | upper).split() | first == t.letter and c.session <= 10 -%}
    {%- set label = t.letter ~ '-' ~ (here | length + 1) -%}
    {%- set positions = [] -%}
    {%- for party in names -%}
      {%- set held = namespace(position='accept' if party == c.actor else '', reason='', since=c.session, earlier='accept' if party == c.actor and c.session < latest else '') -%}
      {%- for r in store.actor(none).records('replies') if r.actor == party and r.clause | upper == label and r.session > c.session and r.session <= 11 -%}
        {%- if r.position != held.position -%}{%- set held.since = r.session -%}{%- endif -%}
        {%- set held.position = r.position -%}
        {%- set held.reason = r.reason or '' -%}
        {%- if r.session < latest -%}{%- set held.earlier = r.position -%}{%- endif -%}
      {%- endfor -%}
      {%- set _ = positions.append({'party': names[party], 'id': party, 'position': held.position, 'reason': held.reason, 'since': held.since, 'earlier': held.earlier}) -%}
    {%- endfor -%}
    {%- set clause = {'label': label, 'number': here | length + 1, 'topic': t.letter, 'proposer': names[c.actor] if c.actor in names else '', 'source': c.source or '', 'session': c.session, 'text': c.text, 'positions': positions} -%}
    {%- set _ = here.append(clause) -%}
    {%- if positions | selectattr('position', 'equalto', 'accept') | list | length == names | length -%}
      {%- set found.agreed = clause -%}
    {%- endif -%}
    {%- if positions | selectattr('earlier', 'equalto', 'accept') | list | length == names | length -%}
      {%- set found.earlier = clause -%}
    {%- endif -%}
  {%- endfor -%}
  {%- set _ = register.append({'letter': t.letter, 'name': t.name, 'clauses': here, 'agreed': found.agreed, 'earlier': found.earlier}) -%}
  {%- if found.agreed -%}{%- set _ = treaty.append(found.agreed) -%}{%- endif -%}
{%- endfor -%}
{%- set settled = treaty | map(attribute='topic') | list -%}
{#- What left the treaty in the latest session: replaced by another clause, or no longer accepted by all. -#}
{%- set replaced = [] -%}
{%- set dropped = [] -%}
{%- for t in register if t.earlier and (not t.agreed or t.agreed.label != t.earlier.label) -%}
  {%- if t.agreed -%}{%- set _ = replaced.append({'old': t.earlier, 'new': t.agreed.label}) -%}{%- else -%}{%- set _ = dropped.append(t.earlier) -%}{%- endif -%}
{%- endfor -%}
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
{% if t.agreed and c.label != t.agreed.label %}
- {% if c.number > t.agreed.number %}If all three accept {{ c.label }}, it replaces {{ t.agreed.label }} in the treaty, and what {{ t.agreed.label }} gives or requires no longer applies.{% else %}{{ t.agreed.label }} is newer and counts for as long as all three accept it.{% endif %}

{% endif %}

{% endfor %}
{% endfor %}
{%- endmacro -%}
{#- register: end -#}
{% set waiting = [] %}
{% for c in store.actor(none).records('clauses') if (c.topic | upper).split() | first not in letters and c.session <= 10 %}{% set _ = waiting.append(c) %}{% endfor %}
{% if background_context %}
## Fixed facts

These hold throughout the talks and outrank the narrative.

{{background_context}}

{% endif %}This is session {{turn}} of at most 12.{% if turn == 11 %} The parties can only answer clauses or sign. New clauses do not count.{% elif turn == 12 %} The text is locked, and the parties can only sign or decline. New clauses and answers do not count.{% endif %} Sessions have no fixed length: do not name dates, months or the number of weeks.

{#- A session is a final reading when A to E were agreed as it began, so this counts only what came before it. -#}
{% set before = register | selectattr('earlier') | map(attribute='letter') | select('in', ['A', 'B', 'C', 'D', 'E']) | list %}
{% if before | length == 5 %}
**This session is a final reading.** A government whose decision says that it signs has signed, also when it answers other clauses in the same session and when the others do not sign. Record each signature on its own.
{% else %}
**This session is not a final reading.** Nobody can sign in it, whatever a decision says.
{% endif %}

{{metric_rules}}

## Measures at the start of the session

```json
{{metrics_json}}
```

{% if historical_summary %}
## How the talks have developed
{{historical_summary}}
{% endif %}

## The register after this session's changes

{% if store.records('drafts') %}
Clauses marked as drafts were in the register when the talks began. No party has proposed them.
{% endif %}

{{ show_register() }}

**Counted from the register:** agreed clauses are {{ treaty | map(attribute='label') | join(', ') or 'none' }}. {% set lacking = [] %}{% for l in ['A', 'B', 'C', 'D', 'E', 'F', 'G'] if l not in settled %}{% set _ = lacking.append(l) %}{% endfor %}{% if lacking %}Topics without an agreed clause, whose strength is 0: {{ lacking | join(', ') }}. {% endif %}This is exact and outranks your notepad, the earlier report and what the parties say.

{% if replaced or dropped %}
**Left the treaty in this session:** {% for x in replaced %}{{ x.old.label }}, replaced by {{ x.new }}. {% endfor %}{% for x in dropped %}{{ x.label }}, with nothing in its place. {% endfor %}What these clauses gave or required no longer applies, unless an agreed clause says the same. Check every agreed clause that relied on them, also those that do so without naming them, and list what is now missing.

{% endif %}
{% if waiting %}
## Clauses on new topics, waiting for a letter

{% for c in waiting %}
**{{ c.id }}**, proposed by {{ names[c.actor] }}, who calls the topic "{{ c.topic_name or c.topic }}"

> {{ c.text | replace('\n', '\n> ') }}

{% endfor %}
{% endif %}

## The list of missing references

{{ store.rows('missing') }}

## Your notepad

{{notepad}}

{% if triggered_events %}
## External events before this session

{{triggered_events}}

These have happened as described. The narrative shows them happening, and no party can undo them.

{% endif %}
## The parties' responses

Their changes are already in the register.

{{actor_actions}}

{% if negotiation_record %}
## Private notes exchanged before this session

You see all of them; each party saw only those sent to it. An offer made in a private note is not made at the table.

{{negotiation_record}}

{% endif %}
## Your answer

{% if output_language %}
Write in {{output_language}}, but keep the headers in English.

{% endif %}
**`## Store changes`** – one JSON block with entries of these kinds, or `{"store": []}` when none is needed. The format, with placeholders for the content:

```json
{"store": [
  {"op": "add", "table": "topics", "fields": {"letter": "<letter>", "name": "<name of the new topic>"}},
  {"op": "update", "table": "clauses", "id": "<id of the waiting clause>", "fields": {"topic": "<letter>"}, "grounds": "new topic"},
  {"op": "add", "table": "missing", "fields": {"clause": "<clause id>", "reference": "<what is missing, or the case and the step that does not work>"}},
  {"op": "delete", "table": "missing", "id": "<id of the row>"}
]}
```

{% if waiting %}
* Every waiting clause needs a letter. A new topic gets the next free letter, starting with {{ 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[topics | length] }}: add the topic, and update the clause with its letter. Use the id shown above, such as {{ waiting[0].id }}, and change nothing but the topic. These ids are internal: in the narrative, refer to a waiting clause by its topic, not by its id. Put two waiting clauses under the same letter only if they are alternatives, so that the treaty needs just one of them. If a waiting clause is really an alternative on an existing topic, give it that letter and add no topic.
{% endif %}
* Go through the agreed clauses, first for what they name and then by applying them to the cases in the rules, and bring the list of missing references up to date. The table is always called `missing`; the clause goes in the field `clause`. Add what is missing, and delete rows that have been resolved or whose clause is no longer the agreed one.

**`## Metrics`** – every measure, following the rules and the register above, as a JSON object in a ```json code fence: `{"<metric_id>": <value>, "<metric_id>": <value>}`

**`## Narrative`** – what an attentive observer in the room would report, at most 150 words: what moved, what did not and on what grounds. The parties see the register, so refer to clauses by id and do not repeat their wording. Do not say which clauses are agreed, no longer agreed or not yet agreed: the parties get an exact list of that, and a slip in the report would mislead them. Say instead who proposed, accepted or rejected what, and why. Report; do not advise. Say nothing about ratings or missing references.

**`## Notepad`** – what you need to remember for the next session, at most 150 words. It replaces the old notepad.
