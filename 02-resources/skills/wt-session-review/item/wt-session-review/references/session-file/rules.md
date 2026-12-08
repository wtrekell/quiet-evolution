# What clean_session.py keeps, drops and links

## Native sessions (Claude Code)

**Kept:** everything the user typed; slash commands as typed (`/article-discovery x`); `!` shell commands as `! command`; answers to interactive questions as `**Q:** … / **A:** …`, with `**Notes:**` where the user added any; a prompt with a pasted image keeps its text plus `*[1 image attached]*`; every text block the assistant wrote, with blocks split by tool calls merged into one reply.

**Tool calls:** each one sits where it happened among the assistant's words, in three parts:

- `**Tool use:**` a few words for what it did (a shell command's description, or "read", "edited", "wrote" and the path) and the tool's name, then its input. A shell command is a `bash` block, a file written is a block in the file's language, an edit is a `diff` block, and the input fields left over are a `json` block.
- `**File history:**` when Claude Code saved the file before the call changed it (a `file-history-delta` record): the path, its version, the time, and the backup under `$CLAUDE_CONFIG_DIR/file-history/<session>/`, or "new file, nothing to back up" when the call created it.
- `**Tool result:**` (`**Tool result (error):**` for a failed call): the output in a fenced block, in the file's language for a read, `json` for JSON, `text` otherwise. Images are noted as `*[image]*`, loaded tools as `Loaded tool` and the name.

Parallel calls each get their own result, in call order. Each fence is longer than any backtick run inside it, so code fences in the content stay intact. Paths are relative to the session's starting directory. Question prompts show as the user's Q/A, and calls that start, message or hand back from a subagent show as links (its file holds the prompt and report).

**Dropped:** thinking, system reminders, skill bodies, command plumbing and output, interruption markers, `/compact` summaries, and a slash command no reply followed (`/clear`).

**Split:** when a background task finishes, its notification is dropped and the assistant's next words start a new turn with their own time.

**Self-cleaning:** a session cleaned from inside itself ends at the user turn that asked for the cleanup, unless the user said something after it.

**Times** are each turn's own, in this machine's zone, as `YYYY-MM-DD HH:MM TZ`.

**Headings** inside a turn are pushed down two levels so they nest under the turn's own `##` heading. Lines inside fenced blocks are left as they are.

## Subagents (Claude Code)

Each subagent's log is `<session-id>/subagents/agent-<id>.jsonl`, with a `.meta.json` naming the call that started it, its parent agent and its depth. The copy keeps that layout beside the session file, as `<name>/subagents/`, so the measuring scripts read the copy the same way they read the original.

- In the reply that started an agent: `→ **Subagent:** [description](agents/<agent>.md)`. A message sent to a running agent: `→ **Message to** …: summary`. A report coming back: `← **Report from** [description](agents/<agent>.md)`; reports arriving together share one reply with the words that follow them.
- Each agent file: the prompt and any later messages (`## Main agent`, or `## Parent agent` for a nested agent), what it said and did (`## Subagent`), and its hand-back (`## Subagent report`). Its own children are linked the same way.
- `--depth` (default 2) sets how many levels get files. A deeper agent is named with a link to its log.
- A fork's log opens with a copy of its parent's context; its file starts at its own prompt.
- File names come from the agent's description; repeats get `-2`, `-3` in start order.

## Reruns

A rerun of the same session replaces its files; if the title changed since, the existing folder, its files, its subagent-log folder and the reports named after the session are renamed.

## Terminal exports

A `/export` capture or pasted terminal is read by the marker at the start of each line that begins at column 0:

| Marker | Meaning | Treatment |
| --- | --- | --- |
| `❯` | user input | kept; indented lines continue it |
| `!` | shell command | kept as typed; its output dropped |
| `⏺ Name(…)` | tool call | one `**Actions:**` line per run of calls (``read `a.md` · ran `pytest -q` ``); its output dropped, since an export holds only a clipped preview |
| `⏺ User answered Claude's questions:` | interactive answer | a Q/A user turn |
| `⏺ Agent "…" finished` | background agent done | dropped; next words start a new turn |
| `⏺ text` | the assistant speaking | kept and reflowed |
| `✻` | end-of-turn status | dropped; its `done 10:41 AM` dates the reply |
| `※` | recap | dropped |

The startup banner and indented `… (ctrl+o to expand)` lines are dropped. A line is joined to the one before only where the terminal wrapped it, so code and YAML keep their breaks. Box-drawing tables become markdown tables. Times are dated back from the file's modification time; a reply with no `✻` time gets a heading without one, and user turns have none. Bold and heading formatting isn't in an export. The export is moved beside the session file as `.txt`.
