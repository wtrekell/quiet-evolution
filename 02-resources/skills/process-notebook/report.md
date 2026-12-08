# process-notebook

| Field | Value |
| --- | --- |
| Type | Skill (Antigravity/Gemini; Trillian knowledge standards) |
| Status | retired; only backup copy at /Users/trekell/Repositories/divina-commedia/purgatorio/topic/loose-skills/skills/agy-skills/process-notebook-backup |
| Scope | user (Gemini and `.agents` links) |
| Sessions | 18, 1 changed, 2026-10-29 to 2026-12-01 |
| Sessions read | 5 |
| Verdict | retired, correctly |

## Summary

Standardised NotebookLM exports into Markdown. It was replaced by a single `process` skill and its stale links were trashed on request. No session shows it run.

## Open items

None.

## What worked

- Four versions (v1.0.0 to v4.0.0, 2026-09-27 to 2026-10-10) in the item library show it was actively revised before replacement.

## What failed

- home--4278cf82-25ce-4e13-b4b6-fa49440601f4, `-timeline.md`: the agent found "They're stale links to skills that no longer exist." and that the skills "were Gemini skills. Commit `f1fc4b6` replaced them with the single `process` skill".
- Same session, `-prompts.md`: the person ordered the removal: "trash ~/.gemini/config/skills/process-notebook ~/.gemini/config/skills/process-perplexity ~/.agents/skills/process-notebook ~/.agents/skills/process-perplexity".
- Repositories-operations-beholder--49b36e26, `-timeline.md`: "Several named tools exist only as references in documents" and the research step is "proposed, not enacted by any skill"; it was not a running tool by then.

## Right mechanism

Skill was a reasonable rung for a multi-mode procedure with reference material. Merging two sibling skills into one `process` skill is consistent with the person's request to keep one copy of each item.

## Evidence

Read: item.json; history; both sessions.tsv files; home--4278cf82 (prompts, timeline); Repositories-operations-beholder--49b36e26 (timeline); repos--1f1e2267 (timeline line); backup SKILL.md head. Live copy looked for in tycho claude-files, ~/.claude, repositories' .claude folders, purgatorio; only the backup folder exists. Recent session `11302315-goal-analyze-the-contents-of-each` lists the name in a skill-name inventory line only. Not checked: the `process` successor; the other sessions are reads and mentions.
