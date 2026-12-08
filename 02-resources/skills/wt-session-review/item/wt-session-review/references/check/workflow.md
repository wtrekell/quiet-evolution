# Session-check workflow

This workflow finds where a session's work was built on the wrong mechanism or cost more than it needed, and recommends changes that make it cheaper and more reliable without weakening the checks it exists to perform. Report first. Apply fixes only after the user approves them.

Two questions drive every finding:

- **Cost:** how many turns did the work take, and how large was the context when it did?
- **Mechanism:** did the session rely on the model's memory or judgment for something a rule, hook, script, test or better tool choice would do every time?

## The cost model

Each API turn re-sends the agent's whole accumulated context, so:

> **tokens processed ≈ Σ over turns of the context size at that turn**

Usually 90% or more of that is cache reads: cheap per token, but not free, and they still fill the context window. So **turns are the multiplier** (one more turn costs the whole current context again), and **anything that enters the context stays** until the agent ends or compacts: an image viewed at turn 5 of 80 is paid for 75 more times. Judge every instruction by its effect on turns and on context size.

## The mechanism model

Every instruction the model must remember is paid for on every turn and followed only most of the time. A hook, permission rule, script or test is paid for once and always runs. Recommend the highest rung of the enforcement ladder in `mechanisms.md` (section "Ladder") that does the job without false positives, and say when the deterministic option would be worse (meaning-level checks, unstable formats, one-off cases).

## 1. Establish scope

- **Which sessions?** The copy that step 1 of `SKILL.md` made: `<stem>.jsonl`, with its subagent logs in `<stem>/subagents/`. Several sessions of the same workflow are better evidence than one: recurrence across sessions is what separates a pattern from noise. Pass every copy to the scripts in one call.
- **Which workflow?** List every file the sessions loaded or dispatched: the skills and their `references/` and `scripts/`, the agent definitions, the CLAUDE.md files, rules, settings and hooks. `<stem>-signals.md` lists the instruction files, skills, agents and hooks that actually loaded or ran, so start from it rather than guessing.
- **Measure the main conversation too,** even when the request names only the subagents. When it only dispatched background agents, a small main conversation is expected and is not a finding.
- **Timestamps are UTC.** Convert with `date +%z` before using a time in the report.
- **Dispatch prompts are instructions.** The prompt the main conversation wrote for an agent is printed as that transcript's opening prompt, and in `<stem>-prompts.md` under "Prompts written for subagents". Audit it like a file, and cite it as "the dispatch prompt of {agent}".
- **Does the workflow consume a body of inputs** (a source folder, a doc set, a repo)? If so, name it for step 3.

## 2. Read the measurements

`SKILL.md` step 2 wrote `<stem>-cost.md` and `<stem>-signals.md`. Run `wc -l` on both, then read them (`head` first when they are long). The cost report ends with a **Cost check** section: the date the prices were checked and, per session, whether the log-priced cost is within ±10% of the harness's actual cost. A session that is still open has no `cost-state` record, so its cost is a floor.

To see what happened around the person's messages, which is how you tell a real correction from a keyword match and see what the agent did to cause it:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/session_signals.py" <stem>.jsonl --timeline --around 6
```

It writes `<stem>-timeline.md`. Drop `--around` for the whole session. Other extras: `transcript_cost.py --calls` for every call in order with its running cost, `--overlap` for files and searches several transcripts touched, `--agent-type NAME` to keep only some subagents, and `--run-yaml / --words / --outcome` to divide cost by what the run produced. `measurements.md` defines every figure; read the relevant section before quoting one.

Use the output to rank where to look: a cause holding 40% of re-sent cost, a correction the person made three times, or an inline script written in four sessions each deserves more attention than a one-off.

## 3. Size the inputs (only when the workflow consumes a body of inputs)

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/input_inventory.py" <source-dir> [--exclude 'glob'] [--citations <record.md> ...] [--cited-by <record.md> ...] [--out <session-folder>]
```

It writes `<folder-name>-inventory.md` and prints the path. It counts files by kind, finds byte-identical duplicates and the largest files, and estimates the cost of working one unit per turn, after deduplication, and in scripted batches (a floor). `--cited-by` shows which files a record actually names, and which none does. When a measured run exists, compare its per-unit cost with the estimate and state the ratio.

