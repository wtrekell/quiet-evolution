#!/usr/bin/env python3
"""Clean a coding session into a timestamped markdown transcript, in one call: locate the
session, normalize it, render the markdown and its subagent logs, and keep the source
beside them.

Sources: a native Claude Code session (.jsonl), or a raw Claude Code terminal export
(.md or any other text file). With no PATH it cleans the session it runs in.

Output, one folder per session:

  {sessions}/YYMMDD-hhmmss-{name}/
    {name}.md                the transcript
    {name}.jsonl             the session log (.txt for a terminal export, moved here)
    agents/{agent}.md        one per subagent, linked from where it was started
    agents/{agent}.jsonl     its log, with {agent}.meta.json

{sessions} is DEST/.sessions (DEST itself when it is named .sessions), created if
missing. Without --dest it is .sessions at the root of the git repository the command
runs in, or in the current directory outside a repository. YYMMDD-hhmmss is the local
time of the first kept turn. {name} is the session's title (set with /rename, else the one
Claude Code generates), else the first words of the first user turn. A rerun of the same
session replaces its files, renaming its folder if the title changed.

After writing, the script checks its own output (verify_output.py) and exits 1, listing
the problems on stderr, if anything is off.

Usage:
    clean_session.py [PATH | --latest] [--dest DIR] [--name KEBAB-NAME] [--title TITLE]
                     [--cwd DIR] [--depth N] [--drop N[,N...]] [--no-source]
    clean_session.py [PATH | --latest] --list

  PATH        a session log (.jsonl), a Claude Code session UUID, or a terminal export.
              Without PATH or --latest: the session this command runs in
  --latest    the most recent session for --cwd (default: the current directory), for
              use outside a running session
  --dest      the host directory that holds (or gets) .sessions
  --name      kebab-case name for the folder (after the YYMMDD-hhmmss- prefix) and its files
              (default: the session's title)
  --title     the transcript's H1 (default: the name, in words)
  --depth     how many levels of subagents to render (default 2: the session's own
              agents and the agents they start)
  --list      print a one-line index of the normalized turns and write nothing
  --drop      turn indices (from --list) to leave out
  --no-source do not keep the session log or export beside the transcript (a terminal
              export is moved there otherwise; a native log is copied)
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("clean_session.py needs Python 3.9 or newer")

from find_session import find_claude_code_session, find_current_session, project_logs
from normalize_session import PARSERS, in_fence, read_jsonl, to_local
from parse_terminal_export import parse_terminal_export
from subagents import find_agents, parse_agent
from verify_output import verify

PREFIX_FORMAT = "%y%m%d-%H%M%S"  # the folder's time prefix, followed by "-" and the name
KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ROLE_HEADINGS = {"user": "User", "assistant": "Assistant"}


def detect_source(path: str) -> str:
    if path.endswith(".jsonl"):
        return "claude-code"
    return "terminal"


def resolve(args):
    if args.latest:
        # Logs record cwd as an absolute path, so "." or "~/x" must be expanded to match.
        cwd = os.path.abspath(os.path.expanduser(args.cwd or os.getcwd()))
        best = find_claude_code_session(cwd)
        if not best:
            sys.exit(f"no session found for {cwd}")
        return best["transcript_path"], best["source"]
    if not args.path:
        best = find_current_session()
        if not best:
            sys.exit("not running inside a Claude Code session; give PATH or --latest")
        return best["transcript_path"], best["source"]
    path = os.path.expanduser(args.path)
    if not os.path.exists(path) and re.fullmatch(r"[0-9a-f-]{36}", args.path):
        hits = project_logs(args.path)
        if not hits:
            sys.exit(f"no Claude Code session {args.path}")
        if len(hits) > 1:
            sys.exit("session id matches more than one log; pass the path:\n  "
                     + "\n  ".join(map(str, hits)))
        path = str(hits[0])
    if not os.path.isfile(path):
        sys.exit(f"not a file: {path}")
    return os.path.abspath(path), detect_source(path)


def sessions_root(dest):
    if dest:
        p = Path(dest).expanduser().resolve()
        return p if p.name == ".sessions" else p / ".sessions"
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, check=True).stdout.strip()
        return Path(top) / ".sessions"
    except (subprocess.CalledProcessError, FileNotFoundError):
        return Path.cwd() / ".sessions"


def kebab(text, words=None) -> str:
    parts = re.sub(r"[^a-z0-9]+", " ", text.lower()).split()
    return "-".join(parts[:words] if words else parts)


def session_title(path) -> str:
    """The session's latest title: one set with /rename wins over Claude Code's own."""
    custom = ai = ""
    for rec in read_jsonl(path):
        if rec.get("type") == "custom-title" and rec.get("customTitle"):
            custom = str(rec["customTitle"])
        elif rec.get("type") == "ai-title" and rec.get("aiTitle"):
            ai = str(rec["aiTitle"])
    return kebab(custom or ai)


def default_name(turns, path, source) -> str:
    """The session's title, else a kebab-case name from the first user turn's first words."""
    title = session_title(path) if source == "claude-code" else ""
    first = next((t["text"] for t in turns if t["role"] == "user"), "")
    return title or kebab(first, 6) or "session"


FOLDER_PREFIX_RE = re.compile(r"^(?:\d{6}-\d{6}|\d{8})-")  # YYMMDD-hhmmss-, or MMDDhhmm- on older folders


def file_stem(base) -> str:
    """The name the files in a session folder carry: the folder name without its time prefix."""
    return FOLDER_PREFIX_RE.sub("", base, count=1)


def session_id(path) -> str:
    return next((str(r["sessionId"]) for r in read_jsonl(path) if r.get("sessionId")), "")


def claim_folder(root, base, path, source):
    """The folder and base name for this run. An earlier run of the same session, under a
    title that has since changed, is renamed to the new name rather than left beside it.
    A folder that holds a different session's log is never reused: the short session id
    is added to the name."""
    out_dir = root / base
    if source != "claude-code":
        return out_dir, base
    sid = session_id(path)
    if out_dir.exists():
        log = out_dir / f"{file_stem(base)}.jsonl"
        if sid and log.is_file() and session_id(log) not in ("", sid):
            base = f"{base}-{sid[:8]}"
            return root / base, base
        return out_dir, base
    if not root.is_dir():
        return out_dir, base
    for old in sorted(p for p in root.iterdir() if p.is_dir() and FOLDER_PREFIX_RE.match(p.name)):
        log = old / f"{file_stem(old.name)}.jsonl"
        if sid and log.is_file() and session_id(log) == sid:
            old.rename(out_dir)
            old_stem = file_stem(old.name)
            for f in out_dir.glob(f"{old_stem}.*"):
                f.rename(out_dir / (file_stem(base) + f.name[len(old_stem):]))
            break
    return out_dir, base


def stamp(iso_time: str) -> str:
    """The YYMMDD-hhmmss prefix for an ISO timestamp, on the local clock."""
    dt = datetime.fromisoformat(iso_time.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().strftime(PREFIX_FORMAT)


def preview(text: str, n: int = 100) -> str:
    one = " ".join(text.split())
    return one if len(one) <= n else one[: n - 1] + "…"


def heading(label, t):
    return f"## {label} — {t['local_time']}" if t.get("local_time") else f"## {label}"


def demote_headings(text):
    """Push headings inside a turn two levels down (outside code fences), so an agent's
    own "## Section" sits under the turn's heading instead of beside it."""
    lines = text.split("\n")
    out = []
    for line, fenced in zip(lines, in_fence(lines)):
        if not fenced and (m := re.match(r"^(#{1,6}) ", line)):
            line = "#" * min(len(m.group(1)) + 2, 6) + line[len(m.group(1)):]
        out.append(line)
    return "\n".join(out)


