# Prompting and context engineering: all current Claude models

This file holds the guidance that applies to every current Claude model. Behavior that one model shows, and the text that fixes it, is in `models/<model>.md`.

Where a section below names a model, the behavior was measured on that model. Before you apply it to a different model, check the model file.

## 1. Diagnose a prompt that produced a poor result

Start from the person's feedback: the correction, the interruption, the denied call or the answer that turned down a proposal. Then find the prompt that started the work, and ask which of these causes explains the gap. Name the cause in the report. A cause that the session file does not show is a guess. Say so.

### 1.1 The request was implicit

The model follows the words, not the intent behind them. "Can you suggest some changes" gets suggestions, not edits. "Create an analytics dashboard" gets a basic one.

- **Signal:** the person asks again for the same thing with an action verb, or asks for more depth.
- **Fix:** start with the action verb ("Change", "Write", "Analyze"). State what the output must include and how deep it must go. "If you want Claude to do more than the task strictly requires, explicitly request it."
- **Test:** "Show your prompt to a colleague with minimal context on the task and ask them to follow it. If they'd be confused, Claude will be too."

### 1.2 The prompt gave no reason

A rule without its reason is applied too literally or too widely. With the reason, the model can generalize. Source example: "NEVER use ellipses" is less effective than "Your response will be read aloud by a text-to-speech engine, so never use ellipses since the text-to-speech engine will not know how to pronounce them."

- **Signal:** the model kept the rule in a case the person did not intend, or broke it in a case the person did intend.
- **Fix:** add the purpose, the reader or the constraint behind the rule.

### 1.3 Constraints were missing

Missing format, length, scope, audience or success criteria leave the model to choose. It chooses common defaults.

- **Signal:** the follow-up adds a format, a length, a location, a file name or a limit.
- **Fix:** put the constraints in the first prompt: format, length, where the output goes, what is in and out of scope, and how the person will judge the result.

### 1.4 The prompt said what not to do

"Do not use markdown" works less well than "Your response should be composed of smoothly flowing prose paragraphs." The style of the prompt also steers the output: a prompt full of markdown gets markdown back.

- **Fix:** state the wanted behavior. Match the prompt's own style to the output you want.

### 1.5 Unknowns were not found before the work

The prompt is a map; the codebase and the real constraints are the territory. The difference is the unknowns, and the model fills each one with its best guess. Four kinds:

- **Known knowns:** what the prompt says.
- **Known unknowns:** what the person knows they have not decided.
- **Unknown knowns:** what is so obvious to the person that they never wrote it, but would recognize when they see it.
- **Unknown unknowns:** what the person has not thought about.

A prompt that is too specific makes the model follow it when a change of course was right. A prompt that is too vague makes the model fall back on common practice that may not fit.

- **Signal:** the correction states a preference the person held from the start ("I meant…", "obviously…"), or rejects an approach the model had no way to rule out.
- **Fix, by kind:** for unknown unknowns, a "blind spot pass" ("help me figure out my relevant unknown unknowns"). For unknown knowns, a brainstorm or a cheap prototype to react to. For known unknowns, an interview ("Interview me one question at a time about anything ambiguous, prioritize questions where my answer would change the architecture."). Where description is hard, a reference, best of all source code. Before a large change, an implementation plan that leads with the decisions most likely to change. During the work, implementation notes that log each deviation.
- **Also say** where the person's starting point was missing: their experience with the problem and the code, and where they are in their thinking.

### 1.6 Rules where judgment would do, or rules that conflict

Claude 5 generation models do better with judgment than with blanket rules. Anthropic removed over 80% of Claude Code's system prompt for these models with no measurable loss. Conflicting messages across the system prompt, CLAUDE.md, skills and the request ("leave documentation as appropriate" against "DO NOT add comments") make the model spend effort to reconcile them.

- **Signal:** the model followed a standing rule that did not fit the request, or the request conflicted with a standing rule and the model picked the wrong one.
- **Fix:** replace the rule with the principle ("Write code that reads like the surrounding code: match its comment density, naming, and idiom."). Remove one side of a conflict. Name the file and heading of the standing rule.

### 1.7 Absolute or aggressive wording

Newer models respond strongly to the system prompt. Wording built to stop under-triggering on older models now over-triggers. Source: "Where you might have said 'CRITICAL: You MUST use this tool when...,' you can use more normal prompting such as 'Use this tool when...' instead." Some models treat "never" as absolute: write "ask for approval before deleting files" instead of "never delete files" when the model must keep the action.