## 4. Review the instructions and mechanisms

Read `patterns.md` (cost patterns 1–7) and `implementation-patterns.md` (mechanism patterns 8–13), with the ladder in `mechanisms.md`, now, not at the start: they are only useful once you know what the measurements show. For every file in scope, look for instructions that cause each pattern. Quote the instruction's own words, and name the file and heading.

Link each finding to the evidence, for example: "the person corrected `git push` twice (measured); CLAUDE.md under 'Git' says 'push only when asked'; no hook enforces it." A finding backed by the transcript outranks one inferred from the text alone.

Before recommending a mechanism, check what the target already has (settings permissions and hooks, `.claude/hooks/`, scripts, test runner, CI, languages) and name the file the change extends. Read the hook or script you would change. Recommend a new tool only with a reason the existing ones fall short.

## 5. Estimate impact

For a cost finding, estimate the tokens it costs on the measured run and what the fix saves. A result of size S added at turn t of T costs about S × (T − t); cutting a turn saves about the context at that point. For one long-lived agent, T × C ÷ 2 should land near its measured total; if it doesn't, the finding is not the whole story.

For a mechanism finding, count what it cost: corrections, interruptions, failed calls, hook blocks, rework turns, and the tokens of those turns (`--calls` gives the running total around them). Then say what the fix removes: those occurrences, plus the instruction's re-sent tokens if it can be deleted.

Tokens are not money across models. Take dollars from `transcript_cost.py`, never from memory, and say where they came from. Wherever you report a cost, quote the Cost check verdict beside it: within ±10% of the harness's actual cost, or, if not, both estimates, their deviations and the likely cause it names. Where a session has no `cost-state` record, say there is no actual cost to check against and the figure is a floor.

Findings overlap. Never sum separate savings. Give each finding's impact on its own, then one combined estimate made by applying the top changes in order. Mark every number **measured** (from the script output) or **reasoned** (from the cost model and the instructions).

## 6. Weigh the risk

Most expensive or judgment-heavy instructions exist for a reason. For each change, state which check it weakens, if any, and how to keep that check cheaply (a script that verifies everything and returns only failures, a sampled read, a short-lived subagent). For a move up the ladder, state what the new mechanism can't see that the instruction could. A change that silently drops a check is a regression. Name the trade.

## 7. Write the report

Read `templates/check-report-template.md` in this skill's folder now and follow it. Order findings by impact, largest first. Cite each by file, heading and quoted words, never by line number. Write it to `<stem>-investigation.md` in the session folder, unless the user names another location. If writing the file is blocked (for example, when you run as a subagent that must return its findings as text), return the whole report as your final message instead.

A report is done when each finding can be acted on from the report alone: the file, the heading, the quoted words, the exact change (the hook's matcher and what it checks, the script's inputs and outputs, the rewritten instruction), and the evidence.

## 8. Offer fixes

End the report with the changes as a short numbered list, each with its impact and its risk in one line, and ask which to apply. Then:

- Apply the approved fixes in a fresh context, not on top of the investigation. Dispatch one agent with only the report path and the fix numbers; the report already holds everything the edits need. Review its changes from this conversation. If a fix can't be made from the report alone, the report is missing something: fix the report.
- Keep every existing check, or replace it with the cheap equivalent the report named.
- Test what you add: run a new script on the measured transcripts, feed a new hook the input that should block and one that shouldn't.
- Report what changed, by file and heading, and suggest a review of the next session to confirm the effect.

If the project has rules about who may edit which files, follow them, and offer the fix as a recommendation where they require it.

## Scaling

- **One session or one skill:** do everything inline.
- **A pipeline of many stages:** measure everything with one call of each script, then review stages in order of measured cost and of signals (corrections, errors, repeated scripts). Read the two costliest stages' instructions in full; for the rest, `grep` for the pattern signals and read only matching sections. Say which files you sampled. Helper agents, if used, get the cost and mechanism models, both pattern files and their stage's files, and return only findings as text.
- **A pre-run question only** ("what will this cost?"): run step 3 and give the estimate with its assumptions.
