# writing-mechanisms-negative-d05

| Field | Value |
| --- | --- |
| Type | skill (custom skill uploaded to a Managed Agent through the Skills API) |
| Status | retired; archived fixture copies at /Users/trekell/Desktop/purgatorio/old-tests/tools/pro-ai-early/agent-skills/writing-mechanisms-negative-d05/SKILL.md and under /Users/trekell/Desktop/purgatorio/old-tests/tests/managed-agents/setup/skill-sources/writing-mechanisms-negative-d05-v1; the uploaded Skills API copy was deleted |
| Scope | project purgatorio (divina-commedia) experiment `managed-agent-article-test` |
| Sessions | 8, 1 changed, 2026-11-17 to 2026-12-04 |
| Sessions read | 8 (2 in depth, 6 by grep) |
| Verdict | retired, correctly |

## Summary

A skill that carried the "negative dose-5" writing instruction set (rules T03, T15, T19, T24, T29) so a Managed Agent would follow it while writing an article. The person rejected the approach: the instructions govern how the agent writes and belong in its system prompt, not in a skill. Both d05 and d15 skills were deleted from the Skills API and the script moved to a system prompt. Removal was right. A 2026-12-03 session still weighs the instruction text (`negative-d05.txt`) as an experiment arm, not as a skill.

## Open items

1. **low**: Offline copies remain as test fixtures. Keep them only as the record of that run; do not reuse them as a skill.

## What worked

- The instruction text itself was reproducible: "`assemble.py` works again: `--arm negative --dose 5` reproduces `build/negative-d05.txt` exactly." Source: `Repositories-divina-commedia-purgatorio--dafa63cd-.../dafa63cd-...-timeline.md`.
- The skill was saved in the repo byte-for-byte with the uploaded version. Source: same file: "Both skill files are now saved in the repo, in `anti-ai/ai-writing/agent-skills/writing-mechanisms-negative-d05/SKILL.md`".
- The text outlived the skill. Source: `12031601-unzipping-writing-mechanism-archives/unzipping-writing-mechanism-archives.md`: "Arm C: `negative-d05.txt` alone, or with `positive-d05.txt` (8.2.2). Claude Code recommends `negative-d05.txt` alone."

## What failed

- The person's correction: "The expectation that drop 05 and drop 15 instructions must be provided as instructon on how it writes, not part of what it is writing about nor a skill it runs on its writing after. Remove both skills and tell me how this can be corrected." Source: `Repositories-divina-commedia-purgatorio--9b99fa1e-.../9b99fa1e-...-timeline.md`.
- The agent could read it as content rather than as a writing instruction: it read "`/workspace/skills/writing-mechanisms-negative-d05/SKILL.md`, 33 lines" as a file during the run. Source: `dafa63cd` timeline.
- Removal followed: "Deleting the `writing-mechanisms-negative-d05` and `writing-mechanisms-negative-d15` skills (with their versions) from the Skills API." and "I switched the script to the system prompt approach and deleted both skills from the Skills API." Source: `9b99fa1e` timeline.
- The person also asked to remove the skills "so we know it isn't beng used without our knowledge". Source: same file.

## Right mechanism

It sat on the skill rung (loaded on demand by the agent, which may or may not read it). What the sessions show it doing is shaping how every sentence is written, which must hold every run. That belongs in the system prompt (role prompt) of the agent, which is what the work moved to. The 2026-12-03 session treats the same text as a prompt file (`negative-d05.txt`), which confirms it.

## Evidence

Read: item.json; sessions.tsv; events.jsonl; the dafa63cd and 9b99fa1e timelines and prompts; grep in 303ced18, 0d744071, 3a518874, d75108a2 and a4e64898 (inventories and mentions only); in `12031601-unzipping-writing-mechanism-archives` the grep hits for `negative-d05` (a decision list, 2026-12-04). No skills/history.md section exists for this item. The original v1 folder is not on this machine under the library path. Not checked: the d05 article results.
