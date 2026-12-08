#!/usr/bin/env python3
"""Capture every session that touched each named item, and list the files that may belong to it.

An item is given by name: the name is its search term, so no paths are needed. Each item's
spec is written to <name>/item.json in the output folder, and a later run uses that file, so an item
can be refined by editing it:

    {
      "name": "wt-session-review",
      "terms": ["wt-session-review"],
      "paths": ["*/skills/wt-session-review/*", "*/_templates/sessions/*"],
      "exclude": []
    }

- terms: words that name the item. Matched, ignoring case, in file paths, in the text of
  prompts and replies, and in the input of every tool call (including subagent briefs).
- paths: shell-style patterns (fnmatch) for item files whose path doesn't carry a term,
  such as templates kept elsewhere. A file with a term in its path is an item file.
- exclude: patterns for paths that never count as item files.

The script reads every Claude Code session under ROOT (each folder's <stem>.jsonl and its
<stem>/subagents/*.jsonl) and writes, into ROOT/items/<name>/ (or --into DIR/<name>/):

  item.json              the item's spec
  sessions/<folder>/     a copy of each captured session folder
  sessions.tsv           one row per captured session: how it relates to the item
                         (changed; changed? when only a shell command that may write names
                         it; read, which includes running it; mentioned), counts and time span
  events.jsonl           every matching event: session, agent, log file and line, time,
                         tool, action, path, and whether the log holds the diff
  candidates.tsv         files outside the item that captured sessions changed, with the
                         evidence for each: changed together, the file's logged content
                         names a term, an item file names it, or it has an item file's content
  flags.tsv              events a script cannot settle: shell commands that name the item and
                         may write files without naming them, shell paths holding variables or
                         globs, and removals with no logged content; each with its log and line

Capture is deterministic: the same logs and spec give the same output. Widening an item is
optional: review candidates.tsv, add the files that belong to "paths" in item.json, and run
again. Antigravity logs (no sessionId) are counted and skipped. --changed-only keeps only the
sessions whose relation is changed or changed?, leaving out those that only read or mention it.

Usage:
    capture_item.py ROOT NAME|SPEC.json [NAME|SPEC.json ...] [--into DIR] [--changed-only]
    capture_item.py ROOT --list FILE [--into DIR] [--changed-only]    one name per line; # starts a comment
"""

import argparse
import collections
import fnmatch
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess

FILE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read": "read", "Grep": "search", "Glob": "search", "NotebookRead": "read"}
DELETE_CMDS = {"rm", "trash", "rmdir", "unlink"}
SPLIT_RE = re.compile(r"\s*(?:&&|\|\||;|\||\n)\s*")
UNCERTAIN_RE = re.compile(r"[$*?`{}]")
# A command that names the item and matches this may change files in ways the parser cannot
# see (in-place edits, redirects, file writes from code, archive or git restores); one that
# does not only uses the item (runs or lists it).
WRITES_RE = re.compile(
    r"sed\s+-i|perl\s+-\w*i|(?<!\d)>>?\s*(?!&|/dev/null)[^\s&]|\btee\b|open\([^)]*['\"][wa]|write_text|\brm\b|\btrash\b|\bmv\b"
    r"|\bcp\b|\bln\b|\brsync\b|\binstall\b|\btar\b[^|;&]*\s-?x|\bgit\s+(checkout|restore|apply|reset|stash)"
)
NAME_RE = re.compile(r"[A-Za-z]")
CHANGE_ACTIONS = {"create", "modify", "delete", "move-from", "move-to", "copy-from", "copy-to"}


class Item:
    def __init__(self, spec):
        self.name = spec["name"]
        self.terms = [t.lower() for t in spec.get("terms", [])]
        self.paths = spec.get("paths", [])
        self.exclude = spec.get("exclude", [])
        # Bytes a log must contain to be read in full: each term, and the longest literal run of
        # each path pattern, without its slashes so a cwd plus a relative path still matches.
        literals = [max(re.split(r"[*?\[]", p), key=len).strip("/").lower() for p in self.paths]
        self.needles = sorted(
            {t.encode() for t in self.terms} | {lit.encode() for lit in literals if lit}
        )

    def owns(self, path):
        if not path or any(fnmatch.fnmatchcase(path.lower(), x.lower()) for x in self.exclude):
            return False
        low = path.lower()  # macOS paths ignore case: ~/evolve and ~/Evolve are one folder
        return any(fnmatch.fnmatchcase(low, p.lower()) for p in self.paths) or any(
            t in low for t in self.terms
        )

    def mentioned(self, text):
        low = text.lower()
        return any(t in low for t in self.terms)


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def read_lines(path):
    with open(path, "rb") as f:
        for n, raw in enumerate(f, 1):
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            if isinstance(entry, dict):
                yield n, entry


