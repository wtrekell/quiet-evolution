---
name: typo
description: Fixture agent with a misspelled event.
hooks:
  PostTooluse:
    - hooks:
        - type: command
          command: "true"
---
