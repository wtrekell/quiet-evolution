# python-dev

| Field | Value |
| --- | --- |
| Type | Subagent (`deep-thought-python-dev`; `tools: Read, Write, Edit, Bash` plus two Context7 tools, `model: sonnet`, `memory: project`) |
| Status | live at /Users/trekell/repos/utility/deep-thought/.claude/agents/deep-thought-python-dev.md (the proteus and cthulhu-deep paths in item.json do not exist as live copies) |
| Scope | project deep-thought (repos/utility/deep-thought) |
| Sessions | 12, 1 changed, 2026-10-28 to 2026-12-04 |
| Sessions read | 7 |
| Verdict | update |

## Summary

Owns Python application code in the deep_thought package: implementation, tests, changelog entries. It was dispatched for scoped bug fixes with tests and the person raised no complaint, but the live file still ends with pasted memory boilerplate. Update it; do not remove it.

## Open items

1. **medium**: The file's `# Persistent Agent Memory` block (line 93 to the end, line 233) is a pasted copy of the harness memory instructions and ends "Your MEMORY.md is currently empty." while `agent-memory/deep-thought-python-dev/` holds `MEMORY.md` and two project files. The 2026-11-05 review recommended removing it. Delete the pasted block and keep only the agent-specific rules.
2. **medium**: `memory: project` is set and the memory folder holds two stale-looking notes (`project_gdrive_implementation.md`, `project_global_claude_layer.md`). A 2026-10-28 session found stale facts in the agent's memory. Either drop `memory: project` or review those two files and keep only what is still true (the lazy-import mocking technique, the concurrent-agent scope rule).
3. **low**: The reviewer's note that `memory: project` grants Read, Write and Edit on the memory folder was "not verified". Check against the sub-agents documentation before relying on the `tools` line.
4. **low**: Sibling agents in the same repo are Qdrant-centered while the person is moving to SQLite; this agent only says not to design collections, so it needs no change now.

## What worked

- Dispatched twice in one run for bug fixes with tests, with scope fences against concurrent agents. Source: `repos-utility-deep-thought--5d9dc0e5-3e35-45f7-b561-9d1bce195320`, prompts, "Fix two confirmed bugs in the deep-thought `web` tool". Its report listed tests and showed a revert check: "I patched the old retry logic back in temporarily".
- Least-privilege `tools` line added and a destructive command fixed. Source: `home--1bf42153-1a34-4edb-9f68-43d903891ffe`, agents/review-deep-thought-agents-and-brain-skills.md, "**deep-thought-python-dev**: `rm -rf .venv` is now `trash .venv`."
- No complaint or correction followed either use. Source: `repos-utility-deep-thought--5d9dc0e5-3e35-45f7-b561-9d1bce195320`, timeline, only one person turn: "Deploy agents running the appropriate effort and model to resolve all issues".

## What failed

- Stale facts in its memory contradicted the global layer. Source: `10280905-consolidate-configuration-recommendation`, main .md, "It doesn't: the file has no identity, `00-` or file-naming section."
- Memory consolidation was planned for its files. Source: `repos--aa4f319b-4467-414f-8670-73302c448377`, prompts, "delete with the `trash` command (never rm)"; the memory folder still holds files on disk today.
- The agent had no `tools` field and inherited every tool until 2026-11-05. Source: `home--1bf42153-1a34-4edb-9f68-43d903891ffe`, prompts, "all four have no `tools` field: they inherit every tool".

## Right mechanism

Subagent fits: it implements, tests and writes changelogs in a clean context with write tools. Its scope rules are prose, which is right. The memory feature is the weak part. Same.

## Evidence

Read: item.json, history.md section, both sessions.tsv files, the live file (grep of frontmatter and memory section), `agent-memory/` listing; sessions 5d9dc0e5, 1bf42153, aa4f319b, 10280905, 10301748 and 1f1e2267 (grep only); recent session `12032218-source-of-referenced-human-articles`. In that recent session the name appears only in a research subagent's shell grep of the consolidation report (`consolidate-configuration-recommendation.md`), where "deep-thought-python-dev `project_global_claud" is a matched line; the agent did not run. Not checked: older library versions, whether the person kept using`memory: project`.
