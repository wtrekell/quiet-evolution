---
name: process-notebook
description: >-
  Process and standardize Google NotebookLM materials into structured, publication-ready Markdown. Supports two modes: (1) Mode A: Clean raw browser copy-pastes or single-file exports by stripping UI artifacts (Material icons, pills, entity escapes), reconstructing bullet and code-span boundaries, inserting YAML frontmatter, and standardizing filenames to YYMMDD-slug format. (2) Mode B: Assemble multi-source NotebookLM topic folders into unified Obsidian briefs (type: brief) with co-located architecture diagrams, wikilink embeds (![[Image.png]]), card deduplication, and Obsidian callout transformations. Use whenever the user asks to "process notebook files", "clean up notebooklm export", "standardize notebooklm", "assemble notebooklm brief", or convert NotebookLM topic materials into Obsidian notes.
---

# Process NotebookLM Files (`process-notebook`)

Standardize raw Google NotebookLM exports, copy-pastes, and multi-source topic packages into structured, publication-ready markdown and Obsidian briefs following Trillian knowledge architecture standards.

## The NotebookLM UI Model

Google NotebookLM structures its interface around three distinct elements:

```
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
2. **UI Artifacts**: Raw Material icon glyph names (`button_magic`, `arrow_drop_up`) are captured as text.
3. **Pill Run-ons**: Interactive topic pills fuse into an unbroken string (e.g. `Instruction management systemsClaude Code memoryCLAUDE.md hierarchy...`).
4. **Stripped List Markers**: Indented bullet markers (`o`) are dropped, flattening nested parent-child hierarchies into walls of text.
5. **HTML Entities**: Comparison and redirection operators become HTML entities (e.g. `&gt;`, `&lt;`).
6. **Collapsed Code-Span Boundaries**: Inline code tags or tokens fuse with adjacent words without separating whitespace (e.g. `` `FileChanged`have access to `` or `` `CLAUDE.md`is loaded ``), triggering Markdown formatting failures in CI and pre-commit hooks.

---

## Target Markdown Structure

A properly processed NotebookLM file must follow this clean structure:

```markdown
---
title: "Document Title"
type: note
status: draft
created: YYYY-MM-DD
tags:
  - topic
  - notebooklm
summary: "Brief summary of the source and synthesized notes."
---

# Document Title

## Source Guide

> **Summary:** Clean summary paragraph with technical terms in code spans.

### Key Topics

- Topic 1
- Topic 2
- Topic 3

---

## Note Title 1

Introductory paragraph explaining the context of the note.

### 1. Section Title

Lead paragraph before the bullet points.

- **Primary Concept**: Definition or rule:
  - **Sub-attribute**: Specific configuration details.
  - **Behavior**: Expected system operation.
- **Independent Rule**: Standalone guideline.

> 💡 **Follow-up:** Suggested follow-up exploration question.
```

---

## Target Obsidian Brief Structure

When assembling multi-file NotebookLM topic folders into unified Obsidian briefs, use this enhanced knowledge architecture:

```markdown
---
title: "Topic Title: Comprehensive Technical Brief"
type: brief
status: draft
created: YYYY-MM-DD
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

![[NotebookLM Mind Map.png]]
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

## Skill Architecture & Locations

The skill can be located either globally in `~/.gemini/config/skills/process-notebook/` or locally in `.agents/skills/process-notebook/`:

```
<skill_root>/
  SKILL.md                     # Main skill definition and runbook
  scripts/
    process_notebook.py        # Deterministic parser, cleaner, formatter, and CLI harness
```

---

## Agent Execution Workflow

The skill operates in two distinct modes depending on the intake format:

### Mode A: Standalone File / Directory Standardization

When invoked on a single markdown export, raw clipboard paste, or a flat directory of independent notes:

#### Step 1: Discover Target Files

Determine whether the input path is a single markdown file or a directory:

