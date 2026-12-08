# Claude Code mechanisms

## Contents

- Quick chooser
- Ladder
- The mechanisms
- Where the prompt goes
- Common mismatches

## Quick chooser

Ask these in order. The first "yes" is usually the answer. Add a second mechanism only when it covers something the first can't.

1. **Is it a one-time job?** Use a plain request to the main agent. Don't build anything.
2. **Must it always or never happen, with no judgment involved?** Use a permission rule (allow/ask/deny) if it's a yes/no on a tool call. Use a hook if it needs logic, such as running a formatter, checking output, blocking with a reason or adding context.
3. **Is it a property of the files that must hold whoever edits them?** Use a test, linter rule, type check, schema or CI step, run by a hook or the existing test command.
4. **Is it a procedure with several steps that Claude should know how to do on demand?** Use a skill, with a bundled script for any mechanical steps.
5. **Should the work run in its own context, in parallel, with restricted tools, or on a different model?** Use a subagent.
6. **Is it a convention or fact Claude should keep in mind while working?** Use an instruction. Use a rule with `paths:` or a nested CLAUDE.md if only one area needs it. Use CLAUDE.md or a rule without `paths:` if every session needs it.
7. **Does it need data or actions in an outside system?** Use an MCP server (or an existing CLI wrapped in a skill or script).
8. **Should it run at a time or on an interval?** Use a scheduled task or loop.

## Ladder

The enforcement ladder runs from the most deterministic rung (1) to the least (7). Use the highest rung that does the job without false positives. Moving up means toward rung 1. Rungs 1–3 are run by the harness or the project's tooling and can't be skipped by the model. Rungs 4–7 depend on the model loading and following them, and a transcript that shows one skipped is the evidence for moving up. A written rule stays only for judgment: when a mechanism enforces part of it, the text keeps only the part the mechanism can't check.

| Rung | Mechanism | Loads or runs | Use it for |
| --- | --- | --- | --- |
| 1 | Permission rule (`allow`, `ask`, `deny`) or the sandbox | on every matching tool call; the sandbox on every shell command | a command or path that is always fine, or never fine, with no exceptions to judge |
| 2 | Hook (PreToolUse, PostToolUse, Stop, UserPromptSubmit, SessionStart, …) | on every matching event | a check that needs logic: block with a reason, add context, run a formatter, verify output |
| 3 | Script, check or test: a bundled script, test, linter, type check, schema or CI step | a script when called; a check on every change or run | mechanical work (parsing, counting, checking, formatting) and properties of the files that must hold no matter who edits them |
| 4 | Skill, with its reference files | description always; body when the task matches or `/name` is typed | a procedure, or know-how, that one kind of task needs |
| 5 | Path-scoped rule: a rule with `paths:`, or a nested `CLAUDE.md` | when Claude works on matching files | conventions and facts that one area of the files needs |
| 6 | `CLAUDE.md` line, or a rule without `paths:` | every turn of every session | facts and preferences every session needs |
| 7 | Memory | in sessions of the one project or agent it belongs to | facts that change in one project or agent |

Before recommending a rung, check these limits:

- The sandbox covers Bash, PowerShell and Monitor commands and the processes they start. Claude's file tools, MCP servers and hooks run outside it, so hooks keep working when it is on.
- With `autoAllowBashIfSandboxed` at its default (`true`), sandboxed Bash commands run without prompting, even when the permissions include a bare `Bash` ask rule.
- On macOS and Linux, a deny or ask rule written through a symlinked directory also matches at the real location of the directory: `Read(//etc/**)` also blocks `/private/etc/hosts`.
- Ask rules prompt in every mode, auto mode included. They are documented to cover the file tools only, not Bash writers (`sed -i`, `tee`) or redirection targets, so pair them with a hook when a shell command could write the same file.
- A project-level rule symlinked from outside the project counts as an external import: once approved, it loads only if it has no `paths:`. User-level rules (`$CLAUDE_CONFIG_DIR/rules/`) that are symlinks keep their `paths:`.
- `paths:` in a user-level rule are relative to the session's working directory, not to `$CLAUDE_CONFIG_DIR/`, so write them as `**/…` patterns. A bare `*.md` matches only files at the project root.
- Plugins carry no rules or `CLAUDE.md`: a `CLAUDE.md` at a plugin's root isn't loaded. Instructions a plugin ships go in a skill.
- `onFailure` has no effect on Stop, SubagentStop, TaskCompleted, TeammateIdle or async hooks.
- `$CLAUDE_CONFIG_DIR/hooks/CLAUDE.md` never loads in a session started in a repository. `CLAUDE.md` files load only from the working directory, its parents and, on demand, its subfolders. What repository sessions need to know about a user-level hook goes in the hook's own block message or in a check.

## The mechanisms

