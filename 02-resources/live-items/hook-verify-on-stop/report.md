# hook-verify-on-stop

| Field | Value |
| --- | --- |
| Type | hook (Stop, user-level) |
| Status | live at /Users/trekell/.claude/hooks/verify-on-stop.py (source: tycho/claude-files/hooks/, branch reddit-build) |
| Scope | user |
| Sessions | 13, 3 changed, 2026-11-30 to 2026-12-06 |
| Sessions read | 5 |
| Verdict | update |

## Summary

Enforces the global rule to verify work before reporting it complete: `make check`, `npm run check`, or `uv run --frozen mypy` and `pytest` from `uv.lock`. It ran many times in later sessions, but it blocked every file-changing turn in tycho until a fix that the live file lacks.

## Open items

1. **medium**: Live `check_commands` runs `mypy` whenever `uv.lock` locks it. Commit `c78bed9` on `tools` adds: "mypy with no `files` setting is not run because bare `mypy` names nothing to check and always exits 2". `c78bed9` is not an ancestor of HEAD (`reddit-build`). Solution: bring `c78bed9` into the branch that `~/.claude` resolves to (same decision as the settings item).
2. **low**: The note and docstring say 280 s per command with a 600 s registered timeout; two commands at 280 s fit. No action.

## What worked

- Built from the person's rule by a delegated Sonnet agent with a fail-open design. 11301416-copy-claude-files-to-tycho, prompts.md D3: "fail open; a broken Stop hook must not trap the session".
- Ran across many later sessions. 12032218-source-of-referenced-human-articles, signals.md: "47x Stop  python3 -I ~/.claude/hooks/verify-on-stop.py" with no errors listed; 12040045 shows 22 runs and 12051631 shows 3.
- A review found the defect. 12032035-tycho, tycho.md: "the `verify-on-stop` stop hook fails in tycho on every turn that changes files, whatever the change." The fix was reported: "`verify-on-stop.py` now runs mypy only when the project's config sets `files`, so every turn that edits a file in tycho is no longer blocked."

## What failed

- 12032035-tycho, tycho.md: before the fix, "The stop hook still blocks, but not because of these edits." The hook blocked a turn that changed unrelated files.
- The reported fix is absent from the live file (open item 1), so the same failure recurs in any uv project without mypy `files`.
- 12032036-repository-archive-commit-and-tag, signals.md: "14x Stop  python3 -I ~/.claude/hooks/verify-on-stop.py  (errors 2)"; the errors were not read.

## Right mechanism

A hook is right: the rule must hold with no model judgment, and the check is a command's exit code. Same.

## Evidence

Read: live script (lines 105-140), notes/verify-on-stop.md, git log and `git show c78bed9` for tycho, signals and greps for 11301416, 12032035, 12032036, 12032218, 12040045, 12051631. Not checked: what the 2 errors in 12032036 were; tests not run.