- Accepts paths under `0-inbox/`, `0-intake/`, `03-source/`, or any staging directory.
- Tolerates common typos like `01-inbox` by resolving to `0-inbox`.

#### Step 2: Execute Processing Script

Run the automated processor to perform structural separation, artifact stripping, bullet reconstruction, code span highlighting, and frontmatter generation.

Locate the script path dynamically (resolving globally or locally):

```bash
# Resolve script location
SCRIPT="$HOME/.gemini/config/skills/process-notebook/scripts/process_notebook.py"
[ ! -f "$SCRIPT" ] && SCRIPT=".agents/skills/process-notebook/scripts/process_notebook.py"

# Preview transformations without modifying files
python3 "$SCRIPT" path/to/file.md --dry-run

# Process a single file in-place
python3 "$SCRIPT" path/to/file.md

# Process and rename to {YYMMDD}-<slug>.md format
python3 "$SCRIPT" path/to/file.md --rename

# Process to a specific destination (e.g. 03-source/)
python3 "$SCRIPT" path/to/file.md -o 03-source/topic/target.md

# Batch process an entire directory (skipping non-NotebookLM files)
python3 "$SCRIPT" path/to/directory/ --rename
```

### Mode B: Multi-Source Obsidian Brief Assembly

When invoked on topic folders containing multiple NotebookLM exports (e.g., primary guide `[Topic].md` + companion `[Topic] questions.md` + support assets, slide decks, data tables, or full-page vertical scroll exports):

#### Step 1: Anchor Identification & Support Asset Triage

Audit the topic directory and any shared asset directories (e.g., `overview/`):

1. **Identify the Structural Anchor**:
   - Locate the primary full-page scroll capture (e.g., `FireShot Capture *.png`) or primary guide file. This serves as the structural source of truth for section ordering, diagrams, and review cards.
2. **Support Asset Co-Location & Triage**:
   - For multi-topic collections, create a dedicated subfolder for each anchor (e.g., `01-deterministic-control/`, `02-architecting-context/`).
   - Move the matching support files into the same folder as the brief:
     - **Anchor Capture**: Keep the corresponding `FireShot Capture *.png`.
     - **PDF Slide/Deck**: Co-locate the matching PDF (e.g., `Topic_Name.pdf`).
     - **Architecture Diagrams & Infographics**: Co-locate system diagrams (`*_Diagram.png`, `*_Model.png`, `*.png`).
     - **Mind Maps & Concept Maps**: Co-locate `*Concept Map.png` or `*Mindmap.png`.
     - **Data Tables & Exports**: Co-locate `.csv` and `.html` exports.
   - **Boundary Invariant**: Never touch or pull assets from sibling directories outside the target intake folder.

#### Step 2: Full Artifact Conversion & Image Processing Pipeline

Every NotebookLM intake artifact must be converted to Markdown, all images processed through the Proteus `image` tool, and all original files archived into `original-archive/`:

1. **Document & Slide Conversion (`proteus to-md`)**:
   - Convert all PDFs, HTML reports, and presentation slide decks to Markdown using the Proteus converter:
     ```bash
     proteus to-md path/to/document.pdf
     proteus to-md path/to/report.html
     ```
   - This automatically extracts all embedded slide/figure images into `img/`, extracts OCR text, creates `{YYMMDD}-<doc>/`, and moves the original source document into `original-archive/`.
2. **Tabular & Note Standardization**:
   - Standardize tabular intake data (`.csv`) into structured Markdown tables with complete YAML frontmatter (`type: note`, tags, summary).
   - Clean raw browser note pastes (`all-notes-source.md`) to Mode A standards (strip UI artifacts, format code spans, add frontmatter).
3. **Image Optimization & Accessibility (`image` Tool)**:
   - Run all standalone images (mind maps, infographics, concept maps) and extracted slide figures through the Proteus image tool:
     ```bash
     image path/to/image.png
     ```
   - This scales images wider than 800px to 800px using Lanczos, generates WCAG 2.2 Level A alt text and Gemini long descriptions, extracts OCR text, records an `.image.yaml` manifest, and automatically moves the original image to `original-archive/`.
