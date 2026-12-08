# proteus-settings

| Field | Value |
| --- | --- |
| Type | Settings (project `.claude/settings.json`, hooks and `claudeMdExcludes`) |
| Status | live at /Users/trekell/Repositories/proteus/.claude/settings.json |
| Scope | project proteus (archived repository) |
| Sessions | 2, 2 changed, 2026-11-15 to 2026-12-04 |
| Sessions read | 2 |
| Verdict | keep |

## Summary

The file registers two Bash and write-tool hooks that stop git remote operations and any change outside proteus, and excludes one CLAUDE.md. The hooks fired as designed on `git push` and on writes outside the repository. They also blocked read-only `cd` into tycho and variable paths, which forced workarounds. Keep it for the archived repository.

## Open items

1. **low**: `stay-in-proteus.py` denies read-only commands that use `cd` into tycho or a path held in a variable, and the agent had to rewrite them (12032036 t62, t70, t76). Allow `cd` to outside paths when the command only reads, or accept the cost because proteus is archived.

## What worked

- 12032036-repository-archive-commit-and-tag (prompts.md): the person asked "Create a hook in the project to prevent future git operations that would pull/push." At t22 the hook blocked: "This project's hook .claude/hooks/block-git-remote.py denies git push. Do not retry it in another form. Give the user the command to run themselves."
- Same session: the person asked "Add a hook that prevents any action outside of proteus being possible from a session within protues." The agent tested it: "The new hook is in place: from a session in proteus, Claude can no longer change anything outside the repository. I tested it live: `touch ~/fence-live-check` was denied, and reading tycho still works"
- Desktop--4e3632e4 (timeline.md): `claudeMdExcludes` was verified with headless sessions: "Repeat the headless proteus session with the exclusion in place".

## What failed

- 12032036 timeline t63: "My own fence denied that command because it `cd`s into tycho. I'll do the same read with `git -C` instead, which the fence allows for read-only git subcommands."
- 12032036 timeline t77: "My fence denied a read that used `find -exec` on a path held in a variable, so I'll spell the path out and pipe to `cat` instead."
- The project check still failed on 18 unrelated `tests/test_tool_docs.py` tests, reported before and after the hook (t60); not caused by this file.

## Right mechanism

Never-allowed git operations and writes outside the repository need logic over command text, so hooks are right; the file is their registration. Same.

## Evidence

Read: live settings.json; sessions.tsv, events.jsonl; timeline.md of both sessions (grep and surrounding lines). Not read: the hook scripts themselves; the 2026-11-15 file content (inferred from the headless-session lines).
