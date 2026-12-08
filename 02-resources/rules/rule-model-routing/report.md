# rule-model-routing

| Field | Value |
| --- | --- |
| Type | unscoped rule |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/rules/model-routing.md (linked from ~/.claude/rules/model-routing.md) |
| Scope | user |
| Sessions | 29, 5 changed, 2026-11-08 to 2026-12-04 |
| Sessions read | 9 |
| Verdict | keep |

## Summary

Chooses models for subagents, workflow steps and scheduled tasks. It loaded at turn 0 in the recent sessions, first from the proteus path and, after the 2026-12-03 relink, from tycho, and delegation briefs in a recent session carry explicit models. It stays unscoped because any session may delegate. Keep.

## Open items

1. **low**: It costs about 415 tokens re-sent each turn in every session, including those that never delegate. Accepted earlier after the person checked how unscoped rules load; revisit only if context pressure matters.
2. **low**: No session read shows a subagent that missed the rule. Whether delegated work follows it was not checked beyond the briefs named below.

## What worked

- Loaded from turn 0 in recent sessions. 12011646-keys-tol-setup-requirements signals: "User: /Users/trekell/Repositories/proteus/toolchain/dotfiles/claude/.claude/rules/model-routing.md  415 tok, from turn 0, re-sent ~20,335"; the same line appears in 12021106, 12021248, 12031601 and 12012219.
- Delegations named a model per step. 12030910-wt-session-review-skill-scripts prompts (in the hook-agent-task-log recent folder): "### D1 — Move task-log logic into skill (general-purpose, model sonnet, from P4)" and "### D2 — Port history pipeline into skill (general-purpose, model opus, from P4)".
- The rule's current text is in force in this review session (loaded from the tycho path) and matches the file: "Set each subagent's model explicitly, since subagents can account for a large part of a session's cost."
- Earlier: 11081900 prompts: "add the rule to proteus and link it, then use it to assign a model to all claude code agents".

## What failed

- No session shows a correction or a skipped application of the rule. The 12011646, 12012219, 12021106, 12021248 and 12031601 signals only show it loading.

## Right mechanism

An unscoped rule is right: it applies whenever any task delegates, and no path or tool event marks that moment, so no hook or path scope fits. The deterministic part (a `model:` field per agent) is already in agent frontmatter. The same.

## Evidence

Read: item.json, history, report.md, sessions.tsv, events for the recent folder, the live file (13 lines), signals greps in five recent sessions, and the D1 and D2 prompts in 12030910. Not checked: whether subagents spawned in the recent sessions actually used the models the rule would choose; the earlier sessions.
