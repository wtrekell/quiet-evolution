# Claude Code hooks

`~/.claude/settings.json` registers `require-git-approval.py` and `block-destructive.py` as `PreToolUse` hooks on `Bash|Monitor|mcp__.*[Gg]it`, `commit-guard.py` as a `PreToolUse` hook on `Bash`, `scratch-guard.py` as a `PreToolUse` hook on `Bash|Write|Edit|MultiEdit|NotebookEdit`, `feedback-guard.py` as a `PreToolUse` hook on `Write|Edit|MultiEdit|NotebookEdit`, `format-on-edit.py` and `run-hook-tests.py` as `PostToolUse` hooks on `Edit|Write|MultiEdit`, `format-on-edit.py` again as a `PostToolUse` hook on `Bash`, `obsidian-notice.py` as a `SessionStart` hook, `herdr-agent-state.sh` as a `SessionStart` hook on `^(startup|resume|clear|compact|fork)$`, `agent-task-log.py` as a `Stop` and `SubagentStop` hook, and `verify-on-stop.py` as a `Stop` hook. It runs `context-size.py` as the `statusLine` command. Each module docstring lists what it handles. `herdr integration install claude` writes `herdr-agent-state.sh` and its settings entry; it reports the session to herdr so herdr can resume the agent after a server restart. Reinstall it with that command rather than editing it here.

Read a hook's note in `notes/` and its test file before changing the hook. The details live there, so this index stays small in every session that touches a hook.

- Add a test for every new route or form in `block-destructive.py` and `require-git-approval.py`.
- Run a hook's tests with `python3 -I ~/.claude/hooks/test_<name>.py`.

| Hook | Job | Note |
| --- | --- | --- |
| `agent-task-log.py` | Logs each finished main-session turn and subagent run, with its token cost | [agent-task-log](notes/agent-task-log.md) |
| `verify-on-stop.py` | Runs the project's check before a turn that changed files can stop | [verify-on-stop](notes/verify-on-stop.md) |
| `obsidian-notice.py` | Adds the Obsidian vault conventions to a session inside a vault | [obsidian-notice](notes/obsidian-notice.md) |
| `context-size.py` | The status line: context size and cost | [context-size](notes/context-size.md) |
| `require-git-approval.py` | Asks before commits, pushes and discards of uncommitted work | [require-git-approval](notes/require-git-approval.md) |
| `block-destructive.py` | Denies permanent deletion and irreversible disk operations | [block-destructive](notes/block-destructive.md) |
| `commit-guard.py` | Keeps private `__*` material and secrets out of commits | [commit-guard](notes/commit-guard.md) |
| `scratch-guard.py` | Keeps scratch files out of `/tmp` | [scratch-guard](notes/scratch-guard.md) |
| `feedback-guard.py` | Keeps review markup (`==🟣 ...==` and the other colors) unchanged | [feedback-guard](notes/feedback-guard.md) |
| `format-on-edit.py` | Formats the file just written and reports lint | [format-on-edit](notes/format-on-edit.md) |
| `run-hook-tests.py` | Runs a hook's tests when the hook changes | [run-hook-tests](notes/run-hook-tests.md) |
