# case-study

| Field | Value |
| --- | --- |
| Type | skill with scripts/casestudy.py, references and agents evidence-extractor, case-study-writer, case-study-critic |
| Status | live at /Users/trekell/Repositories/marathon/leela/.claude/skills/case-study |
| Scope | project leela (marathon) |
| Sessions | 6, 5 changed, 2026-12-02 to 2026-12-03 |
| Sessions read | 6 |
| Verdict | update |

Note: item.json and group history.md do not exist for this batch.

## Summary

The skill runs select, intake, capture, assemble, draft and review stages with a script that checks every quote and claim link. Sessions are almost all authoring and revising it; its one invocation (/case-study on the hooks, 12021418) ran only the survey. The person ended with no finished tested run. Update: complete a full run and close the review findings.

## Open items

1. **high**: No full run has tested the system after the revisions. Run a complete case study (the hooks one, P02) through M3 and record the result.
2. **high**: In 12021854 an unfinished goal and a deleted audit file left the person without the audit. Make the audit step a script output that is regenerated, not a hand-kept file, and keep it in git.
3. **medium**: Rules produced content the person rejected (a rule that forces typos to be kept, rules requiring a failure). Review all rules for unprofessional or fabrication-forcing requirements; the person asked for this in 12021314 and the autocorrect-level fixes were not complete after the first pass.
4. **medium**: The person asked that fixing typos and grammar match a word processor's autocorrect; extend casestudy.py checks to cover it and test them.
5. **low**: SKILL.md says to stop and ask for restart if a subagent type is missing; test that message.

## What worked

- Skill triggered on the slash command: 12021418-proteus-and-tycho-hooks-prompts.md: "/case-study on the hooks I've created in both proteus and tycho".
- The person asked for a system with checkable milestones and it was built: 12012241-commit-changes-prompts.md: "provide milestones where I can review raw information that has been captured".
- The person accepted the reframing around operator traits and asked for it to be added: 12020841-case-study-creation-system-prompts.md: "Stating one uses AI isn't sufficient. Showing process and polished artifacts also falls short." (traits.json now holds T01 to T18).
- Review-and-fix loop produced validated changes: 12020938-case-study-authoring-system-handoff-prompts.md: "Validate the findings using local references and auditing them via online search, and make the valid updates".

## What failed

- Wrong rule written into the system: 12021314-case-study-authoring-criteria-prompts.md: "Yeah, and that's a stupid rule, what other rules have things I obviuosly wouldn't want in a professional document being included."
- Incomplete fix: 12021314 signals: "I literally stated that anything autocorrect from a standard word processing app should be updated in the last set. It's wider than what you fixed".
- Goal not finished and audit lost: 12021854-missing-research-agent-text-signals.md: "Finish the goal, I said overwrite it, now it's gone." and "So, what I have, is a completely untested system and an audit that didn't actually check a whole run because it choiked on one that wasn't finished."
- Session aborted work repeatedly: 12012241-commit-changes-signals.md lists three "[interrupted]" turns (turns 2, 51 and 110).

## Right mechanism

A skill with a checking script and role subagents is the right rung: a multi-stage procedure with a deterministic link check and independent critic. The person pushed for more checks in the script, which is consistent. Same. The audit document should become a script output.

## Evidence

Read: sessions.tsv, events.jsonl counts, candidates.tsv, SKILL.md (first 60 lines), prompts and signals for all six sessions (grep and sections). Not checked: contents of case-studies/ outputs, casestudy.py tests today, whether the three agents behave as the skill says, the 261202-system-handoff.md file.