| Mechanism | What it is | Runs or loads | Reliable? | Best for | Wrong for |
| --- | --- | --- | --- | --- | --- |
| **Main-agent request** | A prompt in a session | Once | n/a | One-off tasks, exploration, fixes | Anything that should recur without being asked |
| **CLAUDE.md / unscoped rule** | Instructions in `CLAUDE.md` or `.claude/rules/*.md` | Every turn of every session | Usually followed, not guaranteed | Short facts and preferences every session needs | Long procedures (context cost), hard guarantees |
| **Scoped rule / nested CLAUDE.md** | A rule with `paths:` frontmatter, or a CLAUDE.md in a subfolder | When Claude works on matching files | Usually followed | Conventions for one area of the code | Rules that apply everywhere, guarantees |
| **Skill** | `skills/<name>/SKILL.md` plus scripts and references | Description always; body when the task matches or `/name` is typed | Depends on the description triggering, and on the model following steps | Repeatable procedures, domain know-how, bundled scripts | Guarantees; one-off tasks; short facts |
| **Subagent** | `agents/<name>.md` with its own prompt, tools, model | When dispatched | Same as the model; isolated context | Large searches or reads, parallel work, independent review the user asked for, tool or model limits | Small lookups (hand-off overhead), work needing the main thread's full context |
| **Slash command** | A skill invoked by name (`/name`) | When typed | As reliable as a skill | Actions the person wants to start explicitly | Behavior that should happen without being asked |
| **Permission rule** | `permissions.allow/ask/deny` in settings | Every matching tool call | Always | Commands that are always fine or never fine | Cases needing context to judge |
| **Hook** | Command run on an event (PreToolUse, PostToolUse, Stop, UserPromptSubmit, SessionStart, …) in settings | Every matching event | Always | Enforcement with logic, auto-formatting, validation, injecting context, notifications | Judgments about intent or meaning; slow work on every call |
| **Script** | Executable in a repo or in a skill's scripts folder | When called | Deterministic once called | Parsing, counting, checking, formatting: anything mechanical | Meaning-level judgment; brittle free-text parsing |
| **Test / linter / CI** | Checks in the project's existing tooling | On every change or run | Always, for everyone | File properties that must hold regardless of who edits | Session behavior, preferences |
| **MCP server** | External tool server | When its tools are called | As reliable as the server | Live data or actions in outside systems | Things a local script or CLI already does |
| **Scheduled task / loop** | Cron-style routine or recurring prompt | On a schedule | Runs on time; output depends on the model | Recurring checks, reports, polling external state | Event-driven work (use a hook) |
| **Output style** | Changes the system prompt's tone or format | Every turn | Usually followed | Changing how Claude responds in general | Task procedures |
| **Plugin** | A bundle of skills, agents, hooks, commands and MCP servers | When installed | Per component | Sharing a set of mechanisms with a team or across machines | A single personal mechanism |

**Scope** applies to most of these: project (`.claude/` in the repo, shared through git), project-local (`settings.local.json`, not shared), or personal (`$CLAUDE_CONFIG_DIR/`, every project). Pick the narrowest scope that covers where the need applies.

## Where the prompt goes

Name the real command if the session has it. Otherwise, target the main agent.

| Mechanism | Prompt destination |
| --- | --- |
| Main-agent request | A new session in the right directory |
| CLAUDE.md / rule | The main agent ("add a rule at <scope> that…"), or a learning/memory-routing skill if one exists |
| Skill | A skill-creating skill or command (for example `/skill-creator`) |
| Subagent | The `/agents` command, or the main agent ("create a subagent definition at…") |
| Hook, permission rule, env | A settings/config skill if one exists, or the `/hooks` command, or the main agent |
| Script / test / CI | The main agent, in the repo |
| MCP server | The main agent (`claude mcp add …`), with the server's docs |
| Scheduled task / loop | A scheduling skill or command (for example `/schedule`, `/loop`) |
| Plugin | A plugin-authoring skill if one exists, or the main agent |

When the recommendation combines mechanisms, write one prompt that builds them together if one destination can do all of it, for example the main agent writing a rule and a hook. Write separate prompts only if each part needs a different tool, and give them in the order they should run.

## Common mismatches

- **"A skill so Claude always…"**: if it must always happen, it's a hook or permission rule. A skill only runs when its description matches.
- **"A hook that makes sure the code is good"**: hooks can't judge quality. Use a hook to run the linters and tests that check what can be checked, plus a review skill or subagent for the rest.
- **"An agent that knows our conventions"**: that's knowledge, not delegation. Use a rule or skill. Use a subagent only if the work also benefits from its own context.
- **"A rule to never run X"**: use a deny permission rule. Prose can be ignored.
- **"A skill to do this one migration"**: a one-off. Use a main-agent request.
- **"Put this in CLAUDE.md"** for a long procedure: use a skill, so it loads only when needed.
- **"A subagent to run the tests"**: usually a script or hook. A subagent pays off only if reading the failures would flood the main context.
- **"A scheduled task to watch for file changes"**: use a hook, which is event-driven.
- **"Go through its server or API"** when the thing is on disk, has a CLI or has a library: call it directly. A service adds startup, ports, authentication and its own failure modes.
- **"A pipeline with several passes, modes and fallbacks"** for a job one pass does: build the one pass. Add stages when results show they're needed.
