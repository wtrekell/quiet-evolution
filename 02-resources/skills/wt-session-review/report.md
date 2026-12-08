# wt-session-review

| Field | Value |
| --- | --- |
| Type | Skill with bundled scripts, references and templates |
| Status | live at /Users/trekell/.claude/skills/wt-session-review (SKILL.md and README.md link to /Users/trekell/Repositories/marathon/tycho/claude-files/skills/wt-session-review; scripts, references, templates and evals are real folders) |
| Scope | user |
| Sessions | 61, 13 changed, 2026-11-23 to 2026-12-04 |
| Sessions read | 17 |
| Verdict | keep |

## Summary

Copies a session's logs, writes a readable session file, then a session-check report and a prompt-optimization report. It kept running on real sessions, and on 2026-12-03 the person had it extended with the desktop session tools and a commit step. The person's only complaint was about portability, and the fix was accepted. Keep.

## Open items

1. **medium**: Only SKILL.md and README.md in `~/.claude/skills/wt-session-review` are links to the tycho copy. `scripts/`, `references/`, `templates/` and `evals/` are real folders in `~/.claude`, so they can drift from tycho. Link the whole folder, or name one tree as authoritative.
2. **low**: SKILL.md step 6 commits at the end, and one session shows the person asking the commit be bounded to this session's files. No session shows step 6 running in a review. Watch the first runs for staging files other than the session's own.
3. **low**: README.md line 33 points to a path that does not exist: `~/Evolve/docs/reference/claude/`. The automation-check run in `12032005-proteus-to-tycho-user-files` reports it as a dead reference. Remove or repoint the line.
4. **low**: A `__pycache__` folder sits in the tycho scripts folder. It is already ignored by `claude-files/skills/wt-session-review/.gitignore`; delete the folder if it is unwanted.

## What worked

- It was extended on request and the result was accepted. `12030910-wt-session-review-skill-scripts`, prompts: "Perform the appropriate tasks, starting with the diff, to make a full update of tycho's /wt-session-review skill to use deterministic solutions before others integrating or improving ~/Desktop/sessions/tools". The session ended with commit and push with no correction.
- Portability feedback led to a self-contained design, then a test for it. Same session, prompts: "It's unclear if all of this is encapsulated in the skill to ensure portability and functionality once the sessions directory is deleted." Next, "Make the first 3 udpates." changed `scripts/tests/test_self_contained.py`.
- A commit step was added to the skill. `12031111-wt-session-review-skill-commit-step`, prompts: "Update the /wt-session-review skill in tycho to commit the work done in the session as the final step." The live SKILL.md has "## 6. Commit" with "Stage only the files this session wrote or edited, by path".
- Used on request and accepted. `11302322-wt-session-review-sessions`, prompts: "/wt-session-review sessions", followed by the person choosing "1 only" of its recommendations.
- Measures were added to its cost script on the person's direction. `12021106-antigravity-and-claude-code-sessions`, prompts: "The scripts for the desktop sessions directory should be updated to include these measures".
- The skill's scripts passed ruff cleanup and its test suite. `12030825-obsidian-markup-color-rules`, prompts: "Fix the remaining ruff lint findings in a group of Python files in the tycho repository", for `claude-files/skills/wt-session-review/**/*.py`.

## What failed

- The person had to ask for the work to be made portable. `12030910-wt-session-review-skill-scripts`, prompts: "Your earlier \"Keep on Desktop\" answer came from my framing is unclear as to what it means, 4. should not have the dependency on collections. It should remain session specific liek the original skill was." The first pass tied the skill to the collections folder.
- Edits in the large update session hit nine "File has not been read yet" errors (`12030910-wt-session-review-skill-scripts`, signals: "9x tool-use errors  Edit: File has not been read yet. Read it first before writing to it."). This is session behavior, not a skill defect.
- The skill's own install was swept up in the proteus to tycho swap on 2026-11-30 (see earlier history); the links created on 2026-12-03 cover only two files.

## Right mechanism

A multi-step procedure with scripts for the mechanical parts and model judgment for the reports: skill (rung 4) with rung 3 scripts. The 2026-12-03 work moved more of the mechanical steps into scripts, which fits. Same.

## Evidence

Read: item.json, report.md, the live SKILL.md (headings and step 6), the `ls -l` of the live folder, `diff -rq` against the tycho copy, mechanisms.md (head), sessions.tsv, prompts, signals and timeline greps for 12030910, 12031111, 12021106, 12011306, 12011655, 12012148, 11302322, 12030825 and 12031901, and the older sessions listed in the prior report. Not checked: quality of the reports produced in the recent runs; why four "changed" sessions (12011306, 12011310, 12011655, 12012148) show 2 changes each; the group history section (output too long to read in full).
