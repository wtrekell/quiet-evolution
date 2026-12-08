# What worked, what to update and what was set up as the wrong mechanism

## Summary

48 Claude Code items are reviewed in [report-index.md](report-index.md): 36 from the item library and 12 live items the library does not hold (in `live-items/`). 32 are live today, 37 have local item folders (`item/`, `item.json`, `report.md`) in this directory, and 11 retired items are summarized directly in [overarching-report-cards.html](overarching-report-cards.html). The evidence is 1,011 sessions: the 915 already captured and 96 from 2026-11-30 to 2026-12-06 that were copied in for this review.

| Verdict | Items |
| --- | ---: |
| Keep | 21 |
| Retired, correctly | 17 |
| Update | 10 |

No live item earned the verdict "remove". Items that failed were already retired, and the sessions support each retirement.

- **Worked:** the user-level hooks, the skills that pair a procedure with bundled scripts, and the subagents that need their own context.
- **Update:** live files that describe paths or tools that have moved (proteus to tycho), and guards whose coverage depends on which branch or launcher is in use.
- **Wrong mechanism:** rules loaded in every session for a rare task, skills that only wrap a script, and enforcement written as prose.

Rungs are those of [mechanisms.md](skills/wt-session-review/item/wt-session-review/references/check/mechanisms.md). Session names are folders under the named item's `sessions/`, or under `recent-sessions/<item>/sessions/` for the last week.

## Open items

Items 1 to 4 need no decision. Item 5 needs one.

1. **High**: the information-architect agent's rule to group from content, not from existing tags, is prose, and it failed after it was written. The person: "Both proposals in `ia-proposals` are foundationally flawed." (`skills/information-architect`, `11251642-ia-proposals-foundational-flaws`, prompts). Solution: make the ia-proposal read check fail the run when a draft's groups match existing tags or folders without content evidence.
2. **High**: `ia-proposal` starts a long run without testing its converters. One run "burned about 2.0M tokens on 828 image calls that all failed" (`skills/ia-proposal` report, from `12021042-day-one-merged-session-logs`). Solution: a preflight script as the skill's first step that stops with the cause.
3. **High**: `ia-proposal` and the `information-architect` agent still name the proteus converters. Solution: repoint both when the tycho converter ships, and re-test the reading-view step.
4. **High**: the `case-study` skill and its agents (`case-study-critic`, `case-study-writer`) in leela have no completed end-to-end run since their revisions. Solution: run one case study through to the end and record the result before relying on it.
5. **High**: `~/.claude` links into the tycho working tree, which is on branch `reddit-build`. Commit `c78bed9` ("Harden the hooks, lint git-files and record open items before switching to reddit-build") is on `tools` only, so the live `settings.json` runs `scratch-guard` without `Monitor` and the live `verify-on-stop.py` lacks its mypy fix. The user-level configuration changes whenever that checkout changes branch. Decision: which branch carries user-level changes, and whether `~/.claude` should link to a checkout that never switches.

## Set up as one mechanism, better as another

Still open:

| Item | Is | Fits better as | Why |
| --- | --- | --- | --- |
| User-level configuration | links into a branch-switching working tree | links into a checkout that stays on one branch | open item 5 |
| `information-architect` content-first rule | agent prose | script check in `ia-proposal` | open item 1 |
| `hook-context-size` | filed as a hook | status line script | it is wired as `statusLine`, so hook audits look for it under the wrong event |

Already moved, and the move held:

| Item | Was | Became | Evidence |
| --- | --- | --- | --- |
| `rule-omlx` | unscoped user rule | `omlx` skill plus `permissions.deny` entries | "Two unscoped or wrongly scoped rules load in nearly every session" (`rules/rule-omlx`, `4e3632e4`) |
| `writing-mechanisms-negative-d05`, `-d15` | agent skills | the agent's system prompt, built by a script | "must be provided as instructon on how it writes, not part of what it is writing about nor a skill it runs on its writing after" (`skills/writing-mechanisms-negative-d05`, `9b99fa1e`, timeline) |
| `image-review` | skill around Python scripts | the image tool | most of its work was scripts behind a thin `SKILL.md` |
| `sqlite-fts5` | project subagent | `sqlite` skill plus a thin agent | "That agent is for template development only; step 6 never installs it." (`subagents/sqlite-fts5`, `10161746-personal-task-and-time-management-agent`) |

## What worked, by type

- **Hooks:** `block-destructive`, `require-git-approval`, `scratch-guard`, `format-on-edit`, `run-hook-tests`, `agent-task-log`, `feedback-guard`, `block-git-remote` and `herdr-agent-state` sit on the right rung and are kept. Their open items are defects or coverage gaps, in each report.
- **Skills:** those that pair a procedure with bundled scripts (`wt-session-review`, `automation-check`, `ia-proposal`) are on the right rung.
- **Subagents:** `automation-reviewer`, `information-architect` and the leela case-study agents (`case-study-critic`, `case-study-writer`) are right as subagents: each needs its own context, a tool limit or a model choice.
- **Rules:** the live user rules (`claude-scope`, `model-routing`) are right as rules.
- **CLAUDE.md files:** the user-level files (`user-global-claude-md`, `user-global-hooks-claude-md`) are kept; their open items are stale library paths, not misplaced content.

## Limits

- Each item was reviewed by one Sonnet agent in a batch, reading a sample of its sessions. The "Sessions read" row of each report gives the count.
- A Haiku agent tested 402 quotes in these 48 reports against the files they cite and removed the 2 it could not find. Quotes and file facts in this report were checked again by hand or by `grep -F`.
- In the full review pass, library items with sessions in the last week had their reports revised with that evidence, and reports whose first write failed were re-composed; each saved report is the later one.
- 20 recent logs hold no dialogue and 41 are test runs in temporary folders; neither set was copied in.
- Verdicts rest on what the logs show. An item that worked without comment leaves little trace.