def render(title, turns, headings, intro=None):
    out = [f"# {title.strip()}", ""]
    if intro:
        out += [intro, ""]
    for t in turns:
        out += [heading(headings[t["role"]], t), "", demote_headings(t["text"].strip()), ""]
    return "\n".join(out).rstrip() + "\n"


def localize(turns):
    for t in turns:
        t["local_time"] = to_local(t["time"]) if t.get("time") else ""
    return turns


def plan_agents(session_path, depth, keep_logs):
    """Every subagent of the session, and a function giving the links one caller (the
    main session, parent None, or an agent) needs for the agents it started: to the
    agent's own file within --depth, otherwise to its log (when logs are kept)."""
    agents = find_agents(session_path)
    by_id = {a["agent_id"]: a for a in agents}
    for a in agents:
        a["render"] = a["depth"] <= depth

    def link(a, from_agents_dir):
        label = a["meta"].get("description") or a["meta"].get("agentType") or a["agent_id"]
        prefix = "" if from_agents_dir else "agents/"
        if not a["render"]:
            note = f"depth {a['depth']}, " + (f"[log]({prefix}{a['stem']}.jsonl)" if keep_logs
                                             else "not rendered")
            return {"agent_id": a["agent_id"], "label": label, "href": None, "note": note}
        return {"agent_id": a["agent_id"], "label": label, "href": f"{prefix}{a['stem']}.md"}

    def links_for(parent_id, from_agents_dir):
        links = {}
        for a in agents:
            if a["parent"] == parent_id:
                target = link(a, from_agents_dir)
                links[a["meta"].get("toolUseId", "")] = target
                links[a["agent_id"]] = target
        return links

    return agents, by_id, links_for


