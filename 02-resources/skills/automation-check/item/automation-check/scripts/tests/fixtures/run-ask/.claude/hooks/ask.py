#!/usr/bin/env python3
import json
import sys

command = json.load(sys.stdin)["tool_input"]["command"]
if command.startswith("git commit"):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                             "permissionDecisionReason": "commit: " + command}}))
