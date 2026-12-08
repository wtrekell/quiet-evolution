# Subagent briefs

Fill the braces and send the brief as the subagent's prompt. Each agent's definition holds its method; the brief sets the files, the boundaries and the reply. `{scratchpad}` is the session scratchpad the system prompt names; a hook blocks scratch files anywhere else under `/tmp`.

## evidence-extractor

```text
Extract evidence from one source for case-study project {project-id}.

- Source: {source-id}, at {source-path}. Read it; never change it.
- Project record, for what the case is about: {dir}/project-record.md
- Record format and vocabularies: {repo}/.claude/skills/case-study/references/records.md, section "Evidence file". Read it before writing.
- Requirements the evidence is tagged against: {repo}/.claude/skills/case-study/references/requirements.json
- Traits the author's conduct is tagged against: {repo}/.claude/skills/case-study/references/traits.json
- Write one file and nothing else: {dir}/evidence/{source-id}.json. Scratch output, if you need any, goes only in {scratchpad}/{source-id}/; read anything large there in slices.
- Check your file with: python3 -I {repo}/.claude/skills/case-study/scripts/casestudy.py check {dir} --no-rehash
  Fix every fail line that names {source-id} and rerun until none remain. Ignore lines about other sources.

Reply with: the number of items, the files you read in full and the files you only searched, the three items you judge most important, any internal project names, people's names or unreleased product names you saw, and anything in the source that contradicts the project record. Under 300 words.
```

## case-study-writer

First draft:

```text
Write the working draft of the case study for project {project-id}.

- Claims register, the only statements you may make: {dir}/assembly/claims.json
- Decisions, for the structure of the decision sections: {dir}/assembly/decisions.json
- Gaps, for what must be stated as unknown or left as AUTHOR TODO: {dir}/assembly/gaps.json
- Evidence files, for exact quotes when a claim's wording needs one: {dir}/evidence/
- Project record: {dir}/project-record.md
- Terms that must not appear: {dir}/withheld-terms.txt
- Traits the claims are tagged with: {repo}/.claude/skills/case-study/references/traits.json
- Page structure and writing rules: {repo}/.claude/skills/case-study/references/case-study-page.md. Read it before writing.
- Marker format: {repo}/.claude/skills/case-study/references/records.md, section "Working draft markers".
- Write two files: the page, {dir}/draft/case-study-working.md, and the details file for granular items kept off the page, {dir}/draft/details.md

Reply with: the page in three sentences, the decisions you selected and why, the decisions you left out, the number of AUTHOR TODO lines and what each needs, and any claim whose wording is wrong or too weak to state plainly. Under 250 words.
```

Revision:

```text
Revise {dir}/draft/case-study-working.md for the critique in {dir}/draft/critique-{n}.md.

Fix every Blocker and Warning that the claims register can support. Fix an overstated sentence by cutting it or narrowing it to its claim, not by adding a qualifier. Where a finding needs a fact the register does not hold, don't write the fact: leave one `> AUTHOR TODO:` line that names it. Don't add a sentence without a claim marker. Keep to the same inputs and rules as the first draft, including the length limits.

Reply with: each finding and what you did about it, in one line each.
```

## case-study-critic

```text
Review the case-study draft for project {project-id} as a skeptical senior hiring reader, in the two passes your definition gives. The target role is in {dir}/project-record.md.

- Draft: {dir}/draft/case-study-working.md
- Claims register: {dir}/assembly/claims.json
- Decisions: {dir}/assembly/decisions.json
- Evidence files: {dir}/evidence/
- Gaps: {dir}/assembly/gaps.json
- Standard: {repo}/.claude/skills/case-study/references/case-study-page.md, {repo}/.claude/skills/case-study/references/requirements.json and {repo}/.claude/skills/case-study/references/traits.json
- Terms that must not appear: {dir}/withheld-terms.txt

Report in the format your definition gives. You edit nothing.
```

Verification, after the fixes for the last critique:

```text
Verify the fixes made to the case-study draft for project {project-id} after {dir}/draft/critique-{n}.md.

- Published page, the text a reader receives: {dir}/case-study.md
- Draft with claim markers: {dir}/draft/case-study-working.md
- Claims register: {dir}/assembly/claims.json
- Evidence files: {dir}/evidence/
- Terms that must not appear: {dir}/withheld-terms.txt

For each numbered finding in that critique, reply "fixed", "partly fixed" or "not fixed" with the sentence you checked. For each sentence changed by a fix, open the claim it cites and confirm the sentence says no more than the claim. Report any Blocker a fix introduced, including a fix that buried a sentence in qualifiers. Raise no finding outside the fixes. For each requirement whose ruling a fix changed, write the new ruling line in the form the critique uses (`- R05: met. <reason>`). End with one verdict for the page as it stands: Ready, Needs revision or Not ready. You edit nothing.
```
