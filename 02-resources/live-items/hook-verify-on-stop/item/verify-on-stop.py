#!/usr/bin/env python3
"""Verify on stop.

Stop hook. Enforces "verify work before reporting it complete": when the main session's turn changed files, it
runs the project's checks, and a failing check blocks stopping with the output so Claude fixes it first.

The turn starts at the last user prompt in the transcript (a message typed by the user, not a tool result or a
system reminder). It changed files when an assistant entry after that prompt has an Edit, Write, MultiEdit or
NotebookEdit `tool_use` block. Otherwise nothing runs.

The project directory is CLAUDE_PROJECT_DIR, else the event's cwd. The first match picks the check, and every
command runs there:
1. a Makefile with a `check:` target runs `make check`;
2. a package.json whose `scripts` has `check` runs `npm run check`;
3. a uv.lock runs `uv run --frozen mypy` when it locks mypy, then `uv run --frozen pytest` when it locks pytest;
   a tool that is not locked is not run, and a uv.lock that locks neither has no check;
4. otherwise nothing runs.

A command that exits nonzero, times out (280 s) or cannot start prints {"decision": "block", "reason": ...} on
stdout, naming the command and giving the last 40 lines of its combined output. Passing checks print nothing.

The hook fails open and exits 0 in every other case. A Stop event with stop_hook_active true is skipped because
Claude Code re-invokes Stop after a block, and the hook must not loop. A non-Stop event, malformed JSON or an
unreadable transcript is also skipped, since a broken Stop hook must not trap the session. The settings timeout
for this hook must exceed the time of every command it can run (two commands at 280 s each for a uv project).
"""

import json
import os
import re
import subprocess
import sys

EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
TIMEOUT = 280
TAIL_LINES = 40
MAKE_CHECK_RE = re.compile(r"^check\s*:", re.MULTILINE)


def read_text(path):
    try:
        with open(path, errors="replace") as f:
            return f.read()
    except OSError:
        return None


def read_entries(path):
    entries = []
    with open(path) as f:
        for line in f:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                entries.append(entry)
    return entries


def prompt_text(entry):
    """The text of a user message that a person wrote; None for tool results and reminders."""
    if entry.get("type") != "user" or entry.get("isMeta"):
        return None
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, list):
        if any(isinstance(part, dict) and part.get("type") == "tool_result" for part in content):
            return None
        content = " ".join(part.get("text") or "" for part in content if isinstance(part, dict))
    if not isinstance(content, str):
        return None
    text = content.strip()
    if not text or text.startswith("<system-reminder>"):
        return None
    return text


def task_start(entries):
    """Index of the last user prompt, or None."""
    found = None
    for index, entry in enumerate(entries):
        if prompt_text(entry) is not None:
            found = index
    return found


def turn_changed_files(entries):
    start = task_start(entries)
    if start is None:
        return False
    for entry in entries[start + 1 :]:
        if entry.get("type") != "assistant":
            continue
        content = (entry.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if (
                isinstance(part, dict)
                and part.get("type") == "tool_use"
                and part.get("name") in EDIT_TOOLS
            ):
                return True
    return False


def check_commands(root):
    """The commands to run in root, in order; empty when the project has no check."""
    makefile = read_text(os.path.join(root, "Makefile"))
    if makefile and MAKE_CHECK_RE.search(makefile):
        return [["make", "check"]]
    package = read_text(os.path.join(root, "package.json"))
    if package:
        try:
            scripts = json.loads(package).get("scripts")
        except (ValueError, AttributeError):
            scripts = None
        if isinstance(scripts, dict) and "check" in scripts:
            return [["npm", "run", "check"]]
    lock = read_text(os.path.join(root, "uv.lock"))
    if lock is not None:
        return [
            ["uv", "run", "--frozen", tool]
            for tool in ("mypy", "pytest")
            if re.search(r'^name = "%s"$' % tool, lock, re.MULTILINE)
        ]
    return []


def failure(command, root):
    """A description of how the command failed, or None when it passed."""
    name = " ".join(command)
    try:
        out = subprocess.run(
            command,
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return f"`{name}` timed out after {TIMEOUT} seconds."
    except OSError as error:
        return f"`{name}` could not start: {error}"
    if out.returncode == 0:
        return None
    tail = "\n".join((out.stdout or "").rstrip().splitlines()[-TAIL_LINES:])
    return f"`{name}` failed with exit code {out.returncode}. Last {TAIL_LINES} lines of output:\n{tail}"


def main():
    try:
        data = json.load(sys.stdin)
        if (
            not isinstance(data, dict)
            or data.get("hook_event_name") != "Stop"
            or data.get("stop_hook_active")
        ):
            return
        entries = read_entries(data.get("transcript_path") or "")
    except (ValueError, OSError, TypeError):
        return
    if not turn_changed_files(entries):
        return
    root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd")
    if not root or not os.path.isdir(root):
        return
    for command in check_commands(root):
        problem = failure(command, root)
        if problem:
            reason = (
                f"This turn changed files, and the project check failed. {problem}\n"
                "Fix the failure before finishing. If you can't fix it, report it to the user."
            )
            print(json.dumps({"decision": "block", "reason": reason}))
            return


if __name__ == "__main__":
    main()
