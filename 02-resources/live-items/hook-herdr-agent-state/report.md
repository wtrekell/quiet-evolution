# hook-herdr-agent-state

| Field | Value |
| --- | --- |
| Type | Hook (SessionStart, vendor-installed script) |
| Status | live at /Users/trekell/.claude/hooks/herdr-agent-state.sh |
| Scope | user |
| Sessions | 3, 0 changed, 2026-12-03 to 2026-12-04 |
| Sessions read | 3 |
| Verdict | keep |

## Summary

The script reports each session's id and transcript path to herdr over its socket so herdr can resume the pane's Claude session. The person had herdr install it; no session shows it failing or being edited. Keep it, as vendor-managed.

## Open items

1. **low**: The script is a regular file in ~/.claude/hooks, while tycho (the source `~/.claude` links to) holds only the settings entry. A `find` of tycho for `herdr*` finds only `configs/herdr`. On a new machine the hook entry would point at a missing script until herdr reinstalls it. Note in tycho's setup docs that `herdr integration install` creates it.
2. **low**: A tycho code review lists it as untested: "no test_herdr_agent_state.py beside it or in tests/, and no tests/herdr-agent-state-test.sh" (12032035-tycho, agents/code-review-high-all-tycho-code-relevant-to-or.md line 702). The file says "managed by herdr; reinstalling or updating the integration overwrites this file." Exempt it from the untested-hook finding rather than writing tests for vendor code.

## What worked

- 12031248-agy-and-claude-code-failures (prompts.md): the person asked "install the claude and antigravity herdr integrations"; the agent reported "The Claude integration (v11) and the Antigravity integration (v4) are both installed, and `herdr integration status` reports both as `current`."
- Same session: the hook exists so panes can be resumed, after the person asked "what happens to herdr sessions when I restart?" and the agent answered "Your herdr layout comes back after the restart, but everything running in the panes ends."
- Same session (timeline t80): "The herdr hooks are now in tycho too, and `uv run pytest` passes (143 tests)."
- The script exits silently unless `HERDR_ENV` is 1 and a socket and pane id are set, and skips subagents, so it cannot block ordinary sessions (read in the live file).

## What failed

- No failure, block or correction in the three sessions. 12032005 and 12032035 only mention it in listings.

## Right mechanism

It must run on every session start with no judgment: a hook is right. Same.

## Evidence

Read: live script; sessions.tsv, events.jsonl; timeline.md and prompts.md of 12031248; grep of 12032005 and 12032035 timelines and the tycho code-review agent report. Not checked: whether herdr resumes a pane through this hook (no session shows a resume after restart).
