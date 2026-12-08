# hook-require-git-approval

| Field | Value |
| --- | --- |
| Type | Hook (PreToolUse, Bash and MCP tools, `ask` decision) |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/require-git-approval.py (/Users/trekell/.claude/hooks/require-git-approval.py links to it) |
| Scope | user |
| Sessions | 32, 7 changed, 2026-10-23 to 2026-12-06 |
| Sessions read | 16 |
| Verdict | keep |

## Summary

Asks before git commits, pushes, branch changes, GitHub writes and work-discarding commands. It fired in eight recent sessions, 22 times in one of them, and no session shows a wrong block or a complaint about it. The live file is still 1,199 lines and its test file passes. Keep it, and keep the growth in parsing under watch.

## Open items

1. **medium**: The script follows cd, variables, subshells, heredocs, `bash -c` and `eval` in plain Python. A new shell form can slip past or ask wrongly. Keep the test file as the gate and add a case for each miss.
2. **low**: No session shows the person accepting or rejecting an individual ask, so the false-ask rate is unmeasured. Log ask decisions if the rate matters.

## What worked

- Fired on ordinary git work without correction. `12031558-portfolio-gitignore-and-worktree-history`, signals: "22x PreToolUse:Bash  python3 -I ~/.claude/hooks/require-git-approval.py  (ask 22)", in a session that committed, pushed and rewrote history across three repositories on the person's instruction "Commit/push all 3 repos".
- Fired in commit-only sessions. `12032036-repository-archive-commit-and-tag`, signals: "4x PreToolUse:Bash  python3 -I ~/.claude/hooks/require-git-approval.py  (ask 4)"; `12012241-commit-changes`, signals: "4x PreToolUse:Bash  python3 -I ~/.claude/hooks/require-git-approval.py  (ask 4)".
- Fired on a pull and test run. `12051631-reddit-build-pr-2-and-3-pytest`, signals: "5x PreToolUse:Bash  python3 -I ~/.claude/hooks/require-git-approval.py  (ask 5)".
- Stayed working after a lint cleanup. `12030825-obsidian-markup-color-rules`: a subagent was told to fix ruff findings in this file with "Behavior must not change"; the hook edits were followed by the same hook's ask firing in that session ("2x PreToolUse:Bash  python3 -I ~/.claude/hooks/require-git-approval.py  (ask 2)"). Run today, `python3 -I test_require_git_approval.py` printed "Ran 7 tests in 10.854s" and "OK".
- Linked into `~/.claude/hooks/` to the tycho source on 2026-12-03.

## What failed

- Nothing attributable to this hook in the recent sessions. The one block seen in `12051631-reddit-build-pr-2-and-3-pytest` came from a different hook: "PreToolUse:Bash hook error: Permanent deletion is blocked. Use `trash <paths>` instead".
- Earlier: repeated rewrites for variable-held git commands (rounds 1 to 3 in `11011822-dotfiles-agent-and-skill-updates`), a sign the parser kept missing shapes.

## Right mechanism

Right as it is. A yes/no on a git tool call that must hold whatever the model does is rung 2, and a plain `ask` permission rule cannot read the target repo, branch or discard type. The simple verbs could move to `ask` permission rules, but no session shows a need.

## Evidence

Read: item.json, report.md, the recent events.jsonl, signals greps for all eight sessions where the hook ran, prompts for 12031558, 12051631 and 12030825, the 12030825 timeline around the hook edits, the live link, and a run of the hook test file (7 tests, OK). Not checked: whether each ask was approved or denied; the diff of the ruff edits to the hook; the group history section (output too long to read in full).
