{% if background_context %}
## Fixed facts

These hold throughout the talks and outrank the narrative.

{{background_context}}

{% endif %}This is session {{turn}} of at most 10. Sessions have no fixed length: do not name dates, months or the number of weeks.

{{metric_rules}}

## Measures at the start of the session

```json
{{metrics_json}}
```

{% if historical_summary %}
## What has happened before
{{historical_summary}}
{% endif %}

## The situation at the start of the session
{{world_state}}

## The table of issues at the start of the session

{{ store.rows('issues', ['id', 'issue', 'status', 'text', 'objections']) }}

## Your notepad

{{notepad}}

## External events before this session

{% if triggered_events %}
{{triggered_events}}

These have happened as described. The narrative shows them happening, and no actor can undo them.
{% else %}
None
{% endif %}

## What the actors do

{{actor_actions}}

{% if negotiation_record %}
## Private notes exchanged before this session

You see all of them; each actor saw only those sent to it. They help you understand what the actors do. An offer made in a private note is not made at the table.

{{negotiation_record}}

{% endif %}
## Your answer

{% if output_language %}
Write in {{output_language}}, but keep the headers in English.

{% endif %}
**`## Store changes`** – first bring the table of issues up to date, following the rules for keeping it. It must show where every issue stands after this session, not only what is agreed. An item that someone has proposed wording for has status "proposed", with each party's current wording in `text` and the public objections in `objections`. Write one `update` for every item whose wording, status or objections changed and one `add` for every new issue. The list is empty only when nobody said anything about any item. Never leave a field empty, since that makes the whole update invalid: write "None" when nobody objects. Keep each `text` under 200 words, but keep numbers and conditions, and spell out terms that a reader outside the room would not understand.

The format, with placeholders for the content:

```json
{"store": [{"op": "update", "table": "issues", "id": "<id>", "fields": {"status": "<status>", "text": "<wording>", "objections": "<objections or None>"}, "grounds": "<one clause>"}, {"op": "add", "table": "issues", "fields": {"issue": "<new issue>", "status": "proposed", "text": "<wording>", "objections": "<objections or None>"}, "grounds": "<one clause>"}]}
```

**`## Metrics`** – then every measure, following the rules and the updated table, as a JSON object in a ```json code fence: `{"<metric_id>": <value>, "<metric_id>": <value>}`

**`## Narrative`** – what an attentive observer in the room would report, at most 300 words: what each party put forward, where wordings came closer or drew apart, and what happened away from the table. Report; do not advise.

**`## Notepad`** – what you need to remember for the next session, private matters included. It replaces the old notepad.
