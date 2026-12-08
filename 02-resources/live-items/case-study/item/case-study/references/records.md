# Records

Every record is JSON, written with two-space indentation, so `casestudy check` can validate it and `casestudy render` can turn it into the review files. Field names are snake_case. Use the vocabularies exactly as written.

## Contents

- [Identifiers](#identifiers)
- [Project folder](#project-folder)
- [Source register](#source-register)
- [Evidence file](#evidence-file)
- [Decisions](#decisions)
- [Claims](#claims)
- [Gaps](#gaps)
- [Amendments](#amendments)
- [Working draft markers](#working-draft-markers)
- [Answers file](#answers-file)
- [Confirmation sheet](#confirmation-sheet)
- [Critique file](#critique-file)

## Identifiers

| Record        | Pattern          | Example        |
| ------------- | ---------------- | -------------- |
| Project       | `P<nn>`          | `P01`          |
| Source        | `P<nn>-S<nnn>`   | `P01-S004`     |
| Evidence item | `<source>-E<nn>` | `P01-S004-E07` |
| Decision      | `P<nn>-D<nn>`    | `P01-D03`      |
| Claim         | `P<nn>-C<nn>`    | `P01-C12`      |
| Gap           | `P<nn>-G<nn>`    | `P01-G02`      |
| Requirement   | `R<nn>`          | `R14`          |
| Milestone     | `M0` to `M3`     | `M2`           |

An identifier is never reused or renumbered. A withdrawn claim keeps its ID and takes the status `do-not-use`.

Requirements are defined in `requirements.json`. The author's work may serve people, an AI system, or the author alone (a side lab). Write no requirement or rule that assumes who the work served; ask the author and write the answer in the project record.

## Project folder

```text
P01-<slug>/
├── MANIFEST.md              what the folder holds (authored)
├── project.json             id, slug, title (casestudy init)
├── status.json              milestone states (casestudy milestone)
├── project-record.md        context, role, collaborators, AI relationship (authored at M0)
├── sources.json             source register (casestudy intake)
├── withheld-terms.txt       one term per line that must not appear in case-study.md
├── evidence/<source>.json   one evidence file per source (evidence-extractor)
├── assembly/                decisions.json, claims.json, gaps.json, amendments.json
├── author-notes/            the author's dated corrections and answers
├── reviews/                 M1, M2 and M3 review files (casestudy render)
├── draft/                   case-study-working.md, details.md (granular items kept off the page), critique-<n>.md
└── case-study.md            the reader's version (casestudy publish)
```

## Source register

`sources.json` is written only by `casestudy intake`. A source is one folder or one file. Each entry holds its `id`, `batch`, `added` date, `kind`, absolute `path`, `label` and, for every file in it, the relative `file` path, `bytes` and `sha256`. `check` fails when a registered file has changed.

`kind` values in use: `session-log` (a Claude Code session folder), `author-note`, `artifact` (a design file, document or export), `repository` (a folder of project files).

## Evidence file

`evidence/<source-id>.json`, one per source, written by the `evidence-extractor` subagent.

```json
{
  "source": "P01-S004",
  "extracted": "261201",
  "summary": "Two or three sentences: what this source records and why it matters to the case.",
  "coverage": [
    { "file": "example-prompts.md", "read": "full", "note": "" },
    {
      "file": "example.md",
      "read": "searched",
      "note": "searched for each prompt and for 'audit', 'reject'; read lines 1-400 in full"
    },
    { "file": "example.jsonl", "read": "not-read", "note": "raw log behind example.md" }
  ],
  "items": [
    {
      "id": "P01-S004-E01",
      "file": "example-prompts.md",
      "line": 24,
      "when": "2026-11-09 17:02 PST",
      "speaker": "person",
      "category": "human-statement",
      "stage": "correction",
      "quote": "Verbatim text copied from the file, 15 to 600 characters.",
      "shows": "One sentence: what this quote establishes, in plain words.",
      "limitation": "What it does not establish, or an empty string.",
      "requirements": ["R11", "R14"],
      "traits": ["T01"]
    }
  ]
}
```

- `coverage` lists every markdown file of the source, and any other file read. `read` is `full`, `searched` or `not-read`.
- `line` is the 1-based line where the quote starts. `check` looks for the quote in the file and near that line, ignoring whitespace differences and blockquote `>` prefixes.
- `quote` is copied, never retyped or tidied. Typos stay. Cut a long passage to the part that carries the point; don't join separate passages into one quote.
- `when` is the time the record gives for the event, in the record's own form, or an empty string. Never a file date.
- `traits` is optional: the traits in `traits.json` that the quote shows the author acting on. Tag the author's conduct only, never an agent's.

| Field | Values |
| --- | --- |
| `speaker` | `person` (the author), `other-person` (anyone else: a collaborator, a reviewer, someone the work served), `assistant` (the main agent), `subagent`, `tool-result` (output of a command or tool), `report` (a file generated about the session, such as a cost or signals report) |
| `category` | `human-statement`, `ai-proposal`, `ai-completion-claim`, `direct-result`, `derived-measure` (a figure computed about the session), `hypothetical`, `unclear` |
| `stage` | `context`, `problem`, `proposal`, `choice`, `implementation`, `evaluation`, `outcome`, `failure`, `correction`, `effort` |

## Decisions

`assembly/decisions.json`: `{ "decisions": [ ... ] }`.

```json
{
  "id": "P01-D01",
  "batch": 1,
  "title": "A heading that states the decision, not the activity",
  "when": "2026-11-09 to 2026-11-10",
  "question": "What had to be settled.",
  "proposed": "What was proposed, and by whom.",
  "alternatives": ["Each alternative the record shows was actually considered."],
  "chosen": "What was chosen.",
  "chosen_by": "person",
  "rationale": "The reason on record, or 'unknown'.",
  "tradeoff": "The cost accepted, or 'unknown'.",
  "implementation": "What the record shows was done about it.",
  "check": "What check ran and what it found, or 'none on record'.",
  "result": "What changed as a result.",
  "ai_contribution": "What the agents did.",
  "human_contribution": "What the author did.",
  "inferred": "Anything in this record that is inferred and not shown.",
  "conflicts": "Evidence that disagrees, or an empty string.",
  "open_question": "What only the author can settle, or an empty string.",
  "requirements": ["R10", "R14"],
  "evidence": ["P01-S004-E01", "P01-S004-E03"]
}
```

`chosen_by` is `person`, `assistant`, `joint` or `unknown`.

## Claims

`assembly/claims.json`: `{ "claims": [ ... ] }`. A claim is one statement the case study may make.

```json
{
  "id": "P01-C01",
  "batch": 1,
  "wording": "The statement, worded as it could appear in the case study, in the author's first person where it is about the author.",
  "type": "fact",
  "category": "decision",
  "evidence": ["P01-S004-E01"],
  "decisions": ["P01-D01"],
  "limitations": "What the evidence does not establish.",
  "disclosure": "clear",
  "status": "usable",
  "author_confirmed": false,
  "requirements": ["R10"],
  "traits": ["T01", "T08"]
}
```

| Field | Values |
| --- | --- |
| `type` | `fact` (the evidence shows it directly), `interpretation` (a reading of several items), `author-recollection` (stated by the author with no other evidence) |
| `category` | `context`, `problem`, `contribution`, `decision`, `ai-use`, `output`, `evaluation-result`, `outcome`, `intended-benefit`, `limitation`, `unknown` |
| `status` | `usable`; `qualify` (usable only with its limitation stated, which `limitations` must hold); `investigate` (not usable until a gap is answered); `do-not-use` |
| `disclosure` | `clear`; `generalize` (usable once names are replaced by descriptions, as the wording already does); `withhold`; `author-to-decide` |

- `output`, `evaluation-result`, `outcome` and `intended-benefit` are never merged. A file that was produced is an `output`. What a named check found is an `evaluation-result`. An `outcome` is a change for people or the organization and needs evidence of that change.
- A number in a claim needs its source item, what was counted and over what period.
- `traits` is optional: the traits in `traits.json` this claim shows the author acting on. The M2 and M3 reviews list the claims behind each trait.
- `author_confirmed` is set to `true` only by `casestudy confirm --apply`, from the author's tick on a confirmation sheet, or by `casestudy note` for a claim made from the author's own answer.
- A `fact` that is `usable` needs at least one evidence item that is not an agent's statement (`ai-completion-claim` or `ai-proposal`). Otherwise its status is `qualify`.

## Gaps

`assembly/gaps.json`: `{ "gaps": [ ... ] }`.

```json
{
  "id": "P01-G01",
  "batch": 1,
  "requirements": ["R02"],
  "missing": "What the sources do not establish.",
  "question": "The question for the author, answerable in a sentence or two.",
  "effect": "How the draft handles the gap until it is answered.",
  "status": "open"
}
```

`status` is `open`, `answered` or `accepted-limit` (the author has said it will stay unknown and the draft states it as a limit).

## Amendments

`assembly/amendments.json`: `{ "amendments": [ ... ] }`. One entry for each record a later batch adds or changes.

```json
{
  "batch": 2,
  "date": "261201",
  "record": "P01-C07",
  "change": "qualified",
  "summary": "What changed in the record and why, in one or two sentences.",
  "evidence": ["P01-S015-E04"]
}
```

`change` is `added`, `corroborated` (independent evidence supports the record), `qualified`, `corrected`, `withdrawn` or `confirmed` (the author ticked the claim on a confirmation sheet; written only by `casestudy confirm`). Every decision and claim whose `batch` is 2 or more needs an `added` entry.

## Working draft markers

In `draft/case-study-working.md`, every sentence ends with the claims it rests on, in square brackets before the full stop or at the end of the list item: `I split the work into six projects [P01-C12].` Several claims share one bracket: `[P01-C12, P01-C14]`. After a quotation that ends the sentence, the marker follows the closing quote: `I asked: "Who decides?" [P01-C36]`.

- `check` fails a sentence in a paragraph or list item that has no marker. A marker covers its own sentence only, never the ones before it.
- A sentence that states nothing about the project, such as one that joins two marked sentences or the required sentence about how the page was made, ends with `[no-claim]`. A `[no-claim]` sentence may not hold a number. `check` counts them and the M3 review lists them.
- Headings, the lines of a fenced block, tables and a lead-in that ends with a colon need no marker.
- `casestudy publish` removes the markers and every `> AUTHOR TODO:` line to write `case-study.md`.

## Answers file

The input of `casestudy note`. Write it in the session scratchpad; the command turns it into the author note and its records. An unknown key, or a claim, decision, gap or requirement that does not exist, fails the command before anything is written.

```json
{
  "topic": "author-answers",
  "description": "One sentence for the note's frontmatter.",
  "answers": [
    {
      "heading": "who else has used the structure",
      "question": "The question as asked.",
      "answer": "The option label the author chose, or their typed words, verbatim.",
      "typed": false,
      "option": "The description of the chosen option as offered. Leave out for a typed answer.",
      "stage": "evaluation",
      "shows": "One sentence on what the answer establishes.",
      "limitation": "Optional. Defaults to saying the answer was chosen from options the agent wrote.",
      "requirements": ["R19"],
      "claim": {
        "wording": "A new claim.",
        "category": "limitation",
        "limitations": "",
        "requirements": ["R19"],
        "decisions": [],
        "traits": ["T07"]
      },
      "disclosure": { "P01-C31": "clear" },
      "amend": [{ "record": "P01-D12", "change": "corrected", "summary": "What changed and why." }],
      "gaps": { "P01-G03": { "status": "answered", "missing": "Nothing." } }
    }
  ]
}
```

- `heading`, `question`, `answer`, `stage` and `shows` are required for each answer; the rest are optional.
- `claim` adds one claim of type `author-recollection`, confirmed by the author, with an `added` amendment. A claim in the category `problem`, `contribution`, `decision`, `evaluation-result`, `outcome` or `intended-benefit` needs `"typed": true`: ask that question with no options.
- `disclosure` sets a claim's disclosure and writes an amendment entry.
- `amend` writes an amendment entry for a change you make by hand to a decision or to a claim's wording. Make that change after the command runs.
- `gaps` updates the named fields of a gap: `status`, `missing`, `question` or `effect`.

## Confirmation sheet

`casestudy confirm <dir>` writes `author-notes/YYMMDD-claim-confirmation.md`: one line for each claim the working draft cites that the author has not confirmed.

```markdown
- [ ] P01-C12: I split the work into six projects. Correction:
```

- The author ticks a line (`- [x]`) to confirm it, leaves it empty when they cannot, or writes a correction after `Correction:` and leaves the line unticked. Only the author marks the sheet.
- `casestudy confirm <dir> --apply <sheet>` registers the marked sheet as the next batch, writes its evidence file with one item per marked line, sets `author_confirmed` on each ticked claim with a `confirmed` amendment, and sets each corrected claim to `investigate` until it is amended.
- It writes nothing when a line names an unknown claim, when a claim's wording has changed since the sheet was written, or when a line is both ticked and corrected.

## Critique file

`draft/critique-<n>.md` is the critic's report, saved by the main session with frontmatter. After its findings it holds the heading `## Requirements` and one line for each requirement:

```markdown
- R05: unmet. No artifact from the work is on the page.
- R19: limit. "What the evidence showed" says no participants took part in the evaluation.
- R10: met.
```

- The ruling is `met`, `limit` (the page states the requirement as a limit) or `unmet`, followed by the reason.
- `check` and the M3 review read the rulings from the critique with the highest number. A later line for the same requirement, such as one added under "Verification", replaces an earlier one.
- `check` notes each requirement the latest critique does not rule on and each `must` requirement it rules `unmet`. The M3 review shows the ruling beside the count of cited claims.
