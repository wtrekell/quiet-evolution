# hook-block-git-remote

| Field | Value |
| --- | --- |
| Type | Hook (PreToolUse on Bash, with a pytest file) |
| Status | live at /Users/trekell/Repositories/proteus/.claude/hooks/block-git-remote.py |
| Scope | project proteus |
| Sessions | 1, 1 changed, 2026-12-04 to 2026-12-04 |
| Sessions read | 1 |
| Verdict | keep |

## Summary

Denies any Bash command that would run `git push` or `git pull` in the proteus project, including chained, wrapped, `bash -c`, `eval` and `$(...)` forms. It was written, tested and fired live in its creation session, and the person kept it when asked to delete all other proteus hooks. Keep it: logic is needed (git global options, wrappers), so a hook is the right rung.

## Open items

None.

## What worked

- Request was a hook. Source: repository-archive-commit-and-tag, repository-archive-commit-and-tag-prompts.md, P4: "Create a hook in the project to prevent future git operations that would pull/push."
- It fired live on a dry-run push. Source: repository-archive-commit-and-tag-timeline.md, t22: "PreToolUse:Bash hook error: This project's hook .claude/hooks/block-git-remote.py denies git push. Do not retry it in another form. Give the user the command to run themselves."
- The assistant reported it tested. Source: same file, t23: "I tested it live: a dry-run `git push` in this session was denied."
- It survived the cleanup. The person ordered all other hooks deleted: "Delete all of the proteus hooks with the excception of open item #3." (prompts.md, P7). Item 3 in the session report is this hook: "Tycho's `require-git-approval.py` only asks before them. I recommend keeping it at project level in proteus." (repository-archive-commit-and-tag.md). The live file, its settings.json entry and the CLAUDE.md pointer exist today.
- No correction followed in the session after it fired (signals.md: 2 of 9 later messages read as corrections, both about other work).

## What failed

- Nothing in the session. One lint error between two of its own edits was fixed before registration (timeline t20: "That lint error was raised between my two edits; the second edit defined the name, and `ruff check` now passes.").

## Right mechanism

Current rung: hook (rung 2). Right rung. A permission deny rule on `Bash(git push *)` would miss `git -C dir push`, `env git push`, `bash -c` and `eval` forms the hook parses. The user-level `require-git-approval.py` only asks, so the project hook adds a hard block. Same.

## Evidence

Read: sessions.tsv, events.jsonl, candidates.tsv, the live hook file, the session prompts, signals and timeline, and grep hits in the session .md. Not available: item.json and a group history.md are not in the item folder. No later session shows the hook in use or misfiring; the 32 tests were reported by the session, not re-run.
