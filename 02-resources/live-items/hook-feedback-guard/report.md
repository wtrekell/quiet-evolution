# hook-feedback-guard

| Field | Value |
| --- | --- |
| Type | hook (PreToolUse, user-level) |
| Status | live at /Users/trekell/.claude/hooks/feedback-guard.py (source: tycho/claude-files/hooks/) |
| Scope | user |
| Sessions | 14, 4 changed, 2026-11-30 to 2026-12-05 |
| Sessions read | 3 |
| Verdict | keep |

## Summary

Protects the person's review comments from being edited away. It follows the person's direction on every iteration, has tests (`test_feedback_guard.py`), and is registered with `onFailure: block` in the live settings. Keep.

## Open items

1. **low**: Bash edits (`sed -i`, `tee`) are not checked (notes/feedback-guard.md: "Bash edits are not checked."). Solution: accept; add a check only if a mark is lost through Bash.

## What worked

- Fail-closed on the person's instruction. 11301022-replacing-user-level-claude-files-with-tycho-s, prompts.md P4: "1. Fix it, failures shouldn't alow things to pass." Live settings: `"onFailure": "block"`.
- Scope widened on the person's decision. 12030825-obsidian-markup-color-rules, prompts.md P2: "Now that I think about it, let's protect all instances where this system is employed, neer know when I'll need it." The hook, its test and the doc were updated in P3.
- Other agents respected it. 11301022 .md: "Their old entries hold your 🟣 review comments, which the feedback guard protects."
- Caught an edit. 12041850-frontmatter-and-tags-directory-documents, .md: "removes or alters review markup" and "Keep it unchanged; the user removes it." The agent then inspected the hook logic and carried on without removing the mark.

## What failed

- Nothing found. The hook's block message reached the agent, which did not retry in another form.
- In 12030825 the audit found the first version covered only purple: "Green isn't protected in practice yet (high)." Fixed in the same session.

## Right mechanism

A hook is right: it must always hold and its check (marks before and after) is mechanical. Same.

## Evidence

Read: live script note, live settings entry, prompts and .md greps for 11301022, 12030825 and 12041850. Not checked: 11 other sessions beyond their signals rows; test results were not run.
