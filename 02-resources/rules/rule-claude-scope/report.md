# rule-claude-scope

| Field | Value |
| --- | --- |
| Type | unscoped rule |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/rules/claude-scope.md (linked from /Users/trekell/.claude/rules/claude-scope.md) |
| Scope | user |
| Sessions | 25, 5 changed, 2026-11-05 to 2026-12-02 |
| Sessions read | 7 |
| Verdict | keep |

## Summary

Sets the default scope for `.claude` items: create at project level unless told otherwise, check the project then `~/.claude`, and ask only when an item exists at both levels. It loads from turn 0 in every session, including the sessions of 2026-12-01 and 2026-12-02. No session shows a correction or a skipped application. Keep.

## Open items

1. **low**: The rule is 121 tokens and applies only when touching `.claude` items, yet loads in every session. A `paths:` scope of `**/.claude/**` cannot cover work that creates the first item, so leave it unscoped.

## What worked

- Loaded from turn 0. Source: rule-claude-scope/sessions/11070928-user-level-frontmatter-information-architecture/user-level-frontmatter-information-architecture-signals.md: "claude-scope.md  121 tok, from turn 0, re-sent ~10,043".
- Still loaded from turn 0 in the newest sessions. Source: recent-sessions/rules/rule-claude-scope/sessions/12021106-antigravity-and-claude-code-sessions/antigravity-and-claude-code-sessions-signals.md: "121 tok, from turn 0, re-sent ~13,915"; and 12021248-disable-claude-ai-synced-integrations-signals.md: "121 tok, from turn 0, re-sent ~2,057".
- The person made no correction aimed at it in the short session. Source: 12021248-disable-claude-ai-synced-integrations-signals.md: "2, 0 read as corrections".
- Tightened rather than removed after review. Source: rule-claude-scope history, 2026-11-26 18:26: "Edited `claude-scope.md` three times after items 1 to 4 of a rule review were approved".

## What failed

- The original wording asked a question each time. Source: history, 2026-11-05 19:49: "Created `claude-scope.md` as a user-level memory to ask before creating undefined `.claude` items"; the live text replaced this with a default.
- Nothing new failed. The 2026-12-01 session 11302315 only appended item summaries to scratch files (shell-write events); it did not apply or test the rule.

## Right mechanism

An unscoped rule fits: a default behavior needed whenever configuration work starts.

## Evidence

Read: item.json, history section, sessions.tsv, signals greps of 12021106 and 12021248, the live rule (via the session context and the ~/.claude/rules symlink listing), prompts head of 11302315 (a /goal analysis session, not item use). Not read: the 2026-11-26 Evolve session in full; session 12021106 beyond the load lines and the one mention.
