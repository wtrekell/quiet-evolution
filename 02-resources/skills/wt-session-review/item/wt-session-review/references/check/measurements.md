# What the scripts measure

Read the section for a figure before you quote it in a report.

Each script writes its report beside the first path it is given (a `.jsonl`'s folder, or the folder given), or into `--out DIR`, and prints the paths it wrote: `<stem>-cost.md` and `.json`, `<stem>-signals.md` and `.json`, `<stem>-timeline.md`, `<stem>-prompts.md`, `<folder-name>-inventory.md`. `--out -` prints the report instead; `--json FILE` sends the JSON to FILE either way.

## transcript_cost.py: tokens, context, causes

For each transcript:

- API turns and tool calls by name
- tokens processed and the share that is cache reads
- context size at the start, the peak and the end, and the turns where it compacted (from the log's compaction records, or a fall of over 40% in older logs)
- fixed overhead: the starting context times the number of turns
- re-sent cost by cause (images, file reads, re-reads, shell output, web pages, search, subagent returns), files read more than once, and the single results that cost most

`--calls` lists every tool call in order, with the context size at that point, the running total of tokens processed, and what the call cost. The cost of a stretch of calls, such as a side quest, is the difference between the running totals at its ends.

`--overlap` lists the files, URLs and search patterns that more than one transcript touched: measured evidence of repeated work (cost pattern 3, implementation pattern 13).

The shares by cause are of the **re-sent tool-result tokens**, not of all tokens processed. Say which base you use whenever you compare them with a figure from elsewhere.

## transcript_cost.py: time

Measured from the log's timestamps. Each gap between entries is charged to the entry that ended it: model time (with thinking shown separately), tool time, subagent waits, waiting on the person, and other. Tool gaps over two minutes are split out (`WT_SESSION_REVIEW_LONG_TOOL_S` changes the cut-off); the log doesn't mark the time a permission prompt waited, so a long gap is usually that, or a long-running command.

Where the session closed and wrote its `cost-state` record, the script also gives the harness's own totals: cost in USD by model, API time with and without retries, tool time and session length, covering the session's subagents too. A session still open, or one that was killed, has no such record.

Across transcripts it gives **active time** (something was running: a session working on a turn, or a subagent between its first entry and its last), **summed agent time** (the work done) and **overlap** (how much ran in parallel). Report those three, kept apart. The wall clock includes time waiting on the person, so it is printed only for reference and is not a measure of usage.

**Working time** (`working_time` in the JSON, printed with every report) is model time, tool time and tool gaps over the cut-off, for the main sessions and for the subagents separately, with the number of each. Waiting on the person, idle gaps and a session's waits on its subagents are left out, so subagent work counts once. Claude Code's `turn_duration` records and the active-time figures are not used for it, because a turn's duration includes the time it waited on the person or sat idle. Tool gaps over the cut-off stay a separate column, because the log does not mark how much of one was a permission prompt.

## transcript_cost.py: dollars, errors, the person, the scorecard, outcomes

- **Cost in dollars**, each turn priced at the rates in `scripts/prices.json`, which `update_prices.py` writes from the provider's pricing page with the date it was checked (`--prices FILE.json` overrides it). The logs miss part of what the harness bills (18% to 33% on the runs checked so far), so the priced figure is a floor. Where a `cost-state` record exists, each transcript also gets an **allocated** cost, the harness's bill spread over its transcripts model by model; allocated costs add up to the bill, so use them for per-step dollars. A model the table doesn't list is never priced as a similar one: its turns are marked UNPRICED, the script warns on stderr, and refreshing `prices.json` or `--prices` adds its rates.
- **Cache rebuilds**: turns that rewrote most of the context to the cache instead of reading it, with their extra cost. Those after an idle gap past the cache lifetime are the dollar cost of waiting on the person.
- **Errors** by kind: hook blocks, denials, tool-use errors, failed commands, API errors.
- **The person pulled in**: prompts, questions asked, probable permission prompts, interruptions. Counted, not timed.
- **Effort by turn**, next to the model.
- **The scorecard** (more than one transcript): one row per transcript with agent type, model, effort, status, active time, model and tool time, tokens, cost priced and allocated, cache-rebuild cost and errors; then rework (agent types run more than once, agents not completed, agents resumed). Some repeats are by design, such as review and fix passes. Say which are rework.
- **Outcomes** (`--run-yaml FILE`, `--words FILE ...`, `--outcome key=value ...`): cost, tokens and active time divided by what the run produced, such as per finding, per 1,000 words, or per accepted output. Use the run's own record of what it produced.

## transcript_cost.py: the Cost check

The last section of the cost report, and `cost_checks` in its JSON. It opens with the date the prices were checked. When `prices.json` is older than 7 days (`WT_SESSION_REVIEW_PRICES_MAX_AGE_DAYS` changes that), the script refreshes it from the pricing page first; if that fails it uses the old prices and the line reads "prices last checked N days ago; refresh failed: `<reason>`". `update_prices.py --check` shows what the page would change without writing (exit 1 when something differs).

Then, for each main session (with the subagents passed in beside it):

- **Actual cost**: the harness's `cost-state` total, summed over the processes that ran the session. It is what was billed.
- **Log-priced estimate** and its **deviation**: the session's and its subagents' turns priced from the logs, as a share above or below actual. Within ±10% (`COST_CHECK_TOLERANCE`) the line says "within ±10%" and stops.
- **Second estimate**, only when the first is off by more than 10%: the harness's own per-model token counts (`modelUsage`) priced with `prices.json`. Those counts don't split cache writes into 5-minute and 1-hour, so all are priced at the 1h rate when the transcripts wrote 1h entries, else at the 5m rate, and the line says which. Fast mode, US-only inference and Haiku 5.5's long-prompt tier can't be seen in totals, so they are priced at standard rates.
- **Verdict and likely cause.** Second estimate within 10%: the prices hold, and the log-priced estimate is likely outside ±10% because the logs are missing calls (the cause names subagent transcripts not passed in and the models with the largest gap between billed and logged cost), or, when the logs price more than actual, count turns twice or carry turns over from another session. Both out: the prices are the likely cause: models the table can't price (named), models whose priced cost disagrees with the harness's by over 10%, turns billed at fast or US-only rates, unpriced web searches, and stale or incorrect prices with their checked date.
- **No `cost-state` record**: there is no actual cost to check against, and the log-priced figure is a floor.

Quote the verdict beside any dollar figure you report.

## session_signals.py

- **Instructions in force**: each CLAUDE.md, nested CLAUDE.md, memory index and skill loaded, its estimated size, the turn it loaded at, and size × turns re-sent.
- **Hooks that ran**: per hook command, runs and how many asked, denied, blocked, errored or exited non-zero.
- **The person's messages after the first**, marked `*` when the opening reads like a correction, and interruptions with the call they cut off. The marking is a keyword match: read the text before you call something a correction.
- **Failed tool calls**, grouped by kind and the first line of the message.
- **Repeated command shapes**: Bash commands with arguments stripped, run 3+ times.
- **Inline scripts**: heredoc, `-c` and `-e` programs over 200 characters, with a fingerprint that ignores literals so a rewritten copy matches.
- **Tool and agent choice**: each subagent dispatched (type, model, background or not, prompt and return size), skills invoked, ToolSearch calls, shell reads and searches next to Read/Grep/Glob counts, sleep or poll loops, identical calls repeated.
- **Across transcripts**: command shapes and inline scripts that recur in more than one, and all corrections together.
- **`--timeline`** (instead of the report): one line per event, the person's messages, the agent's text, each call (by its description or command) and each failure, with the API turn. `--around N` keeps only the N events before each of the person's messages.
- **`--prompts`** (instead of the report): each prompt the person typed, with the API turns, tool calls and tokens processed up to the next prompt (measured, from the usage fields), the files written or edited, the subagents started, questions asked, failures and interruptions in that stretch, and whether the next prompt reads as a correction (the same keyword match). Then the files more than one prompt changed, and each prompt written for a subagent. The header names the models the main conversation and each subagent ran on, and the prompting reference files that exist for them.

## Measured or estimated

Turn counts, usage totals, context sizes and times are **measured**. Per-result token sizes and instruction sizes are **estimated**: text at characters ÷ 4, images from their pixel dimensions (`WT_SESSION_REVIEW_IMAGE_MODE=standard` for older models). A count of calls, errors, hook runs or messages is measured. Whether a message is a correction, or a script is worth bundling, is your judgment: say so.
