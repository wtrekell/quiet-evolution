---
name: ia-proposal
description: Produce an audited information architecture proposal for a large body of material (a folder of research, notes, documents, an archive, a content set) by orchestrating information-architect subagents. Two architects draft independently, argue to an explicit agreement, and a third audits the result adversarially, while the person reviews and course-corrects with the main session between rounds. The output is the information architecture, documented as a content inventory and audit sheet and a schema (IA structure, taxonomy and vocabulary, content model, metadata), plus a prose proposal that argues for it (stated audiences and their needs, the approach and why, how the grouping serves those needs, governance, limits), with every claim citing a script-built inventory and every item read. Use it whenever someone wants an IA proposal, review or rationale for how a body of work should be organized, asks for architects to work out a structure and audit it, or wants the reasoning behind a taxonomy rather than just a structure, even if they never say "IA proposal". Not for one quick classification question, and not for navigation, page or search design or anything else built from the IA; those come after, as separate steps.
---

# IA proposal

Produce an audited IA proposal for a body of material too large to read in one sitting, so architects read it in batches. The main session (you) coordinates and talks to the person; `information-architect` subagents do the reading and the writing, by the method in their agent file. This skill sets only the order, the files and the checks. Agreement between two architects tests each one's judgment, and an adversarial audit tests the agreement. The architects propose; they don't decide anything. The person course-corrects between rounds.

`S` is this skill's folder. `F` is the folder the proposal covers. `W` is the working directory: use the one the person names, otherwise `<F>-ia-proposal/` beside the folder. Tell the person which you chose. Nothing is ever written inside `F`.

Read `references/briefs.md` before the first dispatch, and send its briefs as written with the fields filled. Read `references/proposal.md` only if you need to judge whether a file meets the format.

## Your role

- Relay paths, not content. Agents write their files in `W` and read each other's work there; you pass them paths and short messages. After each step, check that the files the brief names exist. Don't read the material yourself.
- Keep every document name clear of the pattern `^(REPORT|SUMMARY|FINDINGS|ANALYSIS).*\.md$` (any case). Claude Code refuses to let a subagent write a file whose name matches it.
- Treat each agent's reply as a lead. Before you tell the person anything an agent claims, check it in the file or the inventory.
- Take the person through open questions one at a time: the question, why it matters, and, for a decision that is theirs, the architects' recommendation and its evidence. For a fact the material doesn't state, give what would settle it, not an answer. Record what the person says in `W/course-corrections.md`, with the date and their words. Every later brief points agents to that file.

## Steps

### 1. Frame and inventory

Take any goals, audiences or constraints the person stated; don't interview them beyond step 2, because the architects list what is unstated as open questions. When this is a new proposal for material an earlier proposal covered, carry into the new `W/course-corrections.md` only the person's goals, audiences and exclusions from the earlier one. Its decisions about tags, projects, grain, names or vocabulary were made over that proposal's structure, and carrying them forward would settle the existing organization before the content is grouped. Then run:

```bash
python3 -I <S>/scripts/inventory.py <F> --out <W>/inventory.json --blind-out <W>/inventory-blind.json
```

The blind copy has no paths; architects use it until their content groups are locked (step 4). It prints the summary only. Tell the person the item count and the breakdown by kind in one or two lines.

### 2. Questions the folder names raise

Run:

```bash
python3 -I <S>/scripts/folder_questions.py <W>/inventory.json --term <word> ...
```

Pass as `--term` each word in the person's goals or constraints that a folder could be named with, such as a stage, a quality level or a status. The script reads only paths and content hashes and lists layouts that share content, folders holding the same content under different names, near-identical names, names that say nothing, and folders named with a term.

From its output, put to the person only the questions whose answer would change the structure: which layout is the main one, whether two names mean the same thing, what a folder that says nothing holds, and what a folder named with one of their terms should mean. Leave versions, typos inside one project and other cosmetic variants to the architects. Take the person through the questions one at a time as in "Your role". Record an answer that excludes or scopes material in `W/course-corrections.md` (and its patterns in `W/excluded.txt`, step 3). Record an answer about what a folder or name means in `W/folder-answers.md`, which architects read only after their content groups are locked, because it describes the existing organization.

### 3. Document every item

