# hook-format-on-edit

| Field | Value |
| --- | --- |
| Type | Hook (PostToolUse on Edit, Write, MultiEdit and Bash) |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/format-on-edit.py (linked from ~/.claude/hooks/; the proteus and evolve copies no longer exist) |
| Scope | user |
| Sessions | 190, 7 changed, 2026-10-24 to 2026-12-06 |
| Sessions read | 18 |
| Verdict | keep |

## Summary

Formats and lints each file after a write (markdownlint, ruff, Prettier, prose lint, ShellCheck, jq) and covers shell writes and a manual `--files` mode. Recent sessions show its "errors" are real ruff findings returned as blocking errors, and no session shows the person complaining about it. The earlier noise worry is settled, the copies are consolidated into tycho, and the markdownlint base file it needs is now linked, so keep.

## Open items

1. **low**: Agents still pipe `--files` output through `grep -v "ruff$"` (older session `Repositories-proteus--8a00d0a6`). Not re-checked in the recent sessions. Check whether `--files` is silent on success; if not, make it so.
2. **low**: A write from `python -c` or `node -e` is not seen (the live docstring says so). Accept it unless a session shows a file slipping through.

## What worked

- Errors are real lint findings, not hook faults. Source: `12030825-obsidian-markup-color-rules` session jsonl, hook_blocking_error text: "ruff check on /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/feedback-guard.py:\nE501 Line too long (121 > 100)". The signals report counts them: "7x PostToolUse:Edit  python3 -I ~/.claude/hooks/format-on-edit.py  (errors 5)" (`obsidian-markup-color-rules-signals.md`).
- It carried a ruff clean-up of tycho scripts. Source: `12012219-resolve-intake-cleanup-and-tycho-live-check-failures` session jsonl: "PTH120 `os.path.dirname()` should be replaced by `Path.parent`" (repeated on check-docs-live.py, doc_links.py, collect-kiro-docs.py); signals: "37x PostToolUse:Edit  python3 -I ~/.claude/hooks/format-on-edit.py  (errors 37)".
- Clean runs with no blocking errors in other long sessions. Source: `12012241-commit-changes` signals: "86x PostToolUse:Edit  python3 -I ~/.claude/hooks/format-on-edit.py" and "17x PostToolUse:Write  python3 -I ~/.claude/hooks/format-on-edit.py", with no errors count.
- Used as a deliberate step through `--files`. Source: `11302315-goal-analyze-the-contents-of-each` flags.tsv: "python3 -I ~/.claude/hooks/format-on-edit.py --files collections/*/history.md 2>&1 | tail -4".
- The shell-write gap is closed and registered on Edit, Write, MultiEdit and Bash in the live settings.json (timeout 90 both entries). Earlier: `Desktop--4e3632e4-e89f-49b3-a1fc-0d151096d63c`, prompts: "A file an agent changes from the shell (a heredoc script, `sed -i`) never passes through it, so it is never formatted or linted."
- Copies were consolidated: only the tycho file exists now, and `~/.claude/hooks/format-on-edit.py` links to it (checked with ls).

## What failed

- With `~/.markdownlint.jsonc` missing, the hook reported every long line as a finding. Source: `/Users/trekell/Repositories/marathon/issues/261202-leela-stop-check-and-markdownlint-base.md`, written in `12020938-case-study-authoring-system-handoff`: "reported every line over 80 characters". The link now exists (ls shows it points to tycho/configs/markdownlint), so this is fixed.
- Output filtered by hand in an older session, which suggests noisy `--files` output. Source: `Repositories-proteus--8a00d0a6-eb78-49de-8d65-b38f3aab8a2e`: "python3 -I ~/.claude/hooks/format-on-edit.py --files src/process/staging.py src/image/manifest.py | grep -v \"ruff$\"". Not re-checked.
- Shell-written files went unformatted until the `--files` mode was added (Desktop--4e3632e4 quote above).

## Right mechanism

Right rung. Formatting and linting after a write that must happen whoever edits is a PostToolUse hook, rung 2, routing to ruff, markdownlint and Prettier (rung 3 tools). The recent blocking errors show the hook doing its job of returning findings to the agent. Same.

## Evidence

Read: item.json, hooks history section, sessions.tsv for both folders, live file head (lines 1 to 25) and function list, ~/.claude/settings.json registrations, symlink checks. Recent sessions read through signals, prompts, timelines and raw hook_blocking_error records: 12030825-obsidian-markup-color-rules, 12012219-resolve-intake-cleanup-and-tycho-live-check-failures, 12012241-commit-changes, 12020938-case-study-authoring-system-handoff (issues file), 12011306-wt-session-review, 12011655-wt-session-review-command, 12021106-antigravity-and-claude-code-sessions, 12011159-commit-all-changes, 12031959-claude-md-quality-audit, 12012148-wt-session-review, 11302315-goal-analyze-the-contents-of-each. Eight older sessions were read for the earlier report. Not checked: whether the E501 and PTH120 findings were on lines the edit changed, and 30 other recent sessions that only mention the hook.
