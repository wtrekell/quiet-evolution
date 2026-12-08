# Google NotebookLM Format Specification

This reference guide documents the UI model, DOM serialization quirks, transformation rules, and output schemas for Google NotebookLM materials. It covers both Mode A (deterministic browser copy-paste cleanup) and Mode B (multi-source Obsidian brief assembly).

---

## 1. The NotebookLM UI Model

Google NotebookLM structures its interface around three distinct elements:

```text
+-------------------------------------------------------------------------+
| Container: Source Header & Document Title (e.g. 9/25/2026 - CLAUDE.md)  |
+-------------------------------------------------------------------------+
| Panel 1: Source Guide                                                   |
|   - Material Icons: button_magic (sparkle), arrow_drop_up (collapse)    |
|   - Source Summary: High-level synthesis paragraph                      |
|   - Key Topics: Interactive pill buttons at the bottom of the card      |
+-------------------------------------------------------------------------+
| Panel 2: Notes / Studio Panel                                           |
|   - Note Cards: Independent notes generated or saved from sources       |
|   - Card Structure: Note Title, lead overview paragraph                 |
|   - Subsections: Numbered (1. ...) or titled (Best Practices for ...)   |
|   - Hierarchical Bullets: Multi-level lists (originally 'o' bullets)   |
|   - Follow-up Prompts: Suggested next queries (💡 or 🛠️)                |
+-------------------------------------------------------------------------+
```

### The Browser Copy-Paste Problem

When copying NotebookLM content directly from the browser into a markdown file:
1. **Collapsed Block Boundaries**: Browser serialization concatenates block elements without line breaks (e.g. `OrderCLAUDE.md`, `RulesHuman-written`, `PreferencesIn`).
2. **UI Artifacts**: Raw Material icon glyph names (`button_magic`, `arrow_drop_up`, `auto_awesome`, `arrow_drop_down`) are captured as text.
3. **Pill Run-ons**: Interactive topic pills fuse into an unbroken string (e.g. `Instruction management systemsClaude Code memoryCLAUDE.md hierarchy...`).
4. **Stripped List Markers**: Indented bullet markers (`o`) are dropped, flattening nested parent-child hierarchies into walls of text.
5. **HTML Entities**: Comparison and redirection operators become HTML entities (e.g. `&gt;`, `&lt;`, `&amp;`).
6. **Collapsed Code-Span Boundaries**: Inline code tags or tokens fuse with adjacent words without separating whitespace (e.g. `` `FileChanged`have access to `` or `` `CLAUDE.md`is loaded ``), triggering Markdown formatting failures in CI and pre-commit hooks.

---

## 2. Target Schemas

### Mode A: Target Note Structure

The `process` CLI writes a cleaned standalone NotebookLM note in this shape:

```markdown
---
source: notebooklm-export.md
source_format: md
process_version: 0.1.0
created: 2026-11-09T09:30:00-08:00
updated: 2026-11-09T09:30:00-08:00
title: Document Title
type: note
tags:
  - notebooklm
---

# Document Title

## Source Guide

> **Summary:** Clean summary paragraph.

---

## Note Title 1

Introductory paragraph explaining the context of the note.

### 1. Section Title

Lead paragraph before the bullet points.

- **Primary Concept**: Definition or rule.
- **Behavior**: Expected system operation.

> 💡 **Follow-up:** Suggested follow-up exploration question.
```

### Mode B: Target Obsidian Brief Structure

When assembling multi-file NotebookLM topic folders into unified Obsidian briefs, use this knowledge architecture:

```markdown
---
title: "Topic Title: Comprehensive Technical Brief"
type: brief
status: draft
created: 2026-11-09T09:30:00-08:00
tags:
  - topic
  - obsidian
  - notebooklm
  - architecture
summary: "Executive summary synthesizing the primary guide, companion Q&A cards, and architectural diagrams."
aliases:
  - "Topic Title Brief"
---

# Topic Title: Comprehensive Technical Brief

## Executive Summary & Source Guide

> [!ABSTRACT] Source Synthesis
> High-level synthesis paragraph with technical terms and file paths in code spans.

### Key Architecture Topics

- Key Topic 1 (`code-term`)
- Key Topic 2

---

## Visual Architecture & Concept Maps

![NotebookLM mind map](notebooklm-mind-map.png)
_(Optional caption explaining the mind map or architectural diagram flow)_

---

## Core Technical Specifications

### 1. Conceptual Foundation

Detailed explanation synthesizing core principles...

### 2. Implementation Mechanics

- **Configuration Scope**: Details and examples.
- **Operational Cadence**: Step-by-step behavior.

> [!TIP] Best Practice
> Actionable implementation tip.

---

## Diagnostic & In-Session Workflows

### Command & Inspection Reference

| Command / Hook | Operational Role | Precedence / Scope |
| :------------- | :--------------- | :----------------- |
| `/context`     | Token audit      | Eager launch       |

---

## Frequently Asked Questions & Deep Dives

> [!QUESTION] Key Architectural Nuance
> Answer explaining subtle behaviors, non-obvious caching, or failure recoveries...
```

---

## 3. Execution Procedures

### Mode A: Deterministic Browser Paste Cleanup

Use the `process` command-line tool (`docs/process-spec.md` in the proteus repository):

```bash
# Preview without changing files
process path/to/file.md --format notebooklm --dry-run

# Process into {YYMMDD}-<name>/{YYMMDD}-<name>.md and archive the source
process path/to/file.md --format notebooklm
```

