# ia-proposal

| Field | Value |
| --- | --- |
| Type | Skill (orchestrates `information-architect` subagents, bundled scripts and brief templates) |
| Status | live at /Users/trekell/.claude/skills/ia-proposal (SKILL.md and scripts symlinked to /Users/trekell/Repositories/marathon/tycho/claude-files/skills/ia-proposal; a second copy at /Users/trekell/Repositories/evolve/pfhor/skills/ia-proposal differs in 12 files) |
| Scope | user |
| Sessions | 117, 25 changed, 2026-10-30 to 2026-12-06 |
| Sessions read | 13 |
| Verdict | update |

## Summary

An orchestration skill: two architects draft independently, agree, a third audits, and the person course-corrects with the main session between rounds. It was built on 2026-11-06 and rewritten after each real run (eight library versions in 22 days). The one run since 2026-11-30 stopped in the conversion step, before any architect started, because the stored Gemini key was invalid, and the person had the output removed. The structure is right, but the skill has no preflight for its converters, so it needs the open items below.

## Open items

1. **high**: The skill starts a long run without checking that its converters work. The 2026-12-02 run on day-one-merged burned about 2.0M tokens on 828 image calls that all failed, then was deleted. Add a preflight step (the session review proposed `image doctor`) that runs before inventory work, and stop with the cause if it fails. Source: 12021042-day-one-merged-session-logs, day-one-merged-session-logs.md: "Add an `image doctor` check as the first step of the `ia-proposal` skill."
2. **high**: The skill and the `information-architect` agent still depend on the proteus converters (SKILL.md line 47). The proteus-to-tycho review lists this as open. Switch to the tycho converter when `convert` ships, and re-test the reading-view step. Source: 12032005-proteus-to-tycho-user-files, proteus-to-tycho-user-files.md: "The proteus CLI tools are still the converters."
3. **high**: The Gemini key in Secret Manager is rejected, so the skill cannot convert images until it is replaced. This is outside the skill; the person called it "a bigger issue". Fix the key, then re-run the skill on day-one-merged from scratch. Source: 12020840-duplicate-removal-in-day-one-merged, duplicate-removal-in-day-one-merged-timeline.md: "The key fails before the model is ever checked."
4. **medium**: The evolve copy (/Users/trekell/Repositories/evolve/pfhor/skills/ia-proposal) differs from the live copy in SKILL.md, briefs, proposal reference and six scripts. Pick tycho as the single source and delete or link the pfhor copy. Source: 12052059-skills-archive-availability, skills-archive-availability.md: "`pfhor/skills` has 4 skills: `antigravity-sessions`, `ia-proposal`, `lancedb-embedded`, `mechanism-advisor`."
5. **medium**: Confirm with one finished run that only one audit runs after consensus and that the skill ends at the review-and-approve step (SKILL.md line 127). The 2026-12-02 run never reached either step, so the 2026-11-13 complaint is still untested.
6. **low**: Lint fixes to `inventory.py` in tycho were made by a subagent and one edit landed wrongly first ("My noqa landed mid-expression. Fixing."). The 68 tests passed after the install on 2026-12-02; re-run them after the lint changes: `python3 -m unittest discover -s scripts/tests` in the skill folder.

## What worked

- The design came from the person's own request and held across runs. 11052053-review-ia-proposal-skill, 11052053-review-ia-proposal-skill-prompts.md: "An orchestration skill if you will."
- The course-corrections file carried the person's decisions between rounds. 11091702-raw-day-one-ia-proposal-proposal-md-ia-presentation, 11091702-raw-day-one-ia-proposal-proposal-md-ia-presentation-prompts.md: "It holds the person's course corrections: follow them and don't argue them again."
- The person kept choosing it for new bodies of material, and installed the newest copy to run it. 12020834-ai-proposal-skill-active-version, ai-proposal-skill-active-version-prompts.md: "yes, install the tycho copy"; timeline: "all 68 of the skill's tests pass."
- On 2026-12-02 the opening steps ran as designed: inventory built, scope and unclear folder names put to the person as questions, and the person's rulings recorded in the course-corrections file. 12020840-duplicate-removal-in-day-one-merged, duplicate-removal-in-day-one-merged-timeline.md: "With _unassigned left out, the proposal covers 26,505 items"; "No Proteus converter reads 846 of the in-scope items, and the skill says not to convert them any other way."
- The live copy is now one tree linked to tycho. 12032005-proteus-to-tycho-user-files, proteus-to-tycho-user-files-timeline.md: "Proteus is no longer the source of any home symlink: 0 links into `proteus/toolchain/dotfiles` remain".
- The live SKILL.md keeps the reading-view step (lines 55 to 58) and the review-and-approve step (line 127), which the 2026-11 failures led to.

## What failed

- The 2026-12-02 run could not finish: the image step failed on an invalid key and the person had the skill's output deleted. 12020840-duplicate-removal-in-day-one-merged, duplicate-removal-in-day-one-merged-prompts.md: "Remove all of the files created from running the skill, leave the files on the desktop, the key tool has a bigger issue so we'll have to start from scratch later."
- The main session asked the person for a key the person does not hold, with a command that failed in zsh. 12020840, prompts: "How can I give it the key if I dn't know what it is, why aren't you using the one in proteus' keys?"
- Output of the 2026-11 runs could not be used and the cause was the method (tag bias). 11251642-ia-proposals-foundational-flaws, 11251642-ia-proposals-foundational-flaws-prompts.md: "Both proposals in `ia-proposals` are foundationally flawed."
- Repeated audits and no review hand-off (2026-11-13). 11131629-ia-proposal-individual-projects, 11131629-ia-proposal-individual-projects-prompts.md: "I'm unclear on why you keep running audits, the skill should only call for 1 after the initial ia agents are done"
- The proposal did not present the IA (2026-11-09). 11091702-raw-day-one-ia-proposal-proposal-md-ia-presentation, 11091702-raw-day-one-ia-proposal-proposal-md-ia-presentation-prompts.md: "I'm failin gto see anything that actually presents the IA, am I looking at the wrong thing"
- The installed copy was stale for about a month. 12020834, timeline: "its files were last changed on 2026-11-07."

## Right mechanism

A skill is the right rung: a multi-step procedure the person starts by name, with bundled scripts for the mechanical steps. The recent failure was a missing preflight inside the procedure, not a wrong mechanism, and the preflight belongs in the skill's own scripts so it fails the run deterministically. Same.

## Evidence

Read: item.json, the ia-proposal section of history.md, both sessions.tsv files, the live SKILL.md (greps), a diff of the live tree against tycho and pfhor. Earlier sessions: 11052053, 11072155, 11080827, 11091702, 11131629, 11251642. Recent sessions: 12020834, 12020840, 12021042, 12032005, 12030825 (lint group), 12052059; 12021314 and 12032218 only read old session logs. Not checked: the other recent sessions (mentions or reads of old logs), the version folders (absent), and whether the pfhor copy is still used.
