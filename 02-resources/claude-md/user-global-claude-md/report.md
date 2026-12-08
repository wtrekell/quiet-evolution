# user-global-claude-md

| Field | Value |
| --- | --- |
| Type | CLAUDE.md (user level) |
| Status | live at /Users/trekell/.claude/CLAUDE.md (symlink to /Users/trekell/Repositories/marathon/tycho/claude-files/CLAUDE.md, 5,812 bytes) |
| Scope | user |
| Sessions | 24, 18 changed, 2026-10-30 to 2026-12-04 |
| Sessions read | 9 |
| Verdict | keep |

## Summary

The user-level CLAUDE.md holds scope, communication, verification, git and machine rules for every session. It loaded from turn 0 in every session read. The person's corrections concerned wording and one dropped line, not the rules themselves, and the 2026-12-03 edits and audit show no complaint. Keep it; the open items are housekeeping.

## Open items

1. **low**: item.json lists `/Users/trekell/Repositories/proteus/dotfiles/claude/.claude/CLAUDE.md` and `.../proteus/toolchain/dotfiles/claude/.claude/CLAUDE.md`, which no longer exist, and omits the live source `tycho/claude-files/CLAUDE.md` that the 2026-12-03 edit events carry. Replace the paths so future edits are captured.
2. **low**: The file was rewritten repeatedly (9 edits in one session, 4 in another, 6 on 2026-12-03) by an AI editor. Keep the single source in tycho/claude-files under git and review diffs before accepting rewrites. The 2026-12-03 edits were requested line by line, so this is a watch item, not a defect.

## What worked

- It loaded every session: Repositories--51c2c9c2, 51c2c9c2-b40f-4ec6-8d4c-87e11b8d2778-signals.md: "User: /Users/trekell/.claude/CLAUDE.md  1,999 tok, from turn 0, re-sent ~263,868".
- The person extended it when a fact was needed everywhere: home--718796e1, 718796e1-33d2-48bb-a2dd-9c4607d49be9-signals.md: "Add information to global claude about there being 2 machines named cthulhu and dante." The live file has the Machines section.
- Wording was tuned to Anthropic best practice and accepted: 51c2c9c2 signals: "Verify anthopric's documented best practices for CLAUDE.md files has been applied and ensure it uses imperitive language that leads with the imperitive verb." Later turns show no complaint about the result.
- Repositories-divina-commedia--298de6dc, 298de6dc-e54c-45c9-a417-716ca0586613-signals.md: "The rest are approved as is." after targeted line edits.
- A new rule was added on request and accepted. `12030825-obsidian-markup-color-rules`, prompts P11: "add it as a rule in tycho"; timeline t70 records the added line in the Working method section: "Before changing files, run the project's checks on the files you will touch and report what already fails." The live file carries it. The session's signals read "13, 0 read as corrections".
- A quality audit found nothing to change. `12031959-claude-md-quality-audit`, session md: "`claude-files/CLAUDE.md` (the staged global file) | 87 (B) | Nothing needs to change"; timeline t7: "The two files under `claude-files/` are accurate."

## What failed

- An edit dropped the Machines line and the person had to ask for it back: 51c2c9c2 signals: "Restore `Machines:" followed by the cthulhu and dante text (turn 43).
- An AI cleanup of CLAUDE.md files went badly: Repositories-divina-commedia--b181e1eb, b181e1eb-3240-4990-801e-f97045418313-signals.md: "Assume all of these actions were highly questionable." and "Analyze the progression of CLAUDE.md file edits in today/current-recommendations/ to determine where the AI editor made mistakes".
- Early review rounds mis-read lines: Repositories-divina-commedia--08b0663a (hooks session, signals): "You're recommendations focus on a portion of a line, gloss over the rest of it, then recommend changes that would remove both portions".
- In 12030825 the person had to ask what to do about checks that the new feedback hook blocked; this concerned a hook, not this file: prompts P4, "What can we do to maintain the functionality and avoid the issue. Going without the checks seems less than optimal."

## Right mechanism

Correct. It holds facts and preferences every session needs (mechanisms.md rung 6). Long procedures are already moved out (references/ and hooks index), as the ladder asks: in 12030825 the hooks documentation was split into a short index. Nothing in it is a pure never-do rule that a deny rule would serve better, from the lines read.

## Evidence

Read: history.md section, sessions.tsv (both folders), item.json, the live file (via system context and the symlink), signals.md of 51c2c9c2, 718796e1, 4e3632e4, 11281017, b181e1eb, 298de6dc, 63d07179, and for 12030825 and 12031959 the prompts, timeline and signals files plus the audit table in the session md. Not read: the other 15 older sessions (mostly single-edit or read-only), the library version folders (not on this machine).
