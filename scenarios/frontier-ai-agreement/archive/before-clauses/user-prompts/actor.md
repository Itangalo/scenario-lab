{% if background_context %}
## Fixed facts

These hold throughout the talks and outrank everything else you read about them.

{{background_context}}

{% endif %}This is session {{turn}} of at most 10.{% if turn > 1 %} Some time has passed since the previous session; how much does not matter.{% endif %}

{% if historical_summary %}
## What has happened before
{{historical_summary}}
{% endif %}

## Current situation
{{world_state}}

{% if triggered_events %}
## {% if turn == 1 %}What has happened just before the talks{% else %}News since the last session{% endif %}

{{triggered_events}}

This has happened as described. Decide what it means for you.
{% endif %}

Signed so far: United States {{ "yes" if metric_signed_us >= 1 else "no" }}, China {{ "yes" if metric_signed_china >= 1 else "no" }}, middle powers {{ "yes" if metric_signed_middle_powers >= 1 else "no" }}.

How urgent decision-makers and the public consider the risks from frontier AI, from 0 to 100, where 50 is the level in early 2027: {{ metric_perceived_urgency }}.

## The table of issues

{{ store.rows('issues', ['id', 'issue', 'status', 'text', 'objections']) }}

## Your statements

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
Now act in the session. Respond with the sections described in your instructions: Statement changes (if any), Actions and Private memo.
{% endif %}
