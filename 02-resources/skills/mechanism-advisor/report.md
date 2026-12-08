# mechanism-advisor

| Field | Value |
| --- | --- |
| Type | Skill (two-stage: recommend, then write the build prompt), with `references/mechanisms.md` and four evals |
| Status | retired from user level; copies remain at /Users/trekell/Repositories/evolve/pfhor/skills/mechanism-advisor and in the evolve `split-prepare` worktree; not in ~/.claude/skills or tycho `claude-files/skills` |
| Scope | user until 2026-12-03 |
| Sessions | 95, 7 changed, 2026-10-24 to 2026-12-06 |
| Sessions read | 14 |
| Verdict | retired, correctly |

## Summary

Takes a request that names a mechanism, finds the outcome, recommends the simplest approach, waits for approval, then writes a build prompt. It produced approved recommendations in several sessions, once drew "Fix or delete the skill" for over-building, and was fixed. On 2026-12-03 the person chose to remove it from home as part of replacing proteus with tycho; the mechanism chooser it carried now lives in `wt-session-review/references/check/mechanisms.md`. Retired deliberately; no session since asks for it.

## Open items

1. **low**: Three or more copies remain (evolve pfhor/skills, the split-prepare worktree, purgatorio and inferno reference folders). If it is truly retired, delete the evolve copy; if it may return, record the source copy in tycho NEXT.md. 12052059-skills-archive-availability still lists it: "`pfhor/skills` has 4 skills: `antigravity-sessions`, `ia-proposal`, `lancedb-embedded`, `mechanism-advisor`."
2. **low**: `mechanisms.md` in the evolve copy and the wt-session-review copy had drifted by 13 lines; only the wt-session-review one is live. Treat it as the source.

## What worked

- Earlier: recommendations approved after review (`10241902-high-level-assessment-and-rollup-files`, "Approved"); scoped request handled (`10251538`: "Approved with one caveat, both I and the main agent must be able to invoke it as needed."); review found it sound (`11011822`: "Neither skill has a finding that would make it fail to trigger, fail to run or behave wrongly.").
- Its reference file was reused: `home--e70159a0` timeline: "cp -p ~/.claude/skills/mechanism-advisor/references/mechanisms.md wt-session-check/references/mechanisms.md".

## What failed

- Over-built recommendation (`10251658`): "It's unclear to me why the mechanism advisor recommended such a complicated solution." Fixed the same session.
- Broken reference to a missing prompting guide (`11052053`).
- Not carried into tycho. 12032005-proteus-to-tycho-user-files asked: "100 home symlinks still point into proteus because tycho has no file for them: Claude skills sqlite, frontmatter-tree, mechanism-advisor" and the answer was "**A:** Remove all 100". The session then trashed the links (timeline t10: "Trash remaining proteus symlinks, link ia-proposal to tycho, and verify").

## Right mechanism

As a skill it was the right rung (a person-gated, multi-step procedure that uses judgment). Its retirement leaves the mechanism table in `mechanisms.md` as a reference file of wt-session-review, which is the part that was mechanical. Same.

## Evidence

Read: item.json, history, report.md, sessions.tsv, events for the recent folder, and greps in 12032005, 12032036, 12052059 and 12012241 (recent); the earlier sessions per the first report. Searched for live copies in ~/.claude/skills, tycho claude-files and /Users/trekell/Repositories (found only the evolve, divina-commedia reference and worktree copies). Not checked: whether the evals still pass.