def shell_actions(command):
    """(action, path, certain) for each file a shell command removes, moves, copies or writes."""
    out = []
    for part in SPLIT_RE.split(command or ""):
        try:
            words = shlex.split(part)
        except ValueError:
            continue
        if words[:1] == ["sudo"]:
            words = words[1:]
        if words[:2] == ["git", "mv"] or words[:2] == ["git", "rm"]:
            words = [words[1], *words[2:]]
        if not words:
            continue
        cmd, args = os.path.basename(words[0]), [w for w in words[1:] if not w.startswith("-")]
        if cmd in DELETE_CMDS:
            out += [("delete", a, not UNCERTAIN_RE.search(a)) for a in args]
        elif cmd in ("mv", "cp") and len(args) >= 2:
            action = "move" if cmd == "mv" else "copy"
            for a in args[:-1]:
                out.append((action + "-from", a, not UNCERTAIN_RE.search(a)))
            out.append((action + "-to", args[-1], not UNCERTAIN_RE.search(args[-1])))
        elif cmd == "sed" and any(w.startswith("-i") for w in words[1:]):
            out += [("modify", a, False) for a in args[1:]]
        elif cmd == "tee":
            out += [("modify", a, not UNCERTAIN_RE.search(a)) for a in args]
        for m in re.finditer(r"(?<!\d)>>?\s*([^\s;&|]+)", part):
            if m.group(1) != "/dev/null":
                out.append(("modify", m.group(1), not UNCERTAIN_RE.search(m.group(1))))
    return out


def absolute(path, cwd):
    """A shell path as an absolute path: ~ expanded, a relative path joined to the call's cwd."""
    path = os.path.expanduser(path)
    return os.path.normpath(os.path.join(cwd, path)) if cwd and not os.path.isabs(path) else path


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text"
        )
    return ""


def scan(lines, log, agent, item, folder):
    """Every event in one log's parsed lines: (event dicts, logged contents by path)."""
    events, contents, calls = [], collections.defaultdict(list), {}
    for line, e in lines:
        ts, msg = e.get("timestamp"), e.get("message") or {}
        base = {
            "session": folder,
            "agent": agent,
            "log": os.path.basename(log),
            "line": line,
            "time": ts,
        }
        content = msg.get("content")
        if e.get("type") in ("user", "assistant") and item.mentioned(text_of(content)):
            events.append({**base, "tool": None, "action": "mention", "path": None, "item": True})
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                name, inp = part.get("name"), part.get("input") or {}
                calls[part.get("id")] = (name, inp, line, ts)
                if name in ("Agent", "Task") and item.mentioned(json.dumps(inp)):
                    events.append(
                        {**base, "tool": name, "action": "mention", "path": None, "item": True}
                    )
                if name in READ_TOOLS:
                    path = inp.get("file_path") or inp.get("notebook_path") or inp.get("path")
                    hit = item.owns(path) or item.mentioned(json.dumps(inp))
                    if hit:
                        events.append(
                            {
                                **base,
                                "tool": name,
                                "action": READ_TOOLS[name],
                                "path": path,
                                "item": True,
                            }
                        )
                if name == "Bash":
                    cmd = inp.get("command", "")
                    acts = [(a, absolute(p, e.get("cwd")), c) for a, p, c in shell_actions(cmd)]
                    for action, path, certain in acts:
                        events.append(
                            {
                                **base,
                                "tool": "Bash",
                                "action": action,
                                "path": path,
                                "certain": certain,
                                "item": item.owns(path),
                                "diff": False,
                            }
                        )
                    if item.mentioned(cmd) and not any(item.owns(p) for _, p, _ in acts):
                        writes = bool(WRITES_RE.search(cmd))
                        events.append(
                            {
                                **base,
                                "tool": "Bash",
                                "action": "shell-write" if writes else "shell-use",
                                "path": None,
                                "certain": not writes,
                                "item": True,
                                "command": cmd[:300],
                            }
                        )
            if part.get("type") == "tool_result" and part.get("tool_use_id") in calls:
                name, inp, cline, cts = calls[part["tool_use_id"]]
                if name not in FILE_TOOLS or part.get("is_error"):
                    continue
                result = e.get("toolUseResult") if isinstance(e.get("toolUseResult"), dict) else {}
                path = inp.get("file_path") or inp.get("notebook_path") or result.get("filePath")
                created = name == "Write" and (
                    result.get("type") == "create" or result.get("originalFile") in (None, "")
                )
                events.append(
                    {
                        **base,
                        "line": cline,
                        "time": cts,
                        "tool": name,
                        "action": "create" if created else "modify",
                        "path": path,
                        "item": item.owns(path),
                        "diff": "structuredPatch" in result,
                    }
                )
                for text in (
                    result.get("originalFile"),
                    result.get("content"),
                    inp.get("content"),
                    inp.get("new_string"),
                    result.get("newString"),
                ):
                    if isinstance(text, str) and text:
                        contents[path].append(text)
    return events, contents


