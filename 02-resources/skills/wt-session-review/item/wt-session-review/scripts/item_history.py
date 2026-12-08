#!/usr/bin/env python3
"""Write the history of one captured item: a lifecycle diagram and a timeline with one row per
session that changed it, from the folder capture_item.py wrote for the item.

    item_history.py ITEM_DIR digest
    item_history.py ITEM_DIR build

digest reads ITEM_DIR's item.json, sessions.tsv, events.jsonl and candidates.tsv, and each
captured session's logs under sessions/, and writes history/rows.json: one row per session rated
changed or changed?, with its settled file changes, the shell commands that may have written,
the prompts in force at each change and the tool-call descriptions. It then writes the timeline
rows that still need a summary to history/digests/chunk-NN.md, 100 per file: rows with no
summary, and rows whose summary names a scratchpad or /tmp path, names a file in backticks that
is nowhere in the row's evidence, or matches the item's "unrelated" patterns. Chunks are
numbered after the last history/summaries/chunk-NN.jsonl, so a summary written for a chunk
overrides the earlier ones. A rerun lists only the rows still to summarize.

A model writes history/summaries/chunk-NN.jsonl from each chunk: one {"id", "summary"} per line.
Summary files are read in sorted name order; a later line for the same id replaces an earlier one.

build writes ITEM_DIR/history.md and history/build-report.json, the ids of the timeline rows
with no summary, over 50 words, or naming files absent from their evidence, and prints the counts.

Optional item.json keys (references/many-sessions.md describes them): origin, milestones,
changes_within, unrelated. An item.json with a "library" key ({"versions": [...]}) is a library
item: its versions are the diagram's milestones, and only sessions with a settled change count.
"""

import argparse
import collections
import csv
import datetime
import fnmatch
import glob
import json
import os
import re
import subprocess
import sys
from urllib.parse import quote

SANE = re.compile(r"^[\w./@+~ -]+$")
EXT = re.compile(r"\.[A-Za-z0-9]{1,8}$")
CHANGE = {"create", "modify", "delete", "move-from", "move-to", "copy-to", "copy-from"}
CHUNK = 100
MAX_WORDS = 50
# A change under /tmp or a scratchpad folder never counts. A summary naming one is redone, and
# the session-specific part of a scratchpad path in a summary is shortened to "scratchpad/".
TMP = re.compile(r"^/(?:private/)?tmp/|/scratchpad/")
SCR = re.compile(r"/(?:private/)?tmp/claude-\d+/[^/`\s]+/[0-9a-f-]{36}/scratchpad/")
SCRATCH = re.compile(r"scratchpad|/tmp/")
QUOTED_FILE = re.compile(r"`([^`\s]*(?:/|\.[A-Za-z0-9]{1,8})[^`\s]*)`")
SKIP_PROMPT = (
    "<bash-stdout",
    "<local-command",
    "<system-reminder",
    "<task-notification",
    "Caveat:",
    "[Request interrupted",
)
LABEL = [
    ("created", {"create"}),
    ("edited", {"modify"}),
    ("removed", {"delete"}),
    ("moved or renamed away", {"move-from"}),
    ("moved in", {"move-to"}),
    ("copied in", {"copy-to"}),
    ("copied out to elsewhere", {"copy-from"}),
]
LEGEND = (
    "Dates are UTC. A diamond is a single event, a bar is a run of days with sessions or "
    "changes, and red marks a file that was archived, moved or removed and not changed again."
)
NO_ORIGIN = "The original version is not on record."
HOME = os.path.expanduser("~")
csv.field_size_limit(10**9)


def hist(item_dir, *parts):
    return os.path.join(item_dir, "history", *parts)


def read_json(path):
    with open(path) as f:
        return json.load(f)


def read_tsv(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f)


# --- digest: rows from the capture files and the session logs ---


