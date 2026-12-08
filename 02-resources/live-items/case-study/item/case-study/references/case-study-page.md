# The case-study page

The structure is the one recommended in `reference/case-study-templates/261123-1910-2027-ux-case-study-structure.md`: "Lead with the project, your contribution, and the result. Explain the problem, then show selected decisions and evidence." It is a recommended structure, not a hiring standard. Adapt it; don't invent an activity to fill a section.

The page has two jobs and they pull against each other. It must say nothing the records don't support, and it must be worth a hiring reader's time. A page that is accurate and unreadable has failed as surely as one that is inflated. When a sentence overstates its claim, cut it or narrow it. Don't repair it by attaching a qualifier.

## Readers

- A recruiter reads the opening and little else. "Recruiters and hiring managers should be able to determine if you're a strong candidate by scanning your portfolio" (Toptal, a recruiter's account, updated August 2026). Nielsen Norman Group: "Include the most important points in the first two paragraphs on the page" (Pernice, "F-Shaped Pattern of Reading on the Web", 2017), and write so "Readers can stop reading at any point on the page and still come away with the main point" (Schade, "Inverted Pyramid: Writing for Comprehension", 2018). The title, subtitle, artifact and "At a glance" must carry the work, the author's part and the result on their own, most important first.
- A design leader or hiring manager reads the decisions. A reviewer of five years: "the write-up shows the activity and hides the reasoning", and "The two or three decisions that shaped the outcome deserve most of the page. The routine steps can be one line each" (`reference/hiring-perspectives/01-reddit-omerari-5-years-reviewing-portfolios.md`).
- Both include people outside design, and neither knows the project, its tools or its file names. Both discount unsupported numbers, unclear personal contribution, buzzwords, and an account that hides a failure the work had.

## Skeleton

```markdown
# [Title: a proper title that names the work (content rule 13)]

[One-sentence subtitle: the problem, the author's part and the result]

[An artifact from the work, with a caption: what to notice, what the author contributed]

## At a glance

- The work:
- My role:
- When:
- Result:
- AI:

## Why this work was needed

## [Decision heading that states the choice]

[Two or three decisions]

## What the evidence showed

## How the AI was set up

## Appendix: what remains and what comes next
```

The page's narrative ends before "How the AI was set up". `casestudy check` counts the narrative's words against the length limits and leaves those two closing sections out. It fails a draft with no title, no "At a glance", an "At a glance" missing one of its five items, or no closing sections, and notes a page with fewer than two or more than three decision sections.

"My role" comes first among what a reader checks: "Include a clearly stated role at the beginning of a case study" (Toptal, a recruiter's account), and a hiring manager quoted by Nielsen Norman Group asks: "Tell me the problem you were trying to solve, your role, any constraints, project timeline" (Krause, "5 Steps to Creating a UX-Design Portfolio", 2019). "When" gives the period and how long the work ran.

## Rules for content

1. Lead with the result. The title, subtitle and "At a glance" say what was made, the author's part and what state it is in before anything explains how. They hold no limits, caveats or process: a reader who stops there takes away the main point. When no outcome was measured, say what was delivered there; say why there is no outcome and what would measure it later in the page: "If you can't show outcomes, explain why (project was cancelled, metrics weren't tracked, NDA restrictions) and share what you learned or would measure differently" (Lyssna, April 2026). Never write an intended benefit as a result.
2. Select two or three decisions: the ones where the author's judgment changed the result. Prefer a judgment call that changed the result, such as a correction, rejection or reversal of AI output, over a smooth approval. They take most of the page. Everything else the project did gets one line or nothing. Name the unselected decisions in your reply, not in the page.
3. Give each decision a heading that states the choice, such as "Split one catch-all project into six", never "Ideation" or "Iteration".
4. Inside a decision, tell it as cause and effect: the question; what was on the table and where it came from; what the author chose and why; what it cost; what a check found. Say plainly who did what: "I" for the author, and for an agent its role in the work ("a second agent that audited the first") and what it did, where that bears on the decision. Its configuration belongs in "How the AI was set up", not in the decision. Leave out dates, housekeeping steps and moment-by-moment exchanges; they go in the details file (rule 12). "Team work is normal, but I need to know which decisions were yours" (the same reviewer).
5. Show the work. "Caption artifacts with what the reader should notice and what you contributed" (the structure guide). Use the first of these that the records allow. When it is not the first, also leave `> AUTHOR TODO:` naming the piece of the work the page needs:
   1. A piece of the work itself: a structure, a schema excerpt, a screen, a before and after, or, where the work specified how an AI behaves, example inputs with the outputs expected of it. A product manager at Figma: "Write out the precise prompts and outputs you have in mind" (LaBarre, "Shipping hype", Figma blog, 2023).
   2. The same piece with withheld names replaced and anything not cleared cut out.
   3. An excerpt of the work's own output rebuilt from claims as a table or list, such as a structure's top levels or the rows of a ruling.
   4. A before and after of one change the author made, rebuilt from claims as two short columns.
   5. The author's own direction at a turning point, as a short quote with a caption saying what it changed.

   A diagram of the process is not an artifact. Never publish a page with no artifact.

6. Show how the author operates with AI, in what they did. `traits.json` lists what a hiring reader looks for: judgment on output, verification, framing, choosing where AI belongs, ownership and the rest. Each decision section should make two or three of them visible through a specific act: the output rejected and why, the check demanded, the task kept from the agent. Choose the decisions so the page covers the traits the claims support most strongly, the ones marked `hiring` first. Never name a trait or claim one ("I showed judgment", "I stayed accountable"); a reader credits only what they watch happen. An AI failure the author caught and handled shows more than a clean account. The author's own lapse goes on the page only when it changed the method, in one sentence; its detail goes in the details file.
7. Put AI where it changed a decision: the task given, the output, what the author accepted, changed or rejected, and the check. "I'd show AI the same way I'd show any other process tool: only where it changed the decision" (`reference/hiring-perspectives/05-reddit-great-portfolio-examples-referencing-ai.md`). Don't build a prompt gallery or a tool list in the narrative. "How the AI was set up" documents each agent, skill, hook and rule that played a direct role in the work, in a table: the item, its kind, how it was configured (model, instructions, tools, limits placed on it) and its part in the work. Leave out tooling that played no direct role. Under the table, three or four sentences give attribution: what the AI did, what the author did and kept away from AI, and one sentence stating that the case study itself was assembled with AI assistance from session records and checked against them.
8. Keep the result categories apart: what was produced, what a check found, what changed for people, what was hoped for, what is unknown. Numbers need their unit, what was counted and their source claim. No percentage saving and no time saved without a baseline.
9. State each limit once, in the place it bears on, never in the opening. The limit of a check goes beside that check's result. A `qualify` claim's limitation must appear on the page once, in the reader's words; it need not be repeated wherever the claim is used.
10. The appendix names real unresolved items and the next check. It must not end on a general lesson. It is an appendix: the page must read whole and lose nothing of its case when the appendix is removed, so nothing the narrative depends on is stated only there.
11. Replace every term in `withheld-terms.txt` with a plain description ("an identity and access product", "six console workstreams"). Use no local file paths; name artifacts by what they are.
12. Granular items go in the details file, `draft/details.md`, never on the page: dates, housekeeping steps, moment-by-moment exchanges, counts that don't bear on a decision. Write it as a dated list in the order things happened, each line with its claim marker. It is a record for the author and is not published.
13. Write the title and headings for a reader who scans the headings and stops: Nielsen Norman Group's layer-cake pattern. The title is a proper title, not a sentence. It names the work, puts its most important words first, and uses no first person, pun, clever wording or teaser: "Microcontent should be an ultrashort abstract of its associated content", "written in plain language, with no puns, and no 'cute' or 'clever' wordings" (Loranger and Nielsen, "Microcontent", 2017). It makes sense alone: "Headline text has to stand on its own and make sense when the rest of the content is not available" (the same article). The author's part and the result go in the subtitle. A section heading describes all of its section and only its section, and leads with its key words: "Lead with some of the most important words" (Pernice, "The Layer-Cake Pattern of Scanning Content on the Web", 2019).

## Rules for prose

1. Write as the author telling a colleague what happened, in the first person and the active voice. The author knows their own work: write "I removed both proposals", never "the sessions record that the folder was removed".
2. Keep the bookkeeping off the page. How a fact reached the claims register is in the records, not in the prose. Don't write "on record", "the sessions show", "by my account of", "chosen from options", "the agent's own account" or "not otherwise verified". If a fact is too weak to state plainly, leave it out; if the weakness matters to the reader, state it once as a limit (content rule 9).
3. Short sentences, one idea each. "Sentences should be no more than 15–20 words" (Nielsen Norman Group, "Plain Language Is for Everyone, Even Experts"). Hold the average under 20 and let none pass 30. Vary them; a run of equally short sentences reads as a list.
4. Plain words. "Use jargon only when your audience expects and uses it" (Nielsen Norman Group, "UX Writing FAQs", May 2026). Design terms such as taxonomy or content inventory are the reader's. Tool terms such as skill, subagent, brief, hook and commit are not: say what the thing does ("a reusable set of instructions", "a second agent that audits the first"). "How the AI was set up" may use them, each with that plain description beside it.
5. Specific nouns and numbers over adjectives. No hype, no modesty for show, no slogans, no rhetorical questions.
6. Tell it as a story with a cause in each step: this happened, so I did that, but it failed, so I changed it. A reader should be able to retell the page in three sentences. Don't recite activity in date order.
7. Avoid the habits readers take for unedited AI text: paired "not X, but Y" constructions used as a rhythm, vague attribution ("it was found that"), three-item lists by reflex, a summary sentence that restates the paragraph. A reviewer: "You can tell when something was generated but not steered" (`reference/hiring-perspectives/06-reddit-ai-generated-portfolios.md`).
8. Quote the author's own words from the evidence where they show judgment better than a paraphrase. Rule 11 applies to quotes as to the rest of the page; change no wording in a quote beyond it. The evidence item keeps the original, because `casestudy check` matches it against the source. Keep each quote to its strongest clause. A quote holding profanity, an insult or anything else unprofessional does not go on the page as it is: leave `> AUTHOR TODO:` with the quote, asking the author to approve, trim or replace it. `casestudy check` flags profanity and insults on the published page from a word list, for the author to rule on. Two or three quotes carry a page; ten bury it. Where the register holds the words of someone the work served or of a collaborator (speaker `other-person`), prefer one of them for the result or a check: "User quotes can also illustrate the importance of your research" (Kane, "Portfolios for UX Researchers", Nielsen Norman Group, 2019).
9. Every sentence carries a claim marker, or `[no-claim]` when it states nothing about the project. If you want to say something no claim supports, leave it out or write `> AUTHOR TODO: <the fact needed>` on a line of its own. `casestudy publish` leaves these lines out of `case-study.md` and the M3 review lists them, so the page must read whole without them.
10. Use claims with status `usable` freely. Never use `investigate`, `do-not-use` or a claim whose disclosure is `withhold`.
11. Every line of the page, prose and quotes alike, gets what a word processor's autocorrect and spelling and grammar check would correct: misspellings and typos, doubled words, capitalization (sentence starts, "I", proper nouns, stray capitals), spacing, punctuation, grammar (agreement, word forms such as "your" and "you're"), straight quotation marks and apostrophes made curly, and double hyphens made dashes. `casestudy check` runs `harper-lint` on `case-study.md` and fails on each finding; a correct word Harper does not know goes in the shared Harper dictionary.
12. Say what an agent did in neutral verbs: it reported, returned, proposed or changed something. Don't give it motives, feelings or guilt: not "admitted", "conceded", "confessed", "insisted" or "refused".

## Length

The sources disagree and none is a standard: one practitioner in `reference/hiring-perspectives/02-reddit-johnny-arcade-urgent-plea-portfolio.md` gives "600-800 words maximum with plenty of images", the structure guide claims no length, and one guide puts the bounds as "One paragraph is too short, but a diary of the entire project is too long" (UX Tools). This skill's own limits, chosen to keep the page inside what a reader finishes:

- The page: 800 to 1,200 words. Over 1,500, cut a decision.
- The title: 60 characters or fewer. "The 40–60 characters that make up the page title influence how well the content ranks in search results and whether people click the links" (Loranger and Nielsen, "Microcontent", 2017).
- "At a glance": under 100 words.

`casestudy check` reports the word count, the title length, the "At a glance" length and the sentences over 30 words.

## The test

A reviewer's cheapest fix: "read your case study out loud to someone outside design and note where they ask questions" (`reference/hiring-perspectives/01-reddit-omerari-5-years-reviewing-portfolios.md`). The critic does this first, from the page alone, before it opens any record.
