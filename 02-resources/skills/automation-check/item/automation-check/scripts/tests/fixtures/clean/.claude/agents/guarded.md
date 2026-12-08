---
name: guarded
description: Fixture agent with a frontmatter hook.
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: 'python3 -I "$CLAUDE_PROJECT_DIR"/.claude/hooks/guard.py'
          onFailure: block
---

Body.
