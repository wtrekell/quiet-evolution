# reference-review-markup

| Field | Value |
| --- | --- |
| Type | reference file (a file CLAUDE.md names, with hook enforcement) |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/references/review-markup.md |
| Scope | user (tycho source of ~/.claude) |
| Sessions | 12, 3 changed, 2026-12-01 to 2026-12-06 |
| Sessions read | 6 |
| Verdict | keep |

## Summary

It defines the highlight colors, their meaning, protection and answer format in one place so templates and agents link instead of restating. It was changed only on the person's explicit requests, no session shows a correction after use, and subagents were told to read it. Keep it.

## Open items

1. **low**: The Blue row says "To be defined". Define it or delete the row so a reader does not treat blue as usable.
2. **low**: Several sessions read it only as mentions (12032005, 12032054, 12042028); none shows a failure, so no action beyond the above.

## What worked

- Rules were set by the person's numbered instructions and applied in one pass. 12030825 prompts P1: "Red, Orange, and Yellow are used 1 of two ways in files:".
- Protection with an exception was agreed through questions, then enforced in the hook. 12030825 prompts P2: "ask 3 questions to understand the concern so you can make a recommendation." and P3: "This requires an exception, but in tycho which will be replacing global funcions of proteus."
- Used by delegated reviewers. 12031109 prompts: "The rules are in /Users/trekell/Repositories/marathon/tycho/claude-files/references/review-markup.md — read it."
- Live file text matches the agreed design: "The `feedback-guard.py` hook enforces this for the `Write`, `Edit`, `MultiEdit` and `NotebookEdit` tools."
- Only one correction in the original authoring session, 12011126 signals turn 28: "If it's not in tycho we don't need to take action, if it is in tycho remove it", a scoping instruction, not a content error.

## What failed

- 12030825 signals show two auto-mode denials during the revision ("Destructive or Unwanted Actions" and "Undermining Oversight"). They concern the session's shell commands, not this file's content.
- Blue left undefined (see item 1).

## Right mechanism

Free-text definition needs a document; mechanical protection is already a hook (feedback-guard.py). The split is right. Same.

## Evidence

Read: live file (first 60 lines and the Green answers section); events, sessions.tsv; signals and prompts of 12011126, 12030825, 12031109; prompts of 12011313, 12041436 (no use of the markup beyond reads). Not read: 12041709, 12041821, 12041850, 12011655 beyond event counts. No group history.md.
