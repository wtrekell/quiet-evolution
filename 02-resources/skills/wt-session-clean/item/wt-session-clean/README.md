# wt-session-clean

A Claude Code skill that turns a raw coding session into a clean, readable markdown
transcript: the user/agent dialogue with each tool call, its result and any file-history
backup in place, code and structured data in fenced blocks, and a timestamp on every turn. Every subagent's conversation gets its own linked file.

## What it accepts

- The session it runs in (the default)
- The newest session for a directory (`--latest`)
- A session log (`.jsonl`) or session UUID
- A Claude Code terminal export (a `.md` or text capture full of `⏺ ⎿ ✻ ❯` glyphs)

## Using it

Ask Claude to "clean up this session", "clean up my last Claude Code session" or "turn this
transcript into markdown", or run the script directly. It needs Python 3.9+ and nothing
outside the standard library.

```bash
python3 <config>/skills/wt-session-clean/scripts/clean_session.py [PATH | --latest] [options]
```

`<config>` is Claude Code's configuration folder: `$CLAUDE_CONFIG_DIR` when set, else `~/.claude`. The script looks for session logs and file-history backups there.

| Option | Effect |
|---|---|
| `--dest DIR` | Directory that holds (or gets) `.sessions`. Default: the git repository root, else the current directory |
| `--name KEBAB-NAME` | Name for the folder and files. Default: the session's title, else the first words of the first user turn |
| `--title TITLE` | The transcript's H1. Default: the name in words |
| `--cwd DIR` | Directory `--latest` searches for. Default: the current directory |
| `--depth N` | Levels of subagents to render as files. Default: 2 |
| `--list` | Print a numbered index of the turns and write nothing |
| `--drop 3,7` | Leave out those turns (numbers from `--list`) |
| `--no-source` | Don't keep the session log beside the transcript |

## Output

```
<root>/.sessions/YYMMDD-hhmmss-<name>/
  <name>.md                the transcript
  <name>.jsonl             the session log (.txt for a terminal export, which is moved)
  agents/<agent>.md        one per subagent, linked from where it was started
  agents/<agent>.jsonl     its log, with <agent>.meta.json
```

`YYMMDD-hhmmss` is the local time of the first kept turn.

The script checks its own output and ends with `verify: ok` (exit 0) or
`verify: FAILED` and a list of problems (exit 1). Rerunning on the same session replaces
its files.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Instructions Claude follows when the skill triggers |
| `references/rules.md` | What is kept, dropped and linked, for answering "why isn't X in the transcript?" |
| `references/transcript-template.md` | Layout of the transcript and subagent files |
| `references/work-report-template.md` | A report on a session's work, rendered by skills that reuse this one's parsing |
| `scripts/clean_session.py` | Entry point: locates the session, renders the files, runs the check |
| `scripts/find_session.py` | Finds the current or latest session log |
| `scripts/normalize_session.py` | Turns a Claude Code log into turns |
| `scripts/subagents.py` | Finds and normalizes subagent logs |
| `scripts/parse_terminal_export.py` | Turns a terminal export into turns |
| `scripts/verify_output.py` | Checks the written files |
| `scripts/tests/test_normalize.py` | Unit tests |

## Tests

```bash
cd <config>/skills/wt-session-clean
python3 -m unittest discover -s scripts/tests
```