- **Fix:** use plain wording, and give each absolute rule its scope and its reason.

### 1.8 Examples that narrowed the work

Few-shot examples steer format, tone and structure reliably (3 to 5, relevant and diverse, in `<example>` tags). But on Claude 5 generation models, examples can also hold the model inside a narrow space. A list of edge cases written as rules is worse than a few canonical examples.

- **Fix:** use examples to fix a format. To steer behavior, design the interface instead: tool parameters, enums and file structure that show the right use.

### 1.9 No room to say "I don't know"

- **Signal:** a fabricated fact, figure, path or source that the person corrected.
- **Fix:** permit uncertainty ("If the data is insufficient to draw conclusions, say so rather than speculating."), and ask for quotes from the source before the answer. For code: "Never speculate about code you have not opened."

### 1.10 Long inputs in the wrong order

For inputs over about 20k tokens, put the documents first and the question last. Source: "Queries at the end can improve response quality by up to 30 percent in tests." Wrap each document in `<document>` tags with `<source>` and `<document_content>`.

### 1.11 A vague approval

"continue", "go" or a thumbs-up does not say which step is approved. Source (measured on Fable 5.2): reply "Yes, run the migration on the staging database" instead.

- **Signal:** after a short approval, the model did more or less than the person meant.

### 1.12 A question that read as a request for action, or the reverse

"Can you suggest" gets suggestions. A request for ideas or a plan on an open request can get a built result. Say which one is wanted.

## 2. Find prompts that could have been one

Two or more prompts are candidates when they serve one outcome and the person knew, at the first prompt, what the later prompts added. Signals, most of them in `<stem>-prompts.md`:

- A follow-up that adds a constraint, format, file or scope the person already held (an unknown known, 1.5).
- The same kind of correction after several prompts.
- Several prompts that change the same files ("Files changed by more than one prompt").
- Short "also do X" or "now do Y" prompts in a row, each with its own cost.
- A request, then a second request to change the format of its output.
- Independent asks sent one at a time that could run in parallel.

For each candidate, write the single prompt, then check it against these points:

- **State the outcome and the success criteria first.** One prompt with clear criteria replaces several rounds of "not quite".
- **Put every known constraint in it:** format, length, location, scope, audience.
- **Give the context once:** what the person knows, where they are in their thinking, what the work is for.
- **Batch independent work.** Newer models run independent tool calls in parallel. One prompt that lists independent tasks lets them run together.
- **Ask for unknowns up front** when the person was unsure: a blind spot pass, an interview or a plan first, in the same prompt.

Do not merge when:

- The person learned something from the first result that they could not know before. Iteration by brainstorm, prototype or review is the intended method then. Record it as such, not as waste.
- The steps need a check between them. Prompt chaining exists for that: "you need to inspect intermediate outputs or enforce a specific pipeline structure."
- The merged task loses focus. "A focused task with clear boundaries consistently produces higher quality results than trying to accomplish multiple objectives in a single prompt."

When the same follow-up recurs across sessions, the fix is not a better prompt but persistent context: a CLAUDE.md line, a skill, a hook or a script. Say which, and point to the session-check report's mechanism ladder (`references/check/mechanisms.md`, section "Ladder").

### Estimate the saving

Take the API turns, tool calls and tokens of the follow-up prompts from the "Summary" table in `<stem>-prompts.md` (measured). The saving is about the cost of the follow-ups and the corrections they needed, less any work the single prompt still needs (reasoned). Never add the savings of separate findings together.

## 3. Context engineering

Context is every token the model sees: the system prompt, tools, CLAUDE.md, skills, memory, the message history and tool results. "Good context engineering means finding the smallest possible set of high-signal tokens that maximize the likelihood of some desired outcome."