Every item is read before anything is designed, and agents read only markdown. Every item that isn't already a markdown file (documents, images, presentations, spreadsheets, audio, video, plain text, JSON and other data) needs a markdown version first, written by Proteus's converters: `proteus to-md` for documents and data, `image` for images and `transcribe` for audio and video. Check each one's options and run it with `--dry-run` before running it. Copy those items into `W/documented/`, keeping each item's path relative to `F`, and run the converters on the copy, never on `F`. If Proteus has no converter for a format, tell the person which items and format, and stop; don't convert them another way. If a converter needs something you can't supply, such as a key or a login, tell the person exactly what it needs and wait. Then run:

```bash
python3 -I <S>/scripts/coverage.py <W>/inventory.json --docs <W>/documented --out <W>/coverage.json [--exclude <W>/excluded.txt]
```

A markdown version (`.md`) counts for an item when it sits in the item's copied folder, or in a folder the converter made directly inside it, names the item's file in a frontmatter `source` field, and holds text beyond image links. Only `.md` items in `F` count as they are. The script exits 1 and lists every item without one. If the converter writes no `source` field, tell the person that is what's missing and stop; don't edit the converter's output. When the person excludes items, record their words in `W/course-corrections.md` and the matching glob patterns, one per line against the item paths, in `W/excluded.txt`, and pass `--exclude`. Don't go on until it exits 0.

Then build the reading view, the only thing architects and auditors read:

```bash
python3 -I <S>/scripts/reading_view.py <W>/inventory.json <W>/coverage.json --out <W>/reading --meta-out <W>/metadata.tsv --keep-fields <fields> --meta-fields <fields> [--meta-sections <names>] [--hashtag-lines]
```

List the frontmatter field names in use with `grep -rhoE --include='*.md' '^[A-Za-z0-9_-]+:' <F> <W>/documented | sort | uniq -c`. Pass as `--keep-fields` the fields that state facts about the item itself (title, author, dates, place). Pass as `--meta-fields` the fields that classify it (tags, categories, keywords, project, collection, status): they are the material's existing organization, which the architects group the content without and then test, so they go to `W/metadata.tsv` with each item's path and not into the batches. Leave out the fields that describe the conversion (model, sizes, run timestamps).

Classification also hides in the text. Find tag lists and category labels written into item bodies with `grep -rhoE --include='*.md' '^\*\*[^*]+\*\*:?[[:space:]]*$|^#{1,6} .*[Tt]ags?.*$' <F> <W>/documented | sort | uniq -c | sort -rn | head -40` and `grep -rlE --include='*.md' '^#[^[:space:]#]+' <F> <W>/documented | wc -l`. Pass the names of sections that hold tags or categories (for example `Relevant Tags`) as `--meta-sections`, and pass `--hashtag-lines` when any lines are made only of `#tags`. After building, check that none remain: `grep -nE '^#[^[:space:]#]+' <W>/reading/batch-*.md | head`.

The view shows items by id only, with no paths or file names, drops converter metadata and image paths, keeps OCR lines only where they add to the description or to a note linking the image, and splits the result into batches. Check `W/reading/dropped-ocr.tsv` by its scores, not by reading the material; if lines that carry meaning were dropped, raise `--threshold` and rebuild. Don't dispatch the drafts until the view is built.

### 4. Two independent drafts

Each draft runs in two phases, so the content groups are fixed before the architect sees the existing organization. Dispatch two `information-architect` subagents in the same message with the first Draft message, as A and B. Keep their agent IDs; every later step resumes them with SendMessage. Don't tell either what the other wrote, and don't pass either anything from `W/metadata.tsv`, `W/inventory.json`, `W/folder-answers.md` or the paths until its groups are locked.

When both reply, check each one's reading and grouping, and lock the groups:

```bash
python3 -I <S>/scripts/read_check.py <W>/coverage.json <W>/draft-<A|B>/content-inventory.csv --groups <W>/draft-<A|B>/content-groups.md --save-lock <W>/locks/<A|B>.json
```

It exits 1 and lists by id every item with no row, or whose `holds` or `content_group` field is empty, and saves no lock. Send that list to the architect to read, group and record, and rerun until it exits 0. Then test the existing organization against each architect's groups:

```bash
python3 -I <S>/scripts/org_check.py <W>/metadata.tsv <W>/draft-<A|B>/content-inventory.csv --out <W>/draft-<A|B>/org-check.tsv
```

