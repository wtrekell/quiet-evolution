---
name: process
description: >-
  Process and standardize raw research intake files, exports, and browser copy-pastes into structured, publication-ready Markdown and Obsidian knowledge assets. Supports Google NotebookLM (cleaning browser copy-pastes, removing Material icon artifacts, and assembling Mode B briefs) and AI research reports from Perplexity, ChatGPT, Claude and DeepSeek (stripping vendor chrome, renumbering citations to [^P_N], and applying 3-tier semantic prompt markup). Use whenever the user asks to "process files", "clean up export", "standardize research", "process notebook files", "clean up notebooklm export", "clean up perplexity export", "format research notes", or "standardize intake files".
---

# Process Intake Files (`process`)

Standardize raw intake exports and copy-pastes from AI research and note tools into clean, publication-ready Markdown and Obsidian notes following Trillian knowledge architecture standards.

---

## Execution Workflow

`SKILL.md` acts as a generic orchestrator. **All format-specific behavior, DOM quirks, cleaning patterns, and target schemas are defined in `references/<format>.md`**. To change how any specific material is handled, update its reference file.

```
[Target File] ──> 1. Detect Format ──> 2. Read Reference Guide ──> 3. Execute Processing ──> 4. Prettier & QA
                                          (references/<format>.md)    (Parser / Flash Agent)     (Format & Frontmatter)
```

### Step 1: Detect Format

Determine the material type from the user's prompt, filename, or file signatures:

- NotebookLM (Material icons, `Source guide`, copy-paste layout) -> `notebooklm`
- AI research reports from Perplexity (logo, `⁂` asterism, `[^P_N]` footnotes), ChatGPT, Claude, DeepSeek and other assistants -> `report`

`process --list-formats` prints the parsers the CLI registers; `--format` takes only those names. Without `--format`, the CLI chooses the parser itself.

### Step 2: Read Reference Guide

**Always read the format specification before performing any processing**:

- [Google NotebookLM](./references/notebooklm.md)
- [AI research reports](./references/report.md) (Perplexity, ChatGPT, Claude, DeepSeek)

The reference file provides all domain rules: UI artifacts to strip, callout styling, citation formats, and whether deterministic scripts or semantic LLM passes are required.

### Step 3: Execute Processing

Follow the instructions laid out in `references/<format>.md`:

1. **Deterministic Pass:** Use the machine-wide `process` CLI tool (`docs/process-spec.md`):
   ```sh
   process <TARGET_PATH> [--format notebooklm|report] [--skip-descriptions] [--dry-run]
   ```
   If `process` is not on PATH, stop and tell the user to install it from the proteus repository; there is no other deterministic pass.
2. **Semantic Transformation (if specified in reference guide):** Spawn a subagent with Flash model (`Model: "flash"`) to perform semantic structuring (e.g., NotebookLM Mode B brief synthesis or Perplexity 3-tier prompt markup) as directed by the reference guide. Ensure no load-bearing content is dropped silently.

### Step 4: Formatting & Quality Check

Verify shared output invariants:

- Each source has its own directory `{YYMMDD}-<name>/` holding `{YYMMDD}-<name>.md`, where `<name>` is the source's file name in kebab case (the time is added to the prefix when the name is already held), plus `img/` and `.process.yaml`. The source has moved into `original-archive/`.
- YAML frontmatter includes `source`, `source_format`, `process_version`, `title`, `type` (`brief` from `report`, `note` from `notebooklm`), and `created` and `updated` as ISO 8601 date-times with the UTC offset, to the second (`2026-11-09T09:30:00-08:00`).
- Image embeds are relative markdown links (`![Alt text](img/<name>-001.png)`), never `![[...]]`. Links between notes may use wikilinks (`[[Note Name]]`).
- Warnings in the run's report and in `.process.yaml` are read and resolved or passed on to the user.
- Cleaned markdown is formatted via Homebrew Prettier (`printWidth: 120`, `proseWrap: "never"`).

---

## Format Reference Catalog

| Format | Reference Guide | Parser Script | Status |
| :-- | :-- | :-- | :-- |
| `notebooklm` | [references/notebooklm.md](./references/notebooklm.md) | `src/process/parsers/notebooklm.py` | Approved & Integrated |
| `report` | [references/report.md](./references/report.md) | `src/process/parsers/report.py` | Approved & Integrated |

---

## Onboarding New Formats

Every new format must pass the Two-Stage Quality Gate in `docs/process-spec.md`, section 6, in the proteus repository:

1. **Stage 1 (Automated Tests):** The parser lives in `src/process/parsers/` in proteus, with a fixture in `tests/corpus/process/<format>/` and tests in `tests/test_process_<format>.py`, passing `uv run pytest tests/test_process_*.py`.
2. **Stage 2 (Owner Approval):** The owner approves the parser and its reference guide before the format is registered in this skill.
