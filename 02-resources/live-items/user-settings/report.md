# user-settings

| Field | Value |
| --- | --- |
| Type | settings.json (user config) |
| Status | live at /Users/trekell/.claude/settings.json (symlink to /Users/trekell/Repositories/marathon/tycho/claude-files/settings.json) |
| Scope | user |
| Sessions | 31, 29 changed, 2026-10-10 to 2026-12-04 |
| Sessions read | 6 |
| Verdict | update |

## Summary

The user-level settings file: permissions, hook registration, plugin switches, model and effort. It was edited constantly and has settled into a single source in tycho, which removes the earlier proteus/tycho drift. The live copy is behind the tycho `tools` branch, so recorded hardening is not active. Verdict: update.

## Open items

1. **high**: Hook coverage for Monitor is not live. `git show tools:claude-files/settings.json` has matchers `"Bash|Monitor"` and `"Bash|Monitor|Write|Edit|MultiEdit|NotebookEdit"`; the live file has `Bash` for commit-guard and `Bash|Write|Edit|MultiEdit|NotebookEdit` for scratch-guard. The tycho checkout is on `reddit-build`, and `c78bed9` (on `tools`) is not an ancestor of it. Solution: merge or cherry-pick `c78bed9` into the branch `~/.claude` resolves to, or keep the tycho checkout used by `~/.claude` on the branch that carries user-level changes. This needs the person's choice of branch.
2. **low**: `modelSettings` lists `claude-fable-5-1` while sessions ran `claude-fable-5-2`. Solution: confirm the model ids the person wants effort levels for.

## What worked

- Single source after consolidation. 12031248-agy-and-claude-code-failures, 12031248-agy-and-claude-code-failures-timeline.md: "Both config files the installer edits are symlinks into proteus (`~/.claude/settings.json` and `~/.gemini/config/hooks.json`)." The person then asked "Make sure these updates are in the tycho versions as well"; the live file now points at tycho.
- Bulk plugin switch-off done in one request. 12021248-disable-claude-ai-synced-integrations-prompts.md: "turn off everything synced from claude.ai, as well as items related to todoist, playwrite, claude in chrome, claude artifacts, gmail, google calender and sheets." The live file has those entries set to false in `enabledPlugins` and `skillOverrides`.
- A reviewer pass found a fail-open hook setting and the guard was changed. 11301022-replacing-user-level-claude-files-with-tycho-s, replacing-user-level-claude-files-with-tycho-s.md: "The `feedback-guard.py` hook has no `\"onFailure\": \"block\"`, so an edit goes through if the hook errors or times out." The person answered "1. Fix it, failures shouldn't alow things to pass." (prompts.md); live file now has `"onFailure": "block"` on feedback-guard.
- Reviews in tycho found and fixed real gaps. 12032035-tycho, tycho.md: "`settings.json` now runs `commit-guard` and `scratch-guard` on commands started through the Monitor tool, not only on Bash."

## What failed

- Two copies drifted. 12032035-tycho, tycho-timeline.md: "Porting newer proteus Claude settings (Dec 2–3) into tycho". Edits went to proteus after tycho was staged, and the person had to reconcile them (also 12031248 above).
- The Monitor fix in the line above is not in the live file (open item 1), so the report of the fix does not match what runs today.
- Settings changes were left uncommitted across sessions: 12021248 prompts "commit the settings change" then "commit those too".

## Right mechanism

Settings is the correct rung: permissions, hook registration, plugin switches and effort are config the harness enforces. The `autoMode.environment` text is prose in config, which is where that setting reads it.

## Evidence

Read: live settings.json (parsed with python3), git branch and diff of tycho, and sessions 10241532-default-model-setting, 12021248, 12031248, 11301416-copy-claude-files-to-tycho, 12032035-tycho, Desktop--4e3632e4 (prompt and timeline greps). Not checked: the other 25 sessions beyond their file-change rows; item.json and history.md do not exist for this batch.
