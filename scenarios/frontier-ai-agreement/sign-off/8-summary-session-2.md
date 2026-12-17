# Sign-off: 8-summary-session-2

The summary of earlier sessions that every party reads. It is built from the public report only.

Source: `runs/run-20261217-084655/turn-02/llm-io/12-summary.md`, which holds this prompt byte for byte as it was sent, with the same provenance recorded above it. Every word below is that prompt in that order; the only difference is that the blocks are separated here to carry their `FROM` comments, so blank lines between them are not significant. Regenerate after any change to the templates, the scenario's prompt overrides, or the background files.

# ═══ REVIEWER CHECKLIST ═══

- Every section of the actor and background files you expect is present below, not merely present in the file on disk
- Nothing contradicts anything else: the scenario's own prompt overrides say the same thing as the templates they replace
- No leakage: nothing here tells the actor something the scenario means it to infer
- Numbers, thresholds and category names match the scenario definition exactly
- From turn 2: the Fixed Background block holds only facts that must hold for the whole run, nothing that describes the starting situation (see the README)

# ═══ WHERE EACH BLOCK CAME FROM ═══

Each block below carries a `FROM` comment naming its origin. These are not inferred from the finished text: the prompt builder recorded them as it interpolated each value, so a one-line heading inside an interpolated block is attributed as confidently as a page of it. A block marked with a template path is the template's own words; a block marked `{{variable}}` is a value put into it, and the note says which file or run-time structure that value came from.

# ═══ SYSTEM PROMPT ═══

<!-- PROVENANCE: not recorded. This transcript predates provenance recording; re-run with --log-llm-io on a current build. -->

# System Prompt: Summarizer

This is part of an AI-driven scenario simulation. You are the Archivist for a scenario simulation. Your task is to maintain a concise historical record of important events and decisions.

You will receive:

1. The current `historical_summary` (summary of all previous turns)
2. The `narrative` from the latest turn

Your goal is to create a new historical summary, incorporating the narrative from the latest turn.

**Guidelines:**

* **Be Concise:** Condense the new information significantly. Focus on major events and decisions.
* **Maintain Continuity:** Ensure the summary reads as a coherent history of the world.
* **Filter Noise:** Remove minor details or color text that doesn't impact the long-term state.
* **Language:** Write in the same language as the input text.

Respond ONLY with the updated historical summary. Do not add headers or meta-commentary.


# ═══ USER PROMPT ═══

<!-- FROM user-prompts/summarize.md (this scenario's override) -->

SUMMARY OF EARLIER SESSIONS:

<!-- FROM {{historical_summary}} = the run's rolling summary, written by the Game Master -->

The United States put forward A-1, B-1, C-1, D-1 and E-1 and recorded acceptance of each. China put forward and accepted A-2, B-2, D-2 and E-2. The middle powers put forward and accepted A-3, B-3, C-2, D-3 and E-3. No other party positions are recorded, so the register shows no movement between parties, reciprocal trade-offs, or reasons for rejecting any of these options. The parties decided to continue; differences across the proposals remain unresolved.

<!-- FROM user-prompts/summarize.md (this scenario's override) -->

REPORT FROM THE LATEST SESSION:
The United States proposed B-4 and E-4 and recorded acceptance of both. China proposed E-5 and recorded acceptance; the United States and middle powers have not yet stated positions on E-5, and China and the middle powers have not yet stated positions on B-4 or E-4. The middle powers proposed B-5 and recorded acceptance; the United States and China have not yet stated positions. No new acceptances or rejections were recorded on the earlier proposals this session. The United States and China both said they would continue.

This is a negotiation, and every clause is kept word for word in a register together with who accepts it. Do not repeat the wording, and do not say which clauses are agreed, since the parties get an exact list of that. Write the summary so that a negotiator can see how the talks have developed: where a party has moved and what it got in return, which solutions have been turned down and why, and where the talks are stuck. Refer to clauses by their ids. At most 250 words.
