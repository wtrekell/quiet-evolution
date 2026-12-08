# hook-context-size

| Field | Value |
| --- | --- |
| Type | statusLine command script (not a event hook any more) |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/context-size.py (~/.claude/hooks/context-size.py exists; settings.json line 167 wires it as statusLine) |
| Scope | user (tycho source for ~/.claude) |
| Sessions | 41, 9 changed, 2026-10-10 to 2026-12-04 |
| Sessions read | 4 |
| Verdict | keep |

Note: item.json and group history.md do not exist for this batch.

## Summary

It was created from the person's request for a clear alert on a large context and later extended for cost. It has a test file and no captured correction targets it. Keep.

## Open items

1. **low**: The original request was an orange alert at 200k (10091805 prompt P12); the script now uses 125k/250k/500k levels. Confirm the thresholds are the ones wanted and that hooks/CLAUDE.md says the same.
2. **low**: Item name says hook; it is a statusLine script. Rename the item so audits look for it under the right event.

## What worked

- Created to the person's spec: 10091805-prettier-setup-from-trillian-prompts.md, P12: "the rule is to clearly notify me when the context window reaches 200k. If this is applicable, applying the color orange would help me."
- Cost display added exactly as asked and tested: 12011152-status-bar-estimated-cost-prompts.md, P3: "The spaces are intentional, don't ignore them. It should be bold but should adopt the color updates, it should remain light grey." Signals show an inline script "Add bold grey cost to status line script and tests, then run tests".
- Copied to tycho with a test file in 11301416-copy-claude-files-to-tycho (events: context-size.py and test_context_size.py modified); no correction followed in that session's prompts.
- Reviewed in 12011313-issues-1 by an Opus hook reviewer whose scope was "Read each hook for correctness bugs (wrong exit codes, unhandled JSON, regex gaps, crash paths)", and the hook file was then edited alongside its tests.

## What failed

- 12011152 P2 was read as a correction ("What dos the standard statusline display, before we customized it"): the person had to ask what the default showed before the cost change; not a defect of the script.
- No failures attributed to the script found in sessions read.

## Right mechanism

A statusLine script is right: it is display only and needs no model, no blocking. It is on the deterministic rung and is tested. Same.

## Evidence

Read: sessions.tsv, events.jsonl path counts, flags.tsv head, live context-size.py in full, prompts of 10091805, 12011152, 12011313, 11301416. Not checked: the other 37 sessions, the early nuitari UserPromptSubmit behaviour, whether test_context_size.py passes today, and whether status line rendering looks right on screen.
