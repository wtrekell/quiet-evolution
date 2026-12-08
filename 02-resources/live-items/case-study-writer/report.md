# case-study-writer

| Field | Value |
| --- | --- |
| Type | subagent (sonnet, tools Read, Grep, Glob, Write, Edit) |
| Status | live at /Users/trekell/Repositories/marathon/leela/.claude/agents/case-study-writer.md |
| Scope | project leela |
| Sessions | 9, 3 changed, 2026-11-14 to 2026-12-03 |
| Sessions read | 4 |
| Verdict | keep |

## Summary

The writer turns a verified register into a page and refuses to invent facts. It reported its choices and open gaps each time, and the critic found problems the writer's own checks did not. The definition is sound; length and motive rules need a script check.

## Open items

1. **medium**: First draft ran past limits. critique-case-study-draft.md (12012241): "2,727 words against a 1,200 to 2,000 guide." Add a word-count and "At a glance" length check to casestudy.py, which the writer must run before returning.
2. **low**: The definition says "Don't state a metric, date, name, quote, outcome or motive that no claim holds", yet the critic reported an invented motive in the first draft. Have the writer's last step grep for motive verbs ("wanted", "because") against claims.
3. **low**: Same load-by-type failure as the other leela agents when created mid-session (see critic report).

## What worked

- It reports its decisions and gaps. write-case-study-draft.md (12012241): "Draft written to /Users/trekell/Repositories/marathon/leela/case-studies/P01-career-archive-ia/draft/case-study-working.md. 6 AUTHOR TODO lines."
- It admits its own marker gaps. redraft-for-batch-3.md: "The last sentence of the AI note (\"assembled with AI assistance from session records\") has no claim marker."
- Typos rule lives in the page standard it reads, not in the agent: case-study-page.md line 83 starts "Every line of the page, prose and quotes alike, gets what a word processor's autocorrect".

## What failed

- Draft over length and with ungrounded plan text: critic quote "No claim supports this as the author's plan." (critique-case-study-draft.md).
- The earlier quote-typos rule it followed was corrected by the person: 12021314 signals turn 25: "Yeah, and that's a stupid rule, what other rules have things I obviuosly wouldn't want in a professional document being included."

## Right mechanism

Writing with restricted inputs in its own context is a subagent. Sonnet fits the routing rule (writing and editing). Same.

## Evidence

Read: live file (first 30 lines); events, sessions.tsv; agents write-case-study-draft.md and redraft-for-batch-3.md (tails), critique-case-study-draft.md (via the critic folder); signals and prompts of 12021314. Not read: 12020841 agents beyond the listing, 12021854, 11141136, home--99affa0f. No group history.md.
