# Many sessions and item histories

Two scripts work on a folder of session folders instead of one session. Each session folder holds one main log, `<stem>.jsonl`, with its subagent logs in `<stem>/subagents/` (`agent-<id>.jsonl` and `agent-<id>.meta.json`), the layout `clean_session.py` writes. Logs with no `sessionId` (Antigravity's step records) are skipped by both. Two more turn one captured item into its history.

## Order

1. `library_specs.py`, only for items kept in a versioned item library: one item folder per item.
2. `capture_item.py`: each item's sessions, into its item folder.
3. `build_reports.py` on `<item>/sessions`: the captured sessions' reports, so the timeline links to each session's `<stem>.md` instead of its log.
4. `item_history.py <item> digest`, the summaries, `digest` again until nothing is left, then `item_history.py <item> build`.

Each script takes the folder it works on as an argument and writes into it.

## build_reports.py: every script-made report

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/build_reports.py" ROOT [-j JOBS] [--no-scorecard]
```

For each session it writes, beside the log:

| File                         | Made by                                                  |
| ---------------------------- | -------------------------------------------------------- |
| `<stem>.md`, `agents/*.md`   | `clean_session.py`                                       |
| `<stem>-cost.md`, `.json`    | `transcript_cost.py --with-subagents`                    |
| `<stem>-signals.md`, `.json` | `session_signals.py --with-subagents`                    |
| `<stem>-prompts.md`          | `session_signals.py --prompts`                           |
| `<stem>-timeline.md`         | `session_signals.py --timeline`                          |
| `<stem>-agent-tasks.jsonl`   | `task_log.py`, which the `agent-task-log` hook also uses |

In ROOT: `agent-tasks.jsonl` (every task record), `all-sessions-cost.md` and `.json` (the cross-session scorecard and working time, left out with `--no-scorecard`) and `build-reports.log` (`ok` or the failed steps, per session). The script exits 1 when any session failed. A log with no dialogue gets no session file and is logged `ok`.

The task log holds what the `agent-task-log` hook writes live: one record per main-session turn, from each typed prompt to the next, and one per subagent log, with the agent, the whole prompt, start, end, duration and tokens. Both the script and the hook import `scripts/task_log.py` in this skill, so the rebuilt records match the live ones.

A rerun replaces every report. No log is changed.

## capture_item.py: every session that touched an item

An item is anything whose history is wanted: a skill, a subagent, a hook, a rule, an instruction file, a set of templates, a repository.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/capture_item.py" ROOT NAME|SPEC.json [...] [--into DIR] [--changed-only]
python3 "${CLAUDE_SKILL_DIR}/scripts/capture_item.py" ROOT --list FILE [--into DIR] [--changed-only]
```

The name is the item's search term. Its spec is written to `ROOT/items/<name>/item.json` (or `DIR/<name>/item.json`), and later runs use that file, so refining an item means editing it:

```json
{
  "name": "my-skill",
  "terms": ["my-skill"],
  "paths": ["*/templates/my-skill/*"],
  "exclude": ["*/archive/*"]
}
```

- `terms`: words that name the item, matched ignoring case in file paths, prompts, replies and every tool call's input, including subagent briefs. A file with a term in its path is an item file.
- `paths`: shell-style patterns for item files whose path doesn't carry a term. Matched ignoring case, as macOS paths are.
- `exclude`: patterns that never count.

A repository whose name is also a command or a common word is captured by its paths alone, with `"terms": []`, so sessions that only run the command don't count. Write that spec before the first run.

One run reads each session once for all the items it names. `--changed-only` keeps only sessions rated `changed` or `changed?`. Each item's folder gets:

| File | What it holds |
| --- | --- |
| `item.json` | the item's spec |
| `sessions/<session-folder>/` | a copy of each captured session, with whatever reports it had |
| `sessions.tsv` | each session's relation to the item (`changed`, `changed?`, `read` or `mentioned`), with counts and time span |
| `events.jsonl` | every matching event: session, agent, log file and line, time, tool, action, path, and whether the log holds the diff |
| `candidates.tsv` | files outside the item that capturing sessions changed, with the evidence for each |
| `flags.tsv` | what the script cannot settle, with the log and line to read |

Session copies that a rerun no longer captures are moved to the Trash. To give the captured sessions their reports, run `build_reports.py` on `<item>/sessions` after capture.

Changes are read from tool calls: `Write`, `Edit`, `MultiEdit` and `NotebookEdit` (create, modify, with the logged before and after); shell commands (`rm`, `trash`, `mv`, `cp`, `git mv`, `sed -i`, `tee`, redirects) for delete, move, copy and write, with relative paths joined to the call's working folder; `Read`, `Grep`, `Glob` and shell commands that name the item without writing for reads; a term in a prompt, reply or subagent brief for mentions.

### Widen the item, when needed

`candidates.tsv` lists, strongest first, files changed with the item: `changed together in N sessions`, `its content names a term`, `an item file names it`, `same content as an item file`. Add those that belong to `paths` and run again, until no new candidate belongs. Each run is deterministic, so the item's boundary is the spec plus those decisions.

### Settle the flags

`flags.tsv` lists shell commands that name the item and may write files without naming them, shell paths that hold a variable, glob or substitution, and removals with no logged content. For each, read that turn in the session's `<stem>-timeline.md` or `<stem>.md`, not the log, and decide whether the item changed; if so, add its path to the spec.

### Items from a versioned item library

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/library_specs.py" LIBRARY OUT
python3 "${CLAUDE_SKILL_DIR}/scripts/capture_item.py" ROOT $(ls OUT) --into OUT
```

An item library keeps a copy of each version of each item. Its `README.md` lists each item under a ``#### `<category>` / <name>`` heading with a table of its version folders (`<category>/<YYMMDD-hhmmss>/<name>_v<version>`), and its `manifest.json` gives each version folder's `original_path`. The script's docstring gives the exact format. Each item gets `OUT/<name>/item.json`; a name shared by items of two types becomes `<name>-<type>` for each.

The type comes from the library category and the name: `skills`, `subagents`, `rules`, `hooks`, `settings`, `claude-md`, `agents-md`, `gemini-md` or `role-prompts`. A spec's paths are every original path of every version, the same path in the home folder for a file under a `dotfiles/<tool>/` folder (where it is linked from), and the item's file names wherever they are copied (`*/skills/<name>/*`, `*/rules/<file>`, `*/agents/<file>`, `*/hooks/<file>`). Its term is the item's name only when the name holds a hyphen, so a one-word name doesn't match every mention of the word. Instruction files, settings and role prompts match by path only. The `library` key keeps the type, category and version folders. An item whose versions have no local original path captures nothing until a path is added to its spec.

## item_history.py: one item's history

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/item_history.py" ITEM_DIR digest
python3 "${CLAUDE_SKILL_DIR}/scripts/item_history.py" ITEM_DIR build
```

`ITEM_DIR` is one item folder that `capture_item.py` wrote. `build` writes `ITEM_DIR/history.md`: a contents list, a Mermaid Gantt diagram (original version, updates, associated files, and files archived, moved or removed) and a timeline with one row per session that changed the item. Its working files go in `ITEM_DIR/history/`:

| File | Written by | Holds |
| --- | --- | --- |
| `rows.json` | `digest` | one row per session rated `changed` or `changed?`: its settled file changes, the shell commands that may have written, the prompts in force at each change and the tool-call descriptions |
| `digests/chunk-NN.md` | `digest` | the timeline rows that still need a summary, 100 per file |
| `summaries/chunk-NN.jsonl` | the summarizing agent | one `{"id", "summary"}` per line |
| `build-report.json` | `build` | the ids of rows with no summary, over 50 words, or naming files absent from their evidence |

### Write the summaries

1. Run `digest`. It prints how many entries need a summary and the chunk files that hold them.
2. For each chunk, give a helper agent on the cheapest model `templates/summarizer-brief.md` in this skill's folder, with `ITEM_DIR` and the chunk number. It writes `summaries/chunk-NN.jsonl`.
3. Run `digest` again. It lists only the rows whose summary is missing, names a scratchpad or `/tmp` path, names a file in backticks that is nowhere in the row's evidence (its changed paths, prompts, shell commands and step descriptions), or matches the item's `unrelated` patterns. Their chunks are numbered after the last summary file, and summary files are read in name order with a later line replacing an earlier one for the same id, so a rewrite replaces the first summary. Repeat until it prints `0 entries`.
4. Run `build`. It prints the number of rows with no summary, over 50 words or naming a file absent from their evidence.

A row's id is its session folder name, which is unique within an item, so each summary stays with its session when a capture rerun adds or drops sessions.

To check the diagram, render it with Mermaid CLI (`mmdc -i ITEM_DIR/history.md -o <scratch>/out.md`), which fails on a diagram that doesn't parse.

### Optional keys in item.json

| Key | Value | Effect |
| --- | --- | --- |
| `origin` | an object, below | the original version in the diagram |
| `milestones` | `[{"date", "label", "note"}]` | more original-version milestones, such as a first versioned copy kept elsewhere; each note goes under the diagram |
| `changes_within` | shell-style patterns | only changes whose path matches count, matched ignoring case; for an item whose terms also match other folders |
| `unrelated` | regular expressions | a shell-only row whose prompts, commands or session folder match is left off the timeline, and a summary that matches is rewritten |
| `library` | `{"type", "category", "versions"}` | written by `library_specs.py`; makes the item a library item |

`origin` takes the first of these that applies:

1. `{"repo": "~/path"}`: the first commit of the git repository there, with the number of commits to date.
2. `{"date": "YYYY-MM-DD", "label": "...", "note": "..."}`: a first commit or creation date read from another source. `label` is the milestone and `note` says where the date came from. A repository that leaves the machine takes its git history with it, so copy its first commit into this form before it goes.
3. `{"first_session": "note"}`: the original version was created in the first captured session; the note says how the logs show it.
4. `{"folder": "~/path"}`: the date the folder was created, used only when it is no later than the first logged change.

When none applies, the note under the diagram says the original version is not on record and names the earliest state in the session logs. `{"note": "..."}` gives the reason instead; `{"note": ""}` leaves the note out. A key may be combined with a later one as a fallback, such as `repo` with `date`.

### What build decides

- A change to a file under `/tmp` or a `scratchpad/` folder doesn't count, and with `changes_within` set, neither does a change to a path it doesn't match.
- A row of an item with no `library` key is listed when it has a settled change, or when it has none at all and its only evidence is shell commands. That row is marked _(shell commands only)_. It is left out when every one of those commands names only a scratchpad, or when its prompts, commands or session folder match `unrelated`.
- A library item row is listed only when the session is rated `changed` and has a settled change.
- The scope line gives the number of captured sessions left off the timeline.
- The original version is, in order: a library item's first version, the `origin`, the `milestones`, then the first logged files. A library item's later versions are update milestones.
- A diagram shows at most 10 runs of update days, the 5 most-changed associated files or folders and the 5 largest groups of archived, moved or removed files; the note under it gives the full counts. A timeline of more than 30 rows is split by month.
- A summary over 50 words is cut to whole sentences. A row with no summary gets one made from its logged changes.
- The diagram and the timeline come from the logs; the summaries are model output. The scripts check their length and every file they name against the row's evidence. Whether the prose describes the work correctly is checked by reading, because matching free text to the logs any further would be brittle.

## Limits

- Changes made outside a session, or by a program whose command names neither the item nor its files, are in no log.
- Whether a change mattered is judgment, made after capture from the patch sizes in `events.jsonl` and the turn that asked for it in `<stem>-prompts.md`.
