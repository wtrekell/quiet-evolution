---
name: wt-session-clean
description: Turn a raw Claude Code session into a clean, timestamped markdown transcript of the user/agent dialogue and the actions taken (each tool call, its result and file-history backup, with code in fenced blocks), with each subagent's conversation in its own linked file. By default it cleans the session it is invoked in; it can also take a session log, a session UUID, or a Claude Code terminal export (a .md full of ⏺ ⎿ ✻ ❯ glyphs and tool-call chrome). Use this whenever the user wants a session written up, cleaned up or saved as a readable conversation log, e.g. "clean up this session," "clean up my last Claude Code session," "turn this transcript into markdown," even when they don't name a file or the skill.
---

# Clean Session Transcript

`clean_session.py` does the whole job and checks its own output. Run one command, report
what it prints, and don't read the transcript back.

## Run it

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/clean_session.py"
```

Run it by its full path. It needs Python 3.9 or newer and nothing outside the standard
library. With no arguments it cleans the session it runs in.

- `--dest <dir>`: the directory that holds, or gets, `.sessions`. Pass it when the user
  named one, whether or not it exists: the script creates any missing folders.
- `--name <kebab-name>`: overrides the session's title as the name. Pass it only when the
  user asked for a name.
- `--title "<Title>"`: the transcript's H1. Defaults to the name in words.
- Input, only when the user means another session: a path or UUID they named (a
  `.jsonl` log, a session UUID, or a terminal export), or `--latest` for the newest
  session in `--cwd` (default: the current directory).
- When the user describes the sessions instead of naming them, such as every session of
  one task, choose each by what its log shows it did. Count files changed through Bash as
  well as through Write and Edit. Run the script once per session, and name in your report
  each session you left out and why.
- `--list` prints a numbered index of the turns and writes nothing. `--drop 3,7` leaves
  those turns out. Use them only when the user asks to see or cut turns.
- `--no-source`: don't keep the session log beside the transcript.

## Check the result

The script ends with `verify: ok` (exit 0) or `verify: FAILED` and a list of problems
(exit 1).

- On `ok`, report the paths it printed and stop.
- On `FAILED`, report the problems. Rerun with different flags only when a problem points
  at one, such as a wrong `--cwd`. A rerun replaces the session's files.

## What it writes

```
<root>/.sessions/YYMMDD-hhmmss-<name>/
  <name>.md                the transcript
  <name>.jsonl             the session log (.txt for a terminal export, which is moved)
  agents/<agent>.md        one per subagent, linked from where it was started
  agents/<agent>.jsonl     its log, with <agent>.meta.json
```

`<root>` is `--dest` (used as-is if it is named `.sessions`), else the root of the git
repository the command runs in, else the current directory. `YYMMDD-hhmmss` is the local time
of the first kept turn. `<name>` is the session's title (from `/rename`, else the one
Claude Code generates), else the first words of the first user turn. If that folder already
holds a different session's log, the script adds the first 8 characters of the session ID
to the name (the files inside carry the same name without the `YYMMDD-hhmmss-` prefix).

## Questions about the output

`references/rules.md` lists what is kept, dropped and linked. Read it when the user asks
why something is or isn't in a transcript, or wants that changed.

`references/transcript-template.md` shows the layout of the transcript and subagent files.
`references/work-report-template.md` is a report on a session's work that other skills
render from the same session log. Read them when the user asks about the output's layout,
or when another skill builds on this one's output.
