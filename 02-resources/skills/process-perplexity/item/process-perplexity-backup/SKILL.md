---
name: process-perplexity
description: >-
  Process and standardize raw Perplexity Deep Research markdown export files and non-markdown documents (PDF, DOCX, etc.) — converting non-markdown formats via Proteus (`proteus to-md`), stripping vendor logos and hidden citation spans, renumbering citations to turn-scoped format ([^P_N]), transforming prompts into semantically annotated blockquotes with operative directives and keyword markup, normalizing multi-turn structure, renaming files to YYMMDD-slug format, and running Prettier formatting using the latest Flash model. Use whenever the user asks to "process perplexity files", "clean up perplexity export", "standardize perplexity research", or format intake files from Perplexity Deep Research.
---

# Process Perplexity Research Files

Standardize raw Perplexity Deep Research markdown exports and non-markdown documents into structured research assets following the Trillian intake specification.

## Core Capabilities

- **Non-Markdown Ingestion via Proteus**: Automatically ingests non-markdown documents (`.pdf`, `.docx`, `.pptx`, `.xlsx`, `.html`, etc.) by converting them to structured markdown with `proteus to-md` before running the standardization pipeline.
- **Single File & Batch Directory Processing**: Accepts a single target file (`.md`, `.pdf`, etc.) or an entire directory of mixed exports.
- **Model Standard**: Uses the latest **Flash model** (`Model: "flash"`) for subagent semantic annotation and prompt transformation tasks.
- **Deterministic Cleanup**: Strips vendor logo headers (`<img src="...perplexity..." />` or extracted header images) and hidden citation spans (`<span style="display:none">...</span>`).
- **Turn-Scoped Citation Indexing**: Renumbers and matches all citations to `[^P_N]` (where `P` is prompt turn index and `N` is sequential citation index) across both markdown exports and numbered PDF citation lists.
- **Three-Tier Semantic Prompt Markup**:
  - **Prose**: Left plain text (natural syntax, greetings, filler).
  - **Operative Directives**: Marked in **`**bold**`** (load-bearing commands, boundary conditions, constraints).
  - **Keywords**: Marked in **`==**highlighted bold**==`** (domain entities, technology names, core subjects).
- **Standardized File Naming**: Preserves Proteus bundle naming for converted documents, and renames standalone files to `{YYMMDD}-<slug>.md` using 2–5 word holistic kebab-case slugs.
- **Automated Formatting**: Runs Prettier to ensure clean markdown wrapping and table alignment.

---

## Skill Architecture

```
.agents/skills/process-perplexity/
  SKILL.md                     # This skill definition
  scripts/
    process_perplexity.py      # Ingestion harness, parser, renumberer, cleaner, and CLI harness
```

---

## Agent Execution Workflow

When invoked to process a single file or a directory of Perplexity files:

### Step 1: Discover and Ingest Target Files

Determine whether the input path is a single file or a directory:
- **Non-Markdown Documents**: If a target file is non-markdown (e.g. `.pdf`, `.docx`), convert it using `proteus to-md <PATH>` (with automatic fallback to `uv run --directory ~/Repositories/proteus proteus to-md`). Locate the generated markdown output and feed it into the standardization pipeline.
- **Single Markdown File**: If a `.md` file is provided, process that single file directly.
- **Directory**: If a directory path is provided:
  1. Identify any non-markdown documents (`.pdf`, `.docx`, etc.) and convert them with `proteus to-md`.
  2. Locate all converted markdown files alongside existing candidate `.md` files.
  3. Filter out non-Perplexity exports using structural fingerprinting (unless `--all` is passed).

### Step 2: Delegate to Flash Model Subagent

For prompt semantic annotation (identifying operative directives vs keywords vs prose) and multi-file processing, invoke a subagent using `Model: "flash"`:

```json
{
  "Subagents": [
    {
      "TypeName": "self",
      "Role": "Perplexity File Processor",
      "Model": "flash",
      "Prompt": "Process the Perplexity Deep Research export at <FILE_OR_DIR_PATH> following .agents/skills/process-perplexity/SKILL.md. Ingest non-markdown files via proteus to-md if needed, clean vendor artifacts, annotate prompts with 3-tier semantic markup (**operative directives** and ==**keywords**==), standardize citations to [^P_N], rename to {YYMMDD}-<slug>.md, and run Prettier."
    }
  ]
}
```

### Step 3: Run Script or Perform Transformations

The processor script handles deterministic ingestion, structural cleanup, citation renumbering, divider placement, and file renaming:

```bash
# Preview planned transformations on a Markdown file or PDF document
python3 .agents/skills/process-perplexity/scripts/process_perplexity.py path/to/document.pdf --dry-run
python3 .agents/skills/process-perplexity/scripts/process_perplexity.py path/to/file.md --dry-run

# Process a single PDF document (converts via proteus to-md and standardizes in-place)
python3 .agents/skills/process-perplexity/scripts/process_perplexity.py path/to/document.pdf

# Process a single Markdown file in-place and rename to {YYMMDD}-slug.md
python3 .agents/skills/process-perplexity/scripts/process_perplexity.py path/to/file.md --rename

# Process an entire directory of mixed Perplexity exports (PDFs and Markdown) in batch
python3 .agents/skills/process-perplexity/scripts/process_perplexity.py path/to/directory/ --rename
```

### Step 4: Semantic Prompt Annotation

Ensure each prompt (`# Heading`) is converted to:
```markdown
> ==**Prompt:**== [Annotated prompt text]
```

With 3-tier markup applied:
1. **Prose**: Unmarked plain text.
2. **Operative Directives**: Enclosed in `**...**` (e.g. `**understand how technical**`, `**Provide a comprehensive brief on this topic**`).
3. **Keywords**: Enclosed in `==**...**==` (e.g. `==**UX designers**==`, `==**AI**==`, `==**LLMs**==`).
4. **Nested Context Quotes**: If `<q>...</q>` tags are present in follow-ups, convert to `> > Quoted text` inside the prompt block.

### Step 5: Verification & Format

1. **Verify Citations**: Check that every inline `[^P_N]` has an exact corresponding entry in `[^P_N]: <url>` at the bottom of its turn.
2. **Run Prettier**:
   ```bash
   npx prettier --write <path/to/file.md>
   ```
3. Report the processed files and standardized filenames to the user.
