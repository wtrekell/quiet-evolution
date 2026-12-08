# wt-session-review

A Claude Code skill that reviews a coding session from a copy of its logs. It copies the session's `.jsonl` log and its subagent logs, then produces a clean markdown session file, a session-check report on cost and mechanisms, and a prompt-optimization report. Scripts do the parsing and measuring; Claude writes the judgment in the two reports.

Status: active.

## What is here

| Path | What it is |
| --- | --- |
| [`SKILL.md`](SKILL.md) | The instructions Claude follows when the skill triggers |
| [`references/`](references/) | Reference files, loaded only for the output in scope |
| [`scripts/`](scripts/) | The copy, session file, measurement, check, capture and item history scripts, with their tests |
| [`templates/`](templates/) | The layouts of the session file and the two reports, and the item history summarizer's brief |
| [`evals/evals.json`](evals/evals.json) | Test prompts for the skill-creator eval loop |

## How it is organized

- `references/session-file/`: what the session file keeps and drops.
- `references/check/`: the session-check workflow, cost and mechanism patterns, the enforcement ladder and the figures the scripts measure.
- `references/many-sessions.md`: reports for a folder of sessions, capturing every session that touched an item, and writing the item's history.
- `references/prompting/`: `general.md` holds guidance for every current Claude model. `models/<model>.md` holds only what differs on one model. The skill reads the general file plus the model files for the models the session and its subagents ran on, or the file for a model the user names.
- `templates/`: the layouts of the session file (`session-template.md`), the session-check report (`check-report-template.md`) and the prompt-optimization report (`prompting-report-template.md`), and the brief for the agent that summarizes an item's history rows (`summarizer-brief.md`).
- `scripts/prices.json` is written by `update_prices.py` from the provider's pricing page. Don't edit it by hand.

## Where to start

1. Ask Claude to "review this session", "clean up this session" or "which of my prompts could have been one", or run the scripts below.
2. Read `SKILL.md` for the order of the steps.

## Related

- `~/Evolve/docs/reference/claude/` holds the Anthropic pages that the `references/prompting/` files condense. The skill never reads them.

## Install

Python 3.9 or newer. Nothing outside the standard library. Everything the scripts need lives in this folder; `scripts/tests/test_self_contained.py` fails on an import from elsewhere, code loaded by file path, a path to a parent folder or a fixed folder outside the skill.

## Use

```bash
python3 scripts/clean_session.py [PATH | UUID | --latest] [--dest DIR] [--name NAME] [--title TITLE]
python3 scripts/transcript_cost.py <stem>.jsonl --with-subagents --top 10
python3 scripts/session_signals.py <stem>.jsonl --with-subagents --top 10
python3 scripts/session_signals.py <stem>.jsonl --with-subagents --prompts
```

- `clean_session.py`: copies the log (the current session by default) to `<root>/.sessions/MMDDhhmm-<name>/<name>.jsonl` and the subagent logs to `<name>/subagents/`, writes `<name>.md` and `agents/<agent>.md`, and checks them. `<root>` is `--dest`, else `$WT_SESSION_REVIEW_DEST`, else the current folder.
- `transcript_cost.py`: tokens, context, time, cost and the Cost check, to `<name>-cost.md` and `.json`.
- `session_signals.py`: corrections, hooks, failures, repeated commands, inline scripts and tool choice, to `<name>-signals.md` and `.json`. `--timeline` writes `<name>-timeline.md`; `--prompts` writes `<name>-prompts.md`.
- `build_reports.py ROOT`: every script-made report for each session folder under `ROOT`, plus a task log and a cross-session cost scorecard.- `task_log.py`: the transcript-reading logic for task records, shared by `build_reports.py` and the `agent-task-log` hook.
- `capture_item.py ROOT NAME ...`: every session under `ROOT` that changed, read or mentioned a named item, with candidate files and flags.
- `library_specs.py LIBRARY OUT`: one item folder with its capture spec for each item in a versioned item library.
- `item_history.py ITEM_DIR digest|build`: one captured item's `history.md`, a lifecycle diagram and a timeline of the sessions that changed it, with summaries a helper agent writes from `templates/summarizer-brief.md`. `references/many-sessions.md` describes these four.
- `input_inventory.py`: sizes a folder of inputs a workflow consumes.
- `update_prices.py`: refreshes `prices.json`. `transcript_cost.py` runs it when the prices are over a week old.

Environment variables: `WT_SESSION_REVIEW_DEST`, the folder that holds `.sessions/` when `--dest` isn't given (set it in the `env` block of `settings.json`); `WT_SESSION_REVIEW_LONG_TOOL_S`, `WT_SESSION_REVIEW_PRICES_MAX_AGE_DAYS` and `WT_SESSION_REVIEW_IMAGE_MODE`, described in `references/check/measurements.md`.

## Check and test

```bash
cd ~/.claude/skills/wt-session-review
python3 -m unittest discover -s scripts/tests
```

A passing run ends with `OK`. `clean_session.py` also checks its own output on every run and ends with `verify: ok`.

## Specification

`SKILL.md` and the files in `references/`.

## Layout

```text
wt-session-review/
├── evals/
│   └── evals.json
├── references/
│   ├── check/
│   ├── prompting/
│   └── session-file/
├── templates/
├── scripts/
│   ├── tests/
│   └── … 16 files
├── .gitignore
├── README.md
└── SKILL.md
```
