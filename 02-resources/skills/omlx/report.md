# omlx

| Field | Value |
| --- | --- |
| Type | skill (instructions only), backed by `permissions.deny` rules |
| Status | live at /Users/trekell/.claude/skills/omlx/SKILL.md (symlink to /Users/trekell/Repositories/marathon/tycho/claude-files/skills/omlx/SKILL.md) |
| Scope | user |
| Sessions | 5, 5 changed, 2026-11-15 to 2026-11-26 |
| Sessions read | 5 |
| Verdict | keep |

## Summary

Tells an agent how to call and control the local oMLX server (port 8000, API key, app shim, no Homebrew service). Every captured session edited it; the one session that loaded it for a real install shows an earlier version steering the agent wrong, which the person corrected and the skill then absorbed. The live 15-line version matches that fix and is backed by deny rules. Keep.

## Open items

1. **low**: The live file mixes server control with dante-only Hermes setup facts (model, 64K context, config path). These load on every oMLX task on either Mac. Split the Hermes lines into a reference file if they are not needed each time.
2. **low**: The skill says `permissions.deny` blocks the Homebrew start commands. The four rules are present in ~/.claude/settings.json today; re-check after any settings change.

## What worked

- The deny rules the skill cites exist: `Bash(brew services start omlx*)`, `Bash(/opt/homebrew/bin/omlx start*)` and two more in `~/.claude/settings.json`; the rule for "Never run" is at rung 1.
- The skill is loaded before oMLX work: `{"skill": "omlx"}` at the start of `home--802ea594-...-timeline.md`, and "skills invoked: omlx 1x" in `home--7cb1dfee-...-signals.md`.
- It was treated as user-level know-how and removed from the project: "Remove everything specific ot omlx from ~/evolve and its child directories." Source: `Evolve--63d07179-...-prompts.md`.

## What failed

- The earlier version led to a wrong install path: "The skill documents this exact setup for Dante (formula with `--with-custom-kernel`, `Qwen3.5-9B-4bit`, which is already downloaded and isn't used by proteus). Installing." Then the person: "I got an idea, how about you search for the app before doing stupid shit". Source: `home--802ea594-...-timeline.md` and `-prompts.md`.
- The skill was then rewritten: "Updating the skill and its documentation page to match Dante's app install." Source: same timeline.
- Churn: 6 edits to SKILL.md across 4 sessions in 11 days, plus a copy to evolve (3 versions in the library). The person also said "The homebrew instal should have ben removed in favor of the app we just installed", which was a false alarm ("Homebrew has no oMLX install to remove").

## Right mechanism

The skill is the right rung for the how-to; the hard "never" is already a permission rule. Same.

## Evidence

Read: live SKILL.md (15 lines); item.json; skills/history.md section; sessions.tsv; prompts, timeline and signals greps in all 5 sessions; ~/.claude/settings.json deny lines. Not checked: the v1 to v3 library folders; whether other sessions ran it after 2026-11-26 (only captured sessions are covered).
