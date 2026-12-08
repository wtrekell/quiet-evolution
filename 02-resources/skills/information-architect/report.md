# information-architect

| Field | Value |
| --- | --- |
| Type | Skill in the library (v1, v2); in use as a subagent definition |
| Status | live at /Users/trekell/Repositories/marathon/tycho/claude-files/agents/information-architect.md (linked from ~/.claude/agents); a differing copy at /Users/trekell/Repositories/evolve/pfhor/agents/information-architect.md; no skill copy found |
| Scope | user |
| Sessions | 125, 21 changed, 2026-10-10 to 2026-12-05 |
| Sessions read | 9 (plus the live file) |
| Verdict | update |

## Summary

Designs the information architecture of large bodies of work: inventory, audit, grouping, taxonomy and metadata. It runs as a subagent under the ia-proposal skill. No recent session shows it running: the only run of the skill since 2026-11-30 stopped before any architect started, and the 2026-12-04 sessions that matched its name only touched a file called `...information-architecture.txt`. The live file still points to proteus converters, so update it.

## Open items

1. **high**: The live agent says "An item that isn't markdown is read only through the markdown a Proteus converter wrote for it" and names `proteus to-md` (lines 26 and 91 to 96). The proteus-to-tycho review lists it as open until `convert` ships. Edit the agent to the tycho converter when it exists, and until then state the dependency in the file. Source: 12032005-proteus-to-tycho-user-files, proteus-to-tycho-user-files.md: "Solution: switch the agent when `convert` ships."
2. **high**: Two proposals built with it were judged unusable in 2026-11 (see failures). The content-first rule that addresses this is now in the tycho file only; the pfhor copy lacks it. Delete or sync the pfhor copy so the old rules cannot be used. Source: 12032036-repository-archive-commit-and-tag, repository-archive-commit-and-tag.md: "Tycho is more mature. It adds a content-first rule: group items by what they contain, then test existing tags, folders and names against those groups".
3. **medium**: No run since the content-first rule was added shows it works. Run one real ia-proposal after the Gemini key is fixed and read the architects' verdicts on existing tags.
4. **medium**: The agent sets `model: sonnet`, while the 2026-10 IA audits ran on opus (10291725). Decide which model the audit step needs and set it per brief.

## What worked

- Parallel IA work by the agent was accepted without correction. 10291725-information-architect-agent-with-sqlite-schema, signals: "agent information-architect (model sonnet, background): IA reference: approaches and theory".
- An opus audit pass per area was requested and followed by fixes. 10291725, signals: "Deploy 1 opus information architect per readme in references to perform an critical audit".
- Directed edits the person approved kept it alive rather than dropping it.
- The tycho file is the most mature copy. 12032036-repository-archive-commit-and-tag, repository-archive-commit-and-tag.md: "Proteus has nothing tycho lacks."
- It now loads from the tycho source through ~/.claude/agents. 12032005-proteus-to-tycho-user-files, proteus-to-tycho-user-files.md line 36 shows the old link target "/Users/trekell/.claude/agents/information-architect.md -> /Users/trekell/Repositories/proteus/toolchain/dotfiles/claude/.claude/agents/information-architect.md"; the live link now points to tycho.

## What failed

- It designed portfolio structure, not IA. 11072155-ia-agent-skill-alignment, signals: "you're not designing IA, your designing the structure of the portfolio".
- The person rejected the process. 11072155, signals: "Item 1 is a bunch of excuses to not do the work."
- Existing tags were trusted over content. 11251642-ia-proposals-foundational-flaws, prompts: "Both proposals in `ia-proposals` are foundationally flawed."
- Approval fatigue during repairs. 11251642, signals: "Make the fixes, don't make me approve every".
- Recent sessions 12040045, 12041538 and 12041642 are matches on the file name `10250142-ux-work-archive-information-architecture.txt`, not uses of the agent.

## Right mechanism

Subagent (own context, restricted tools, chosen model), run under the ia-proposal skill. That is the right type for parallel, long reads. The method's non-negotiable checks (content before tags, every claim backed by a count) belong in a script that fails the run, because the bias recurred after the agent's prose rules were in place (11072155, then 11251642); ia-proposal's `reading_view.py` and `org_check.py` do this. Same.

## Evidence

Read: item.json, history.md section, both sessions.tsv files, the live agent (greps for proteus, tycho, tools, model), a diff against the pfhor copy. Sessions: 10291725, 11072155, 11251642 (earlier); 12032005, 12032036, 12020840, 12041538, 12041642, 12040045 events (recent). Not read: the other recent sessions (they read or mention old session logs by name), the skill v1 and v2 content (library folders absent), the full agent body.
