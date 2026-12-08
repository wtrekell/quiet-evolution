# Process Skill (`process`)

`process` is a consolidated Antigravity and Gemini skill that standardizes raw research intake materials, exports, and browser copy-pastes into structured, publication-ready Markdown and Obsidian knowledge assets.

It uses progressive disclosure to keep baseline token overhead minimal: top-level routing is handled in `SKILL.md`, while format-specific rules are isolated in `references/` and loaded only on-demand.

---

## Directory Structure

```text
process/
├── SKILL.md                          # Router: Frontmatter triggers, source detection, pipeline orchestrator
├── README.md                         # Architecture, catalog of approved formats, onboarding guide
└── references/                       # On-demand format specifications
    ├── notebooklm.md                 # NotebookLM Guide: UI artifacts, Modes A & B, brief assembly
    └── report.md                     # AI research report guide: vendor quirks, citations [^P_N], prompt markup
```

The deterministic pass is the `process` command-line tool in the proteus repository (`docs/process-spec.md`); this skill holds no code of its own.

---

## Approved Formats Catalog

| Format ID | Reference Guide | Parser | Test Suite | Approved Date | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `notebooklm` | `references/notebooklm.md` | `src/process/parsers/notebooklm.py` | `tests/test_process_notebooklm.py` | 2026-11-09 | Approved & Integrated |
| `report` | `references/report.md` | `src/process/parsers/report.py` | `tests/test_process_report.py` | 2026-11-09 | Approved & Integrated |

Parser and test paths are in the proteus repository.

---

## Testing

The parsers and their tests live in the proteus repository. From its root:

```sh
uv run pytest tests/test_process_*.py
```

---

## Onboarding New Formats

Every new format must satisfy the Quality Gate in `docs/process-spec.md`, section 6:

1. **Stage 1 (Automated Tests):** Add the parser to `src/process/parsers/`, a fixture under `tests/corpus/process/<format>/` and tests in `tests/test_process_<format>.py` in proteus. All tests must pass.
2. **Stage 2 (Owner Approval):** The owner approves the parser and its reference guide before the format is registered in `SKILL.md` and this catalog.
