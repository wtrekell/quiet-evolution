# information-architect

| Field | Value |
| --- | --- |
| Type | subagent |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/agents/information-architect.md (symlinked from ~/.claude/agents/information-architect.md) |
| Scope | user |
| Sessions | 126, 21 changed, 2026-10-10 to 2026-12-05 |
| Sessions read | 8 |
| Verdict | update |

## Summary

Designs the information architecture of large bodies of work and serves as the architect worker in the ia-proposal skill. Earlier sessions showed repeated rewrites for one defect, bias from existing organization and from assumed context. The live file now carries a content-first procedure and is the single source. No recent session runs the agent, so the fix is still unproven; keep as a subagent and update after one clean run.

## Open items

1. **medium**: Dispatch records in older sessions show the architects on Opus with "model inherit", while the live frontmatter says `model: sonnet`. Check which model a dispatched architect really uses; set the dispatch or the frontmatter so they agree (model-routing rule: set each subagent's model explicitly).
2. **medium**: The content-first rule (group by content, then test existing tags) is in the live file, but no captured session shows a run after it was written. Re-run ia-proposal on a body with a misleading tag scheme and check that the recorded groups precede the tag comparison.
3. **low**: Item matching on the term `information-architect` also catches folder names containing `information-architecture`. Of the 18 recent sessions, 3 rated changed (12040045, 12041538, 12041642) edited only a transcript text file with that name, not the agent. Add `information-architect.md` path-only matching or exclude those folders so counts stay honest.

## What worked

- 11131629-ia-proposal-individual-projects: two architects plus readers ran for 165 turns and the person accepted the result: "ok, I accept" (prompts.md signals list, turn 149), then asked to commit and push.
- 11080744-information-architect-proteus-image-tool: a one-step edit request was done and accepted: "Update the informaton architect to use the proteus image tool when working with imagees." (prompts.md P1).
- 11251642-ia-proposals-foundational-flaws: the person had the agent file fixed rather than discarded; the root-cause work led to a rewrite (9 edits per history.md).
- The fix reached the live copy. Source: `12032036-repository-archive-commit-and-tag` session md, diff of the old proteus copy against tycho: "=== information-architect proteus=     121 tycho=     122", where the tycho side adds "2. **Content before existing organization.** The structure comes from what the items contain." in place of the old "Discover before designing" step.
- Still listed as an available agent in later sessions. Source: `12012241-commit-changes` timeline t30: "Agent type 'evidence-extractor' not found. Available agents: automation-reviewer, claude, claude-code-guide" with information-architect in the same list.
- The live file now has all its sections, including the tail checked this round: Practices you can run without human participants, Deterministic first, Reading through markdown, Deliverables and Boundaries (grep of headings).

## What failed

- 11251642-ia-proposals-foundational-flaws (prompts.md P1): "Both proposals in `ia-proposals` are foundationally flawed." The person suspected the architects assumed the existing tagging and file prefixes instead of analysing content; the agent was rewritten.
- Same session, P3 and P4: the rewrite still looked biased, "seems like the tags would add bias, did you write the changees to ensure this isn't an issue?", then "Make the fixes, don't make me approve every lie nitem".
- 11072155-ia-agent-skill-alignment (prompts.md P6): "You're slotting what role it should target (this is bias), what projects to feature (also bias)."
- Same session, P16: "Item 2 says you don't feel the need to follow a process." Four changes were then made (P17).
- 11072155 prompts.md lists the architect dispatches as "(information-architect, model inherit, from P5)", against `model: sonnet` in the live frontmatter.
- In `12012241-commit-changes` timeline t173 the main agent had to ask: "you asked for two information-architect agents to draft independently and audit each other, and the sessions record no reason." The reason for the two-architect design was not recorded anywhere.

## Right mechanism

A subagent is the right rung: isolated context, restricted tools (Bash, Read, Write, Edit), a drafting role run twice in parallel and audited by a third. The procedure around it lives in the ia-proposal skill. Mechanical checks (read coverage, org-vs-content comparison) belong in that skill's scripts, so the agent text should keep only judgment. Same.

## Evidence

Read: item.json, history section, sessions.tsv for both folders, the live file (frontmatter, headings, lines 1 to 14 and 100 to 122), events.jsonl of the recent folder, and for older sessions prompts, signals and timeline excerpts of 11251642, 11072155, 11131629, 11080744. Recent sessions read through events and timeline greps: 12012241-commit-changes, 12030910-wt-session-review-skill-scripts, 12032036-repository-archive-commit-and-tag, 12021314-case-study-authoring-criteria. The other recent sessions only touch session folders named `...information-architecture...` and were not read further. Not checked: subagent return text, the middle of the live file (lines 15 to 99).
