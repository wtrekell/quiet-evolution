# Choosing a model for delegated work

Applies when choosing a model for a subagent, an agent definition, a workflow step, a skill or a scheduled task. The user chooses the main session's model.

- Use a script, formula or existing tool instead of a model when it does the job reliably.
- Use Haiku for high-volume, bounded work with a clear expected output: classification, routing, extraction, formatting, file searches and routine tool steps.
- Use Sonnet for everyday work: writing and editing, coding and debugging with tests, data analysis, source-grounded research and agentic tool use.
- Use Opus for long-running agentic coding and knowledge work: large refactors, complex systems engineering, hard code review and long dependent work.
- Use Fable only for demanding reasoning or long-horizon work that Opus at a higher effort still falls short on.
- Adjust effort before changing models. Lower it to cut thinking, cost and latency, since a prompt instruction to think less doesn't reliably do so. Raise it when a worker stops early or reports work as done without checking it.
- Set each subagent's model explicitly, since subagents can account for a large part of a session's cost.
- Escalate for a capability gap: the worker misses a required exception, can't reconcile sources, fails a test on a correctly specified problem, or loses the plan across dependent steps.
- Don't escalate for an access gap. A missing file, failed fetch, broken credential or denied tool needs repair or the user, not a larger model.
- Reduce the task before escalating: separate extraction from interpretation, supply the needed passages, and state which decisions are the user's.
- Move a task that passes repeatedly with explicit inputs and objective checks down to Haiku or a script.
