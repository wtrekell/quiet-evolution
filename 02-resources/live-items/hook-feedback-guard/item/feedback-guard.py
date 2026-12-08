#!/usr/bin/env python3
"""PreToolUse guard (Write|Edit|MultiEdit|NotebookEdit): keep review markup unchanged.

A review mark is a highlight that starts with `==` and a colored circle (🟣 🟢 🔴 🟠 🟡 🔵) and ends at the first `==` on
the same line, as defined in ~/.claude/references/review-markup.md. The marks record the discourse between the user
and Claude, so the user removes them; Claude never does.
Write, Edit, MultiEdit, NotebookEdit: denied when the call removes or alters a mark, counting duplicates (two
       identical marks with one removed is denied). Calls that keep or add marks pass, and so does escalation: a 🟡
       mark becoming 🟠 or 🔴, or a 🟠 mark becoming 🔴, with the rest of the mark unchanged, since the review colors
       count the issues that overlap on a passage. The deny reason names the marks and says the user removes them.
Write compares the current file (a missing file is empty) with `content`. Edit and MultiEdit apply their edits to the
       current file, in order, the way the tool does (the first match, or every match with replace_all). NotebookEdit
       compares the source of the cell named by cell_id with new_source (replace), with nothing (delete), or passes
       (insert). A relative path resolves against the event's cwd.
Bash edits are not checked.
Fails closed: a call the hook cannot check (an unreadable file, an old_string that is not found, an unknown cell) is
denied with the error as the reason. Input that is not a tool event exits 2.
Output: a deny decision as JSON on stdout, else nothing.
"""

import collections
import json
import os
import re
import sys

COMMENT = re.compile(r"==[🟣🟢🔴🟠🟡🔵].*?==")
ESCALATION = ("🟡", "🟠", "🔴")
FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


class CannotCheck(Exception):
    pass


def comments(text):
    return collections.Counter(COMMENT.findall(text))


def lost_marks(before, after):
    """Marks in before that after lacks, less those escalated to a higher review color."""
    old, new = comments(before), comments(after)
    lost, gained = old - new, new - old
    for mark in list(lost):
        color, rest = mark[2], mark[3:]
        if color not in ESCALATION:
            continue
        for higher in ESCALATION[ESCALATION.index(color) + 1 :]:
            target = "==" + higher + rest
            moved = min(lost[mark], gained[target])
            lost[mark] -= moved
            gained[target] -= moved
    return +lost


def read_text(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError as error:
        raise CannotCheck("cannot read %s: %s" % (path, error)) from error
    except UnicodeDecodeError as error:
        raise CannotCheck("cannot decode %s: %s" % (path, error)) from error


def apply_edit(text, edit, path):
    if not isinstance(edit, dict):
        raise CannotCheck("an edit is not an object")
    old, new = edit.get("old_string"), edit.get("new_string")
    if not isinstance(old, str) or not isinstance(new, str):
        raise CannotCheck("an edit lacks old_string or new_string")
    if old not in text:
        raise CannotCheck("old_string not found in %s" % path)
    return text.replace(old, new) if edit.get("replace_all") else text.replace(old, new, 1)


def source_text(source):
    if isinstance(source, list):
        return "".join(part for part in source if isinstance(part, str))
    return source if isinstance(source, str) else ""


def before_after(tool, args, cwd):
    """(path, comments before, comments after) for the call."""
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    path = args.get(key)
    if not isinstance(path, str) or not path:
        raise CannotCheck("no %s" % key)
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    if tool == "Write":
        content = args.get("content")
        if not isinstance(content, str):
            raise CannotCheck("no content")
        before = read_text(path) if os.path.exists(path) else ""
        return path, before, content
    if tool == "Edit":
        before = read_text(path)
        return path, before, apply_edit(before, args, path)
    if tool == "MultiEdit":
        edits = args.get("edits")
        if not isinstance(edits, list):
            raise CannotCheck("no edits")
        before = after = read_text(path)
        for edit in edits:
            after = apply_edit(after, edit, path)
        return path, before, after
    mode = args.get("edit_mode") or "replace"
    if mode == "insert":
        return path, "", ""
    if mode not in ("replace", "delete"):
        raise CannotCheck("unknown edit_mode %r" % mode)
    try:
        notebook = json.loads(read_text(path))
        cells = notebook["cells"]
    except (ValueError, KeyError, TypeError) as error:
        raise CannotCheck("cannot parse notebook %s: %r" % (path, error)) from error
    cell_id = args.get("cell_id")
    for cell in cells:
        if isinstance(cell, dict) and cell.get("id") == cell_id and cell_id is not None:
            before = source_text(cell.get("source"))
            return path, before, "" if mode == "delete" else source_text(args.get("new_source"))
    raise CannotCheck("cell %r not found in %s" % (cell_id, path))


def deny(reason):
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        print("hook input is not valid JSON", file=sys.stderr)
        return 2
    if not isinstance(data, dict) or not isinstance(data.get("tool_input") or {}, dict):
        print("hook input is not a tool event", file=sys.stderr)
        return 2
    tool = data.get("tool_name")
    if tool not in FILE_TOOLS:
        return 0
    cwd = data.get("cwd") if isinstance(data.get("cwd"), str) and data.get("cwd") else os.getcwd()
    try:
        path, before, after = before_after(tool, data.get("tool_input") or {}, cwd)
    except CannotCheck as error:
        deny("feedback-guard cannot check this %s call, so it is denied: %s" % (tool, error))
        return 0
    except Exception as error:  # fail closed
        deny("feedback-guard cannot check this %s call, so it is denied: %r" % (tool, error))
        return 0
    lost = lost_marks(before, after)
    if lost:
        names = "; ".join("%s (x%d)" % (c, n) if n > 1 else c for c, n in lost.items())
        deny(
            "This %s call to %s removes or alters review markup: %s. Keep it unchanged; "
            "the user removes it." % (tool, path, names)
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