The deterministic parser executes (`docs/process-spec.md`, section 3.2):
- HTML entity decoding (`&gt;` -> `>`, `&lt;` -> `<`).
- Material icon stripping (`button_magic`, `arrow_drop_up`, `auto_awesome`, `arrow_drop_down`).
- Card boundary splitting on `--------------------` (20+ dashes), with the Source guide summary under `## Source Guide`.
- Note titles and section headings (`1. Section Title`) split from text a copy-paste ran into them.
- `Label: value` items as bullets.
- Follow-up query styling (`> 💡 **Follow-up:** ...`).
- Frontmatter with `type: note`, `tags: [notebooklm]`, and `created` and `updated` as ISO 8601 date-times with the UTC offset.

Code blocks and code spans are left as they are; putting technical terms into code spans is left to Mode B.

---

### Mode B: Multi-Source Obsidian Brief Assembly

When handling topic packages containing multiple NotebookLM exports (e.g. guide `[Topic].md` + companion `[Topic] questions.md` + support assets, slides, data tables, or full-page vertical scroll exports):

#### Step 1: Anchor Identification & Support Asset Triage
1. **Identify the Structural Anchor**:
   - Locate the primary full-page scroll capture (e.g. `FireShot Capture *.png`) or main guide file. This serves as the structural source of truth for section ordering, diagrams, and review cards.
2. **Support Asset Co-Location & Triage**:
   - For multi-topic collections, keep matching support files in the same folder as the brief:
     - **Anchor Capture**: Keep the corresponding `FireShot Capture *.png`.
     - **PDF Slide/Deck**: Co-locate the matching PDF (`Topic_Name.pdf`).
     - **Architecture Diagrams**: Co-locate diagrams (`*_Diagram.png`, `*_Model.png`).
     - **Mind Maps / Concept Maps**: Co-locate `*Concept Map.png` or `*Mindmap.png`.
     - **Data Tables**: Co-locate `.csv` and `.html` exports.
   - **Boundary Invariant**: Never touch or pull assets from sibling directories outside the target intake folder.

#### Step 2: Full Artifact Conversion & Image Processing Pipeline
1. **Document & Slide Conversion (`proteus to-md`)**:
   - Convert PDFs, HTML reports, and presentation slide decks to Markdown using the Proteus converter:
     ```bash
     proteus to-md path/to/document.pdf
     proteus to-md path/to/report.html
     ```
   - Extracts embedded slide figures into `img/`, extracts OCR text, creates `{YYMMDD}-<doc>/`, and moves the original source document into `original-archive/`.
2. **Image Optimization & Accessibility (`image` Tool)**:
   - Run standalone images through the Proteus image tool:
     ```bash
     image path/to/image.png
     ```
   - Scales images wider than 800px to 800px using Lanczos, generates alt text and long descriptions, extracts OCR text, records `.image.yaml`, and moves the original image to `original-archive/`.
3. **Original Files Archival (`original-archive/`)**:
   - Ensure all raw `.pdf`, `.html`, `.csv`, raw `.png`, and uncleaned `.md` reside in `original-archive/`.
   - Only converted Markdown files, briefs, and tool output directories remain at the root of the topic directory.

#### Step 3: Synthesis & Deduplication Protocol
1. **Merge Overlapping Knowledge**: Synthesize duplicate introductory sections across guides, Q&A cards, and tables.
2. **Embed Visual Assets with Relative Links**: Embed converted images as relative markdown links: `![Alt text](img/<name>-001.png)`, never `![[...]]`.
3. **Apply Obsidian Callouts**:
   - Executive summaries: `> [!ABSTRACT]`
   - Background details & notes: `> [!NOTE]`
   - Implementation best practices: `> [!TIP]`
   - Constraints & breaking rules: `> [!IMPORTANT]` or `> [!WARNING]`
   - Review flashcards: `> [!QUESTION]` with collapsible `> [!SUCCESS]- Answer` blocks.
4. **Format Comparison Dimensions into Tables**: Structure runtime mechanics and settings precedence into GFM tables.

#### Step 4: Subagent Delegation (Flash Model)
For complex multi-note synthesis, spawn a subagent using `Model: "flash"`:
```json
{
  "TypeName": "self",
  "Role": "NotebookLM Brief Synthesizer",
  "Model": "flash",
  "Prompt": "Synthesize the NotebookLM materials in <DIR_PATH> following .agents/skills/process/references/notebooklm.md (Mode B). Convert non-markdown artifacts with proteus to-md, optimize images with the image tool, archive original files in original-archive/, embed diagrams as relative markdown image links (![Alt text](img/image.png)), convert flashcards to Obsidian [!QUESTION] callouts, and format frontmatter with type: brief."
}
```

---

## 4. Verification Gate

All processed files must satisfy:
1. **Frontmatter Integrity**:
   - Mode A notes: `title` non-empty, `type: note`, `created` an ISO 8601 date-time with offset.
   - Mode B briefs: `title` non-empty, `type: brief`, `created` an ISO 8601 date-time with offset, `summary` non-empty.
2. **Co-located Image Links (Mode B)**: Every embedded image link resolves to a file relative to the brief.
3. **Prettier Verification**:
   ```bash
   prettier --check path/to/file.md
   ```
   Must pass with zero formatting diffs.
