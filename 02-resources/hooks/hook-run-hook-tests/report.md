# hook-run-hook-tests

| Field | Value |
| --- | --- |
| Type | hook (PostToolUse on Edit/Write/MultiEdit) |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/run-hook-tests.py (symlinked from ~/.claude/hooks/, registered in ~/.claude/settings.json after format-on-edit.py with timeout 150) |
| Scope | user |
| Sessions | 32, 5 changed, 2026-10-29 to 2026-12-06 |
| Sessions read | 9 |
| Verdict | keep |

## Summary

Runs the matching `test_<name>.py` whenever a hook script or its test changes, and compiles all user hooks under the system Python. Earlier sessions show it failing visibly on intended policy changes. The seven recent sessions only read it, mention it, or committed hook changes; none shows a malfunction. Keep.

## Open items

1. **low**: The signals tool reports "errors" in sessions that edited hooks (85142be4: 11, 08b0663a: 13). These are exit-2 test failures by design. No change needed.
2. **low**: The recent signals files list only format-on-edit.py under PostToolUse:Edit, even in 12030825-obsidian-markup-color-rules where hook scripts were edited ("7x PostToolUse:Edit  python3 -I ~/.claude/hooks/format-on-edit.py  (errors 5)"). The hook's docstring says "Passing tests print nothing", so passing runs may be invisible. If proof of runs is wanted, have it append one line to a log, or confirm with a deliberately failing test.

## What worked

- Registration is in place after the tycho switch: ~/.claude/settings.json line 148 has `"command": "python3 -I ~/.claude/hooks/run-hook-tests.py"`, `"timeout": 150`.
- Hook changes made in recent commits updated tests with them. 12051631-reddit-build-pr-2-and-3-pytest commit message: "Hooks: commit-guard, format-on-edit, require-git-approval, run-hook-tests, scratch-guard and verify-on-stop gain new cases, each with tests and notes".
- Its documented behavior was read as the reference for a hook inventory. 12020938-case-study-authoring-system-handoff shows the hooks README section "## run-hook-tests.py" and the settings entry.
- Earlier: Repositories--85142be4 md: "The hook's edits are in, and the test runner ran after each edit."

## What failed

- No session shows a wrong or skipped run. Earlier 11301022 signals show "1x PostToolUse:Edit  python3 -I ~/.claude/hooks/run-hook-tests.py  (errors 1)"; cause not read.

## Right mechanism

A PostToolUse hook is right: it must run on every edit and cannot be forgotten. The same.

## Evidence

Read: item.json, history, report.md, sessions.tsv, events for the recent folder, the live file docstring, settings.json lines 140 to 155, grep of all recent signals files for `run-hook-tests` (no hit) and `PostToolUse`, and greps in 12020938 and 12032218. Not checked: test_run_hook_tests.py results, the cause of the one error in 11301022.
