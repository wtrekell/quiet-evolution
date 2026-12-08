---
name: open
description: Fixture agent with a fail-open frontmatter hook.
hooks:
  PermissionRequest:
    - hooks:
        - type: command
          command: "true"
---

Body.
