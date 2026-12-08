# Item report index

48 Claude Code items: 37 with a `report.md` in their local item folder, and 11 retired items summarized in [overarching-report-cards.html](overarching-report-cards.html) without local folders. Items under `live-items/` are live items that the item library does not hold. Verdict, status and severity are the reviewing agent's. "Quotes" is the number the checking agent tested against the cited files, then the number it could not find and removed.

| Verdict | Items |
| --- | ---: |
| keep | 21 |
| retired, correctly | 17 |
| update | 10 |

## CLAUDE.md files

| Item | Verdict | Status | Sessions | Severity | Quotes | Top issue |
| --- | --- | --- | ---: | --- | --- | --- |
| [user-global-claude-md](claude-md/user-global-claude-md/report.md) | keep | live | 24 | low | 14 / 0 | item.json still lists the vanished proteus paths and omits the tycho source path. |
| [user-global-hooks-claude-md](claude-md/user-global-hooks-claude-md/report.md) | keep | live | 11 | low | 7 / 0 | item.json paths point at gone proteus folders; update to tycho. |

## Hooks

| Item | Verdict | Status | Sessions | Severity | Quotes | Top issue |
| --- | --- | --- | ---: | --- | --- | --- |
| [hook-agent-task-log](hooks/hook-agent-task-log/report.md) | keep | live | 21 | low | 10 / 0 | The hook logs nothing, silently, if the wt-session-review skill folder moves. |
| [hook-block-destructive](hooks/hook-block-destructive/report.md) | keep | live | 36 | low | 5 / 0 | Decide whether to extend it to flag shell writes to repo paths (proposed in 12011655). |
| [hook-block-git-remote](live-items/hook-block-git-remote/report.md) | keep | live | 1 | none | 6 / 0 | |
| [hook-context-size](live-items/hook-context-size/report.md) | keep | live | 41 | low | 6 / 1 | Thresholds in the script (125k/250k/500k) differ from the 200k alert the person first asked for; the wording in docs may be stale. |
| [hook-feedback-guard](live-items/hook-feedback-guard/report.md) | keep | live | 14 | low | 9 / 0 | It does not check Bash edits, as its note states. |
| [hook-format-on-edit](hooks/hook-format-on-edit/report.md) | keep | live | 190 | low | 10 / 0 | Agents may still filter `--files` output with grep -v; not re-checked. |
| [hook-herdr-agent-state](live-items/hook-herdr-agent-state/report.md) | keep | live | 3 | low | 7 / 0 | Script is untracked in tycho, so a new machine has the settings entry without the script until herdr reinstalls it. |
| [hook-require-git-approval](hooks/hook-require-git-approval/report.md) | keep | live | 32 | medium | 10 / 0 | A new shell form can slip past or ask wrongly in the 1,199-line parser; add a test case for each miss. |
| [hook-run-hook-tests](hooks/hook-run-hook-tests/report.md) | keep | live | 32 | low | 10 / 0 | Passing runs leave no trace in session signals, so recent use cannot be confirmed. |
| [hook-scratch-guard](hooks/hook-scratch-guard/report.md) | update | live | 64 | high | 11 / 0 | A fail-closed guard needs a launcher that cannot fail; and the live settings.json matcher omits Monitor although a commit says it was added. |
| [hook-stay-in-proteus](live-items/hook-stay-in-proteus/report.md) | update | live | 1 | medium | 7 / 1 | cd to another repository is denied even for read-only comparison work, forcing workarounds. |
| [hook-verify-on-stop](live-items/hook-verify-on-stop/report.md) | update | live | 13 | medium | 7 / 0 | The mypy fix is on the tycho tools branch (c78bed9) but the live file, from the reddit-build checkout, still runs bare mypy and blocks uv projects whose mypy config sets no files. |

## Rules

| Item | Verdict | Status | Sessions | Severity | Quotes | Top issue |
| --- | --- | --- | ---: | --- | --- | --- |
| [rule-claude-scope](rules/rule-claude-scope/report.md) | keep | live | 25 | low | 6 / 0 | The rule is 121 tokens in every session although it applies only to `.claude` work; leave it unscoped. |
| [rule-model-routing](rules/rule-model-routing/report.md) | keep | live | 29 | low | 5 / 0 | The rule costs about 415 tokens in every session, including ones that never delegate. |
| `rule-omlx` | retired, correctly | retired | 3 | none | 5 / 0 | |

## Reference files

| Item | Verdict | Status | Sessions | Severity | Quotes | Top issue |
| --- | --- | --- | ---: | --- | --- | --- |
| [reference-review-markup](live-items/reference-review-markup/report.md) | keep | live | 12 | low | 9 / 0 | Blue is still "To be defined". |

## Settings

| Item | Verdict | Status | Sessions | Severity | Quotes | Top issue |
| --- | --- | --- | ---: | --- | --- | --- |
| [proteus-settings](live-items/proteus-settings/report.md) | keep | live | 2 | low | 7 / 0 | The stay-in-proteus fence denies read-only cd and variable paths, forcing rewrites. |
| [user-settings](live-items/user-settings/report.md) | update | live | 31 | high | 11 / 0 | The live settings.json lacks the Monitor matchers for commit-guard and scratch-guard because ~/.claude resolves to a tycho checkout on reddit-build, not the tools branch that holds commit c78bed9. |

