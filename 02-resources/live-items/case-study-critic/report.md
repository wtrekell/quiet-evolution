# case-study-critic

| Field | Value |
| --- | --- |
| Type | subagent (sonnet, tools Read, Grep, Glob) |
| Status | live at /Users/trekell/Repositories/marathon/leela/.claude/agents/case-study-critic.md |
| Scope | project leela |
| Sessions | 9, 4 changed, 2026-11-14 to 2026-12-03 |
| Sessions read | 5 |
| Verdict | keep |

## Summary

The critic reviews a draft as a hiring reader, then checks every sentence against the claims register. In 12012241 it produced specific, source-grounded findings over several rounds. The person's corrections in 12021314 changed its rules (typos, appendix, failures, AI role), and that rewrite has not been exercised. Keep it and run it once on a real draft.

## Open items

1. **medium**: No captured run uses the rewritten definition. 12021854 lists only fetch agents, and 12020841 ran before the rewrite. Run it on a P01 or P02 draft and check that the `## Requirements` lines parse in casestudy.py.
2. **medium**: Earlier runs could not load it by type. Main-agent prompts in 12012241 say: "Its definition could not be loaded as an agent type in this session, so first read" the file. Create agent files before starting the session that uses them, or keep the read-the-file fallback in the skill's stage brief.
3. **low**: The file is long (about 7.7 KB, nine reader checks and six record checks). A hedge-everything critic risks hiding Blockers; check on the next run that the verdict line and Blockers come first.

## What worked

- It caught unsupported claims and length overruns. 12012241 agents/critique-case-study-draft.md: "2,727 words against a 1,200 to 2,000 guide." and "It runs about 176 words against a limit of 150."
- It caught an ungrounded plan statement. Same file: "No claim supports this as the author's plan."
- It confirmed fixes between rounds. second-critique-of-redraft.md: "The Blocker from critique-3 is resolved."
- Read-only tools matched its role; no run wrote to the repo.

## What failed

- A rule it enforced was wrong and cost three corrections. 12021314 signals turn 25: "Yeah, and that's a stupid rule, what other rules have things I obviuosly wouldn't want in a professional document being included." and turn 60: "I literally stated that anything autocorrect from a standard word processing app should be updated in the last set."
- Agent-type not found at first use: 12012241 signals: "Agent type 'evidence-extractor' not found. Available agents:" (same cause for this agent; it ran as general-purpose sonnet).

## Right mechanism

A read-only, parallel, separate-context reviewer with restricted tools is a subagent. Its findings that are mechanical (word counts, requirement tags) are already moved to casestudy.py by the person's request (12021854 prompt: "Prefer deterministic fixes: extend casestudy.py checks"). Same.

## Evidence

Read: live file (about two thirds); sessions.tsv, events; agents critique-case-study-draft.md (head and tail), second-critique-of-draft.md, second-critique-of-redraft.md (grep), critique-batch-3-draft.md (head); prompts and signals of 12021314, 12012241, 12021854, 12020841. Not read: 11141136, home--99affa0f, 12020938, 12021418, 12021827 (mentions or shell-copies). No group history.md.