It writes one row per existing term (each metadata field, each folder and each file-name prefix) with its verdict against the content group it overlaps most: `agrees`, `splits`, `merges` or `scattered`, and prints each content group that no existing term agrees with. Then send each architect the second Draft message. When both reply, confirm the groups didn't move:

```bash
python3 -I <S>/scripts/read_check.py <W>/coverage.json <W>/draft-<A|B>/content-inventory.csv --groups <W>/draft-<A|B>/content-groups.md --lock <W>/locks/<A|B>.json
```

If it lists changed groups, send the architect the list: it restores the locked groups, and records any regrouping it wants as a finding in the proposal instead. Don't start step 5 until both exit 0.

### 5. Agreement

Run the rounds in `briefs.md`: each critiques the other's draft, A merges, B reviews, and A and B each end their file with "AGREE" or "OBJECT". Agreement means both last files end with "AGREE"; check each file's last non-blank line with `grep -v '^[[:space:]]*$' <file> | tail -n 1`, not the replies.

Cap it at three merge-and-review rounds. If they still object at the cap, stop the rounds and send A the Alternatives brief: each remaining objection goes into the proposal as a stated alternative, with both positions argued. Don't ask either agent to concede.

The joint sheet carries A's locked groups. After every merge, and after any later revision (steps 6 and 8), check both drafts against their locks as in step 4, and the joint sheet against A's lock, then run `org_check.py` on the joint sheet:

```bash
python3 -I <S>/scripts/read_check.py <W>/coverage.json <W>/content-inventory.csv --lock <W>/locks/A.json
python3 -I <S>/scripts/org_check.py <W>/metadata.tsv <W>/content-inventory.csv --out <W>/org-check.tsv
```

Send any changed groups back to the agent that wrote the file, as in step 4.

If resuming an agent fails, dispatch a new `information-architect` with the common block and point it at the files; they hold the whole state.

### 6. Open questions

Gather the open questions from the proposal and the agents' replies, then take the person through them. If what the person says changes the schema or the proposal, send it to A to apply before the audit. When the person gave exact wording, check that it is in place with `grep`. Otherwise, send B a review round, which doesn't count toward the cap.

### 7. Adversarial audit

Dispatch a new `information-architect` with the first Audit message, which groups the content blind. When it replies, check and lock its grouping and test the existing organization against it:

```bash
python3 -I <S>/scripts/read_check.py <W>/coverage.json <W>/audit-groups.csv --save-lock <W>/locks/audit.json
python3 -I <S>/scripts/org_check.py <W>/metadata.tsv <W>/audit-groups.csv --out <W>/audit-org-check.tsv
```

Then send the second message by SendMessage, and only after it replies, the third. After the third, check `audit-groups.csv` against `W/locks/audit.json`. A fresh agent audits every time, so no audit is anchored on a previous one; before a new audit, rename `W/audit-groups.csv`, `W/audit-org-check.tsv` and `W/locks/audit.json` with the same `-<n>` suffix as `audit.md` (step 8).

### 8. Review with the person

Give the person the verdict paragraph from `audit.md` and the findings marked as breaking the structure, then take them through what to change, one item at a time, recording their course corrections.

Then ask the person to review the proposal itself before they decide. Give them the full paths to `proposal.md`, `schema.md`, `content-inventory.csv` and `audit.md`, with a short summary of the structure (the top-level groups with a line on each, how items are placed, the metadata fields, and what is left for them to fill in), and ask them to read the files and approve the proposal or name changes. The person can't accept what they haven't been given: don't ask whether they accept until they have the files, and record their approval in `W/course-corrections.md` in their words.

If the person wants changes, send the course corrections to A and B to revise and agree (step 5, with the corrections as the critique), then rename `W/audit.md` to `W/audit-<n>.md` (1 for the first audit, 2 for the next) and run a fresh audit (step 7). Repeat until the person accepts the proposal.

### 9. Stop

The skill ends at an accepted, audited proposal. Tell the person where `content-inventory.csv`, `schema.md`, `proposal.md`, `org-check.tsv`, `audit.md`, `course-corrections.md` and `agreement/` are. Anything built from the IA is a separate step the person starts; don't start it.
