---
name: prompting-report-template
description: "Structure and content rules of the prompt-optimization report that the wt-session-review skill writes: poor prompts, prompts that could have been one, and rewrites. The agent reads it before it writes the report. The report has no frontmatter."
type: template
repository: Evolve
template: "prompting-report 1.0"
created: 2026-11-27T14:50:34
updated: 2026-11-27T14:50:34
---

# Prompt-optimization report template

Use this structure for `<stem>-prompt-optimization.md`. Leave out a section with nothing to report, except "Not measured / limits" and "Recommendations". The reader decides what to change from this report alone, so give each finding the prompt's own words, the evidence and the rewrite.

```markdown
# Prompt optimization: {session name}

{One paragraph: the prompts examined (count, the session's time span), the models of the main conversation and its subagents, the reference files used (and each model with no reference file), the number of prompts with poor or unwanted results, the number of prompt groups that could have been one, and the two or three changes with the largest effect.}

## Prompts with poor or unwanted results

### O1. P{n}: {short name of what went wrong}

- **Prompt:** "{the prompt's own words, cut with … where long}"
- **Result:** {what the agent did, from the session file or the timeline, one or two sentences}
- **Feedback:** "{the person's words that show the result was unwanted: the correction, the interruption, the denied call or the answer}" ({P{n+1}, or the event})
- **Cost:** {API turns, tool calls and tokens of this prompt and of the rework it caused} (measured, from `<stem>-prompts.md`)
- **Cause:** {the cause, named as in `general.md` section 1, or as in the model file's heading, with the file named}
- **Rewrite:** "{the prompt as it should have been written}"
- **Where it belongs:** {this prompt only; or, when the same cause recurs, the persistent place: a CLAUDE.md line, a skill, a hook or a script, with the session-check finding that covers it}

### O2. ...

## Prompts that could have been one

### U1. P{a}–P{c}: {the shared outcome}

- **Prompts:** P{a} "{words}"; P{b} "{words}"; P{c} "{words}"
- **Shared outcome:** {what the prompts together produced}
- **Known at P{a}:** {what the later prompts added that the person already knew, with the evidence}
- **Unified prompt:** "{the single prompt}"
- **Saving:** ~{N} API turns, ~{N} tokens, {N} corrections (measured: the follow-ups' cost from `<stem>-prompts.md`; reasoned: the work the single prompt still needs)
- **Keep separate when:** {the reason a merge would be worse, or "no reason found"}

### U2. ...

## Prompts written for subagents

{Only when the session dispatched subagents and a dispatch prompt caused rework, a large return, or work that overlapped another agent's. Same fields as an O finding, with "D{n}" for the prompt and the agent's report as the result.}

## Model-specific notes

{One line per model the session used: the reference file read, and the model behaviors from it that the session showed. "No reference file: general guidance only" for a model without one.}

## Not measured / limits

{What you could not tell from the logs: corrections that were keyword matches only, prompts whose result you judged without the person's feedback, and estimates whose assumptions are weak.}

## Recommendations

1. {Change}: {what it fixes, the evidence, the saving}. Where: {the prompt habit, or the file and heading}.
2. ...

{Which of these do you want applied?}
```

## Rules for the content

- **Feedback decides "poor or unwanted".** A finding in the first section needs the person's own words or an action of theirs (an interruption, a denied call, an answer that turned down a proposal). A result you judge weak without that evidence goes under "Not measured / limits", marked as your judgment.
- **Quote, don't paraphrase,** the prompt, the feedback and any text taken from a reference file.
- **Cite the principle by file and heading,** for example "`general.md`, 1.5 Unknowns were not found before the work" or "`models/opus-5-5.md`, It acts before it looks around".
- **Mark every number** as measured (from `<stem>-prompts.md` or the cost report) or reasoned.
- **Never add separate savings together.** Give each on its own, then one combined estimate when you apply the top changes in order.
- **Write the rewrite for the model that ran it.** Use the model file's advice for that model, not another model's.
- **One problem, one finding.** When the session-check report already covers the cause (for example, a correction that a hook would prevent), name its finding and keep only the prompt-side fix here.