def cores(spec):
    """The literal parts of the item's paths (or /term/), longest first, to shorten paths."""
    out = []
    for p in spec.get("paths", []):
        core = p.lower().strip("*").rstrip("/")
        core = core.lstrip("/") if p.startswith("*") else core
        if core and core not in out:
            out.append(core)
    if not spec.get("paths"):
        out += ["/" + t.lower() + "/" for t in spec.get("terms", []) if " " not in t]
    out.sort(key=len, reverse=True)
    return out


def rel(path, cs):
    """A path relative to the item, or under ~/ when it is outside the item."""
    low = path.lower()
    for c in cs:
        k = low.find(c)
        if k >= 0:
            r = path[k + len(c) :].strip("/")
            return r if r else os.path.basename(path.rstrip("/"))
    return re.sub(r"^/Users/[^/]+/", "~/", path)


_logcache = {}


def loginfo(path):
    """([(line, prompt text)], {line: (description, command)} for each Bash call)."""
    if path in _logcache:
        return _logcache[path]
    prompts, tools = [], {}
    with open(path, errors="replace") as f:
        for n, line in enumerate(f, 1):
            if '"type":"user"' in line or '"type": "user"' in line:
                try:
                    j = json.loads(line)
                except ValueError:
                    continue
                c = prompt_text(j)
                if c:
                    prompts.append((n, c))
            elif '"tool_use"' in line and '"Bash"' in line:
                try:
                    j = json.loads(line)
                except ValueError:
                    continue
                for x in (j.get("message") or {}).get("content") or []:
                    if (
                        isinstance(x, dict)
                        and x.get("type") == "tool_use"
                        and x.get("name") == "Bash"
                    ):
                        i = x.get("input") or {}
                        cmd = re.sub(r"\s+", " ", i.get("command") or "")[:400]
                        tools[n] = (i.get("description") or "", cmd)
    _logcache[path] = (prompts, tools)
    return _logcache[path]


def prompt_text(j):
    """The typed prompt of a user line (a slash command as its name and arguments), or None."""
    if j.get("type") != "user" or j.get("isMeta"):
        return None
    c = (j.get("message") or {}).get("content")
    if isinstance(c, list):
        c = " ".join(
            x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text"
        )
    if not isinstance(c, str):
        return None
    c = c.strip()
    if not c or c.startswith(SKIP_PROMPT):
        return None
    m = re.search(r"<command-name>(.*?)</command-name>", c, re.S)
    if m:
        a = re.search(r"<command-args>(.*?)</command-args>", c, re.S)
        c = (m.group(1) + " " + (a.group(1) if a else "")).strip()
    c = re.sub(r"<system-reminder>.*?</system-reminder>", "", c, flags=re.S)
    return re.sub(r"\s+", " ", c).strip() or None


def prompt_at(prompts, line):
    last = None
    for n, c in prompts:
        if n > line:
            break
        last = c
    return last


def find_log(sdir, e):
    if e["agent"] == "main":
        p = os.path.join(sdir, e["log"])
        return p if os.path.exists(p) else None
    g = glob.glob(os.path.join(glob.escape(sdir), "**", e["log"]), recursive=True)
    return g[0] if g else None


def transcript(sdir, logname):
    if os.path.exists(os.path.join(sdir, logname[:-6] + ".md")):
        return logname[:-6] + ".md"
    return logname if os.path.exists(os.path.join(sdir, logname)) else None


