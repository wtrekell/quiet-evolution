# hook-agent-task-log

| Field | Value |
| --- | --- |
| Type | hook (Stop, SubagentStop) |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/agent-task-log.py (symlinked from ~/.claude/hooks/, registered in ~/.claude/settings.json) |
| Scope | user |
| Sessions | 21, 7 changed, 2026-11-11 to 2026-12-04 |
| Sessions read | 6 |
| Verdict | keep |

## Summary

Writes a per-task record (agent, prompt, duration, token cost) from the transcript. It ran on every Stop in all recent sessions with no error count, and the log grew from 4,412 to 4,441 lines. On 2026-12-03 its logic moved into the skill's `scripts/task_log.py` and the hook now imports it, with a test that it exits 0 when the skill folder is missing. Keep.

## Open items

1. **low**: The hook imports `task_log` from the wt-session-review skill and exits 0 silently on import failure, by design. The test `test_exits_zero_without_the_skill_folder` covers the exit code, not the lost logging. Check that `~/.claude/logs/agent-tasks.jsonl` keeps growing after any change to the skill folder (a check on the log's last line is enough).
2. **low**: The hook was registered in settings.json before link.sh created the symlink, so Stop errored on every turn (home--f04622f4). Add a check (automation-check or link.sh --check at session end) so a registered hook with no file is caught.

## What worked

- Ran on every turn in recent sessions without error. 12030910-wt-session-review-skill-scripts signals: "24x Stop  python3 -I ~/.claude/hooks/agent-task-log.py"; 12030825-obsidian-markup-color-rules signals: "20x Stop  python3 -I ~/.claude/hooks/agent-task-log.py"; 11302315-goal-analyze-the-contents-of-each signals: "38x Stop  python3 -I ~/.claude/hooks/agent-task-log.py". None lists an error count.
- The planned dependency inversion was carried out and kept the never-block guarantee. 12030910 prompts (D1): "The hook keeps LOG, main(), and its guarantee that it never blocks: it must still exit 0 with no output on any failure, including the import failing." The live file docstring now says: "The hook never blocks: it exits 0 whatever it reads, including when that import fails." `task_log.py` exists in /Users/trekell/Repositories/marathon/tycho/claude-files/skills/wt-session-review/scripts/.
- A broken test was found and fixed on request. 11302315 prompts: "fix the agent-task-log test that errors"; the only file changed was `tools/agent-task-log/test_agent_task_log.py`.
- Lint pass over the hook by a subagent left behavior alone. 12030825 prompts: "the non-test hook scripts in claude-files/hooks/ — block-destructive.py, format-on-edit.py, require-git-approval.py, feedback-guard.py, obsidian-notice.py, agent-task-log.py".
- Earlier: Repositories-divina-commedia-purgatorio--61952734 / home--4278cf82 signals: "35x Stop  python3 -I ~/.claude/hooks/agent-task-log.py".

## What failed

- No recent session shows a wrong, skipped or blocking run.
- Earlier (home--f04622f4 prompts): "Stop hook error: Hook script appears to be missing"; the file had never been linked. The person asked "Does running it fix the actual problem or just stop the message from appearing?"

## Right mechanism

A Stop/SubagentStop hook is right: logging must happen on every event without model action, and it makes no decisions. The same.

## Evidence

Read: item.json, history.md section, report.md, sessions.tsv and events for the recent folder, the live file head and tail of `~/.claude/logs/agent-tasks.jsonl` (4,441 lines), test names in test_agent_task_log.py, and prompts, signals and timeline greps in 11302315, 12030825, 12030910 (recent) and f04622f4, 4278cf82, 51c2c9c2 (earlier). The other recent sessions only mention it. Not checked: log content quality, test results.