def session_logs(root):
    for folder in sorted(glob.glob(os.path.join(root, "*", ""))):
        logs = [
            f
            for f in glob.glob(os.path.join(folder, "*.jsonl"))
            if not f.endswith("-agent-tasks.jsonl")
        ]
        if len(logs) == 1:
            subs = sorted(glob.glob(os.path.join(logs[0][:-6], "subagents", "agent-*.jsonl")))
            yield os.path.basename(folder.rstrip("/")), logs[0], subs


def capture_all(root, items):
    """{item name: (sessions, events, contents, Antigravity logs)}, reading each session once."""
    out = {it.name: ({}, [], collections.defaultdict(list), 0) for it in items}
    for folder, main, subs in session_logs(root):
        files = [main, *subs]
        blobs = [read_bytes(f).lower() for f in files]
        matched = [it for it in items if any(n in b for b in blobs for n in it.needles)]
        if not matched:
            continue
        parsed = {f: list(read_lines(f)) for f in files}
        if not any(e.get("sessionId") for _, e in parsed[main]):
            for it in matched:
                s, ev, co, ag = out[it.name]
                out[it.name] = (s, ev, co, ag + 1)
            continue
        for it in matched:
            sessions, all_events, contents, _ = out[it.name]
            events = []
            for f in files:
                agent = "main" if f == main else os.path.basename(f)[len("agent-") : -len(".jsonl")]
                ev, co = scan(parsed[f], os.path.basename(f), agent, it, folder)
                events += ev
                for path, texts in co.items():
                    contents[path] += texts
            if any(e["item"] for e in events):
                sessions[folder] = events
                all_events += events
    return out


def capture(root, item):
    return capture_all(root, [item])[item.name]


def relation(events):
    acts = {e["action"] for e in events if e["item"]}
    if acts & CHANGE_ACTIONS:
        return "changed"
    if "shell-write" in acts:
        return "changed?"
    if acts & {"read", "search", "shell-use"}:
        return "read"
    return "mentioned"


def keep_changed(sessions, all_events):
    """Only the sessions whose relation is changed or changed?, and their events."""
    kept = {f: ev for f, ev in sessions.items() if relation(ev) in ("changed", "changed?")}
    return kept, [e for e in all_events if e["session"] in kept]


def candidates(sessions, contents, item):
    changed_in = collections.defaultdict(set)
    for folder, events in sessions.items():
        if relation(events) not in ("changed", "changed?"):
            continue
        for e in events:
            if (
                e["path"]
                and not e["item"]
                and e.get("certain", True)
                and e["action"] not in ("read", "search", "shell-use", "shell-write")
            ):
                changed_in[e["path"]].add(folder)
    item_text = "\n".join(t for p, ts in contents.items() if item.owns(p) for t in ts)
    item_hashes = {fingerprint(t) for p, ts in contents.items() if item.owns(p) for t in ts}
    rows = []
    for path, folders in changed_in.items():
        texts = contents.get(path, [])
        reasons = [f"changed together in {len(folders)} sessions"]
        if any(item.mentioned(t) for t in texts):
            reasons.append("its content names a term")
        name = os.path.basename(path.rstrip("/"))
        if (
            len(name) >= 4
            and NAME_RE.search(name)
            and re.search(r"(?<![\w.-])" + re.escape(name) + r"(?![\w-])", item_text)
        ):
            reasons.append("an item file names it")
        if any(fingerprint(t) in item_hashes for t in texts):
            reasons.append("same content as an item file")
        rows.append((len(reasons), len(folders), path, reasons))
    rows.sort(key=lambda r: (-r[0], -r[1], r[2]))
    return rows


def fingerprint(text):
    return hashlib.sha1(text.encode()).hexdigest()  # noqa: S324 content fingerprint, not security


def count(events, actions):
    return sum(e["action"] in actions for e in events)


def row(*fields):
    """One TSV line; tabs and line breaks inside a field (a multi-line command) become spaces."""
    return "\t".join(re.sub(r"[\t\r\n]+", " ", str(f)) for f in fields) + "\n"


