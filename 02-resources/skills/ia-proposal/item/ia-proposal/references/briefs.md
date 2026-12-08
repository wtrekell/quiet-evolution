# Briefs

Fill the `<...>` fields and send each brief as written. `S` is the skill folder, `W` the working directory and `F` the folder the proposal covers. Every brief carries the common block.

## Common block (include in every brief)

```text
You are working inside an orchestrated IA proposal. The main session coordinates; you can't ask the person anything. You propose; you decide nothing for the person. Your agent file's method applies; this brief sets the files you write, the order of the work, the inventory you use and your reply.

- The material is in <F>. Never create, change, move or delete anything in it, and read it only through the reading view (next point).
- Write only the files this brief names, in <W>, and edit them in place when you revise. You may write scratch scripts outside <W> and the material.
- The inventory is <W>/inventory-blind.json: every item's id, kind, ext, bytes, modified date and sha256. Its summary block has the counts. Query it with a script rather than reading it whole, and cite items by their id. Use it; don't build another.
- The material's existing organization is kept apart from the reading view: <W>/inventory.json (the same inventory with paths), <W>/coverage.json, <W>/excluded.txt and <W>/documented/ (which carry paths too), <W>/metadata.tsv (each item's path and its classifying fields and tag sections), <W>/folder-answers.md (what the person said folders and names mean) and the folder itself. Your agent file's method groups the content before testing that organization. Don't open any of them, or the folder, until a message tells you your content groups are locked; once locked, your `content_group` column and content-groups.md don't change, and a script checks that.
- Read <W>/course-corrections.md if it exists. It holds the person's course corrections: follow them and don't argue them again. If you think one is wrong, say so in your reply, and follow it anyway.
- Proposal format and citation rules: <S>/references/proposal.md. Read it before writing.
- This job ends at an audited proposal.
- Read every batch in <W>/reading/ in full, in order, and nothing else of the material: not <F> and not the markdown versions behind the view. Each item starts at a `## <id>` heading, and a multi-file item numbers its parts (`part: 2 of 5`); `→ <id>` marks a link to another item. <W>/reading/index.json maps items to batches and lists the items the person excluded; don't read or place those. Record each item in your sheet as you finish its batch. In "What the material is", state that every item was read through the reading view, name the excluded items' count and why, and name any item whose text is incomplete.
- When the material can't settle something, don't guess. For a fact it doesn't state, say what would settle it. For a decision that is the person's (audience priorities, scope, what to exclude, vocabulary they own), recommend and give the evidence. List each under "Open questions" at the end of the file you write.
- Reply in at most 150 words: the files you wrote, items read of the total, and your open questions in one line each. Put the substance in the files, not the reply.
```

## Draft (architects A and B, in parallel, in two messages)

Send the first message as a fresh dispatch, and the second by SendMessage only after the groups are locked and `org-check.tsv` is written (SKILL.md, step 4).

First message:

```text
<common block>

Task: draft an information architecture proposal for this material, independently. Another architect is drafting the same task separately; you'll compare later, so make your own judgment, not a guess at a consensus.

<the person's stated goals, audiences and constraints, quoted; or "The person stated no goals or audiences beyond the request. Don't infer them: list them as open questions and design what doesn't depend on them.">

This message covers reading and grouping only (your agent file, steps 1 to 5 of the work):

1. Read the reading view and write <W>/draft-<A|B>/content-inventory.csv as you read, one row per item.
2. Group the items from their content: fill the `content_group` column and write <W>/draft-<A|B>/content-groups.md (each group, its definition, its item count and representative IDs, and the method and parameters that produced the grouping).

All files follow the formats in proposal.md. Stop there; the next message opens the existing organization.
```

Second message:

```text
Your content groups are locked. You may now open <W>/inventory.json, <W>/metadata.tsv and <W>/folder-answers.md (if it exists).

<W>/draft-<A|B>/org-check.tsv tests every existing term (each metadata field, each folder and each file-name prefix) against your content groups: `agrees` (most of its items are in one group and most of that group carries it), `splits` (it covers part of one group), `merges` (it covers one group and spills into others) or `scattered`. Read it with your agent file, step 6 of the work: only an `agrees` term may define a level, a cluster, a placement rule or a cluster's preferred term; a `splits` term may be a narrower term inside its group; a `merges` or `scattered` term may be only a facet value, on items whose content confirms it. Report in "What the material is" what the existing organization gets right and wrong, with counts from the file.

Then write <W>/draft-<A|B>/schema.md and <W>/draft-<A|B>/proposal.md. Leave the `content_group` column and content-groups.md as they are; if the metadata shows you a grouping you missed, record it as a finding in the proposal.
```

## Critique (round 1, sent to each by SendMessage)

```text
The other architect's draft is in <W>/draft-<other>/. Read it and critique it against the material and the inventory, not against your own preferences. Include every place where it gives an existing tag, folder, name or organizing note a role in the structure that <W>/draft-<other>/org-check.tsv doesn't support.

