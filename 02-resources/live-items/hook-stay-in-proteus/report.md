# hook-stay-in-proteus

| Field | Value |
| --- | --- |
| Type | PreToolUse hook (332-line Python script with tests) |
| Status | live at /Users/trekell/Repositories/proteus/.claude/hooks/stay-in-proteus.py, wired in .claude/settings.json and documented in CLAUDE.md |
| Scope | project proteus |
| Sessions | 1, 1 changed, 2026-12-04 |
| Sessions read | 1 |
| Verdict | update |

Note: item.json and group history.md do not exist for this batch.

## Summary

The hook denies file edits, shell writes, cd out, MCP tools and Agent/Task/Workflow from a session in proteus. It was requested and then verified live in the same session. It also blocked read-only comparison commands that used cd or a variable path. Tests exist (tests/test_stay_in_proteus_hook.py). Update after deciding whether a read-only cd should pass.

## Open items

1. **medium**: The hook denies `cd` out of the repo and any path held in a variable, though the person's task was comparing proteus to tycho (reads). Decide if cd to read should be allowed; if yes, allow cd when no write follows, and add a test.

## What worked

- Requested by the person: 12032036-repository-archive-commit-and-tag-prompts.md: "Add a hook that prevents any action outside of proteus being possible from a session within protues."
- Blocked an outside write when tested live: 12032036 timeline: "hook .claude/hooks/stay-in-proteus.py denies touch /Users/trekell/fence-live-check, which is outside proteus."
- Block messages are actionable: "A session in proteus must not change anything outside it."

## What failed

- Blocked a read-oriented cd into tycho: 12032036 timeline: "denies cd /Users/trekell/repositories/marathon/tycho, which is outside proteus."
- Blocked unresolvable variable paths in reads: "denies find with -delete or -exec in $T, a path it cannot resolve." The agent said "My fence denied a read that used `find -exec` on a path held in a variable, so I'll spell the path out".
- No complaint from the person followed the blocks.

## Right mechanism

A hook is right: it must always block, with logic over command text. Permission deny rules or the sandbox would not parse cd or redirects. Same.

## Evidence

Read: events.jsonl, the session's prompts, signals and timeline greps, live hook docstring and settings wiring. Not checked: running the tests, a longer period of use (only one session exists).