def session_row(sdir, events, cs, known):
    """(changes, shell writes, requests, step descriptions, main log name) for one session."""
    changes, shellw, reqs, steps, seen = [], [], [], [], set()
    mainlog = None
    for e in sorted(events, key=lambda e: e.get("time") or ""):
        if e["agent"] == "main" and not mainlog:
            mainlog = e["log"]
        act = e["action"]
        if act not in CHANGE and act != "shell-write":
            continue
        lp = find_log(sdir, e)
        prompts, tools = loginfo(lp) if lp else ([], {})
        desc, cmd = tools.get(e["line"], ("", ""))
        pr = prompt_at(prompts, e["line"])
        if pr:
            tagged = ("" if e["agent"] == "main" else "(subagent brief) ") + pr
            if tagged not in reqs:
                reqs.append(tagged)
        if desc and desc not in steps:
            steps.append(desc)
        if act == "shell-write":
            shellw.append(desc or (e.get("command") or cmd)[:160])
            continue
        p = e.get("path") or ""
        ok = bool(p) and SANE.match(p) and e.get("certain", True) is not False
        # A shell redirect target with no extension that no file tool touched is not a file.
        if ok and e["tool"] == "Bash" and act == "modify" and not (EXT.search(p) or p in known):
            ok = False
        k = (e["line"], e["log"], act, p)
        if not ok or k in seen:
            continue
        seen.add(k)
        changes.append(
            {
                "time": e["time"],
                "action": act,
                "tool": e["tool"],
                "path": p,
                "rel": rel(p, cs),
                "line": e["line"],
                "log": e["log"],
                "cmd": cmd if act in ("move-from", "move-to", "delete") else "",
            }
        )
    return changes, shellw, reqs, steps, mainlog


def collect_rows(item_dir, spec):
    """One row per captured session rated changed or changed?. A row's id is its session folder,
    unique within the item, so a summary stays with its session when a capture rerun adds or
    drops sessions."""
    cs = cores(spec)
    kind = "library" if "library" in spec else "project"
    evs, known = collections.defaultdict(list), set()
    with open(os.path.join(item_dir, "events.jsonl")) as f:
        for line in f:
            if not line.strip():
                continue
            e = json.loads(line)
            evs[e["session"]].append(e)
            if e.get("path") and e["tool"] != "Bash":
                known.add(e["path"])
    rows = []
    for s in read_tsv(os.path.join(item_dir, "sessions.tsv")):
        if not s["relation"].startswith("changed"):
            continue
        folder = s["session"]
        sdir = os.path.join(item_dir, "sessions", folder)
        changes, shellw, reqs, steps, mainlog = session_row(sdir, evs[folder], cs, known)
        if not mainlog and os.path.isdir(sdir):
            logs = [
                x
                for x in sorted(os.listdir(sdir))
                if x.endswith(".jsonl") and not x.endswith("-agent-tasks.jsonl")
            ]
            mainlog = logs[0] if logs else None
        rows.append(
            {
                "id": folder,
                "item": spec["name"],
                "kind": kind,
                "session": folder,
                "relation": s["relation"],
                "first": s["first"],
                "last": s["last"],
                "transcript": transcript(sdir, mainlog) if mainlog else None,
                "changes": changes,
                "shellw": shellw,
                "reqs": reqs,
                "steps": steps,
            }
        )
    return rows


# --- summarizer input ---


def cut(s, n):
    s = s.replace("\n", " ")
    return s if len(s) <= n else s[:n].rstrip() + "…"


def plist(paths, cap=10):
    c = collections.Counter(paths)
    items = list(c.items())
    if len(items) > cap:
        dirs = collections.Counter()
        for p, _ in items:
            dirs[(os.path.dirname(p) or ".") + "/"] += 1
        top = dirs.most_common(8)
        rest = len(items) - sum(n for _, n in top)
        s = ", ".join("%d files in `%s`" % (n, p) for p, n in top)
        return s + (", +%d files elsewhere" % rest if rest else "")
    return ", ".join("`%s`" % p + (" ×%d" % n if n > 1 else "") for p, n in items)


def kind_label(spec):
    if "library" not in spec:
        return "project or repository"
    return (spec["library"].get("type", "").rstrip("s") + " library item").strip()


