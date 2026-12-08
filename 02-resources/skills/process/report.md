# process

| Field | Value |
| --- | --- |
| Type | Skill (for Gemini/Antigravity), wrapping the `process` CLI |
| Status | live at /Users/trekell/.gemini/config/skills/process (symlinks into /Users/trekell/Repositories/marathon/tycho/configs/gemini/.gemini/config/skills/process) |
| Scope | user (Gemini, not Claude Code) |
| Sessions | 1, 1 changed, 2026-11-30 to 2026-11-30 |
| Sessions read | 1 |
| Verdict | update |

## Summary
Standardizes NotebookLM and AI research exports into Markdown by choosing a format and calling the `process` CLI. Its only captured session is an edit made during the proteus-to-tycho move, not a use of it. The live files still point at the proteus repository, so update them.

## Open items
1. **High**: SKILL.md line 48 and 74-76, README.md and references/report.md and notebooklm.md name the proteus repository and `docs/process-spec.md` paths that tycho replaces. Rewrite them to the tycho paths (`tools/src/process/`, `tools/docs/process-spec.md`) and confirm that `process` and `proteus to-md` still exist.
2. **Medium**: The session's sed edits targeted the old `dotfiles/gemini` folder, which no longer exists. The live copy under tycho/configs/gemini does not carry them. Reapply there.
3. **Low**: Nothing shows the skill running in a Claude Code session. Confirm it is wanted for Gemini only.

## What worked
- The skill separates the generic flow from format files, as intended. SKILL.md: "`SKILL.md` acts as a generic orchestrator." (live file, line 12).
- The deterministic part lives in a CLI, not the skill. README.md (live): "this skill holds no code of its".

## What failed
- References to proteus remained after the move. Repositories--2b1a69bd-9802-4f1f-a9ee-3069edbefbe0, session file: "If `process` is not on PATH, stop and tell the user to install it from the proteus repository; there is no other deterministic pass."
- The session's link listing showed the skill files as not yet managed by the repository link script. Same session file: "unlinked  /Users/trekell/.gemini/config/skills/process/SKILL.md". The live files are symlinks today.

## Right mechanism
A skill that calls a script is right (rung 4 over rung 3). The format-specific detail sits in reference files. Same.

## Evidence
Read: item.json, history.md note, sessions.tsv, flags.tsv, events.jsonl, grep of the session's prompts, signals, timeline and session file around the skill, and grep and the first 30 lines of the live SKILL.md and references. Could not check: whether the skill ever ran, since no session shows it (it targets Gemini, whose sessions are not in this collection), and the library version folders.
