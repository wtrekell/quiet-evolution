# hook-scratch-guard

| Field | Value |
| --- | --- |
| Type | hook (PreToolUse, `deny` decision, onFailure block) |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/scratch-guard.py (linked from ~/.claude/hooks/) |
| Scope | user, with project copies in inferno and nuitari |
| Sessions | 64, 8 changed, 2026-10-23 to 2026-12-06 |
| Sessions read | 13 |
| Verdict | update |

## Summary

Denies writes under /tmp outside the session scratchpad so scratch files stay there. It works as a deterministic guard but was rewritten nine times in a month and caused real outages and false denials. Recent sessions show it extended and committed (2026-12-05, 2026-12-06) with no new failure, but the Monitor coverage claimed in a commit is not in the live registration. Keep it and fix the gaps below.

## Open items

1. **high**: A fail-closed guard whose launcher fails blocks every call. The inferno copy ran through `uv run`, and a missing `uv` blocked all Bash and Read calls. The user-level entry is `python3 -I ~/.claude/hooks/scratch-guard.py` with `"onFailure": "block"`. Check that no project registers it through anything but `python3 -I`.
2. **medium**: Monitor is not covered by the live registration. The 12051203-sync-with-remote commit message says: "Register commit-guard and scratch-guard on Monitor as well as Bash". /Users/trekell/Repositories/marathon/tycho/claude-files/settings.json (which ~/.claude/settings.json links to) still has `"matcher": "Bash|Write|Edit|MultiEdit|NotebookEdit"` for this hook, and the hook's docstring lists the same tools. Compare the committed settings.json with the commit, then add `Monitor` to the matcher and a test, or correct the commit text and docs.
3. **medium**: Known gap in the docstring: "a write made from a program's own code (python -c \"open(...)\", node -e, perl code, sed's w command) is not checked". Accept it or add the cases.
4. **medium**: Each new command whose `-o` is not an output file (ls, grep, rg, find, ssh, scp are excluded) needs a test.
5. **low**: Several copies exist (inferno, nuitari, proteus, evolve). Keep one source and link the others.

## What worked

- Stayed in place and unchanged in behavior across heavy recent use; no recent signals file lists a scratch-guard block as a failure of the guard. 12032054-00-to-convention signals list a hook block with the message "Scratch files go in the session scratchpad", i.e. it denied a stray temp write and the session carried on.
- It was hardened with tests and notes. 12051631-reddit-build-pr-2-and-3-pytest commit message: "scratch-guard and verify-on-stop gain new cases, each with tests and notes".
- Earlier: `10241422-global-item-reference-blocking-and-subagent-prompt` prompts: "If it fails to start, every Bash, Write and Edit call is blocked, including the ones you'd need to fix it." Testing in a scratch copy first handled the risk.
- Earlier: `Repositories-divina-commedia-inferno--0bafe60c` timeline: "`scratch-guard.py` treats the word after any `-o` as a file being written, whatever the command." Found in review and fixed.

## What failed

- Registration and commit do not match (open item 2); source: 12051203-sync-with-remote commit text above and the settings.json matcher.
- Earlier outage from the launcher. `Desktop--4e3632e4` prompts: "A missing `uv` on the owner's other machine blocked every Bash and Read call, because `scratch-guard.py` is registered with `onFailure: block`."
- Earlier false positive: `grep -o` and `ls -o` treated as writes.
- Nine rewrites, 65 changes in `Desktop--4e3632e4` alone.

## Right mechanism

Right rung. It decides a path rule on a tool call with logic (redirects, tee, cp, sed -i), which a permission deny rule cannot do. A sandbox write allowlist would cover the shell cases, but Write and Edit run outside the sandbox, so the hook stays. Same.

## Evidence

Read: item.json, history, report.md, sessions.tsv, events for the recent folder, the live file docstring, ~/.claude/settings.json matcher (lines 66 to 74), and greps in 12051203, 12051631, 12021314, 12031901, 12032054 and 11302315 (recent), plus the earlier sessions named in the first report. Not checked: the hook's test results; whether committed settings.json differs from the working copy (git log shows 3d7c312 as its last commit).