def digest_entry(r, label):
    lines = [
        "### %s" % r["id"],
        "item: %s (%s)" % (r["item"], label),
        "time: %s → %s" % (r["first"][:16], r["last"][:16]),
    ]
    any_change = False
    for lab, acts in LABEL:
        ps = [c["rel"] for c in r["changes"] if c["action"] in acts]
        if ps:
            any_change = True
            lines.append("%s: %s" % (lab, plist(ps)))
    if not any_change:
        lines.append("logged file changes to the item: none settled")
    if r["shellw"]:
        ex = [cut(x, 140) for x in dict.fromkeys(r["shellw"]) if x][:3]
        lines.append(
            "shell commands naming the item that may have written files (%d): %s"
            % (len(r["shellw"]), " | ".join(ex))
        )
    reqs = r["reqs"]
    if len(reqs) > 5:
        reqs = reqs[:3] + reqs[-2:]
    if reqs:
        lines.append("requests in force when the item was touched:")
        lines += ["- " + cut(q, 320) for q in reqs]
    steps = [s for s in r["steps"] if s][:8]
    if steps:
        lines.append("step descriptions: " + " | ".join(cut(s, 90) for s in steps))
    return "\n".join(lines)


def load_summaries(item_dir):
    """{id: summary} from history/summaries/*.jsonl; later files and lines win."""
    out = {}
    for path in sorted(glob.glob(hist(item_dir, "summaries", "*.jsonl"))):
        with open(path) as f:
            for raw in f:
                text = raw.strip()
                if not text:
                    continue
                try:
                    j = json.loads(text)
                    out[j["id"]] = j["summary"]
                except (ValueError, KeyError, TypeError):
                    print("bad line", path, text[:80], file=sys.stderr)
    return out


def unlogged_files(r, s):
    """Files a summary names in backticks whose name appears nowhere in the row's evidence:
    its changed paths, the prompts in force, the shell commands and the step descriptions.
    The summarizer only sees that evidence, so such a name was invented or generalized."""
    evidence = " ".join(
        [c["path"] + " " + c["rel"] for c in r["changes"]] + r["reqs"] + r["shellw"] + r["steps"]
    )
    return [
        t
        for t in dict.fromkeys(QUOTED_FILE.findall(s))
        if t.rstrip("/").split("/")[-1] not in evidence
    ]


# --- build: the timeline and the document ---


def day(t):
    return t[:10]


def dd(s):
    return datetime.date.fromisoformat(s)


