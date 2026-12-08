# Stages

Read the section for the stage you are running. `<dir>` is the project folder, `case-studies/P<nn>-<slug>`.

In every stage, keep large reading out of the main session. Give a subagent the path of any reference document, raw source or scratch file over about 300 lines, and ask it to return only its conclusions, the file paths and one verbatim quote for each conclusion. Name the session scratchpad in its prompt as the only place for its scratch files; a hook blocks them anywhere else under `/tmp`. Read a file into the main session once; don't read it again after an edit.

## Contents

- [select](#select)
- [intake](#intake)
- [capture](#capture)
- [assemble](#assemble)
- [draft](#draft)
- [review](#review)

## select

Purpose: decide which body of work becomes the case study, and write down what is known about it before any evidence is extracted.

1. Survey the material the author named in a subagent. Tell it to use the material's own indexes, histories and manifests first, to open no raw logs, and to return the candidate bodies of work, the files it read and one verbatim quote for each candidate.
2. Write or update `case-studies/portfolio-direction.md` from the sections already in it: target role and what it asks a portfolio to show, the candidate bodies of work, a coverage table, the selection and its reasons, what the selected case adds beside the portfolio's other cases and whether it is a lead case or a supporting one, and what was held and why. Mark a cell `Unknown` when you did not read enough to judge it. Coverage cells are never summed into a score. Permission and truth are gates, not strengths.
3. Prefer the candidate with the most consequential decisions by the author on record, a problem a design reader recognizes, checks whose results are on record, and a workable disclosure path. Ask the survey subagent which traits in `traits.json` each candidate's sampled prompts show the author acting on, and record them in the coverage table; a candidate that shows the author's conduct across more traits is the stronger one.
4. Apply two gates before selecting, and record the answer to each in the coverage table. A candidate that fails either one is held, unless the author, told which gate it fails, says to go on.
   - A result the author accepted or uses. Work that ended in output the author rejected, or that has not finished, has nothing to report at the top of the page.
   - An artifact from the work that may be shown: a structure, a screen, a diagram, a before and after. A reader has to see the work, not only read about it.
5. Ask the author to confirm the selection before creating the project. The selection is the author's decision, including in a run they asked to go through without stopping.
6. Create the project: `casestudy init case-studies P<nn> <slug> --title "<working title>"`.
7. Write `<dir>/project-record.md` and `<dir>/MANIFEST.md`. The project record holds context, period, project type and state, the author's role, collaborators, the AI relationship, constraints and information handling. Write `Unknown` where the survey did not show it. It is corrected as evidence arrives.
8. List the sources for the first batch in the project record, with the reason each was chosen.
9. Run `casestudy render <dir>`. Milestone M0: the author reviews `reviews/M0-selection-review.md`, which carries the project record and the registered sources, and `portfolio-direction.md`.

## intake

1. Run `casestudy intake <dir> <path> [<path> ...]`. Each path is one source: a session folder, a file, or a folder of files. Add `--kind author-note`, `artifact` or `repository` when it is not a session log.
2. One run is one batch. Put material that arrived together in one run.
3. Update the Provenance table in `<dir>/MANIFEST.md`.

## capture

Purpose: turn each source into evidence items a person can review, without interpretation beyond one sentence per item.

1. Run `casestudy status <dir>` and `casestudy check <dir>`; the note line names the sources with no evidence file.
2. Start one `evidence-extractor` subagent per unextracted source, in parallel, each with the brief in [briefs.md](briefs.md#evidence-extractor). Give each its source ID and path, the project record's path and the output path. Don't paste source text into the brief.
3. When all have returned, run `casestudy check <dir>`. Send each failure back to the subagent that owns the file, with the `fail` lines, until the check passes.
4. Read every evidence file's `summary` and `coverage`. If a file central to the source was `not-read` or only `searched`, and the summary shows the source matters, send the extractor back for it.
5. Add every internal project name, person's name and unreleased product name the extractors report to `<dir>/withheld-terms.txt`.
6. Run `casestudy render <dir>`. Milestone M1: the author reviews `reviews/M1-capture-review.md`.

## assemble

Purpose: show how the evidence goes together. This stage runs in the main session, because it reads across every source.

First batch:

1. Read every evidence file in `<dir>/evidence/` in full, once, and `project-record.md`. Don't build a combined copy of the evidence to read again; when a question needs a second pass over the items, give a subagent the evidence folder's path and the question.
2. Order the items by `when` and find the consequential moments: a choice between alternatives, a correction by the author, a rejection of output, a reversal, a failure and its recovery, a check that changed something.
3. Write `assembly/decisions.json`. One record per consequential decision, built only from items. Keep proposal, choice, implementation, check and result apart, and write `unknown` or `none on record` where the items stop. Put anything you inferred in `inferred`. Six to ten decisions is typical for a large body of work; record them all here and let the draft select.
4. Write `assembly/claims.json`. Tag each claim that shows the author acting on a trait in `traits.json` with that trait in `traits`. Tag only conduct: what the author did, decided, required, refused or changed, shown by the author's own words or a result. A lapse is tagged too, because how the author handled it is the evidence. A trait with no claim is absent from this project; don't stretch a claim to cover it and don't write a gap for it. Cover every requirement in `requirements.json` with at least one claim or a gap. Word each claim as narrowly as its evidence. Set `status` and `disclosure` for each. Claims about what was not measured or not shown are claims too, with category `limitation` or `unknown`. A `fact` whose evidence is only what an agent said it did or proposed (`ai-completion-claim`, `ai-proposal`) takes the status `qualify`, with the limitation that it is the agent's own account; `check` fails it as `usable`. Look first for the tool result or the author's words that show the same thing.
5. Write `assembly/gaps.json`. A gap is a requirement the sources do not meet, or a fact only the author knows. Each has one question the author can answer briefly.
6. Correct `project-record.md` where the evidence disagrees with it or fills an `Unknown`.
7. Ask the author every open gap question in one round, before M2 is presented and before anything is drafted. Ask a reason, a motive, a result or the author's part as an open question with no options; offer options only for a ruling (a disclosure, a yes or no). Record the round with one `casestudy note`. The draft is written once, from a register that already holds the author's answers.
8. Run the loop. Milestone M2: the author reviews `reviews/M2-assembly-review.md`.

Amendment mode, for batch 2 and later:

1. Read only the new evidence files, then the existing decisions, claims and gaps.
2. For each existing record the new evidence touches, decide: `corroborated` (independent support; add the items to its `evidence`), `qualified` (narrow the wording or add a limitation), `corrected` (the record was wrong; fix it), or `withdrawn` (set a claim to `do-not-use`). New records take the new batch number and the change `added`.
3. Record the author's answers to questions with `casestudy note <dir> <answers.json>`, described in [records.md](records.md#answers-file). It writes the note, registers it as the next batch, writes its evidence file, adds the claims, sets disclosure, closes gaps and writes the amendment entries. It refuses a claim about a reason, a result or the author's part unless the author typed the answer. It does not confirm claims; the confirmation sheet does. A note the author wrote as a file enters through `intake --kind author-note` instead.
4. Write one amendment entry per change. Leave untouched records alone.
5. Run the loop and present M2 again, pointing the author at the batch's amendment table.

## draft

Purpose: write the case study from the claims register.

1. Start the `case-study-writer` subagent with the brief in [briefs.md](briefs.md#case-study-writer).
2. When it returns, run `casestudy check <dir>` and send failures back to it.

## review

Purpose: find what a skeptical hiring reader would reject, fix it, and publish.

1. Start the `case-study-critic` subagent with the brief in [briefs.md](briefs.md#case-study-critic). It has not seen the drafting. Save its report as `<dir>/draft/critique-<n>.md` with frontmatter, keeping its `## Requirements` lines as written: `check` and the M3 review read the critic's ruling on each requirement from the latest critique.
2. Send the writer back with the critique: fix every Blocker and Warning it can from the register. A finding that needs a fact the register lacks becomes a gap and an `AUTHOR TODO` line, not new prose. Every fix is the writer's. The main session does not edit the draft, and does not change a claim so that a sentence can stand: when a finding shows a claim is wrong, amend the claim in the `assemble` stage and send the writer back.
3. Run a second critique only when the first had Blockers. Stop after two rounds and report what remains.
4. A later batch starts a new count of two only when it changes a claim the page cites or answers an `AUTHOR TODO`. A batch that only confirms claims or rules on disclosure needs no critique: send the writer the changed claims and verify once. When more than four critiques are on file for the project, `check` says so; stop and ask the author whether another round is worth it.
5. When fixes were made after the last critique, start the critic once more with the verification brief in [briefs.md](briefs.md#case-study-critic). It checks only whether each listed finding is fixed and whether a fix introduced an unsupported sentence, and it gives the verdict the page goes to the author with. Add its result to the last critique file under "Verification", with any ruling lines it changed; a later line for a requirement replaces an earlier one. Send what it reports as not fixed to the writer once. Do not verify again and do not start another round; list anything still unfixed for the author in the M3 hand-off.
6. Run `casestudy publish <dir>`, then the loop.
7. Run `casestudy confirm <dir>` and give the author the sheet it writes in `author-notes/`, with `case-study.md`. When the author has marked it, run `casestudy confirm <dir> --apply <sheet>`. A claim the author corrected is set to `investigate`: amend it in `assemble`, then send the writer back for the sentences that cite it.
8. Milestone M3: the author reviews `reviews/M3-case-study-review.md` and `case-study.md`. `casestudy milestone <dir> M3 approved` succeeds only when every cited claim is confirmed.