def write_agents(agents, by_id, links_for, out_dir, main_name):
    """Render each subagent within --depth whose chain of parents is known, one file each."""
    agents_dir = out_dir / "agents"
    for f in agents_dir.glob("*.md"):
        f.unlink()
    written = 0
    for a in agents:
        if not a["render"] or (a["parent"] and a["parent"] not in by_id):
            continue
        turns = localize(parse_agent(a, links_for(a["agent_id"], True)))
        if not turns:
            continue
        meta = a["meta"]
        parent = by_id.get(a["parent"]) if a["parent"] else None
        back = (f"[{parent['meta'].get('description') or parent['agent_id']}]({parent['stem']}.md)"
                if parent else f"[the main session](../{main_name}.md)")
        bits = [f"`{meta.get('agentType', 'agent')}`"]
        if meta.get("model"):
            bits.append(f"model `{meta['model']}`")
        if meta.get("isFork"):
            bits.append("fork (the context it inherited is left out)")
        intro = f"Subagent, depth {a['depth']}, started by {back}. " + ", ".join(bits) + "."
        headings = {"caller": "Parent agent" if parent else "Main agent",
                    "agent": "Subagent", "report": "Subagent report"}
        agents_dir.mkdir(parents=True, exist_ok=True)
        (agents_dir / f"{a['stem']}.md").write_text(
            render(meta.get("description") or a["agent_id"], turns, headings, intro), encoding="utf-8")
        written += 1
    return written


def keep_source(path, source, out_dir, base, agents):
    """Put the session log (or the export, moved) beside the transcript under the same
    name, and each subagent's log and meta beside its file. Returns the copy and the
    number of agent logs."""
    p = Path(path)
    if source == "terminal":
        target = out_dir / f"{base}.txt"
        if p.resolve() != target.resolve():
            shutil.move(str(p), target)
        return target, 0
    target = out_dir / f"{base}.jsonl"
    shutil.copy2(p, target)
    for a in agents:
        log = Path(a["path"])
        (out_dir / "agents").mkdir(exist_ok=True)
        shutil.copy2(log, out_dir / "agents" / f"{a['stem']}.jsonl")
        meta = log.with_name(log.name.replace(".jsonl", ".meta.json"))
        if meta.is_file():
            shutil.copy2(meta, out_dir / "agents" / f"{a['stem']}.meta.json")
    return target, len(agents)


