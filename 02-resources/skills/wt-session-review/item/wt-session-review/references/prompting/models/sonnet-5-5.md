# Prompting Claude Sonnet 5.5

This file holds only what differs from `../general.md` on Claude Sonnet 5.5 (`claude-sonnet-5-5`).

## Profile

| Item | Value |
| --- | --- |
| Built for | Everyday coding, agent and enterprise work: code generation, data analysis, content, visual understanding, agentic tool use. For the hardest long-horizon work, an Opus model is the better choice |
| Thinking | Adaptive, on by default. Lowest setting `between_tools` (no up-front thinking), accepted at `high` effort or below |
| Default effort | `high`. Levels are recalibrated against Claude Sonnet 5 |
| Price / MTok | $2 input, $10 output; cache read $0.10 |
| Other | `temperature`, `top_p` or `top_k` returns a 400 error |

## Behaviors to check when a prompt went wrong

### Effort set for another model or task

- **Change:** for agentic coding and multistep tool use, start at `medium` for well-specified tasks and `high` for harder ones. For chat and latency-sensitive work, `medium` or `low`. To get less thinking, lower effort; prompt text does not reliably reduce it. At `low` it keeps thinking short and can skip verifying a change.

### It checks in before the work is done

At `low` and `medium` on agentic coding, it can pause to confirm a plan, ask what it could find out itself, or stop after one part.

- **Signal:** the person's next prompt is "yes", "continue" or an answer to a question the model could have answered.
- **Change:** raise effort first. Or add: "Keep working until everything the user asked for is done, and only stop to ask when you can't go on without the user or before a risky step."

### It adds what was not asked for

At every effort level, more at higher effort, it adds tests, docs and small supporting files.

- **Signal:** the person asks to remove files or changes they did not request.
- **Change:** "When the work the user asked for is done and checked, stop and report. Don't add features, tests, files, docs, or refactors that weren't asked for. If you think one would help, mention it at the end instead of doing it."

### Extra review rounds at `xhigh` and `max`

After the task it can start its own review rounds, sometimes with reviewer subagents.

- **Change:** run routine work at `high` or below. Or: "When the work the user asked for is done and its checks pass, stop and report. Don't start extra rounds of review or hardening on your own, and don't launch reviewer subagents unless the user asked for a review. If you think a deeper review is worth doing, say so at the end." Measured at `max`: no reviewer subagents, session cost down about a third, same quality.

### It built something when the person wanted ideas

On open-ended requests it can start building a report, deck or video.

- **Change:** say "ideas" or "a plan" in the request, or: "When the user asks for ideas, options, or a plan, give them that and stop. Don't start building or changing anything until they say to go ahead."

### JSON answers to reasoning tasks

It often answers without thinking at `low` and `medium`, and loses accuracy. With structured outputs, add "Think the problem through before you answer." or use `xhigh`. Without structured outputs, parse the last JSON value in the response, not the span from the first `{` to the last `}`. Treat `stop_reason: "max_tokens"` as a failure.

### It answered from memory where a search would catch changes

- **Change:** remove lines such as "minimize tool calls". With a search tool: "Use the search tool to check specifics that may have changed since your training, such as what is allowed, required, or charged, even when you feel confident."

### A message typed mid-turn treated as an injection

When user text arrives inside a `tool_result` or right after one as a system message, it can treat it as an injection, ignore it or ask to confirm it. Frequent harness notices after tool results, or a token countdown, make this more likely.

- **Signal:** the model says a tool result contained text posing as the user.
- **Change (harness):** deliver mid-turn input as a user text block after the last `tool_result`; keep harness notices in a separate system message; drop per-step countdowns in interactive sessions.

### Changes reported done without a real check

At `low` effort it sometimes skips the tests, for example when dependencies are not installed.

- **Change:** "When you change code that can be run, built, or type-checked, run a real check that exercises the change before reporting it done: the project's tests, type-checker, or build, or the changed command itself. A syntax-only check, or a check command that failed to start, does not count; if all that is missing is the project's declared dependencies, install them with its own package manager and lockfile (for example, npm install or pip install -r requirements.txt), never through sudo or the system package manager, unless told not to. Only if no real check can run here, say which one you did not run and why instead of reporting the change as done."

### Tool names in the wrong case

It sometimes calls `bash` for `Bash` or misnames a parameter. A harness that rejects these hard wastes a turn; accept unambiguous matches or return an error that states the exact name.

### Visual inputs

For dense charts and technical drawings, crop, zoom or code tools help more than higher effort.

### Refusals

Categories `cyber`, `bio`, `frontier_llm`, `reasoning_extraction`, `general_harms`. Remove instructions that ask it to write its reasoning in the response.

## Source

Condensed from <https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-5> and <https://platform.claude.com/docs/en/models/sonnet-5-5/overview>, fetched 2026-11-22. The live pages are authoritative.
