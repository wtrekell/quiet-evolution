# Universal AI Research Report Format Specification (`report`)

> **Status:** Approved & Integrated into Proteus `process` toolkit (per `docs/process-spec.md`).

This reference guide documents the vendor quirks, cascading cleaning rules, turn boundaries, citation renumbering (`[^P_N]`), and semantic prompt markup for universal AI research reports (Perplexity, Claude, ChatGPT, DeepSeek, and generic web AI exports).

---

## 1. Upstream Tool Characteristics

AI research report exports commonly contain vendor-specific DOM chrome and non-standard citation formatting:

- **Perplexity Deep Research:**
  - Vendor CDN logo image header (`<img src="https?://r2cdn.perplexity.ai/...">`).
  - Hidden metadata citation spans (`<span style="display:none">...</span>`).
  - Turn dividers (`<div align="center">⁂</div>` and `---` horizontal rules).
  - Quoted context tags (`<q>...</q>`) for follow-up turns.
- **ChatGPT & Canvas:**
  - Interactive UI buttons (`<button class="copy-button">...</button>`).
  - UI action wrappers (`<div class="copy-code-container">...</div>`).
  - Numbered list footnotes (`1. <u>https://...</u>` or `1. [Title](URL)`).
- **Claude & Artifacts:**
  - Artifact XML wrappers (`<antArtifact identifier="..." type="..." title="...">...</antArtifact>`).
  - Multi-agent turn navigation banners and headers.
- **DeepSeek & Open Web AI:**
  - Browser print navigation bars, breadcrumbs, and pagination footers.
  - Empty formatting spans (`<span ></span>`).

---

## 2. Transformations

### Phase 1: Deterministic Cascading Parsing

Executed via the Proteus `process` CLI tool (`src/process/parsers/report.py`):

1. **Non-Destructive Cascading Artifact Stripping:**
   - Strips vendor logo image headers and empty icon tags before the first content heading.
   - Strips hidden spans, buttons, `<div>` wrappers whose class names hold the word `copy`, `feedback`, `action(s)` or `share` (whole elements, nesting balanced), and artifact wrapper tags.
   - Never touches code blocks or code spans.
   - Normalizes asterism dividers (`⁂`) to standard horizontal rules (`---`).
2. **Turn Boundary Parsing & Prompt Formatting:**
   - Splits content into sequential prompt-response turns.
   - Formats user prompt queries into standard blockquotes:
     ```markdown
     > ==**Prompt:**== <User directive or query>
     ```
   - Nested `<q>...</q>` context quotes are formatted as nested blockquotes (`> > ...`).
   - Recognizes companion documents and standalone guides (e.g., `# Document Title`) and preserves their top-level headings rather than converting them into prompt blockquotes.
3. **Turn-Scoped Citation Indexing:**
   - Inline citations and footnotes are mapped sequentially in order of appearance to `[^P_N]` (Prompt turn `P`, footnote index `N`).
   - Supports both CommonMark style footnotes (`[^1_1]`) and numbered citations (`<u>[1]</u>`) whose sources are a trailing numbered block of URLs (`1. URL`, optionally under a `References`, `Sources` or `Citations` heading). A numbered list of URLs in the answer itself stays text.
   - Each turn ends with the footnotes for the citations it uses; a definition no turn cites is kept once, in the turn it was written in.
   - A citation without a source keeps its new number and its footnote reads `no source given (was [^x])`; the run records a warning for it. Find the source and fill it in, or tell the user.

### Phase 2: Semantic Prompt Markup (Agent Orchestrator)

When invoked for multi-turn prompt enrichment by the Tier 2 skill:

- Spawns a subagent using the Flash model (`Model: "flash"`).
- Annotates prompts with three semantic tiers:
  - **Plain prose:** Natural language syntax, greetings, and conversational filler.
  - **`**Operative directives**`:** Load-bearing instructions, constraints, and boundary criteria.
  - **`==**Keywords**==`:** Domain entities, technical terms, and core subjects.

---

## 3. Frontmatter & Output Standards

- The output is `{YYMMDD}-<name>/{YYMMDD}-<name>.md`, `<name>` being the source's file name in kebab case.
- Frontmatter includes `source`, `source_format`, `process_version`, `created` and `updated` (ISO 8601 date-times with the UTC offset), `title`, and `type: brief`.
- Footnotes strictly resolve locally within the document note.
