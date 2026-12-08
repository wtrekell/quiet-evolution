# wt-session-clean

| Field | Value |
| --- | --- |
| Type | Skill with bundled scripts (SKILL.md, scripts/clean_session.py, tests, references) |
| Status | retired at user level; copies still live at /Users/trekell/Repositories/marathon/thoth/.claude/skills/wt-session-clean and /Users/trekell/Repositories/metaverse/rifeland/.claude/skills/wt-session-clean (Claude Code); /Users/trekell/Repositories/marathon/tycho/configs/gemini/.gemini/config/skills/wt-session-clean (Antigravity, linked into ~/.gemini) |
| Scope | user (~/.claude), copies in project repos azathoth, durandal, thoth |
| Sessions | 176, 12 changed, 2026-10-31 to 2026-12-04 |
| Sessions read | 18 |
| Verdict | retired, correctly |

## Summary

Turned a raw Claude Code session into a clean timestamped markdown transcript through one script that verified its own output. It was invoked by name across many repositories and iterated through six library versions, then replaced by wt-session-review and removed from user level. The retirement is correct. Stale Claude Code copies remain in two project repos, and the Antigravity variant in tycho is a separate live skill.

## Open items

1. **medium**: Stale Claude Code copies remain in thoth (files dated Nov 17) and rifeland, and their descriptions still claim the job wt-session-review now covers. Remove both, or confirm the repos need them.
2. **low**: The Antigravity variant (tycho configs/gemini) keeps the name wt-session-clean while the Claude Code successor is wt-session-review. Decide whether to rename it for the same reason purgatorio's docs were renamed.
3. **low**: Copies drifted across proteus toolchain, azathoth, durandal and user level. Keep one source (tycho) and link it.

## What worked

- It was run by name and produced output the person kept using. Session `repos--aa4f319b-4467-414f-8670-73302c448377`, signals: "python3 ~/.claude/skills/wt-session-clean/scripts/clean_session.py --dest ~/repos/nuitari/rebuild-files/great-old-ones".
- The person invoked it by slash command repeatedly. `Repositories--6fde24d6-d200-4ffa-bf45-8a0baea9b0fc`, prompts: "/wt-session-clean builder repo in 00-source". `home--e70159a0-2227-4589-8798-1155413be7f4`, prompts: "/wt-session-clean save the session in the `leela` directory."
- It shipped with tests. `repos--bb0b9a8b-2e86-461e-9aa6-5c42809f2058`, prompts: "46 tests pass; the fixed files were copied back to the staged copy so both are identical."
- The person moved logic into its scripts rather than a hook. `261117-140641-durandal-wt-session-clean-hook-migration`, prompts: "deterministically inside its scripts (not via a hook or an instruction)".
- Its output convention outlived it: purgatorio's CLAUDE.md said transcripts in `.sessions/` are "written by the `wt-session-clean` skill" (12011005-purgatorio-directory, purgatorio-directory.md), and the person approved the rename to the successor in the same session ("all approved, is operations in this repo?"). The three purgatorio files now contain 0 mentions.

## What failed

- Its copies drifted. `repos--bb0b9a8b-2e86-461e-9aa6-5c42809f2058`, prompts: "The installed copy differs from the staged copy in solinari `00-new` (a pending decision)."
- Repeated edits to the same lines in one pass. `11171217-root-claude-md-initial-instructions`, signals: "identical calls repeated: 2x Edit:".
- It was replaced. group history.md, wt-session-clean section: "Removed `wt-session-clean` while installing `wt-session-review` as its replacement".
- Docs kept naming the retired skill after removal. 12011005-purgatorio-directory, purgatorio-directory.md: "It names the `wt-session-clean` skill. `~/.claude/skills` has `wt-session-review` and no `wt-session-clean`."
- Its path and naming assumptions needed fixes per install. `repos--bb0b9a8b-2e86-461e-9aa6-5c42809f2058`, prompts: "installed from `~/repos/solinari/00-new/user/skills/wt-session-clean/` with a voice-path fix".
- No recent session ran it; the 2026-12 mentions are greps or edits of references to it (12012148-wt-session-review, 12032036-repository-archive-commit-and-tag).

## Right mechanism

A skill whose work is done by a tested script (rung 4 over rung 3). The sessions show a multi-step job on demand with the script doing the mechanical parts. Same.

## Evidence

Read: item.json, history section, both sessions.tsv files, thoth and tycho-gemini SKILL.md heads, mechanisms.md, grep of purgatorio files. Earlier sessions: aa4f319b, bb0b9a8b, f0cc534e, 6fde24d6, 3b1ce60f, 11171217, hook-migration, e70159a0, a47718e2, 11301022, 75a6a0c7, a33f9264, 61952734, b181e1eb. Recent: 12011005, 12032036, 12012148, 12032005 (events and greps). Not checked: version folders (absent), script bodies, the rifeland copy's content, the other recent sessions (mentions only). The removal claim rests on the history file.
