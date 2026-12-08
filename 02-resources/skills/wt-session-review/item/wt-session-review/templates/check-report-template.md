---
name: check-report-template
description: "Structure and content rules of the session-check report that the wt-session-review skill writes: measured run, findings by impact and fixes available. The agent reads it before it writes the report. The report has no frontmatter."
type: template
repository: Evolve
template: "check-report 1.0"
created: 2026-11-27T14:50:34
updated: 2026-11-27T14:50:34
---

# Report template

Use this structure. Leave out a section that does not apply, such as "Measured run" when there are no session files. Write plainly. The reader decides what to change from this report, so give each finding enough evidence to act on without reopening the session files, and enough detail to make the change without re-investigating.

```markdown
# Session investigation: {workflow or session name}

{One paragraph: what was investigated (sessions, dates, files), the headline cost and the headline reliability problem, and the top two or three changes with their combined estimated impact.}

## Measured run

| Session / agent   | Model | API turns | Tool calls | Tokens processed | Cost | Active time | Context start → end |
| ----------------- | ----- | --------: | ---------: | ---------------: | ---: | ----------: | ------------------: |
| Main conversation |       |           |            |                  |      |             |                     |

{Below the table: the harness's cost by model when a `cost-state` record exists, and the Cost check verdict with the prices' checked date (or that there is no actual cost to check against and the cost is a floor); active time, summed agent time and overlap. Re-sent context by cause, stating that the shares are of re-sent tool-result tokens and that per-result sizes are estimates. Rework, errors, times the person was pulled in, and cache rebuilds.}

## What the session leaned on judgment for

{From `session_signals.py`, only what bears on a finding: corrections grouped by the rule they point to, hook blocks and errors, repeated command shapes and inline scripts (noting any that recur across sessions), and tool or agent choices that cost turns. One line each, with counts.}

## Outcomes

{When the run produced countable output: cost, tokens and active time per unit, and the previous run's figures for comparison. A change that cut cost per run but raised cost per accepted output is a regression.}

## Findings, by impact

### F1. {Short name of the problem} ({pattern number and name})

- **Where:** `{file}`, under "{heading}" (or "the dispatch prompt of {agent}", or "no instruction covers this"): "{the instruction's own words}"
- **Evidence:** {what the session files show: counts, the correction's words, the failed call, the repeated script's fingerprint and the sessions it appears in}
- **Mechanism:** {current, e.g. "CLAUDE.md instruction"} → {recommended, e.g. "PreToolUse hook on Bash in `.claude/settings.json`"}
- **Change:** {the exact change: the rewritten instruction; or the hook's event, matcher, what it checks and its block message; or the script's name, inputs, output and test; or the setting to add. Name the existing file it extends.}
- **Impact on this run:** ~{N} tokens / ${N} / {N} corrections or failures ({measured | reasoned}: {one line on how})
- **Risk:** {the check this weakens or what the new mechanism can't see, and how to keep it cheaply. "None" only when that is true.}

### F2. ...

Combined estimate for the top changes, applied in order (never a sum of the separate figures): ~{N} ({reasoned}).

## Early warning

{Only when the workflow consumes a body of inputs and no finding covers it: what the user should be told before the costly step, the threshold, and the `input_inventory.py` numbers.}

## Curating the inputs

{Only when relevant: what the user can do to the inputs before a run with no workflow change, with the estimated cost with and without curation.}

## Not measured / limits

{What you could not check, any sample and its size, estimates whose assumptions are weak, and signals you judged to be noise (e.g. a keyword-matched "correction" that wasn't one).}

## Fixes available

1. {Change} ({current → recommended mechanism}): ~{impact}. Risk: {one line}. Files: `{file}`, under "{heading}".
2. ...

{Which of these do you want applied?}
```

## Rules for the content

- **Cite by file, heading and quoted words, never by line number.** Line numbers drift.
- **Mark every number as measured or reasoned.**
- **Order findings by impact,** not by where they appear in the workflow. Impact is cost, plus what a failure costs the person: a repeated correction outranks a small token saving.
- **Every finding names a mechanism,** current and recommended, even when the recommendation is "keep it an instruction, reworded".
- **Give every change its risk.** A finding that saves tokens or turns by removing a check, with nothing in its place, has to say so.
- **One problem, one finding.** When a cost pattern and a mechanism pattern describe the same instruction, write one finding that names both. Minor items may share a finding, but each still gets its own Mechanism line.
- **End with the question,** even when no fixes will be applied in this run.
