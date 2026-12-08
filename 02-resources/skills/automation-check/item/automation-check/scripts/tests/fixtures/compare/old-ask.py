#!/usr/bin/env python3
import json
import sys

command = json.load(sys.stdin)["tool_input"]["command"]
if command.startswith(("git commit", "git push")):
    kind = "commit" if command.startswith("git commit") else "push"
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                             "permissionDecisionReason": kind + ": " + command}}))
