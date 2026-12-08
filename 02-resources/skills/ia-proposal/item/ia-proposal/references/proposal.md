# The IA proposal

The deliverable is three files in the working directory: `content-inventory.csv`, the items as read and audited; `schema.md`, the structure itself; and `proposal.md`, the argument for it. They are separate so the auditor can test the structure against the material before reading the reasoning.

## Evidence and citations

Every claim about the material points to the inventory, so it can be checked without re-reading the material.

- Cite items by inventory ID in backticks: `i-3fa2c1d9e0`. Give two or three representative IDs for a claim, not all of them.
- Counts taken from the inventory say what was counted: "212 of the 1,480 items are PDFs (inventory, kind = document)".
- Counts that come from reading say so: "31 of the 60 notes discuss onboarding (by reading)". The proposal states its coverage once, in "What the material is": every item was read through the reading view, apart from the items the person excluded, with their count and the reason.
- Never state a count you didn't take. If a claim rests on judgment rather than a count, say so.

## `content-inventory.csv`

One row per inventory item, written as each item is read. Columns, in this order, with a header row:

- `id`: the inventory ID.
- `holds`: what the item contains, in one sentence, from reading it.
- `audit`: its usefulness to the stated audiences, accuracy, tone and overall effectiveness, and any quantitative finding (duplicate, stale, orphan).
- `content_group`: the group its content puts it in, assigned before the existing organization was read (see `content-groups.md`).
- `terms`: the taxonomy terms and cluster assigned to it, separated by `;`.

## `content-groups.md`

Each architect's grouping of the items from their content alone, written before reading paths, file names or `metadata.tsv`: each group with a one-sentence definition, its item count and two or three representative IDs, then the method and parameters (the script, its features and thresholds) so the grouping can be rerun. It stays in the architect's draft folder, and a lock fixes it and the `content_group` column once written.

## `org-check.tsv`

Written by `org_check.py`, not by an architect: each existing term (metadata field, folder, file-name prefix) against the content groups, with its verdict (`agrees`, `splits`, `merges`, `scattered`). `schema.md` and `proposal.md` cite it for every role an existing term plays: only an `agrees` term defines a level, a cluster, a placement rule or a cluster's preferred term.

## `schema.md`

The structure, stated so a script or a reader could apply it. Lists, tables and diagrams are right here.

- The organizing model in one sentence.
- The IA structure: each cluster (category, facet value or sequence, as the model has them) with its label, a one-sentence definition, the membership rule that settles whether an item belongs, the representative item IDs placed in it, and its count; then the same structure as a Mermaid diagram.
- The taxonomy and controlled vocabulary: preferred terms, the variants they replace, broader, narrower and related terms, and scope notes where a term could be misread.
- The content model: the content types, the information each holds, and how the types link.
- The metadata scheme: each field, its allowed values or vocabulary, and which content types it applies to.
- Relationship types, if the model has any: name, direction, and what may link to what.

## `proposal.md`

Prose, written for the person who owns the material. Each section argues; none is a bullet list. Headings, in this order:

1. **Purpose and audiences.** Who the body of work serves, the tasks and questions they bring, and what they need from it, as the person or the material they named states it. List what they didn't state under "Open questions".
2. **What the material is.** What the inventory and the reading show: size, kinds, spread across folders and years, duplicates, what could not be read, the groups the content forms and the vocabulary actually in use, the existing organization (folders, file names, tags, organizing notes in the material) and where it agrees and disagrees with the content groups, with counts, the gaps, and the qualitative audit (what is useful to the stated audiences, accurate and effective, and what isn't). State coverage here.
3. **The approach.** The organizing model chosen and why it fits the stated audiences and this material. Name the alternatives considered and why each was rejected, fairly enough that the person could disagree.
4. **How the grouping serves the audiences' stated needs.** The core of the proposal. For each stated audience need, walk through where the structure groups what serves it, what that audience would expect to find together, and where the structure meets or breaks that expectation, with item IDs.
5. **Taxonomy and vocabulary.** Why the categories are drawn where they are, with the content groups each one rests on and any existing term it keeps because the content confirms it, the hard boundary cases and how the membership rules settle them, and why the preferred terms were chosen over the variants.
6. **Relationships and content model.** How items and content types connect, and what the metadata lets someone find.
7. **Governance.** How the structure holds up as material is added, moved or retired: who owns it, how the vocabulary is reviewed, and what rule settles a new item that fits nowhere or everywhere.
8. **Limits.** What this proposal claims without participant testing, which claims would need it, and what that research would add.
9. **Open questions.** For a fact the material doesn't state, what would settle it. For a decision that is the person's, the recommendation and the evidence for it. Each disagreement left at the round cap as a stated alternative with both cases argued. This is the one section that may be a list.

How the architects reached agreement is recorded in `agreement/`, and the audit in `audit.md` (see `briefs.md`); neither is part of the proposal.
