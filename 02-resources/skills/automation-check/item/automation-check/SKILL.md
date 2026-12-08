---
name: automation-check
description: Quick wiring check of Claude Code hooks, settings and hook scripts at user, project and plugin scope. A script checks that settings and frontmatter parse, hook events and matchers are valid, hook script paths resolve and are executable, permission rules are well formed and hook scripts pass their linters; with --run it runs each command hook on sample payloads in a read-only sandbox on macOS, and with --compare it reports every payload on which a changed hook script decides differently from its earlier version. It is the mechanical first step of the automation-reviewer agent, which preloads it. Use it directly only for a wiring check with no review or fixes; send a review, an audit, a fix or a hook that misfires to the automation-reviewer agent.
---

# Automation check

`scripts/check_automation.py` runs the mechanical checks. Run it and report its output. Judging what it can't check, and fixing what it finds, belong to the automation-reviewer agent.

## Run

```bash
python3 -I ~/.claude/skills/automation-check/scripts/check_automation.py [TARGET] [--run]
```

- `TARGET` is the project directory, and defaults to the current directory. User scope (`~/.claude`) is always included.
- With no flag, nothing is executed: only files are read, and node, shellcheck and yq run as checkers. Node also checks `.ts`, `.mts` and `.cts` scripts by stripping their types the way it does when it runs them, so non-erasable syntax such as `enum` is a finding.
- `--run` executes every command hook on sample JSON payloads for its event, with `CLAUDE_PROJECT_DIR` set to the target:
  - Bash: a plain command, a heredoc `git commit -m "$(cat <<'EOF' …`, a `git commit -F -`, and a `grep` with an unquoted glob.
  - Edit, Write or Read: one existing file per extension (`.py`, `.sh`, `.md`, `.json`) from the target's `.claude` folder or top level, and one sample file per extension in a temporary folder outside the target.
  - Other events: one sample payload.
- On macOS, `--run` runs each hook under `sandbox-exec`, which refuses writes to the target and `~/.claude` and outbound network, so it changes nothing there. A hook that tries to write gets a `SKIPPED` line for that payload. Without `sandbox-exec`, a `SKIPPED` line says so, hooks run unsandboxed and get no files inside the target. In that case read each hook's script first, and don't use `--run` when any hook would change state you need to keep.

## Compare

```bash
python3 -I ~/.claude/skills/automation-check/scripts/check_automation.py [TARGET] --compare OLD NEW [--payloads FILE]
```

- `NEW` is a hook script as registered, and `OLD` is a copy of it from before a change, such as a backup. Only the comparison runs, with no static checks.
- Each hook whose command runs `NEW` is run as registered, and again with `OLD` in its place, under the same sandbox as `--run`.
- Both runs get the same payloads:
  - the `--run` samples for the hook's event;
  - every distinct tool call in `TARGET`'s 10 most recent session logs that the matcher accepts, for `PreToolUse` and `PermissionRequest` hooks only, because a hook that acts on a call would change the real files it names;
  - each line of `FILE`: one JSON object per line, merged over a sample payload for the hook's event. A line with a `hook_event_name` or a `tool_name` the hook doesn't take is left out.
- A `CHANGED` line reports each payload whose exit code, decision (pass, ask, deny, block) or reason differs. It gives both outcomes.
- Each `CHANGED` line is either an intended effect of the change or a regression. The script can't tell which, so judge each one.
- Exit 0 means no payload changed, 1 means at least one did, and 2 means the script failed, including when no registered hook runs `NEW`.

## What it checks