- **Context rot.** Recall falls as the context grows. Treat context as a finite budget with falling returns.
- **The right altitude.** Between brittle if-else logic in the prompt and vague guidance that assumes shared context: "specific enough to guide behavior effectively, yet flexible enough to provide the model with strong heuristics."
- **Minimal is not short.** Start with a minimal prompt, then add instructions and examples for the failures you see.
- **Progressive disclosure.** Load context when it is needed: skills and reference files that load on demand, deferred tools. "A common myth is that you want to make these a central repository for every known practice that you might run into."
- **Just-in-time retrieval.** Keep paths, queries and links. Load the data with tools when it is needed. File names, folders and timestamps are signals too.
- **Tools.** Each tool clear, self-contained and without overlap. "If a human engineer can't definitively say which tool should be used in a given situation, an AI agent can't be expected to do better." Put how to use a tool in its description, not in the system prompt.
- **Do not repeat instructions.** Claude 5 generation models do not need an instruction repeated.
- **CLAUDE.md.** Keep it light: what the repository is for and its gotchas. Leave out what the model can see from the files.
- **Skills.** Lightweight guides that encode the user's own opinions and practices. Not over-constrained, except in areas that matter most.
- **Rich references.** Code, tests, HTML mockups and rubrics beat prose specs and screenshots.
- **Long tasks.** Compaction keeps a long conversation going. Structured notes (a progress file, a to-do list) keep state outside the context. Subagents explore in their own context and return a condensed summary, "often 1,000-2,000 tokens".
- **Memory.** Claude Code saves memories on its own. Instructions that pile up in memory and notes can make a model too cautious; delete the ones whose reason no longer holds.

## 4. Thinking and effort

- Current models use adaptive thinking. Effort is the main control for how much the model thinks. To get less thinking, lower the effort; a prompt instruction to think less does not reliably work on the newest models.
- Effort level names do not mean the same amount of thinking on different models. A setting tuned on one model must be measured again on another.
- General instructions ("think thoroughly") often do better than a hand-written step list.
- Do not ask the model to write its reasoning in the response. Newer models can decline it with the `reasoning_extraction` category. Ask for a short explanation of the answer, or read the summarized thinking.
- A self-check line ("Before you finish, verify your answer against [test criteria].") catches errors on most models. On models that already verify well, it adds over-verification. Check the model file.
- When the model thinks too long or keeps changing its approach: "When you're deciding how to approach a problem, choose an approach and commit to it."

## 5. Agentic work

- **Act or advise.** Choose the default and say it. To act: "By default, implement changes rather than only suggesting them." To advise: "Do not jump into implementation or change files unless clearly instructed to make changes."
- **Parallel calls.** "If you intend to call multiple tools and there are no dependencies between the tool calls, make all of the independent tool calls in parallel."
- **Subagents.** Newer models delegate readily, sometimes where one grep would do. "Use subagents when tasks can run in parallel, require isolated context, or involve independent workstreams that don't need to share state. For simple tasks, sequential operations, single-file edits, or tasks where you need to maintain context across steps, work directly rather than delegating." Check which model the subagents run on: they can be a large share of the cost.
- **Scope.** Against over-engineering: "Only make changes that are directly requested or clearly necessary." Against extra files: ask the model to remove temporary files at the end.
- **Tests.** Against solutions that only pass the tests: "Implement a solution that works correctly for all valid inputs, not just the test cases."
- **Risky actions.** Name the actions that need confirmation (destructive, hard to reverse, visible to others). A prompt that tells the model to keep going does not replace that confirmation.
- **State across context windows.** Tests in a structured file, progress in free-text notes, git as the log. A fresh context that reads those files can beat compaction.
- **Research.** Give success criteria, ask for checks across sources, and keep hypotheses with confidence levels in a notes file.

## 6. Output and format

- Newer models are concise and may skip a summary after tool calls. Ask for one when the person wants it.
- For formatting preferences, describe the wanted output in detail, or put prose in tags.
- For structured output, use structured outputs or a tool with an enum. Prefills on the last assistant turn are not supported on Claude 4.6 and later models.
- To stop preambles: "Respond directly without preamble."
- XML tags and heavy role prompts matter less than they did. Clear headings and explicit language usually do as well. Tags still help when a prompt mixes instructions, context, examples and inputs.

## 7. Sources

Condensed from Anthropic's pages, as fetched on 2026-11-22. The live pages are authoritative.

- Prompting best practices: <https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices>
- Best practices for prompt engineering for 2026: <https://claude.com/resources/articles/best-practices-for-prompt-engineering>
- Effective context engineering for AI agents: <https://www.anthropic.com/research/effective-context-engineering-for-ai-agents>
- The new rules of context engineering for Claude 5 generation models: <https://claude.dev/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models/>
- A field guide to Claude Fable 5: Finding your unknowns: <https://claude.com/resources/articles/a-field-guide-to-claude-fable-finding-your-unknowns>
