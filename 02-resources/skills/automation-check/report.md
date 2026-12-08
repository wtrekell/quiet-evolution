# automation-check

| Field | Value |
| --- | --- |
| Type | Skill with a bundled script (`scripts/check_automation.py`), preloaded by the automation-reviewer agent |
| Status | live at /Users/trekell/.claude/skills/automation-check (SKILL.md and scripts/check_automation.py link to /Users/trekell/Repositories/marathon/tycho/claude-files/skills/automation-check) |
| Scope | user |
| Sessions | 54, 7 changed, 2026-10-24 to 2026-12-06 |
| Sessions read | 17 |
| Verdict | keep |

## Summary

A wiring check for hooks, settings and hook scripts, with `--run` sandboxed execution and `--compare` for changed hooks. The recent sessions show it run once after the move to tycho, where it reported a real untested hook and a dead reference; elsewhere it was only mentioned or edited for lint. Keep; the script is the right rung.

## Open items

1. **medium**: The script is 1,573 lines in one file. Split it by check family (settings, frontmatter, scripts, run, compare) before the next large addition; the tests folder covers the move.
2. **low**: The live run still reports an open finding: "FINDING /Users/trekell/.claude/hooks/herdr-agent-state.sh untested-hook". Add a test beside the hook or accept it explicitly so a clean run is possible.
3. **low**: The live run also reports a dead reference in `~/.claude/skills/wt-session-review/README.md` line 33 (`~/Evolve/docs/reference/claude/`). Remove or repoint the line.
4. **low**: SKILL.md description is long and carries routing advice (use the agent for a review). Cut it to what triggers the skill.
5. **low**: Only SKILL.md and `scripts/check_automation.py` are links to tycho; `references/` and `scripts/tests/` are real folders in `~/.claude`. Link the whole skill folder or name one tree as authoritative.

## What worked

- It ran as the wiring check after the files moved to tycho, and found real items. `12032005-proteus-to-tycho-user-files`, tool result: "summary: 1 finding(s), 0 skipped check(s), 1 to review, 10 file(s) scanned". The person's session then continued with no complaint about it.
- It was run alongside the deployed hook tests as a combined check (same session, timeline: "Run the automation wiring check and the deployed hook tests"), and all eleven hook tests printed OK.
- Its script and tests passed the ruff cleanup. `12030825-obsidian-markup-color-rules`, prompts: "Your files (only these): claude-files/skills/automation-check/**/*.py and claude-files/skills/ia-proposal/**/*.py. The automation-check fixtures folder is excluded from ruff; don't touch it."
- Earlier evidence stands: `--compare` was named as the regression check in a delegated brief, and the skill was extended with node, react, typescript, python and shell reference files (the five files are in `references/` today).

## What failed

- Nothing attributable to the skill in the recent sessions. The open findings it reports (herdr hook, wiring dead reference) persist because nobody has fixed or accepted them; the earlier 19 findings on inferno were also left open.
- The other recent sessions only mention it (`12021248-disable-claude-ai-synced-integrations`, `12021418-proteus-and-tycho-hooks`, `12031901-tasks-md-work`, `12051631-reddit-build-pr-2-and-3-pytest`), so they show neither use nor failure.

## Right mechanism

The checks are a script (rung 3) wrapped in a skill (rung 4) that the automation-reviewer agent preloads. The script does the deterministic work and the skill tells the model how to read the output. Same.

## Evidence

Read: item.json, report.md, recent sessions.tsv and events.jsonl, greps of prompts, signals and timelines in all eight recent sessions, the run output in 12032005 (lines 2316 to 2380), the live links, the first lines of SKILL.md, and a live run of the script. Not checked: the test suite results; the group history section (output too long to read in full); how 12030825 and 12032005 used the skill beyond the lint brief and the run above.