## Skills

| Item | Verdict | Status | Sessions | Severity | Quotes | Top issue |
| --- | --- | --- | ---: | --- | --- | --- |
| [automation-check](skills/automation-check/report.md) | keep | live | 54 | medium | 4 / 0 | The 1,573-line check_automation.py is one file; split it by check family before the next large addition. |
| [case-study](live-items/case-study/report.md) | update | live | 6 | high | 9 / 0 | The system has no completed end-to-end test; the audit/goal session was derailed and the person stated the state as untested. |
| `clean-session` | retired, correctly | retired | 116 | low | 11 / 0 | Possible leftover .skill copies under proteus; none found in the places searched. |
| `frontmatter-tree` | retired, correctly | retired | 56 | low | 10 / 0 | inventory.py has no live copy if the IA inventory is needed again. |
| [ia-proposal](skills/ia-proposal/report.md) | update | live | 117 | high | 19 / 0 | No preflight for converters: the 2026-12-02 run spent about 2.0M tokens on 828 failing image calls and was deleted. |
| `image-review` | retired, correctly | retired | 50 | none | 7 / 0 | |
| [information-architect](skills/information-architect/report.md) | update | live | 125 | high | 11 / 0 | The live agent still requires proteus converters (lines 26, 91-96), which the tycho migration review lists as open. |
| [mechanism-advisor](skills/mechanism-advisor/report.md) | retired, correctly | retired | 95 | low | 10 / 0 | Copies remain in evolve pfhor/skills and elsewhere; a second copy of mechanisms.md has drifted from the live one. |
| [omlx](skills/omlx/report.md) | keep | live | 5 | low | 5 / 0 | |
| [process](skills/process/report.md) | update | live | 1 | high | 4 / 0 | Live SKILL.md, README and references still cite the proteus repository and proteus paths; the session's repointing edits did not reach the live tycho/configs copy. |
| [process-notebook](skills/process-notebook/report.md) | retired, correctly | retired | 18 | none | 5 / 0 | |
| [process-perplexity](skills/process-perplexity/report.md) | retired, correctly | retired | 18 | none | 4 / 0 | |
| `session-investigator` | retired, correctly | retired | 20 | none | 7 / 0 | |
| `token-cost-audit` | retired, correctly | retired | 6 | low | 8 / 0 | Two catalog records still point to the old name. |
| `web-collection-refresh` | retired, correctly | not-on-this-machine | 3 | low | 5 / 0 | |
| [writing-mechanisms-negative-d05](skills/writing-mechanisms-negative-d05/report.md) | retired, correctly | retired | 8 | low | 9 / 0 | Offline fixture copies remain; keep as record only. |
| [writing-mechanisms-negative-d15](skills/writing-mechanisms-negative-d15/report.md) | retired, correctly | live | 9 | low | 11 / 0 | The archived copy can go stale; mark it a frozen snapshot. |
| `wt-session-check` | retired, correctly | retired | 33 | none | 7 / 0 | |
| [wt-session-clean](skills/wt-session-clean/report.md) | retired, correctly | retired | 176 | medium | 12 / 0 | Stale Claude Code copies of the retired skill remain in thoth and rifeland. |
| [wt-session-review](skills/wt-session-review/report.md) | keep | live | 61 | medium | 14 / 0 | Only SKILL.md and README.md are links; scripts, references, templates and evals in ~/.claude are separate real folders that can drift from tycho. |

## Subagents

| Item | Verdict | Status | Sessions | Severity | Quotes | Top issue |
| --- | --- | --- | ---: | --- | --- | --- |
| [automation-reviewer](subagents/automation-reviewer/report.md) | keep | live | 42 | medium | 13 / 0 | A recommended commit-guard timeout fix is waiting on the person's approval to dispatch this agent; no later session shows it. |
| [case-study-critic](live-items/case-study-critic/report.md) | keep | live | 9 | medium | 9 / 0 | The current definition, rewritten on 2026-12-02, has no captured run; its Requirements output format, which a script reads, is unverified. |
| [case-study-writer](live-items/case-study-writer/report.md) | keep | live | 9 | low | 7 / 0 | Drafts exceed length and scan limits and carried an invented motive; critic is the only catch. |
| [information-architect](subagents/information-architect/report.md) | update | live | 126 | medium | 13 / 0 | Dispatch records show Opus with model inherit while the frontmatter says sonnet. |
| [python-dev](subagents/python-dev/report.md) | update | live | 12 | medium | 10 / 0 | Pasted harness memory boilerplate still ends the file and memory: project has little effect. |
| `sqlite-engineer` | retired, correctly | retired | 40 | low | 7 / 0 | None open beyond keeping library version v5.0.0 if SQLite work returns. |
| `sqlite-fts5` | retired, correctly | not-on-this-machine | 6 | none | 5 / 0 | |
| `ux-ai-docs-writer` | retired, correctly | not-on-this-machine | 2 | none | 4 / 0 | |