def write_outputs(root, into, item, sessions, all_events, cands, antigravity):
    out = os.path.join(into, item.name)
    copies = os.path.join(out, "sessions")
    os.makedirs(copies, exist_ok=True)
    stale = [d for d in os.listdir(copies) if d not in sessions]
    if stale:
        subprocess.run(["trash", *[os.path.join(copies, d) for d in stale]], check=True)
    for folder in sessions:
        shutil.copytree(
            os.path.join(root, folder), os.path.join(copies, folder), dirs_exist_ok=True
        )
    with open(os.path.join(out, "sessions.tsv"), "w") as f:
        f.write("session\trelation\titem events\tchanges\treads\tmentions\tagents\tfirst\tlast\n")
        for folder, events in sessions.items():
            mine = [e for e in events if e["item"]]
            times = sorted(e["time"] for e in mine if e["time"])
            f.write(
                row(
                    folder,
                    relation(events),
                    len(mine),
                    count(mine, CHANGE_ACTIONS),
                    count(mine, {"read", "search", "shell-use"}),
                    count(mine, {"mention", "shell-write"}),
                    len({e["agent"] for e in mine}),
                    times[0] if times else "",
                    times[-1] if times else "",
                )
            )
    with open(os.path.join(out, "events.jsonl"), "w") as f:
        for e in all_events:
            if e["item"]:
                f.write(json.dumps(e) + "\n")
    with open(os.path.join(out, "candidates.tsv"), "w") as f:
        f.write("path\tsessions\tevidence\n")
        for _, n, path, reasons in cands:
            f.write(row(path, n, "; ".join(reasons)))
    with open(os.path.join(out, "flags.tsv"), "w") as f:
        f.write("session\tagent\tlog\tline\taction\tpath or command\treason\n")
        logged = {e["path"] for e in all_events if e.get("diff")}
        for e in all_events:
            if not e["item"]:
                continue
            reason = None
            if e["action"] == "shell-write":
                reason = "shell command names the item and may write files the parser cannot name"
            elif e.get("certain") is False:
                reason = "shell path holds a variable, glob or substitution"
            elif e["action"] == "delete" and e["path"] not in logged:
                reason = "removed; no logged content for this path"
            if reason:
                f.write(
                    row(
                        e["session"],
                        e["agent"],
                        e["log"],
                        e["line"],
                        e["action"],
                        e["path"] or e.get("command", ""),
                        reason,
                    )
                )
    return out


def spec_for(into, arg):
    """The spec for one command-line item: a .json spec file as given; else an item name,
    using <into>/<slug>/item.json when an earlier run or a person left one, otherwise the
    name as its only term (written there, so it can be refined later)."""
    if arg.endswith(".json"):
        with open(arg) as f:
            return json.load(f)
    slug = re.sub(r"[^a-z0-9]+", "-", arg.lower()).strip("-")
    path = os.path.join(into, slug, "item.json")
    if os.path.isfile(path):
        with open(path) as f:
            return json.load(f)
    spec = {"name": slug, "terms": [arg], "paths": [], "exclude": []}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(spec, f, indent=2)
        f.write("\n")
    return spec


def main():
    p = argparse.ArgumentParser(usage=__doc__.split("Usage:")[1].strip())
    p.add_argument("root")
    p.add_argument("items", nargs="*")
    p.add_argument("--list", help="file with one item name per line; # starts a comment")
    p.add_argument("--into", help="folder for the item folders (default: ROOT/items)")
    p.add_argument(
        "--changed-only",
        action="store_true",
        help="capture only sessions that changed the item (changed or changed?)",
    )
    a = p.parse_args()
    root = os.path.abspath(os.path.expanduser(a.root))
    into = os.path.abspath(os.path.expanduser(a.into)) if a.into else os.path.join(root, "items")
    names = list(a.items)
    if a.list:
        with open(a.list) as f:
            names += [n.strip() for n in f if n.strip() and not n.lstrip().startswith("#")]
    if not names:
        p.error("name at least one item, or give --list")
    items = [Item(spec_for(into, arg)) for arg in names]
    results = capture_all(root, items)
    for item in items:
        sessions, all_events, contents, antigravity = results[item.name]
        if a.changed_only:
            sessions, all_events = keep_changed(sessions, all_events)
        cands = candidates(sessions, contents, item)
        out = write_outputs(root, into, item, sessions, all_events, cands, antigravity)
        rel = collections.Counter(relation(ev) for ev in sessions.values())
        flags = read_bytes(os.path.join(out, "flags.tsv")).count(b"\n") - 1
        print(
            f"{item.name}: {len(sessions)} sessions {dict(rel)}, {len(cands)} candidate files, "
            f"{flags} flags, {antigravity} Antigravity logs skipped"
        )


if __name__ == "__main__":
    main()
