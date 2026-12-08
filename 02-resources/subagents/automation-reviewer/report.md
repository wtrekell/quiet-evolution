# automation-reviewer

| Field | Value |
| --- | --- |
| Type | Subagent (`tools: Read, Write, Edit, Bash, WebFetch`, `model: sonnet`, preloads the `automation-check` skill) |
| Status | live at /Users/trekell/.claude/agents/automation-reviewer.md (symlink to /Users/trekell/Repositories/marathon/tycho/claude-files/agents/automation-reviewer.md) |
| Scope | user |
| Sessions | 42, 9 changed, 2026-10-21 to 2026-12-04 |
| Sessions read | 9 |
| Verdict | keep |

## Summary

Reviews and fixes Claude Code hooks, rules and the scripts behind them, running a deterministic check script first. It was dispatched in review-fix-review rounds, found real defects, and moved to the Tycho source without a complaint about its behavior. No session since 2026-11-30 dispatched it. Keep it.

## Open items

1. **medium**: A pending dispatch is on record: a session review recommended fixing commit-guard's scan-timeout handling and said it "needs your approval before the `automation-reviewer` agent works on it". No later session shows approval or a dispatch. Ask the person whether to run it, and follow the file's rule that the diff needs an independent review. Source: 12021042-day-one-merged-session-logs, day-one-merged-session-logs.md: "This changes how a hook runs, so it needs your approval before the `automation-reviewer` agent works on it."
2. **low**: The Evolve copy could not be found. /Users/trekell/Repositories/evolve/pfhor/agents holds information-architect.md and lancedb-engineer.md but no automation-reviewer.md, so the 2026-11 adaptation is gone or lives elsewhere. Confirm and drop the library's evolve reference.
3. **low**: The file is 82 lines and its description is long. Trim the description to the triggers if it ever crowds the agent list.

## What worked

- Real defects found in the hook set. `11011822-dotfiles-agent-and-skill-updates`, timeline: "The two reviewers found real defects".
- Iterated rounds converged: "found five further defects, all with fixes proven on scratch copies" in round two, then "The fourth review found no defect, so the hook work is closed." Same session, timeline.
- Used again for user-level hook fixes, with sonnet and opus overrides. `Desktop--4e3632e4-e89f-49b3-a1fc-0d151096d63c`, signals: "agent automation-reviewer (model sonnet, background): User-level hook fixes".
- Edited in place across the Evolve and Tycho moves and stayed stable. `11301022-replacing-user-level-claude-files-with-tycho-s`, timeline: "Tycho is replacing proteus, update the link script."
- The proteus and tycho copies match. 12032036-repository-archive-commit-and-tag, repository-archive-commit-and-tag.md: "Same content. Proteus's last edit, in the archive commit on 2026-12-03, changed the session-script path from `wt-session-check` to `wt-session-review`; tycho already has that path."

## What failed

- The reviewer's own hooks blocked its commands (a hook defect, not the agent's). `10241422-global-item-reference-blocking-and-subagent-prompt`, timeline: "Your user-level \"oracle privacy fence\" hook blocked one of my commands and two of the reviewer's".
- A round-two fix was a regression, found by the next review. `11011822`, timeline: "scratch-guard has one regression". This is why the file ends reviews with "the diff needs an independent review".
- An Opus fix run stopped at an API limit before any change. `Desktop--4e3632e4-e89f-49b3-a1fc-0d151096d63c`, timeline: "your earlier run stopped at an API limit before any change". Not the agent's fault.
- No recent session shows a failure of the agent.

## Right mechanism

Subagent is right: it needs its own context, Bash and Write, a model choice and a preloaded skill. Its mechanical first step already sits on a lower rung (the `automation-check` script). Same.

## Evidence

Read: item.json, history.md section, both sessions.tsv files, the live file head and line count, grep of recent sessions 12021042 and 12032036 (all four recent sessions checked; 11302315 and 12021248 only mention the name in session summaries). Earlier sessions: 11011822, 10241422, Desktop--4e3632e4, Evolve--63d07179 (timeline lines only), 11301022. Not checked: the earlier library versions, the Evolve copy.
