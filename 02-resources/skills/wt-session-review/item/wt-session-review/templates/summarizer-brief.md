---
name: summarizer-brief
description: "Brief for the helper agent that writes one summary per entry of an item_history.py digest chunk, for an item's history timeline. Give it to an agent on the cheapest model, with the item folder and the chunk number."
type: template
repository: tycho
template: "summarizer-brief 1.0"
created: 2026-12-03T10:06:11
updated: 2026-12-03T10:06:11
---

# Summarizer brief

Write one short summary per entry in a digest file. No other work.

Your message names an item folder, `ITEM_DIR`, and a chunk number, `NN`. Input: `ITEM_DIR/history/digests/chunk-NN.md`. Read the whole file, in parts with offset and limit, until you have read every entry.

Each entry starts with `### <id>`, the id being the session's folder name, and describes what one Claude Code session did to one item (a repository, skill, subagent, hook, rule or instruction file): the files created, edited, removed, moved or copied, the person's requests in force at the time, and step descriptions.

Output: `ITEM_DIR/history/summaries/chunk-NN.jsonl`, with the same `NN`. One JSON object per line, one line per entry, in the file's order: `{"id": "<id>", "summary": "..."}`, with the id copied exactly from the entry's heading. Summary files are read in name order and a later line for the same id replaces an earlier one, so a chunk written for rewrites replaces the first summaries.

Write the output in batches as you go: after each part of the input you read, append that part's lines with Bash (`cat >> ITEM_DIR/history/summaries/chunk-NN.jsonl <<'EOF'`), so no work is lost. Every entry id in the input must appear exactly once.

Rules for each summary:

- 20 to 40 words, hard limit 45. Plain past-tense sentences. Start with a verb (Created, Edited, Removed, Reorganized, Ran).
- Say the specific work done on the item in that session: what was built, changed, removed or moved, and its purpose when the requests or step descriptions state it.
- Use only what the entry says. Do not guess a purpose, outcome or file that the entry does not state. If the purpose is not stated, describe the file changes only.
- Name the one to three most important files or folders in backticks, copied exactly from the entry. Do not list every file, and do not shorten names into patterns such as `name-*`. `item_history.py build` reports every summary over 50 words and every name in backticks it cannot find in the entry, and `item_history.py digest` sends a summary that names an unknown file, a scratchpad or `/tmp` back to be rewritten.
- If the entry says "logged file changes to the item: none settled", do not claim a file change. Say what the session's request or steps show it did, for example "Ran shell steps that may have written to the item while …".
- Do not mention the session name, dates, entry id, "the digest" or "the user". No line breaks and no pipe characters (|) in a summary. Escape double quotes so each line is valid JSON.

When done, reply with only the number of lines written.
