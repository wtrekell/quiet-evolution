#!/usr/bin/env python3
"""Agent task log.

Stop and SubagentStop hook. Appends one JSON line to ~/.claude/logs/agent-tasks.jsonl for each finished task:
the main session's turn (Stop) or a subagent's run (SubagentStop). The record holds the full session ID, the
agent (`main` or the subagent's type and id), the task (the entire prompt that started it), the start and end
time, the duration in seconds and the token cost summed from the transcript.

Everything is read from the transcript, so no state is kept between events. A turn starts at the last user
prompt (a message typed by the user, not a tool result or a system reminder); a subagent run starts at its
first message. A response is streamed into several transcript lines that share a requestId; each request is
counted once, with its largest usage. That logic lives in the wt-session-review skill's scripts/task_log.py,
which this hook imports from ../skills/wt-session-review/scripts. The hook never blocks: it exits 0 whatever
it reads, including when that import fails.
"""

import json
import os
import sys

LOG = os.path.expanduser("~/.claude/logs/agent-tasks.jsonl")
SKILL_SCRIPTS = os.path.abspath(
    os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "skills", "wt-session-review", "scripts"
    )
)


def main():
    try:
        sys.path.insert(0, SKILL_SCRIPTS)
        from task_log import record

        data = json.load(sys.stdin)
        if not isinstance(data, dict) or data.get("hook_event_name") not in (
            "Stop",
            "SubagentStop",
        ):
            return
        row = record(data)
        if row:
            os.makedirs(os.path.dirname(LOG), exist_ok=True)
            with open(LOG, "a") as f:
                f.write(json.dumps(row) + "\n")
    except Exception:  # noqa: S110 - the hook never blocks
        pass


if __name__ == "__main__":
    main()
