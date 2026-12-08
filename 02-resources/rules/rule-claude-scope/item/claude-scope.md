# User or project scope for `.claude` items

Applies to `CLAUDE.md` files, rules, skills, agents, hooks, commands and settings, which can live in the user-level `~/.claude` or a project's `.claude`.

- Create a new item at the project level unless the user states otherwise.
- Check the project's `.claude` first, then `~/.claude`, when a task implies changing an existing item.
- Ask which one to work on when the item exists at both levels.
