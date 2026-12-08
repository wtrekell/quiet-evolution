# Prompting Claude Fable 5.2 (and Claude Mythos 5.2)

This file holds only what differs from `../general.md` on Claude Fable 5.2 (`claude-fable-5-2`) and Claude Mythos 5.2, which has the same capabilities and guidance.

## Profile

| Item | Value |
| --- | --- |
| Built for | Demanding reasoning and long-horizon agentic work: agent sessions that run for hours, multistep deep research, analysis carried to a finished document |
| Thinking | Adaptive, always on. Cannot be turned off |
| Default effort | `high`. At `high` and above it thinks before almost every reply, a greeting included |
| Price / MTok | $8 input, $40 output; cache read $0.20 |
| Other | Forced tool use (`tool_choice` `any` or `tool`) returns a 400 error. Omit `temperature`, `top_p`, `top_k` |

## Behaviors to check when a prompt went wrong

Each item: what the session shows, then what to change. The quoted text is Anthropic's; adapt it to the user's setup.

### Effort, not prompt text, controls thinking

An instruction to answer directly without deliberating does not stop thinking at `medium` and above. Effort has little effect on the length of replies; prompt for length and tone instead.

- **Change:** lower the effort for simple turns. Use `low` for quick, well-specified work and fast subagents, `medium` for interactive coding, chat and everyday knowledge work, `high` for hard coding, research and long unattended runs. Remove "think less" lines.

### It stops before the work is done

At `low` and `medium` effort on long tasks, it can end a turn by listing what is left, offering to continue, or stopping at an ordinary obstacle such as a timeout.

- **Signal:** the person's next prompt is "continue", "keep going" or "finish it".
- **Change:** add, in a new conversation:

```text
# Finishing work
Please avoid stopping while you still owe work the user asked for. Be persistent and do not stop unless needed.

While status notes are welcome, as is clarifying with the user on open decisions, carry on with work that does not depend on the user's answer without unnecessary stops.

If you notice yourself inviting the user to redirect you or offering to wait, instead proceed on the next part of the task. You may meet ordinary obstacles like errors, timeouts, locked files, empty results or failing tools. Diagnose them first, and when they are not real blockers, work through them with the access you have (wait and retry, fix the request, use another tool or source) rather than stopping unnecessarily.

If someone clearly decided something is a hard blocker, such as a file marked not to be touched, access that was intentionally withheld, or a safety guardrail, leave it alone, say plainly what you found, and look for another safe way to finish the task. Stopping before the task is complete is very rarely merited, as in when the task can't move forward without user input, or where the blocker is deliberate and should not be worked past. This does not override the need for confirmation on risky or destructive actions.
```

Measured: about half as many sessions ended with unfinished work; output tokens rose about 30%. It does not remove endings that list what remains and then stop. Keep a confirmation step for risky actions.

### Approvals that are too vague, or approval rules that are too wide

- **Signal:** a "go" or "continue" that the model read more widely or more narrowly than the person meant; or the model held back routine steps for approval.
- **Change:** approve the exact step ("Yes, run the migration on the staging database"). In approval rules, name the specific actions. A rule that listed "sending messages to people outside this conversation" made the model hold back about half of its routine requests to colleagues.

### Ownership of the code changes how much it restructures

With no statement of ownership, or when the code is presented as someone else's, it adds to the existing structure, even when that duplicates code. Told the code is its own, it consolidates and makes unasked fixes.

- **Change:** where the person wants structure improved: "You are the owner and long-term maintainer of this codebase, and its design is up to you." Measured: consolidation rose from under 10% to about 75% of runs; output tokens rose 70 to 80%, with unasked tests, docs and sometimes changed behavior. Leave it out where the person wants minimal change. A scope rule such as "No drive-by refactors" does not cancel it.

### It goes quiet during long turns

- **Signal:** the person interrupts or asks what is happening.
- **Change, where a human is in the loop:** "Before you start, say in a line what you're about to do; brief updates while you work help the user follow along. Close with a short recap that stands on its own (what you found, what you did, and what's next), so a reader who only sees the last message has the full picture." Output tokens rose about 20%. Without a harness reminder: "Every few tool calls, give the user a one-line update on where things stand."

### It delegates more than the task needs

Delegation depends on the harness. At `xhigh` and `max` it used subagents to review its own work. Subagents can be a large share of a session's cost.

- **Change:** first remove standing lines that tell it to delegate (system prompt, skills, agent files). Then, only if needed, rewrite the subagent tool description: what a subagent adds to the cost, when delegation is and is not worth it, and how to brief one. Check the model the subagents default to.

### Caution piles up

Cautions in memory, notes and instruction files build up, some written by the model itself. It follows them closely and asks for approvals it does not need.

- **Change:** delete notes whose reason no longer holds ("never retry"). List the routine steps that need no approval. Narrow stopping conditions such as "stop and review at the first error". Rewrite "never" rules with their scope and reason.

### Prompts written for earlier models

Reconsider: standing instructions to delegate; a token budget shown in the prompt (removing a large one lowered cost with the same results); harness code that edits earlier turns (invalidates preserved thinking); the "treat that answer as done" lines from the Opus 5.5 guide (the model became far less likely to point out its own mistakes); instructions to think less; strict writing-style rules such as "one instruction per sentence, in 20 words or fewer", which it follows so closely that the prose turns choppy.

### Final reports are hard to follow

- **Change:** for reports and handoffs, the text under "Communicating clearly" in the source page. It asks for a low-context reader, key points first, plain words, no invented terms, and "mostly in the style of ASD-STE100 Simplified Technical English". Remove older hard style limits first.

### Refusals

Classifiers can decline with `stop_reason: "refusal"` and a category: `cyber`, `bio`, `frontier_llm`, `reasoning_extraction`, `general_harms` or `null`. A prompt, skill or tool description that asks it to write out its reasoning in the response invites `reasoning_extraction`. Remove those instructions.

## Source

Condensed from <https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2> and <https://platform.claude.com/docs/en/models/fable-5-2/overview>, fetched 2026-11-22. The live pages are authoritative.