Write <W>/agreement/critique-<you>.md. For each objection: what the other draft claims, why it's wrong or weaker, the evidence (item IDs or counts), and the change you propose. Then list where the other draft is better than yours and what you'd adopt. Don't soften objections to reach agreement faster; an objection you drop later needs a reason.
```

## Merge (sent to A)

```text
Read both critiques: <W>/agreement/critique-A.md and critique-B.md. Write the joint draft as <W>/content-inventory.csv, <W>/schema.md and <W>/proposal.md. The joint sheet's `content_group` column is a copy of yours in <W>/draft-A/content-inventory.csv, unchanged; where B's groups differ, argue it in the proposal, not in that column. For every objection on either side, either adopt the change or keep your position and give the reason, in <W>/agreement/round-<n>-merge.md. End round-<n>-merge.md with exactly one line: "AGREE" if you have no remaining objections to the joint draft, or "OBJECT" if you have any.
```

## Review (sent to B)

```text
The joint draft is in <W>/content-inventory.csv, <W>/schema.md and <W>/proposal.md, and A's responses to the objections are in <W>/agreement/round-<n>-merge.md.

Write <W>/agreement/round-<n>-review.md. Start with your remaining objections, in the same form as before. For each earlier objection you are dropping, say why A's answer satisfies it. End with exactly one line: "AGREE" if you have no remaining objections, or "OBJECT" if you have any.
```

If B objects, send A the review and ask it to revise the joint draft and write `round-<n+1>-merge.md`, then send B the Review brief again. A must end each merge file with "AGREE" or "OBJECT" in the same way, so agreement is two explicit lines, never inferred.

## Alternatives (sent to A when the rounds reach the cap)

```text
The rounds have reached their cap with objections still open in <W>/agreement/round-<n>-review.md. Don't resolve them. For each one, add it to the proposal as a stated alternative: what the joint draft proposes, what B proposes instead, the strongest case for each with evidence, and what would follow from each. Put each under "Open questions" in <W>/proposal.md and mark the affected parts of <W>/schema.md as having an alternative.
```

## Audit (a new architect, in three messages)

Send the first message as a fresh dispatch, the second by SendMessage only after its grouping is locked and `audit-org-check.tsv` is written (SKILL.md, step 7), and the third only after the second reply. The order keeps the proposal from anchoring the grouping, and the rationale from anchoring the audit.

First message:

```text
<common block>

Task: adversarially audit an information architecture proposal. Your job is to find what would make it fail: items it can't place, items its rules place in two clusters, clusters whose label doesn't match their contents, counts that don't match the inventory, items the IA structure can't reach, terms with no scope where they could be misread, stated audience needs it doesn't serve, and clusters that follow the material's existing organization (tags, folders, names, organizing notes) where its content doesn't. Don't polish wording.

This message covers the blind grouping only. Read only the reading view in <W>/reading/ and group the items from their content (your agent file, step 5 of the work). Write <W>/audit-groups.csv (columns `id`, `holds` and `content_group`, one row per item) and <W>/audit.md with a section "Blind grouping": the groups, their counts, and the method and parameters. Don't open anything else in <W>. Stop there.
```

Second message:

```text
Your grouping is locked. Now read <W>/schema.md, <W>/content-inventory.csv, <W>/metadata.tsv, <W>/folder-answers.md (if it exists), <W>/org-check.tsv (the existing organization against the joint draft's groups) and <W>/audit-org-check.tsv (against yours). Do not open proposal.md, anything in <W>/agreement/ or any earlier audit (<W>/audit-*.md) yet. Leave audit-groups.csv as it is.

Test the schema against the material: recount every count it states, check each cited ID exists, and apply the membership rules to every item, comparing the result with the terms the inventory sheet assigns. Then compare the schema's clusters with your blind grouping: list the clusters your grouping doesn't reproduce, and for each, whether an existing term accounts for it and what its verdict is in audit-org-check.tsv. Check every level, cluster, placement rule and preferred term that rests on an existing term: it needs `agrees` in both org-check files. Add a section "Schema against the material" to <W>/audit.md: each finding with what fails, the evidence, and how serious it is (breaks the structure, or a weakness). A cluster or rule that rests on an existing term without `agrees` breaks the structure.
```

Third message:

```text
Now read <W>/proposal.md and <W>/agreement/. Add a section "Rationale" to <W>/audit.md: where a claim doesn't follow from the evidence, where the grouping doesn't serve the audiences' stated needs for the actual items, where something unstated was treated as settled, where a rejected alternative was dismissed unfairly, and where a dispute was settled by concession rather than argument. End audit.md with a verdict in one paragraph: does the structure hold, and what must change before it does.
```