def clean(s, n=72):
    s = re.sub(r'[:;#"`\[\]{}<>|%]', " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else "…" + s[-(n - 1) :]


def words(s):
    return len(s.split())


def vdate(v):
    m = re.search(r"/(\d{2})(\d{2})(\d{2})-\d{6}/", v)
    return "20%s-%s-%s" % m.groups() if m else None


def vlabel(v):
    m = re.search(r"_v([\d.]+)$", v)
    return "v" + m.group(1) if m else os.path.basename(v)


def runs(days, cap=10):
    """Days with sessions merged into at most cap runs, widening the gap allowed in a run."""
    days = sorted(days)
    gap = 1
    while True:
        out = []
        for x, n in days:
            if out and (dd(x) - dd(out[-1][1])).days <= gap:
                out[-1][1] = x
                out[-1][2] += n
            else:
                out.append([x, x, n])
        if len(out) <= cap:
            return out
        gap += 1


def part(r):
    if r.startswith("scratchpad/"):
        return "scratchpad/"
    if r.startswith(("~/", "/")):
        segs = r.split("/")
        return "/".join(segs[:4]) if len(segs) > 4 else r
    return r.split("/")[0] + ("/" if "/" in r else "")


def lifecycle(rows):
    """Per path: first change, last change, count, end state."""
    files = {}
    for r in rows:
        for c in r["changes"]:
            if c["action"] == "copy-from" or not c["time"]:
                continue
            f = files.setdefault(
                c["rel"], {"first": c["time"], "last": c["time"], "n": 0, "end": None}
            )
            f["first"] = min(f["first"], c["time"])
            if c["time"] >= f["last"]:
                f["last"] = c["time"]
                if c["action"] == "delete":
                    f["end"] = "removed"
                elif c["action"] == "move-from":
                    f["end"] = "archived" if "archive" in c["cmd"].lower() else "moved or replaced"
                else:
                    f["end"] = None
            f["n"] += 1
    return files


def first_logged(rows):
    ch = sorted(
        (c for r in rows for c in r["changes"] if c["time"] and c["action"] != "copy-from"),
        key=lambda c: c["time"],
    )
    if not ch:
        return None
    d0 = day(ch[0]["time"])
    same = [c for c in ch if day(c["time"]) == d0]
    return {
        "date": d0,
        "parts": list(dict.fromkeys(part(c["rel"]) for c in same)),
        "made": any(c["action"] in ("create", "copy-to", "move-to") for c in same),
    }


def git_first(path):
    p = os.path.expanduser(path)
    if not os.path.isdir(os.path.join(p, ".git")):
        return None
    out = subprocess.run(
        ["git", "-C", p, "log", "--reverse", "--max-parents=0", "--format=%aI|%h|%s"],
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not out:
        return None
    date, h, subj = out.split("\n")[0].split("|", 2)
    n = subprocess.run(
        ["git", "-C", p, "rev-list", "--count", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
    return {
        "date": date[:10],
        "hash": h,
        "subject": subj,
        "commits": n,
        "path": p.replace(HOME, "~"),
    }


def born(path):
    p = os.path.expanduser(path)
    if not os.path.exists(p):
        return None
    out = subprocess.run(
        ["stat", "-f", "%SB", "-t", "%Y-%m-%d", p], capture_output=True, text=True
    ).stdout.strip()
    return (path, out) if out else None


class History:
    """One item folder's rows, with the timeline rules applied, and its summaries."""

    def __init__(self, item_dir):
        self.dir = item_dir
        self.spec = read_json(os.path.join(item_dir, "item.json"))
        self.kind = "library" if "library" in self.spec else "project"
        self.rows = read_json(hist(item_dir, "rows.json"))["rows"]
        within = [p.lower() for p in self.spec.get("changes_within", [])]
        self.unrelated = [re.compile(p) for p in self.spec.get("unrelated", [])]
        for r in self.rows:
            r["had"] = len(r["changes"])
            r["changes"] = [
                c
                for c in r["changes"]
                if not TMP.search(c["path"])
                and (not within or any(fnmatch.fnmatchcase(c["path"].lower(), p) for p in within))
            ]
            if not r["first"]:
                t = [c["time"] for c in r["changes"] if c["time"]]
                r["first"] = min(t) if t else ""
        self.shown = [r for r in self.rows if self.keep(r)]
        self.sums = load_summaries(item_dir)
        self.missing, self.over, self.unlogged = [], [], []

    def keep(self, r):
        """Whether a row reaches the timeline."""
        if r["changes"]:
            return r["kind"] == "project" or r["relation"] == "changed"
        if r["kind"] != "project" or r["had"]:
            return False
        if r["shellw"] and all("scratchpad" in x or TMP.search(x) for x in r["shellw"]):
            return False
        text = " ".join([*r["reqs"], *r["shellw"], r["session"]])
        return not any(p.search(text) for p in self.unrelated)

    def needs_summary(self, r):
        s = self.sums.get(r["id"], "")
        return not s or bool(
            SCRATCH.search(s) or any(p.search(s) for p in self.unrelated) or unlogged_files(r, s)
        )

    def summary(self, r):
        s = self.sums.get(r["id"])
        if not s:
            self.missing.append(r["id"])
            return fallback(r)
        if unlogged_files(r, s):
            self.unlogged.append(r["id"])
        s = re.sub(r"\s+", " ", s.replace("|", "/")).strip()
        s = SCR.sub("scratchpad/", s)
        if words(s) > MAX_WORDS:
            self.over.append(r["id"])
            keep = []
            for x in re.split(r"(?<=[.!?])\s+", s):
                if words(" ".join([*keep, x])) > MAX_WORDS:
                    break
                keep.append(x)
            s = " ".join(keep) if keep else " ".join(s.split()[: MAX_WORDS - 1]) + "…"
        return s

    def gantt(self, title):
        """(Mermaid Gantt text, notes under it)."""
        out = [
            "```mermaid",
            "%%{init: {'gantt': {'leftPadding': 210}}}%%",
            "gantt",
            "    title " + clean(title, 80),
            "    dateFormat YYYY-MM-DD",
            "    axisFormat %b %d",
        ]
        notes, n = [], [0]

        def ms(label, date, crit=False):
            n[0] += 1
            out.append(
                "    %s :%smilestone, t%d, %s, 0d"
                % (clean(label), "crit, " if crit else "", n[0], date)
            )

        def bar(label, a, b):
            n[0] += 1
            out.append("    %s :t%d, %s, %dd" % (clean(label), n[0], a, (dd(b) - dd(a)).days + 1))

        versions = self.spec.get("library", {}).get("versions", [])
        vers = [(vdate(v), vlabel(v)) for v in versions if vdate(v)]
        fl = first_logged(self.rows)
        out.append("    section Original version")
        if vers:
            ms("%s in the item library" % vers[0][1], vers[0][0])
        found = self.origin(fl, ms, notes)
        for m in self.spec.get("milestones", []):
            ms(m["label"], m["date"])
            if m.get("note"):
                notes.append(m["note"])
        if fl:
            more = " and %d more" % (len(fl["parts"]) - 3) if len(fl["parts"]) > 3 else ""
            ms("First logged files %s%s" % (", ".join(fl["parts"][:3]), more), fl["date"])
        else:
            dated = [r for r in self.shown if r["first"]]
            if dated:
                ms("First captured session", day(min(r["first"] for r in dated)))
        why = self.spec.get("origin", {}).get("note", NO_ORIGIN)
        if self.kind == "project" and not found and why:
            if fl:
                notes.append(
                    "%s The earliest state on record is in the session logs: %s, first %s on %s."
                    % (
                        why,
                        ", ".join("`%s`" % p for p in fl["parts"][:5]),
                        "created" if fl["made"] else "edited",
                        fl["date"],
                    )
                )
            else:
                notes.append(why)
        out.append("    section Updates")
        for date, label in vers[1:]:
            ms("%s in the item library" % label, date)
        days = collections.Counter(day(r["first"]) for r in self.shown if r["first"])
        for a, b, k in runs(list(days.items())):
            bar("%d session%s" % (k, "" if k == 1 else "s"), a, b)
        if not vers[1:] and not self.shown:
            notes.append("No update is logged after the original version.")
        files = lifecycle(self.rows)
        parts = {}
        for r, f in files.items():
            q = parts.setdefault(part(r), {"first": f["first"], "last": f["last"], "n": 0})
            q["first"] = min(q["first"], f["first"])
            q["last"] = max(q["last"], f["last"])
            q["n"] += f["n"]
        top = sorted(parts.items(), key=lambda kv: -kv[1]["n"])[:5]
        if top:
            out.append("    section Associated files")
            for p, q in sorted(top, key=lambda kv: kv[1]["first"]):
                label = "%s (%d change%s)" % (p, q["n"], "" if q["n"] == 1 else "s")
                bar(label, day(q["first"]), day(q["last"]))
            if len(parts) > 5:
                notes.append(
                    "Associated files shows the 5 most-changed of %d files or folders." % len(parts)
                )
        ends = collections.defaultdict(list)
        for r, f in files.items():
            if f["end"]:
                ends[(f["end"], day(f["last"]), part(r))].append(r)
        if ends:
            out.append("    section Archived, replaced or removed")
            biggest = sorted(ends.items(), key=lambda kv: -len(kv[1]))[:5]
            for (end, date, p), rels in sorted(biggest, key=lambda kv: kv[0][1]):
                if len(rels) == 1:
                    ms("%s %s" % (rels[0], end), date, crit=True)
                else:
                    ms("%d files in %s %s" % (len(rels), p, end), date, crit=True)
            if len(ends) > 5:
                notes.append(
                    "Archived, replaced or removed shows the 5 largest of %d groups." % len(ends)
                )
        else:
            notes.append("No archive, replacement or removal of an item file is logged.")
        out.append("```")
        return "\n".join(out), notes

    def origin(self, fl, ms, notes):
        """Add the original-version milestone from item.json's "origin"; False when none applies.
        The first that applies wins: repo, date, first_session, folder."""
        o = self.spec.get("origin", {})
        g = git_first(o["repo"]) if o.get("repo") else None
        b = born(o["folder"]) if o.get("folder") else None
        if g:
            ms("First commit %s %s" % (g["hash"], g["subject"]), g["date"])
            notes.append(
                "The original version is the first commit of `%s` (%s, %s commits to date)."
                % (g["path"], g["hash"], g["commits"])
            )
        elif o.get("date"):
            ms(o["label"], o["date"])
            notes.append(o["note"])
        elif o.get("first_session") and fl:
            dates = [fl["date"]] + [day(r["first"]) for r in self.shown if r["first"]]
            ms("Original version created in the first captured session", min(dates))
            notes.append(o["first_session"])
        elif b and (not fl or b[1] <= fl["date"]):
            ms("%s created on this Mac" % b[0], b[1])
            notes.append(
                "The item is not one git repository, so the original version is dated by "
                "when `%s` was created on this Mac (%s)." % b
            )
        else:
            return False
        return True

    def table(self, rows):
        out = [
            "| When (UTC) | Session folder (links to its transcript) | Work |",
            "| --- | --- | --- |",
        ]
        for r in sorted(rows, key=lambda r: r["first"] or "9"):
            link = "sessions/%s/%s" % (quote(r["session"]), quote(r["transcript"] or ""))
            when = day(r["first"]) + " " + r["first"][11:16] if r["first"] else "not logged"
            mark = "" if r["changes"] else " _(shell commands only)_"
            out.append(
                "| %s | [`%s`](%s) | %s%s |" % (when, r["session"], link, self.summary(r), mark)
            )
        return "\n".join(out)

    def scope(self):
        s, bits = self.spec, []
        if s.get("paths"):
            more = " and %d more" % (len(s["paths"]) - 2) if len(s["paths"]) > 2 else ""
            bits.append("paths " + ", ".join("`%s`" % p for p in s["paths"][:2]) + more)
        if s.get("terms"):
            bits.append("terms " + ", ".join("`%s`" % t for t in s["terms"]))
        return "; ".join(bits)

    def counts(self):
        total = len(read_tsv(os.path.join(self.dir, "sessions.tsv")))
        s = "%d captured session%s, %d on the timeline" % (
            total,
            "" if total == 1 else "s",
            len(self.shown),
        )
        if total - len(self.shown):
            s += (
                "; %d not listed (they read, mentioned or ran it, or changed only scratch "
                "files; see `sessions.tsv`)" % (total - len(self.shown))
            )
        return s + "."

    def related(self):
        out = []
        for c in read_tsv(os.path.join(self.dir, "candidates.tsv"))[:400]:
            ev, path, n = c.get("evidence"), c.get("path"), c.get("sessions") or ""
            if not ev or not path or not n.isdigit() or TMP.search(path):
                continue
            if ("names" in ev or "same content" in ev) and int(n) >= 2 and SANE.match(path):
                out.append("- `%s`: %s" % (re.sub(r"^/Users/[^/]+/", "~/", path), ev))
            if len(out) == 5:
                break
        return out

    def document(self):
        name = self.spec["name"]
        g, notes = self.gantt("%s lifecycle from captured sessions" % name)
        months = collections.OrderedDict()
        for r in sorted(self.shown, key=lambda r: r["first"] or "9"):
            months.setdefault(r["first"][:7] or "Not dated", []).append(r)
        split = len(self.shown) > 30 and len(months) > 1
        out = [
            "# %s: history" % name,
            "",
            "The body of work is every file matched by %s. %s" % (self.scope(), self.counts()),
            "",
            "## Contents",
            "",
            "- [Lifecycle diagram](#lifecycle-diagram)",
            "- [Timeline](#timeline)",
        ]
        if split:
            out += ["  - [%s](#%s)" % (m, anchor(m)) for m in months]
        out += ["", "## Lifecycle diagram", "", g, "", " ".join([LEGEND, *notes])]
        related = self.related()
        if related:
            out += [
                "",
                "Files outside the item that its sessions changed with it (from `candidates.tsv`):",
                "",
                *related,
            ]
        out += ["", "## Timeline", ""]
        if not self.shown:
            out.append("No session changed the item.")
        elif split:
            for m, rs in months.items():
                out += ["### " + m, "", self.table(rs), ""]
        else:
            out.append(self.table(self.shown))
        return "\n".join(out).rstrip() + "\n"


def fallback(r):
    c = collections.Counter(x["action"] for x in r["changes"])
    parts = ["%d %s" % (n, a) for a, n in c.items()]
    files = list(dict.fromkeys(x["rel"] for x in r["changes"]))[:3]
    s = "Logged changes: " + ", ".join(parts) + ". " if parts else "No settled file change logged. "
    if files:
        s += "Files: " + ", ".join("`%s`" % f for f in files) + "."
    return " ".join(s.split()[:MAX_WORDS])


def anchor(h):
    return re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-")


# --- commands ---


def next_chunk(item_dir):
    nums = [
        int(m.group(1))
        for f in glob.glob(hist(item_dir, "summaries", "chunk-*.jsonl"))
        for m in [re.search(r"chunk-(\d+)\.jsonl$", f)]
        if m
    ]
    return max(nums, default=0) + 1


def digest(item_dir):
    spec = read_json(os.path.join(item_dir, "item.json"))
    rows = collect_rows(item_dir, spec)
    for sub in ("digests", "summaries"):
        os.makedirs(hist(item_dir, sub), exist_ok=True)
    write_json(hist(item_dir, "rows.json"), {"rows": rows})
    h = History(item_dir)
    todo = [r for r in h.shown if h.needs_summary(r)]
    label, start, names = kind_label(spec), next_chunk(item_dir), []
    for k in range(0, len(todo), CHUNK):
        names.append("chunk-%02d.md" % (start + k // CHUNK))
        with open(hist(item_dir, "digests", names[-1]), "w") as f:
            f.write("\n\n".join(digest_entry(r, label) for r in todo[k : k + CHUNK]) + "\n")
    print("%s: %d rows, %d on the timeline" % (spec["name"], len(rows), len(h.shown)))
    print(
        "%d entries to summarize in %d chunks%s"
        % (len(todo), len(names), (": " + ", ".join(names)) if names else "")
    )


def build(item_dir):
    h = History(item_dir)
    text = h.document()
    with open(os.path.join(item_dir, "history.md"), "w") as f:
        f.write(text)
    report = {"missing": h.missing, "over": h.over, "unlogged": h.unlogged}
    write_json(hist(item_dir, "build-report.json"), report)
    print(
        "missing summaries %d over %d words %d naming unlogged files %d"
        % (len(h.missing), MAX_WORDS, len(h.over), len(h.unlogged))
    )


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("item_dir", help="an item folder written by capture_item.py")
    p.add_argument("command", choices=("digest", "build"))
    a = p.parse_args()
    item_dir = os.path.abspath(os.path.expanduser(a.item_dir))
    (digest if a.command == "digest" else build)(item_dir)


if __name__ == "__main__":
    main()
