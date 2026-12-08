# user-global-hooks-claude-md

| Field | Value |
| --- | --- |
| Type | nested CLAUDE.md |
| Status | live at /Users/trekell/.claude/hooks/CLAUDE.md (symlink to /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/CLAUDE.md, 2,889 bytes, 22 lines) |
| Scope | user |
| Sessions | 11, 11 changed, 2026-10-21 to 2026-12-03 |
| Sessions read | 6 |
| Verdict | keep |

## Summary

The file indexes each user-level hook, says to read a hook's note and test before changing the hook, and now lists 11 hooks with a note each. Sessions show it loading as a nested file when hook files are touched, and every edit was a small, requested one with no complaint about the file. Keep it.

## Open items

1. **low**: item.json paths `/Users/trekell/Repositories/proteus/dotfiles/...` and `.../proteus/toolchain/dotfiles/...` are gone. Point it at tycho/claude-files/hooks/CLAUDE.md.
2. **low**: It loads only when a session touches the hooks folder. mechanisms.md says it never loads in a session started in a repository, so facts repository sessions need must live in each hook's block message. The block messages seen in sessions ("Permanent deletion is blocked. Use `trash <paths>` instead") already do that; keep it so.
3. **low**: The index grows by one sentence per hook registered (the herdr hook was added on 2026-12-03). Keep new hook detail in `notes/`, not in the first paragraph, so the file stays near its current 2,889 bytes.

## What worked

- The index plus notes design is in place: live file: "Read a hook's note in `notes/` and its test file before changing the hook. The details live there, so this index stays small in every session that touches a hook." Eleven notes exist in hooks/notes.
- Edits were small and per request, with no complaint about the file. `12030825-obsidian-markup-color-rules`, obsidian-markup-color-rules-prompts.md, P9: "Apply items 1 and 2, show me an example of 4 based on this session, 5 was a genuine change of mind." (the file was edited in P3 and P9, with no correction about it).
- It was kept current when a hook was added. `12031248-agy-and-claude-code-failures`, agy-and-claude-code-failures.jsonl line 643, Edit new_string: "`herdr integration install claude` writes `herdr-agent-state.sh` and its settings entry; it reports the session to herdr so herdr can resume the agent after a server restart." A third edit (line 670) removed an extra word from the first one; the timeline shows "t73   call Edit      /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/CLAUDE.md".
- It loaded in the session that worked on hooks, so the nested mechanism fires as designed. `12030825-obsidian-markup-color-rules`, obsidian-markup-color-rules-signals.md: "nested: /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/CLAUDE.md  5,319 tok, from turn 15, re-sent ~335,097".

## What failed

- Cost when it was large: `12030825-obsidian-markup-color-rules`, obsidian-markup-color-rules-signals.md, "nested: /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/CLAUDE.md  5,319 tok, from turn 15, re-sent ~335,097". The signals file reports 5,367 tok later in the same session. The live file is 2,889 bytes after the full rewrite at line 824 of that session's log, so the cost shown no longer applies; it was not remeasured.
- Its wording came under the same review criticism as the global file in an earlier session: Repositories-divina-commedia--08b0663a signals: "You're recommendations focus on a portion of a line, gloss over the rest of it" (that session edited the hooks file twice).

## Right mechanism

Correct for conventions that only hook work needs (rung 5). Hook behaviour itself is enforced by the hooks and their tests, as the file says. Same.

## Evidence

Read: history section, sessions.tsv, item.json, live file in full, earlier-session signals (51c2c9c2, 63d07179, 08b0663a) and greps (10210841, 4e3632e4, 61952734), and in the recent folder events.jsonl, prompts and signals of 12030825-obsidian-markup-color-rules and 12031248-agy-and-claude-code-failures, plus the Edit inputs in both logs. Not checked: the 5,319 token figure against the live file's present size; the other earlier sessions.
