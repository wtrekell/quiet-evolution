# Cost patterns (1–7)

Each pattern multiplies turns, or context size, or both.

## 1. One turn per unit

**What it looks like.** Instructions that walk a list one item at a time: "for each source, open it and record...", "check every citation against its target", "view each screenshot and describe it", "verify each fact". An agent read literally does one tool call per item, and every call re-sends the whole context.

**How to find it.**

- In the text, grep for `each`, `every`, `one by one`, `for every`, `open .* and`, `view`, and `check .* against`.
- In the transcript, look for long runs of the same tool with different arguments. A high ratio of tool calls to distinct purposes, or a Read count close to the number of files, also points to it.

**Cost.** Items × the average context during the loop. A context of 200K over 60 items re-sends 12M tokens before counting anything the loop adds.

**Fix.**

- Replace the loop with one command or bundled script that does it in a single call and returns a compact table. Examples: a citation checker that greps every quoted string in its target file, a hash pass over the images, or a link checker.
- Where judgment is needed per item, batch the items, for example ten citations per call with only their excerpts.

**Risk.** A script checks what it was written to check. A per-item reading also catches the unexpected, such as a quotation that exists but means something else. Keep the judgment for the failures, and for a random sample of the passes.

## 2. Context that outlives its use

**What it looks like.**

- Viewing images: about 1.5K–4K tokens each, depending on size and model.
- Holding fetched web pages.
- `cat` of whole files or records when one section would do.
- Verbose shell output: full `git log`, unfiltered `find`, test runs.
- Re-reading a file already read.
- Reading a large record "to understand context" at the start of a long step. That is the costliest time to read it.

**How to find it.**

- In the transcript output, the largest results by re-sent cost and the re-read list name these directly.
- In the text, look for "read X" with no section named, "view", "open the screenshot", "fetch", and "re-read".

**Cost.** Size × the turns remaining. A 15K record read at turn 5 of 48 costs about 650K. Read five times, it costs about 2M.

**Fix.**

- Name the section to read, or have a script extract it.
- Describe images with a cheap side agent that returns one line of text, or rely on filenames and metadata.
- Pipe shell output through `head`, `grep -c` or `wc`.
- Fetch with a prompt that returns only the needed facts. Save fetched pages to disk and grep them.
- Read late, not early.

**Risk.** Reading less can miss what was not looked for. Keep a full read where the step genuinely needs the whole, such as a final consistency pass, and do it once, as late as possible.

## 3. Repeating an earlier step's work

**What it looks like.** A later step re-verifies what an earlier step recorded: the same citations, the same images, the same counts. The instructions say "check again", "confirm independently", "re-verify every...", "do not trust the earlier record".

**How to find it.** Run `transcript_cost.py --overlap` on the transcripts of the consecutive steps or dispatches. It lists the files, URLs and patterns that both touched, with a count for each. The same targets appearing in both is the signal. In the text, look for a validation step whose wording mirrors the step before it.

**Cost.** Roughly the earlier step's cost for that work again, often at a larger context, because it comes later in the step.

**Fix.**

- Have the earlier step write a machine-checkable result: a table of citation, target, quoted words and status.
- Have the later step re-run a script against that table, and judge only a sample and the failures.
- Trust counts and hashes. Re-judge meaning only where it matters.

**Risk.** Independent re-verification exists to catch errors that the earlier step recorded as passes. A sampled check, plus a scripted check of every item, keeps most of that protection. Say so explicitly, and state the sample size.

## 4. Scaling with the input set instead of with what is used

**What it looks like.** "Document every source", "rule on every file in the folder", "view all images", "audit every UI surface", "check the whole repo". The scope is open, or is set by what exists rather than by what the task needs. The cost grows with the size of the folder, not with how much of it the output uses. In a measured case, 57 of 90 screenshots supported no point, and all 90 were documented.

**How to find it.**

- In a dispatch prompt or briefing, look for a scope that lists open-ended surfaces, or that never says where to stop. In the transcript, `--calls` shows the stretch spent outside the task's core.
- Run `input_inventory.py` on the folder, where there is one.
- Compare its file count with the number of sources the output actually cites, and with the duplicates it lists.

**Cost.** Per-unit cost × the unused units.

**Fix.**

- Work from what the outline or plan cites, and list the rest by filename only.
- Remove duplicates by hash before any agent sees the set.
- Let the author curate the folder first.

**Risk.** An uncited source can hold a fact that contradicts the article. A cheap filename and size listing of the rest, plus a grep for key terms, catches most of these.

## 5. One long-lived agent instead of several short-lived ones

**What it looks like.** One agent runs a whole multi-part step and accumulates every part's material. The context climbs steadily, for example 13K → 529K, and every late turn pays for everything early.

**How to find it.**

- In the transcript output, look for a context curve that rises without plateau or compaction, and a peak many times the starting context.
- In the text, look for one briefing that covers several independent tasks.

**Cost.** For T turns whose context grows to C, the cost is about T × C ÷ 2. Splitting it into k independent parts gives about T × C ÷ (2k), plus k × the base context × the turns.

**Fix.**

- Split the independent parts into short-lived subagents. Each starts small and returns only counts and failures, written to disk.
- Have the coordinator read the files, not the agents' transcripts.

**Risk.** A split loses cross-part judgment, such as noticing that two sources disagree. Keep one short synthesis pass over the parts' written outputs.

## 6. More model or effort than the task needs

**What it looks like.**

- A large model, or high effort, set for counting, comparing, moving, quoting or recording.
- A model that is never specified, so it inherits the session's most expensive one.
- Extended thinking on mechanical steps.

**How to find it.**

- Check `model:` in the agent frontmatter, model choices in dispatch instructions, and any effort settings.
- In the transcript output, the models line shows what actually ran.

**Fix.**

- Use the smallest model that can do the task. Mechanical steps go to a small model, or to a script.
- Reserve the large model for design, and for judging how a change can fail.

**Risk.** A smaller model can miss subtle faults. Keep the larger model on the checks whose failure reaches the user unnoticed.

## 7. No early warning

**What it looks like.** Nothing tells the user before an expensive step that the input is large. The run discovers its own size by paying for it.

**How to find it.** Look for the absence of a sizing step before the first step that consumes the input. Check whether the main conversation itself viewed the inputs during setup or discovery. That is a cost too.

**Fix.**

- Add a gate before the costly step. Run `input_inventory.py`, or an equivalent, and report the file count, duplicates, images, citations and an estimated cost range.
- Above a threshold the user sets, stop and ask whether to curate first.

**Risk.** It adds a step and an interruption. Keep the gate silent below the threshold.

---

## Not a cost pattern

Some items look expensive but are not worth flagging:

- **A single read of a large file the step needs whole,** done late.
- **Turns spent on writing output.** Output tokens are a small share.
- **Fixed overhead** (system prompt and tools × turns), when it is under about 10% of the total. Reducing turns reduces it anyway.
