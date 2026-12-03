It is now turn {{turn}} which covers {{time_period}}.

{% if turn == 1 %}
This is the first turn, so there is no previous history. Current metrics look like this:
{% else %}
Current metrics look like this:
{% endif %}

```json
{{metrics_json}}
```

The world state at the start of the turn is described as follows:

{% if historical_summary %}
## Previous History
{{historical_summary}}
{% endif %}

## Current Situation ({{time_period_lower}})
{{world_state}}

---

The notepad contains the following information:

{{notepad}}

---

The list of potential external events looks like this:

{{events_list}}

{% if event_history %}
---

## What has actually fired so far

This is the run's own record, not a summary of it. Judge any condition that depends on what has happened — gate windows above all — against this list and nothing else. The narrative and the historical summary condense and lose dates; they are not evidence that an event occurred, and atmosphere is not an event.

{{event_history}}

Windows are counted in completed turns and exclude the current one.
{% endif %}

---

Use the background information to determine which external events can occur in this turn. If the probability is specified as a formula or description, you should calculate the actual value.

Eligibility is binary, and listing is not harmless: every entry you output gets rolled. An event whose Condition is not satisfied this turn must be omitted from the array entirely — including it "just in case" with a small probability is an error of the same weight as omitting an eligible one. When a condition is genuinely uncertain, judge conservatively and omit.

IMPORTANT: For events with date-specific conditions (e.g., "September 2026 is included"), check if the current time period ({{time_period}}) covers that date.

- If the current period is "January-June 2026", it does NOT cover September 2026.
- If the current period is "July-December 2026", it DOES cover September 2026.

{% if emergent_events_enabled %}
In addition to the listed events, propose exactly one novel *emergent* event every turn: a consequential surprise for this turn's time window that the listed events do not cover, given the world state. Whether it actually happens is decided by the dice at a fixed probability, so do not hold back because a surprise seems unlikely; pick one that would matter if it did happen. Requirements:

- It must change how AI development or the geopolitics of AI unfolds: plausibly move frontier capability, the pace of AI research automation, open-weight capability, the balance between the US and China, international coordination or the risk of catastrophe. A surprise that only shifts public mood or the economy does not qualify.
- It must be exogenous: not an action by one of the actors, and not a restatement of something already in the narrative or history.
- It must not be a global catastrophe in itself (a major loss of control, a war between great powers, an engineered pandemic or something of that scale); the listed event `global_catastrophe_strikes` covers that. It may be serious, and it may make one more likely.
- It must not duplicate a listed event.
- Over a run, balance the directions: surprises that speed AI up and ones that slow it down; ones that make coordination or verification easier and ones that make them harder; ones that favor the US and ones that favor China. Choose this turn's direction with that balance in mind, looking at the emergent events in the history above.
- Do not repeat the domain or mechanism of an earlier emergent event in this run; start from a part of the space the run has not touched yet.
- Give it an id starting with `emergent_` (snake_case), a description of 1–3 sentences, and the probability {{ emergent_max_probability }}.
- Do not re-propose emergent events that already occurred in previous turns.

Your response should be a JSON array where every object has four fields: `id`, `probability`, `emergent`, and `description`. For listed events, set `"emergent": false` and `"description": ""`.

```json
[
  {"id": "event1_id", "probability": 0.10, "emergent": false, "description": ""},
  {"id": "emergent_example_id", "probability": 0.08, "emergent": true, "description": "One to three sentences describing the novel event."}
]
```

The probability should be specified as a value between 0 and 1. Always include the emergent event, even if no listed event meets its conditions.
{% else %}
Your response should be a JSON array with objects for each event whose conditions are met, in this format:

```json
[
  {"id": "event1_id", "probability": 0.10},
  {"id": "event2_id", "probability": 0.24}
]
```

The probability should be specified as a value between 0 and 1. If no event meets the conditions, respond with an empty array: `[]`
{% endif %}

Respond *only* with this JSON array, nothing else.