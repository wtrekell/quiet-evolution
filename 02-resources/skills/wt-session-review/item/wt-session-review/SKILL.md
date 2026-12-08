---
name: wt-session-review
description: Review a Claude Code session from a copy of its logs. It copies the session's .jsonl log and subagent logs (the current session unless another is named) and writes a timestamped markdown session file, a session-check report on how the session's agents, skills, hooks, scripts, tools and instructions could be cheaper and more reliable (tokens, cost, corrections, errors, repeated work), and a prompt-optimization report on prompts that produced poor or unwanted results by the person's feedback, and prompts that could have been one. Use it whenever someone wants a session cleaned up, written up or saved as a readable log; asks why a session was slow, expensive or kept needing correction; wants a session, skill, agent or pipeline reviewed for efficiency or reliability; wants reports for a folder of sessions, or every session that touched a skill, hook or other item; asks whether something should be a hook, rule or script; or wants to know how to prompt better, which prompts went wrong, or which could have been combined, even when they don't name the skill or a file.
model: sonnet
---

# Session review

One copy of a session's logs feeds three outputs.

| Output                     | File in the session folder       | Who writes it                                      |
| -------------------------- | -------------------------------- | -------------------------------------------------- |
| Session file               | `<stem>.md`, `agents/<agent>.md` | `clean_session.py`                                 |
| Session-check report       | `<stem>-investigation.md`        | you, from `<stem>-cost.md` and `<stem>-signals.md` |
| Prompt-optimization report | `<stem>-prompt-optimization.md`  | you, from `<stem>-prompts.md`                      |

Produce all three unless the user asks for fewer. A request only to "clean up" or "write up" a session is the session file alone. A request about cost, mechanisms or corrections is the session-check report. A request about prompts is the prompt-optimization report. Steps 1 and 2 run for every output that needs them.

## Keep the review cheap

A review that costs what the session cost has failed.

- **Never read a log or a session file whole, and don't write your own parser.** A log can run to tens of MB. The scripts cover what a review needs and write their reports to files. Read those in parts, once.
- **View no images and fetch no web pages** from the session.
- **Batch shell commands:** one call that runs several scripts, not one call each.
- **Helper agents only for large reviews,** on the cheapest model that can do the task.

## 1. Copy the logs and write the session file

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/clean_session.py" [PATH | UUID | --latest] [--dest DIR] [--name NAME] [--title TITLE]
```

With no input it copies the session it runs in. Pass an input only when the user means another session: a `.jsonl` path, a session UUID, a terminal export, or `--latest` for the newest session in `--cwd`. The output goes to `.sessions/` in the folder `WT_SESSION_REVIEW_DEST` names, else in the current folder; pass `--dest` only when the user asks for another place. Pass `--name` and `--title` only when they ask for them. `--list` and `--drop 3,7` show or leave out turns, only when the user asks.

When the user describes sessions instead of naming them (every session of one task), choose each by what its log shows it did, run the script once per session, and say which sessions you left out and why.

For a folder of session folders, every session that touched a skill, hook or other item, or that item's history, use `build_reports.py`, `capture_item.py` and `item_history.py` instead of steps 1 and 2 run by hand per session. Read `references/many-sessions.md` first.

The script copies the log to `<stem>.jsonl` and the subagent logs to `<stem>/subagents/`, in Claude Code's own layout, then writes the session file and checks it. It ends with `verify: ok` (exit 0) or `verify: FAILED` and the problems (exit 1). On `FAILED`, report the problems and stop; rerun only when a problem points at a flag, such as a wrong `--cwd`. A rerun replaces the session's files. Don't read the session file back.

Every later step reads the copy, never the live log. `references/session-file/rules.md` says what the session file keeps, drops and links; read it only when the user asks why something is or isn't in it. `templates/session-template.md` in this skill's folder shows its layout.

## 2. Measure

For either report, run the three measurements in one call on the copy. `LOG` is the `source:` path step 1 printed:

```bash
S="${CLAUDE_SKILL_DIR}/scripts"; LOG="<source path>"
python3 "$S/transcript_cost.py" "$LOG" --with-subagents --top 10
python3 "$S/session_signals.py" "$LOG" --with-subagents --top 10
python3 "$S/session_signals.py" "$LOG" --with-subagents --prompts
```

They write `<stem>-cost.md` and `.json`, `<stem>-signals.md` and `.json`, and `<stem>-prompts.md` into the session folder. Skip the first two when only the prompt report is in scope, and the third when only the session-check report is. `references/check/measurements.md` defines every figure; read the section for a figure before you quote it.

## 3. Session-check report

Read `references/check/workflow.md` and follow it. It loads the cost patterns, mechanism patterns, enforcement ladder and report template when they are needed.

## 4. Prompt-optimization report

The report documents two things: prompts that produced poor or unwanted results, as the person's feedback shows, and prompts whose outcomes were spread across several prompts that one prompt could have reached.

1. **Load only the references in scope.** Read `references/prompting/general.md`. Then read the model files that `<stem>-prompts.md` lists under "Prompting references to read", which cover the models of the main conversation and of each subagent. When the user names a model, or gives an instruction that names one, read that model's file instead. Read no other model file. A model listed under "No model reference for" gets the general guidance only; say so in the report. Model files exist only for the models the user runs. Older models are left out on purpose, so don't suggest adding files for them.
2. **Find the feedback.** In `<stem>-prompts.md`, start from the prompts whose next prompt reads as a correction, the interrupted ones, those with failed or denied calls, and the answers to questions. The marking is a keyword match. To see what the agent did before the feedback, run `session_signals.py "$LOG" --timeline --around 6` and read `<stem>-timeline.md`. Count a result as poor or unwanted only when the person's words or actions show it.
3. **Diagnose each one** against `general.md` section 1 and the model file. Name the cause, quote the prompt and the feedback, and write the rewrite for the model that ran it.
4. **Find prompts that could have been one** with `general.md` section 2: the "Files changed by more than one prompt" list, follow-ups that add what the person already knew, and short prompts in a row toward one outcome. Write the unified prompt, the measured cost of the follow-ups, and the reason to keep them apart where one exists.
5. **Check the subagent prompts** under "Prompts written for subagents" against the same guidance, for the model each subagent ran on.
6. **Write the report** to `<stem>-prompt-optimization.md` in the session folder. Read `templates/prompting-report-template.md` in this skill's folder first and follow it. When the session-check report is also in scope and covers a cause, name its finding instead of repeating it.

A helper agent that writes part of this report gets `general.md` and only the model files for the models in its part.

## 5. Report back

Give the paths of the files written, the `verify` result, the Cost check verdict beside any cost, and each report's numbered recommendations. Ask which recommendations to apply. Apply them only after the user approves, as `references/check/workflow.md` step 8 describes.

## 6. Commit

End by committing the work done in this session, once the user has answered which recommendations to apply. Run `git status` in each repository the session changed, since the user may be working in it at the same time. Stage only the files this session wrote or edited, by path, and commit them with a message that states what changed and why. Don't push. When the session changed nothing that git tracks, say so instead of committing.
