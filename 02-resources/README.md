# Claude Code Resources & Review Archive

A curated set of **48 reviewed Claude Code items** — hooks, skills, subagents, rules, CLAUDE.md files, settings, and reference files — evaluated against 1,011 captured sessions.

- **37 items** include a full local folder (`item/`, `item.json`, `report.md`) in this directory.
- **11 retired items** have no local folder and are summarized directly in [overarching-report-cards.html](overarching-report-cards.html) and [report-index.md](report-index.md).

## Start Here

| File | Description |
| --- | --- |
| [overarching-report-cards.html](overarching-report-cards.html) | Self-contained interactive page with verdict bar chart, table view, and expandable cards for all 48 items |
| [overarching-report.md](overarching-report.md) | Executive summary of what worked, open items, mechanism-fit changes, and review limits |
| [report-index.md](report-index.md) | Full 48-item index grouped by type, with verdict, status, session count, severity, and top issue |

## Verdict Summary

| Verdict | Items |
| --- | ---: |
| Keep | 21 |
| Retired, correctly | 17 |
| Update | 10 |

## Directory Layout

| Directory | Contents | Local folders |
| --- | --- | ---: |
| `claude-md/` | User-level `CLAUDE.md` files (`user-global-claude-md`, `user-global-hooks-claude-md`) | 2 |
| `hooks/` | Library hooks (`agent-task-log`, `block-destructive`, `format-on-edit`, `require-git-approval`, `run-hook-tests`, `scratch-guard`) | 6 |
| `live-items/` | Live items held outside the item library (hooks, settings, case-study skill/subagents, `reference-review-markup`) | 12 |
| `rules/` | User-level rules (`rule-claude-scope`, `rule-model-routing`) | 2 |
| `skills/` | Library skills (`automation-check`, `ia-proposal`, `information-architect`, `mechanism-advisor`, `omlx`, `process*`, `writing-mechanisms-negative-*`, `wt-session-*`) | 12 |
| `subagents/` | Library subagents (`automation-reviewer`, `information-architect`, `python-dev`) | 3 |
| `overarching-report-cards-build/` | Build scripts (`extract.py`, `build.py`) and HTML template (`template.html`) for regenerating `overarching-report-cards.html` | — |

Each local item folder follows the same layout:

```text
<category>/<item-name>/
├── item/        # Snapshot of the reviewed item (scripts, prompts, references, tests)
├── item.json    # Item metadata
└── report.md    # Session-grounded review report
```

## Rebuilding the Card Page

`overarching-report-cards.html` is built by injecting an items JSON array into `overarching-report-cards-build/template.html` via `build.py`:

```bash
python3 overarching-report-cards-build/build.py items.json \
  overarching-report-cards-build/template.html \
  overarching-report-cards.html
```

- `extract.py` parses linked rows from `report-index.md` and reads each local `report.md` (covering the 37 items with folders on disk).
- The 11 retired items without local folders are preserved in the embedded `ITEMS` JSON inside `overarching-report-cards.html` rather than extracted from disk.