| Check | Meaning |
| --- | --- |
| `json` | A settings or `hooks.json` file does not parse |
| `frontmatter` | Agent or skill frontmatter with `hooks:` is invalid YAML |
| `structure` | The hooks block has the wrong shape (not an object, a missing `hooks` list, an empty `command`) |
| `event` | A hook event name isn't in the list from the hooks docs |
| `matcher` | A regex matcher doesn't compile as a JavaScript regex (`*` matches every tool and is valid) |
| `relative-path` | A hook script path depends on the working directory |
| `script-path` | A hook script doesn't exist |
| `executable` | A hook script is invoked directly but isn't executable |
| `permission` | An allow, ask or deny rule is malformed |
| `python-syntax`, `node-syntax`, `typescript-syntax`, `shellcheck` | A hook script fails its syntax check or linter. `.tsx` and `.jsx` files get a `SKIPPED` line, since they need the project's tsc or eslint |
| `noise` | A hook has a `statusMessage` and runs on every call of a frequent tool (Bash, Read, Edit, Write, Grep, Glob) or on every turn, so the message flashes each time |
| `fail-open` | A command hook on `PreToolUse`, `PermissionRequest` or `UserPromptSubmit`, in settings or agent or skill frontmatter, has no `"onFailure": "block"`, so the action goes ahead when the hook errors or times out. Hooks with `"async": true` and hooks from plugins are skipped |
| `untested-hook` | A user- or project-scope hook script has no `test_<name>.py` (dashes become underscores) beside it or in `tests/`, and no `tests/<name>-test.sh`. The script is the file the command runs, so `python3 -I ~/.claude/hooks/x.py` resolves to `x.py`. Hooks from plugins are skipped |
| `orphan-hook` | A script in a `hooks/` folder, or a skill script whose header says it is a hook, that no settings file, frontmatter or status line runs, and no registered hook script uses |
| `agent-frontmatter` | An agent has a field Claude Code doesn't recognize, a `name` it skips (over 256 characters, containing `:` or starting with `-`), no `description`, or a `model`, `permissionMode`, `effort`, `color`, `memory` or `isolation` value outside the documented ones |
| `skill-frontmatter` | A skill has a field Claude Code doesn't recognize, no `description`, `description` plus `when_to_use` over the 1,536 characters the skill listing keeps, an `effort`, `context` or `shell` value outside the documented ones, or `agent` without `context: fork` |
| `tool-name` | An entry in an agent's `tools` or `disallowedTools`, or a skill's `allowed-tools` or `disallowed-tools`, is not a documented built-in tool, a `Tool(specifier)` rule for one, or an `mcp__` name |
| `skill-preload` | A name in an agent's `skills:` is not a user or project skill, or names a skill that sets `disable-model-invocation`, so Claude Code skips it |
| `scope` | Under `--run`, a project hook changed a file outside its project, or a project `PostToolUse` hook exited 2 on one |
| `run` | Under `--run`, a hook timed out, exited with a code other than 0 or 2, blocked without a reason on stderr, or printed non-JSON stdout on an event where stdout must be JSON |

Python files are compiled with the `python3` on PATH. A syntax error may only reflect that interpreter's version when the hook runs under a different one (for example through `uv run`). The finding names the version used.

## Reading the output

Each line is tab-separated: kind, file, check, message.

- `FINDING`: a defect.
- `SKIPPED`: a check that could not run, such as a missing tool or a path built from a variable the script can't resolve. A skipped check is not a pass, so report it as open.
- `RAN`: a hook executed under `--run`. One line per hook gives the number of payloads and silent passes (exit 0 with no output). One line per payload that wasn't silent gives the exit code, the kind of stdout (json, text or empty), any ask, deny or block decision with its reason as the person would see it, and the first line of stderr. Under `--compare`, one line per hook gives the number of payloads and how many changed.
- `CHANGED`: under `--compare`, a payload whose outcome differs between `OLD` and `NEW`, with both outcomes.

- `REVIEW`: a candidate the script can't settle, to judge by reading. `dead-reference` lists a path in agent or skill Markdown that resolves to no file: a `~/` or absolute path, a `.claude/` path in a project file, or a path in a skill that starts with scripts/, references/ or assets/ (tried against the skill folder, then the project). Such a path may name a place to look or a file made at run time, so it is not a finding. `inherits-tools` lists an agent with no `tools` field, which inherits every tool. `search-tools` lists an agent whose `tools` has Grep or Glob but not Bash; both are absent by default on macOS. `skill-length` lists a SKILL.md over the 500 lines the docs advise. `agent-frontmatter` and `skill-frontmatter` REVIEW lines list a file with no frontmatter or an agent with no `name`, which Claude Code treats as documentation.

The last line is a summary count. Exit 0 means no findings, 1 means findings, and 2 means the script itself failed. Treat exit 2 as an open problem, never as a clean result.

An `event` finding can also mean the event list in the script is outdated. Check the name against <https://code.claude.com/docs/en/hooks> before treating it as a typo.

## References

`references/` holds one best-practice checklist per script language: `node.md`, `typescript.md`, `react.md`, `python.md` and `shell.md`. Each gives the structure, input and output contract, exit codes, safety, portability and test layout a hook or skill script in that language should follow, and the commands that check it. The script covers only syntax and linting; the automation-reviewer agent reads the matching reference before it judges, changes or tests a script. A `.tsx` or `.jsx` file is React only when it uses JSX or imports `react`; otherwise read `typescript.md` or `node.md`.

## Tests

```bash
cd ~/.claude/skills/automation-check && python3 -m unittest discover -s scripts/tests
```
