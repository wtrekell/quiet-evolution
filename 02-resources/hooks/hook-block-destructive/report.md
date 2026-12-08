# hook-block-destructive

| Field | Value |
| --- | --- |
| Type | hook (PreToolUse on Bash, fails closed) |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/hooks/block-destructive.py (1,110 lines; symlinked from ~/.claude/hooks/) |
| Scope | user |
| Sessions | 36, 7 changed, 2026-10-28 to 2026-12-04 |
| Sessions read | 8 (3 older by grep; of the 5 recent, 12030825 in depth and the other four by event lines and grep) |
| Verdict | keep |

## Summary

Denies `rm` and similar commands and tells Claude to use `trash`. It fired as designed in earlier sessions and was hardened after an independent review found holes. The recent sessions only lint-fixed it with no behavior change and its tests still pass. Keep it; the length is a maintenance cost, not a failure.

## Open items

1. **low**: The scratchpad exception for `rm` had bypasses (`cd` followed wrongly, ANSI-C quoting, depth). They were fixed under a fail-closed rule; keep their deny cases in test_block_destructive.py so they cannot return.
2. **low**: A review in `12011655-wt-session-review-command` proposed extending this hook to flag shell writes to repo paths. It is a decision for the person, who has not answered in the sessions read. If accepted, add the deny cases and the false-positive cases to the test file first.
3. **low**: At 1,110 lines it is hard to review. If another bypass round is needed, consider replacing the `rm` exception with a plain deny (the sessions show `trash` works) rather than parsing more shell.

## What worked

- Evolve-leela--ce835d48-95e0-45fa-9a09-52477736ea32/ce835d48-95e0-45fa-9a09-52477736ea32-timeline.md (older session): "Permanent deletion is blocked. Use `trash <paths>` instead" appeared on an `rm` and the work continued with trash.
- Desktop--4e3632e4-e89f-49b3-a1fc-0d151096d63c prompts (older): fixes were applied to a scratchpad copy, tested and installed, "Prefer denying a harmless command over passing a harmful one."
- 12030825-obsidian-markup-color-rules, agents/fix-ruff-findings-hook-scripts.md: a subagent changed the file for ruff findings under a no-behavior-change brief and reported "all 11 print `OK`; one prints `OK (skipped=1)`" for the hook tests. The brief in `-prompts.md` said "Behavior must not change." The hook tests passing after the edit shows the hook's deny cases held.

## What failed

- Desktop--4e3632e4-e89f-49b3-a1fc-0d151096d63c prompts (older): "An independent review found holes in hook changes made today." The review listed inputs that passed but should deny.
- No session, old or recent, shows a complaint about a wrong block. The recent sessions that matched the term only edited, listed or mentioned the file.

## Right mechanism

A hook is right: it needs shell parsing and a fail-closed decision on every Bash call. A permission deny rule on `rm` would be simpler but cannot express the scratchpad exception. Same.

## Evidence

Read: item.json, history.md section, sessions.tsv (both folders), events.jsonl of the recent folder, and in the recent sessions: 12030825 prompts, timeline and the hook-scripts agent report; 12011655 session text at the proposal line; 12032218 and 12021418 event lines. 11302315 matched only through summary-writing shell commands. Not checked: running the hook tests myself, whether the recent noqa comments changed any decision, and the older sessions beyond the three read before.