4. **Original Files Archival (`original-archive/`)**:
   - Ensure **all original files** (raw `.pdf`, `.html`, `.csv`, raw `.png`, and uncleaned `.md`) reside in `original-archive/` (the same folder named in the image tool and Proteus).
   - Only converted Markdown files, briefs, and tool output directories remain at the root of the topic directory.

#### Step 3: Synthesis & Deduplication Protocol

Assemble a comprehensive Obsidian brief (`[topic-slug]-brief.md`):

1. **Unified Frontmatter**:
   - Set `type: brief`, `status: published`, `date: YYYY-MM-DD`, `tags: [...]`, `summary: "..."`, and `aliases: [...]`.
2. **Merge Overlapping Knowledge**:
   - Synthesize duplicate introductory sections and align definitions across the guide, Q&A cards, slide decks, and data tables.
3. **Embed Visual Assets with Wikilinks or Optimized Relative Paths**:
   - Embed converted/optimized images: `![Alt text](YYYYMMDD-<name>/img/YYYYMMDD-<name>.png)` or `![[YYYYMMDD-<name>.png]]`.
   - Place diagrams directly in their relevant technical sections or under a visual architecture overview, linking to their full description markdown files.
4. **Convert Callouts to Obsidian Callout Format**:
   - Executive summaries: `> [!ABSTRACT]`
   - Background details & notes: `> [!NOTE]`
   - Implementation best practices: `> [!TIP]`
   - Constraints & breaking rules: `> [!IMPORTANT]` or `> [!WARNING]`
   - Flashcards & review assessments: `> [!QUESTION]` with collapsible `> [!SUCCESS]- Answer` blocks.
5. **Format Comparison Dimensions into Tables**:
   - Structure runtime mechanics, settings precedence, and tool fences into GFM markdown tables.

#### Step 4: Subagent Delegation for Semantic Refinement (Flash Model)

For complex multi-note documents requiring OCR transcription, nuanced domain synthesis, or custom topic restructuring, invoke a subagent using `Model: "flash"`:

```json
{
  "Subagents": [
    {
      "TypeName": "self",
      "Role": "NotebookLM Brief Synthesizer",
      "Model": "flash",
      "Prompt": "Synthesize the NotebookLM materials in <DIR_PATH> following .agents/skills/process-notebook/SKILL.md (Mode B). Convert all non-markdown artifacts with proteus to-md, optimize images with the image tool, archive all original files in original-archive/, embed diagrams via Obsidian callouts/wikilinks, and format frontmatter with type: brief."
    }
  ]
}
```

---

### Step 5: Verification & Prettier Compliance Gate

All final processed files must pass strict YAML validation and Prettier compliance:

1. **Validate Frontmatter**:

   ```bash
   # For Mode A notes:
   python3 -c "import yaml; fm = yaml.safe_load(open('path/to/file.md').read().split('---')[1]); assert fm.get('title') and fm.get('type') == 'note'"

   # For Mode B briefs:
   python3 -c "import yaml; fm = yaml.safe_load(open('path/to/brief.md').read().split('---')[1]); assert fm.get('title') and fm.get('type') == 'brief' and fm.get('summary')"
   ```

2. **Verify Co-Located Wikilink Assets (Mode B)**:
   Ensure all embedded `![[image.png]]` files exist in the same directory as the brief.

3. **Format via Prettier**:

   ```bash
   npx prettier --write path/to/file.md
   ```

4. **Verify Prettier Compliance (Required Gate)**:
   Ensure Prettier verification passes with zero formatting diffs:

   ```bash
   npx prettier --check path/to/file.md
   # Or batch check all files in target folder:
   npx prettier --check path/to/directory/*.md
   ```

5. Report processed files, titles, and verified locations back to the user.