def shown(path, root) -> str:
    """path relative to root, the folder that holds .sessions, when it lies inside it."""
    try:
        return str(Path(path).resolve().relative_to(root))
    except ValueError:
        return str(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="?")
    ap.add_argument("--latest", action="store_true")
    ap.add_argument("--cwd")
    ap.add_argument("--dest")
    ap.add_argument("--title")
    ap.add_argument("--name")
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("--drop", default="")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--no-source", action="store_true")
    a = ap.parse_args()
    # Previews and paths can hold any character; a non-UTF-8 terminal mustn't crash the run.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")

    if a.path and a.latest:
        ap.error("give either PATH or --latest, not both")
    path, source = resolve(a)
    root = sessions_root(a.dest)
    root_dir = root.parent.resolve()

    links_for, agents = None, []
    if source == "claude-code":
        agents, by_id, links_for = plan_agents(path, a.depth, not a.no_source)
        turns = PARSERS[source](path, links_for(None, False))
    elif source == "terminal":
        turns = parse_terminal_export(path)
    localize(turns)
    if not turns:
        sys.exit(f"no dialogue found in {path}")

    if a.list:
        print(f"{source}: {shown(path, root_dir)}")
        for i, t in enumerate(turns):
            print(f"{i:3} {t['role'][:4]} {t['local_time'] or '(no time)':20} "
                  f"{len(t['text']):6}ch  {preview(t['text'])}")
        return

    if a.name and not KEBAB_RE.match(a.name):
        ap.error(f"--name must be kebab-case: {a.name!r}")
    try:
        drop = {int(x) for x in a.drop.split(",") if x.strip()}
    except ValueError:
        ap.error(f"--drop takes turn numbers from --list, like 3,7: {a.drop!r}")
    bad = [i for i in drop if not 0 <= i < len(turns)]
    if bad:
        ap.error(f"--drop index out of range: {bad} (0..{len(turns) - 1})")
    kept = [t for i, t in enumerate(turns) if i not in drop]

    a.name = a.name or default_name(kept, path, source)
    first = next((t["time"] for t in kept if t.get("time")), "")
    when = stamp(first) if first else datetime.fromtimestamp(os.path.getmtime(path)).strftime(PREFIX_FORMAT)
    base = f"{when}-{a.name}"
    out_dir, base = claim_folder(root, base, path, source)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = file_stem(base)
    md = out_dir / f"{stem}.md"
    md.write_text(render(a.title or a.name.replace("-", " ").capitalize(), kept, ROLE_HEADINGS),
                  encoding="utf-8")

    n_agents = write_agents(agents, by_id, links_for, out_dir, stem) if links_for else 0
    src, n_logs = (None, 0) if a.no_source else keep_source(path, source, out_dir, stem, agents)

    print(f"transcript: {shown(md, root_dir)}")
    if src:
        print(f"source:     {shown(src, root_dir)}" + (" (moved)" if source == "terminal" else ""))
    if n_agents or n_logs:
        print(f"agents:     {shown(out_dir / 'agents', root_dir)} ({n_agents} transcripts, {n_logs} logs)")
    span = [t["local_time"] for t in kept if t["local_time"]]
    print(f"turns: {len(kept)} kept ({sum(t['role'] == 'user' for t in kept)} user), "
          f"{len(drop)} dropped by --drop"
          + (f"; session {span[0]} -> {span[-1]}" if span else "; no turn times in source"))

    problems = verify(out_dir, md, len(kept), n_agents, src, n_logs, source)
    if problems:
        print("verify: FAILED", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        sys.exit(1)
    print("verify: ok (transcript, turn count, agent files, links, logs)")


if __name__ == "__main__":
    main()
