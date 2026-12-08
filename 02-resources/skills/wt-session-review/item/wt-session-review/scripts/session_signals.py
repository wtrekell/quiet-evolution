#!/usr/bin/env python3
"""Find where a session leaned on the model for work a rule, hook, script or better tool
choice could do, from Claude Code JSONL transcripts.

transcript_cost.py says what a session cost. This script lists the evidence for *how*
the work could be built better. It prints only short excerpts, never whole results.

Usage:
    session_signals.py PATH [PATH ...] [--with-subagents] [--top N] [--out DIR | --out -] \
[--json OUT]
    session_signals.py PATH [PATH ...] --timeline [--around N] [--out DIR | --out -]
    session_signals.py PATH [PATH ...] --prompts [--with-subagents] [--width N] \
[--out DIR | --out -]

The report goes to <stem>-signals.md and <stem>-signals.json (the timeline to
<stem>-timeline.md, the prompts to <stem>-prompts.md) beside the first PATH \
(the .jsonl's folder, or the folder given;
stem is its name without .jsonl), or into --out DIR; the paths written are printed.
--out - prints the report instead, and --json OUT writes the JSON to OUT either way.

What it reports, per transcript:
  - instructions in force: CLAUDE.md files, nested CLAUDE.md files and skills loaded,
    with their estimated size and how many turns each was re-sent for
  - hooks that ran: by command, how often, and how often they asked, denied, blocked
    or errored
  - the person's messages after the first, each marked when it reads like a
    correction (the strongest sign an instruction is not doing its job), and the tool
    call each interruption cut off
  - failed tool calls, grouped by kind and the first line of the message
  - repeated command shapes: Bash commands with their arguments stripped, run 3+ times
  - inline scripts: heredoc, -c and -e programs, with a fingerprint so the same
    script written again in another transcript is caught
  - tool and agent choice: subagents dispatched (type, model, prompt and return size),
    skills invoked, deferred tools loaded one ToolSearch at a time, shell used to
    read or search files, sleep/poll loops, identical calls repeated

Across transcripts, it lists the command shapes, inline scripts and corrections that
recur in more than one. Recurrence across sessions is the best evidence that work
belongs in a script, a rule or a reference file instead of in each session's judgement.

--prompts lists, per main session, each prompt the person typed: its text, what the work
up to the next prompt cost (API turns, tool calls, tokens processed) and changed (files
written or edited, subagents started, questions asked, failures, interruptions), and
whether the next prompt reads as a correction; then the files more than one prompt
changed, and the prompts the session wrote for subagents. Its header names the models the
session and its subagents ran on, and the prompting reference files to read for them
(references/prompting/general.md, plus references/prompting/models/<model>.md where the
skill has one).
"""

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transcript_cost import (
    content_text,
    error_kind,
    expand,
    parse_ts,
    person_text,
    report_path,
    report_to,
    require_files,
    utf8_stdio,
)

CORRECTION = re.compile(
    r"\b(no[,.!]|nope|don'?t|do not|stop|instead|again|i said|i told|i asked|wrong|not what|"
    r"why did you|why are you|you should(?:n'?t)?|should have|shouldn'?t|never|undo|revert|"
    r"that'?s not|didn'?t ask|not asked|already (?:said|told|answered)|"
    r"inaccurate|incorrect|omitted|"
    r"you (?:missed|forgot|left out|only|skipped|ignored)|fabricat|isn'?t (?:right|what|true)|"
    r"not (?:right|true|correct)|still (?:not|isn'?t|doesn'?t|broken|failing)|"
    r"i need(?:ed)? (?:you|to see)|"
    r"why (?:is|isn'?t|did|didn'?t|are|aren'?t))",
    re.I,
)
INLINE = re.compile(
    r"(?:python3?|node|ruby|perl|bash|sh|zsh)\s+(?:-I\s+)?(?:-\s*<<|-[ce]\s)|<<-?\s*['\"]?\w+['\"]?"
)
SHELL_READ = re.compile(r"^\s*(cat|head|tail|sed\s+-n|less|grep|rg|find|ls|wc)\b")
SLEEP = re.compile(r"\bsleep\s+\d|while\s+.*;\s*do\b.*\bsleep\b", re.S)
ALWAYS_SHOW = 3  # a shape or script must recur this often to count as repeated


def toks(s):
    return max(0, len(s or "") // 4)


text_of = content_text


def first_line(s, n=160):
    s = (s or "").strip()
    s = re.sub(r"</?tool_use_error>", "", s).strip()
    return (s.splitlines() or [""])[0][:n]


def shape(cmd):
    """A Bash command with its arguments stripped: the verbs of each segment, in order."""
    cmd = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n\1\b", "<<HEREDOC", cmd, flags=re.S)
    cmd = re.sub(r"'[^']*'|\"[^\"]*\"", "Q", cmd)
    out = []
    for seg in re.split(r"\s*(?:&&|\|\||;|\||\n)\s*", cmd):
        words = [w for w in seg.split() if not re.match(r"^[A-Z_]+=", w)]
        if not words or words[0] in ("cd", "export", "set"):
            continue
        verb = os.path.basename(words[0])
        sub = (
            words[1]
            if len(words) > 1
            and re.match(r"^[a-z][\w-]*$", words[1])
            and verb
            in (
                "git",
                "gh",
                "npm",
                "uv",
                "pnpm",
                "yarn",
                "docker",
                "brew",
                "cargo",
                "go",
                "kubectl",
                "make",
            )
            else ""
        )
        out.append(f"{verb} {sub}".strip())
    return " | ".join(out[:6])


def inline_body(cmd):
    """The program text of an inline script, or None."""
    if not INLINE.search(cmd):
        return None
    m = re.search(r"<<-?\s*['\"]?(\w+)['\"]?\s*\n(.*?)\n\1\b", cmd, re.S)
    if m:
        return m.group(2)
    m = re.search(r"\s-[ce]\s+(['\"])(.*)\1", cmd, re.S)
    return m.group(2) if m else None


def fingerprint(body):
    """Stable across paths and literals, so the same script rewritten elsewhere matches."""
    lines = [
        ln.strip()
        for ln in body.splitlines()
        if ln.strip() and not ln.strip().startswith(("#", "import ", "from "))
    ]
    norm = re.sub(r"'[^']*'|\"[^\"]*\"|\d+", "_", "\n".join(lines))
    return hashlib.sha1(norm.encode()).hexdigest()[:10]  # noqa: S324 content fingerprint, not security


def analyse(path):
    r = {
        "path": path,
        "turns": 0,
        "instructions": {},
        "hooks": defaultdict(Counter),
        "messages": [],
        "errors": Counter(),
        "error_example": {},
        "shapes": Counter(),
        "shape_example": {},
        "scripts": {},
        "agents": [],
        "skills": Counter(),
        "toolsearch": [],
        "shell_reads": Counter(),
        "polls": 0,
        "dupes": Counter(),
        "tools": Counter(),
    }
    calls = {}  # tool_use_id -> (name, input, turn)
    seen_calls = Counter()
    last_call = None
    opening = True
    msg_ids = set()

    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            att = d.get("attachment")
            if isinstance(att, dict):
                t = att.get("type")
                if t == "instructions":
                    for f in att.get("files") or []:
                        r["instructions"].setdefault(
                            f.get("path"),
                            {
                                "kind": f.get("type"),
                                "tokens": toks(f.get("content")),
                                "from_turn": r["turns"],
                            },
                        )
                elif t == "nested_memory":
                    c = att.get("content")
                    body = c.get("content") if isinstance(c, dict) else c
                    r["instructions"].setdefault(
                        att.get("path"),
                        {"kind": "nested", "tokens": toks(body), "from_turn": r["turns"]},
                    )
                elif t == "invoked_skills":
                    for s in att.get("skills") or []:
                        r["instructions"].setdefault(
                            f"skill:{s.get('name')}",
                            {
                                "kind": "skill",
                                "tokens": toks(s.get("content")),
                                "from_turn": r["turns"],
                            },
                        )
                elif t in ("hook_success", "hook_blocking_error", "hook_non_blocking_error"):
                    cmd = (
                        att.get("command")
                        or (att.get("blockingError") or {}).get("command")
                        or att.get("hookName")
                        or "?"
                    )
                    h = r["hooks"][f"{att.get('hookName', '?')}  {cmd[:110]}"]
                    h["runs"] += 1
                    out = str(att.get("stdout") or "")
                    for dec in ("deny", "ask", "block"):
                        if f'"{dec}"' in out:
                            h[dec] += 1
                    if t != "hook_success" or str(att.get("exitCode")) not in ("0", "None"):
                        h["errors" if t != "hook_success" else "nonzero exit"] += 1
            if d.get("type") == "system" and d.get("subtype") == "stop_hook_summary":
                for hi in d.get("hookInfos") or []:
                    h = r["hooks"][f"Stop  {str(hi.get('command'))[:110]}"]
                    h["runs"] += 1
                if d.get("preventedContinuation"):
                    r["hooks"]["Stop  (summary)"]["block"] += 1
            msg = d.get("message")
            if not isinstance(msg, dict):
                continue
            if d.get("type") == "assistant":
                if msg.get("model") == "<synthetic>":
                    continue  # written by Claude Code itself, not an API turn
                mid = msg.get("id") or d.get("uuid")
                if mid not in msg_ids:
                    msg_ids.add(mid)
                    r["turns"] += 1
                for b in msg.get("content") or []:
                    if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                        continue
                    name, inp = b.get("name") or "?", b.get("input") or {}
                    calls[b.get("id")] = (name, inp, r["turns"])
                    last_call = f"{name}: {json.dumps(inp)[:120]}"
                    r["tools"][name] += 1
                    key = name + json.dumps(inp, sort_keys=True)
                    seen_calls[key] += 1
                    if seen_calls[key] == 2:
                        r["dupes"][f"{name}: {json.dumps(inp)[:120]}"] = 2
                    elif seen_calls[key] > 2:
                        r["dupes"][f"{name}: {json.dumps(inp)[:120]}"] = seen_calls[key]
                    if name in ("Bash", "PowerShell") and inp.get("command"):
                        cmd = inp["command"]
                        sh = shape(cmd)
                        if sh:
                            r["shapes"][sh] += 1
                            r["shape_example"].setdefault(sh, cmd.replace("\n", " ")[:160])
                        body = inline_body(cmd)
                        if body and len(body) > 200:
                            fp = fingerprint(body)
                            s = r["scripts"].setdefault(
                                fp,
                                {
                                    "count": 0,
                                    "chars": 0,
                                    "first": first_line(
                                        body.split("\n", 3)[-1] if body.count("\n") > 2 else body,
                                        100,
                                    ),
                                    "desc": inp.get("description", "")[:80],
                                },
                            )
                            s["count"] += 1
                            s["chars"] += len(body)
                        m = SHELL_READ.match(re.sub(r"^\s*cd\s+\S+\s*(&&|;)\s*", "", cmd))
                        if m:
                            r["shell_reads"][m.group(1).split()[0]] += 1
                        if SLEEP.search(cmd):
                            r["polls"] += 1
                    elif name in ("Agent", "Task"):
                        r["agents"].append(
                            {
                                "id": b.get("id"),
                                "type": inp.get("subagent_type") or "general-purpose",
                                "model": inp.get("model") or "inherit",
                                "desc": inp.get("description", "")[:80],
                                "prompt_tokens": toks(inp.get("prompt")),
                                "background": bool(inp.get("run_in_background")),
                                "return_tokens": None,
                            }
                        )
                    elif name == "Skill":
                        r["skills"][inp.get("skill")] += 1
                    elif name == "ToolSearch":
                        r["toolsearch"].append(str(inp.get("query"))[:80])
            elif d.get("type") == "user":
                content = msg.get("content")
                text = text_of(content)
                if "[Request interrupted" in text:
                    r["messages"].append(
                        {
                            "turn": r["turns"],
                            "text": "[interrupted]",
                            "after": last_call,
                            "correction": True,
                        }
                    )
                elif person_text(d) and "/subagents/" not in path:
                    if opening:
                        opening = False
                    else:
                        clean = re.sub(r"<[^>]+>", " ", person_text(d))
                        r["messages"].append(
                            {
                                "turn": r["turns"],
                                "text": " ".join(clean.split())[:240],
                                "correction": bool(CORRECTION.search(clean[:160])),
                            }
                        )
                if not isinstance(content, list):
                    continue
                for b in content:
                    if not isinstance(b, dict) or b.get("type") != "tool_result":
                        continue
                    name, inp, _ = calls.get(b.get("tool_use_id"), ("?", {}, 0))
                    body = (
                        text_of(b.get("content"))
                        if not isinstance(b.get("content"), str)
                        else b["content"]
                    )
                    if name in ("Agent", "Task"):
                        for a in r["agents"]:
                            if a["id"] == b.get("tool_use_id"):
                                tur = d.get("toolUseResult")
                                if isinstance(tur, dict) and tur.get("isAsync"):
                                    a["background"] = True
                                else:
                                    a["return_tokens"] = toks(body)
                    if b.get("is_error"):
                        fl = first_line(body)
                        kind = error_kind(body, d)
                        key = f"{kind}  {name}: {re.sub(r'[0-9a-f]{8,}|/[^ ]+', '…', fl)[:120]}"
                        r["errors"][key] += 1
                        r["error_example"].setdefault(key, f"{name}: {json.dumps(inp)[:120]}")
    for ins in r["instructions"].values():
        ins["resent"] = ins["tokens"] * max(0, r["turns"] - ins["from_turn"])
    return r


def timeline(path, around=None, width=200):
    """One line per event: the person's messages, the agent's text, tool calls and failures.

    With `around`, only the `around` events before each of the person's messages, and the
    message.
    """
    ev = []
    turn = 0
    seen, calls = set(), {}
    opening = True
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = d.get("message")
            if not isinstance(msg, dict):
                continue
            if d.get("type") == "assistant":
                if msg.get("model") == "<synthetic>":
                    continue
                mid = msg.get("id") or d.get("uuid")
                if mid not in seen:
                    seen.add(mid)
                    turn += 1
                for b in msg.get("content") or []:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "text" and b.get("text", "").strip():
                        ev.append((turn, "agent", " ".join(b["text"].split())))
                    elif b.get("type") == "tool_use":
                        inp = b.get("input") or {}
                        calls[b.get("id")] = b.get("name")
                        what = (
                            inp.get("description")
                            or inp.get("command")
                            or inp.get("file_path")
                            or inp.get("prompt")
                            or inp.get("pattern")
                            or json.dumps(inp)
                        )
                        ev.append((turn, f"call {b.get('name')}", " ".join(str(what).split())))
            elif d.get("type") == "user":
                content = msg.get("content")
                text = text_of(content)
                if "[Request interrupted" in text:
                    ev.append((turn, "PERSON", "[interrupted]"))
                elif person_text(d):
                    clean = " ".join(re.sub(r"<[^>]+>", " ", person_text(d)).split())
                    ev.append((turn, "PERSON" if not opening else "OPENING", clean))
                    opening = False
                for b in content if isinstance(content, list) else []:
                    if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                        body = (
                            b["content"]
                            if isinstance(b.get("content"), str)
                            else text_of(b.get("content"))
                        )
                        ev.append(
                            (
                                turn,
                                f"FAILED {calls.get(b.get('tool_use_id'), '?')}",
                                first_line(body, width),
                            )
                        )
    keep = range(len(ev))
    if around is not None:
        keep = sorted(
            {
                j
                for i, e in enumerate(ev)
                if e[1] == "PERSON"
                for j in range(max(0, i - around), i + 1)
            }
        )
    out, prev = [], -2
    for i in keep:
        if i != prev + 1:
            out.append("…")
        t, kind, text = ev[i]
        lim = 600 if kind in ("PERSON", "OPENING") else width
        out.append(f"t{t:<4} {kind:<14} {text[:lim]}")
        prev = i
    return "\n".join(out)


PROMPTING_REFS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "references", "prompting"
)
MODEL_ID = re.compile(r"claude-(fable|mythos|opus|sonnet|haiku)-(\d+)(?:-(\d{1,2}))?(?!\d)")
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")


def model_reference(model_id):
    """The model-specific prompting reference for a model id, as a path relative to the skill,
    or None when the skill has none for that model. Mythos shares Fable's guidance."""
    m = MODEL_ID.search(model_id or "")
    if not m:
        return None
    family = "fable" if m.group(1) == "mythos" else m.group(1)
    name = f"{family}-{m.group(2)}" + (f"-{m.group(3)}" if m.group(3) else "") + ".md"
    return (
        f"references/prompting/models/{name}"
        if os.path.isfile(os.path.join(PROMPTING_REFS, "models", name))
        else None
    )


def first_model(path):
    """The model of a transcript's first API turn."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            m = (
                (d.get("message") or {}).get("model")
                if isinstance(d.get("message"), dict)
                else None
            )
            if d.get("type") == "assistant" and m and m != "<synthetic>":
                return m
    return None


def local_time(ts):
    t = parse_ts(ts or "")
    return t.astimezone().strftime("%Y-%m-%d %H:%M %Z") if t else ""


def prompts(path):
    """Each prompt the person typed, with what the work it started cost and changed, up to
    the next prompt; and each prompt the session wrote for a subagent."""
    out, dispatches, seen = [], [], set()
    cur, cwd = None, None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            cwd = cwd or d.get("cwd")
            msg = d.get("message")
            if not isinstance(msg, dict):
                continue
            if d.get("type") == "user":
                content = msg.get("content")
                text = person_text(d)
                if "[Request interrupted" in text_of(content):
                    if cur:
                        cur["interrupted"] = True
                elif text:
                    clean = re.sub(r"</?[\w-]+(?:\s[^>]*)?>", " ", text).strip()
                    cur = {
                        "n": len(out) + 1,
                        "time": local_time(d.get("timestamp")),
                        "text": clean,
                        "correction": bool(CORRECTION.search(clean[:160])),
                        "turns": 0,
                        "calls": 0,
                        "tokens": 0,
                        "output": 0,
                        "models": Counter(),
                        "files": [],
                        "agents": [],
                        "questions": 0,
                        "failures": 0,
                        "interrupted": False,
                    }
                    out.append(cur)
                elif cur and isinstance(content, list):
                    cur["failures"] += sum(
                        1 for b in content if isinstance(b, dict) and b.get("is_error")
                    )
                continue
            if d.get("type") != "assistant" or msg.get("model") == "<synthetic>" or cur is None:
                continue
            mid = msg.get("id") or d.get("uuid")
            if mid not in seen:
                seen.add(mid)
                u = msg.get("usage") or {}
                cur["turns"] += 1
                cur["models"][msg.get("model") or "?"] += 1
                cur["tokens"] += sum(
                    u.get(k) or 0
                    for k in (
                        "input_tokens",
                        "cache_creation_input_tokens",
                        "cache_read_input_tokens",
                        "output_tokens",
                    )
                )
                cur["output"] += u.get("output_tokens") or 0
            for b in msg.get("content") or []:
                if not (isinstance(b, dict) and b.get("type") == "tool_use"):
                    continue
                name, inp = b.get("name"), b.get("input") or {}
                cur["calls"] += 1
                if name in WRITE_TOOLS and (inp.get("file_path") or inp.get("notebook_path")):
                    f = inp.get("file_path") or inp.get("notebook_path")
                    if f not in cur["files"]:
                        cur["files"].append(f)
                elif name == "AskUserQuestion":
                    cur["questions"] += 1
                elif name in ("Agent", "Task"):
                    a = {
                        "from": cur["n"],
                        "desc": inp.get("description", ""),
                        "prompt": inp.get("prompt") or "",
                        "type": inp.get("subagent_type") or "general-purpose",
                        "model": inp.get("model") or "inherit",
                    }
                    cur["agents"].append(a["desc"])
                    dispatches.append(a)
    for p, nxt in zip(out, [*out[1:], None]):
        p["next_correction"] = bool(nxt and nxt["correction"])
    return out, dispatches, cwd


def clip(text, width):
    return (
        text if len(text) <= width else text[:width] + f" … [{len(text) - width:,} more characters]"
    )


def render_prompts(path, sub_files, width):
    ps, ds, cwd = prompts(path)

    def rel(f):
        if cwd and os.path.isabs(f) and f.startswith(cwd + os.sep):
            return os.path.relpath(f, cwd)
        return f

    models = Counter()
    for p in ps:
        models.update(p["models"])
    subs = Counter(m for m in (first_model(f) for f in sub_files) if m)
    out = [f"# Prompts: {os.path.basename(path)}", ""]
    used = [f"{m} (main conversation, {c} API turns)" for m, c in models.most_common()]
    used += [f"{m} ({c} subagent{'s' if c > 1 else ''})" for m, c in subs.most_common()]
    out.append("**Models:** " + ("; ".join(used) or "none recorded"))
    refs = sorted({r for r in map(model_reference, list(models) + list(subs)) if r})
    missing = sorted({m for m in list(models) + list(subs) if not model_reference(m)})
    out.append(
        "\n**Prompting references to read:** "
        + ", ".join(["references/prompting/general.md", *refs])
    )
    if missing:
        out.append(
            f"\n**No model reference for:** {', '.join(missing)}. "
            "Use the general reference only for "
            "these, and say so in the report."
        )
    out += [
        "",
        "## Summary",
        "",
        "| # | Time | Characters | API turns | Tool calls | Tokens processed | Files changed "
        "| Next prompt reads as a correction |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for p in ps:
        out.append(
            f"| P{p['n']} | {p['time']} | {len(p['text']):,} | {p['turns']} | {p['calls']} "
            f"| {p['tokens']:,} | {len(p['files'])} "
            f"| {'yes' if p['next_correction'] else ''}"
            f"{' (interrupted)' if p['interrupted'] else ''} |"
        )
    out += ["", "## Prompts"]
    for p in ps:
        out += ["", f"### P{p['n']} — {p['time']}", ""]
        out += ["> " + ln if ln.strip() else ">" for ln in clip(p["text"], width).split("\n")]
        out.append("")
        out.append(
            f"- Cost until the next prompt: {p['turns']} API turns, {p['calls']} tool calls, "
            f"{p['tokens']:,} tokens processed ({p['output']:,} output); "
            + ", ".join(f"{m} {c}" for m, c in p["models"].most_common())
        )
        if p["files"]:
            out.append("- Files changed: " + ", ".join(f"`{rel(f)}`" for f in p["files"]))
        if p["agents"]:
            out.append("- Subagents started: " + "; ".join(p["agents"]))
        extra = [
            f"{p['questions']} questions asked" if p["questions"] else "",
            f"{p['failures']} failed tool calls" if p["failures"] else "",
            "interrupted by the person" if p["interrupted"] else "",
            "the next prompt reads as a correction (keyword match: read it)"
            if p["next_correction"]
            else "",
        ]
        if any(extra):
            out.append("- " + "; ".join(e for e in extra if e))
    shared = defaultdict(list)
    for p in ps:
        for f in p["files"]:
            shared[f].append(f"P{p['n']}")
    shared = {f: n for f, n in shared.items() if len(n) > 1}
    if shared:
        out += ["", "## Files changed by more than one prompt", ""]
        out += [
            f"- `{rel(f)}`: {', '.join(n)}"
            for f, n in sorted(shared.items(), key=lambda x: -len(x[1]))
        ]
    if ds:
        out += ["", "## Prompts written for subagents"]
        for i, a in enumerate(ds, 1):
            out += [
                "",
                f"### D{i} — {a['desc']} ({a['type']}, model {a['model']}, from P{a['from']})",
                "",
            ]
            out += ["> " + ln if ln.strip() else ">" for ln in clip(a["prompt"], width).split("\n")]
    return "\n".join(out)


def render(r, top):
    out = [f"## {os.path.basename(r['path'])}  ({r['turns']} API turns)"]
    if r["instructions"]:
        out.append("\n**Instructions in force** (estimated tokens x turns re-sent)\n")
        for p, i in sorted(r["instructions"].items(), key=lambda x: -x[1]["resent"])[:top]:
            out.append(
                f"- {i['kind']}: {p}  {i['tokens']:,} tok, from turn {i['from_turn']}, "
                f"re-sent ~{i['resent']:,}"
            )
    if r["hooks"]:
        out.append("\n**Hooks that ran**\n")
        for h, c in sorted(r["hooks"].items(), key=lambda x: -x[1]["runs"])[:top]:
            extra = ", ".join(f"{k} {v}" for k, v in c.items() if k != "runs" and v)
            out.append(f"- {c['runs']}x {h}" + (f"  ({extra})" if extra else ""))
    if r["messages"]:
        n = sum(m["correction"] for m in r["messages"])
        out.append(
            f"\n**The person's messages after the first** "
            f"({len(r['messages'])}, {n} read as corrections; "
            "marked *)\n"
        )
        for m in r["messages"][: top * 3]:
            after = f"  (cut off: {m['after']})" if m.get("after") else ""
            out.append(f"- {'*' if m['correction'] else ' '} turn {m['turn']}: {m['text']}{after}")
    if r["errors"]:
        out.append("\n**Failed tool calls**\n")
        for e, c in r["errors"].most_common(top):
            out.append(f"- {c}x {e}")
    rep = [(s, c) for s, c in r["shapes"].most_common() if c >= ALWAYS_SHOW]
    if rep:
        out.append(f"\n**Repeated command shapes** (run {ALWAYS_SHOW}+ times)\n")
        for s, c in rep[:top]:
            out.append(f"- {c}x `{s}`  e.g. `{r['shape_example'][s]}`")
    if r["scripts"]:
        tot = sum(s["chars"] for s in r["scripts"].values())
        out.append(
            f"\n**Inline scripts** ({sum(s['count'] for s in r['scripts'].values())} written, "
            f"~{tot // 4:,} tokens of output)\n"
        )
        for fp, s in sorted(r["scripts"].items(), key=lambda x: -x[1]["chars"])[:top]:
            out.append(f"- [{fp}] {s['count']}x, {s['chars']:,} chars: {s['desc'] or s['first']}")
    choice = []
    if r["agents"]:
        for a in r["agents"]:
            ret = (
                f"{a['return_tokens']:,} tok"
                if a["return_tokens"] is not None
                else "in its own transcript"
            )
            choice.append(
                f"- agent {a['type']} "
                f"(model {a['model']}{', background' if a['background'] else ''}): "
                f"{a['desc']}  prompt {a['prompt_tokens']:,} tok, return {ret}"
            )
    if r["skills"]:
        choice.append("- skills invoked: " + ", ".join(f"{s} {c}x" for s, c in r["skills"].items()))
    if len(r["toolsearch"]) > 1:
        choice.append(
            f"- ToolSearch called {len(r['toolsearch'])}x: " + "; ".join(r["toolsearch"][:6])
        )
    if r["shell_reads"]:
        choice.append(
            "- shell used to read or search files: "
            + ", ".join(f"{k} {v}" for k, v in r["shell_reads"].most_common())
            + f" (Read {r['tools']['Read']}, Grep {r['tools']['Grep']}, Glob {r['tools']['Glob']})"
        )
    if r["polls"]:
        choice.append(f"- sleep or poll loops in shell: {r['polls']}")
    if r["dupes"]:
        choice.append(
            "- identical calls repeated: "
            + "; ".join(f"{c}x {k}" for k, c in r["dupes"].most_common(5))
        )
    if choice:
        out.append("\n**Tool and agent choice**\n")
        out += choice
    return "\n".join(out)


def render_cross(reports, top):
    out = []
    shapes, scripts, corr = defaultdict(set), defaultdict(set), []
    for r in reports:
        name = os.path.basename(r["path"])
        for s, c in r["shapes"].items():
            if c >= 2:
                shapes[s].add(name)
        for fp in r["scripts"]:
            scripts[fp].add(name)
        corr += [
            m["text"] for m in r["messages"] if m["correction"] and m["text"] != "[interrupted]"
        ]
    sh = [(s, n) for s, n in shapes.items() if len(n) > 1]
    sc = [(s, n) for s, n in scripts.items() if len(n) > 1]
    if not (sh or sc or corr):
        return ""
    out.append(f"## Across {len(reports)} transcripts")
    if sh:
        out.append("\n**Command shapes run 2+ times in more than one transcript**\n")
        for s, n in sorted(sh, key=lambda x: -len(x[1]))[:top]:
            out.append(f"- {len(n)} transcripts: `{s}`")
    if sc:
        out.append("\n**The same inline script in more than one transcript**\n")
        for fp, n in sorted(sc, key=lambda x: -len(x[1]))[:top]:
            out.append(f"- [{fp}] {len(n)} transcripts: {', '.join(sorted(n))[:200]}")
    if corr:
        out.append(f"\n**All corrections** ({len(corr)}) — group these by the rule they point to\n")
        out += [f"- {t}" for t in corr[: top * 3]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("paths", nargs="+")
    ap.add_argument(
        "--with-subagents", action="store_true", help="also analyse <session>/subagents/*.jsonl"
    )
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument(
        "--out",
        metavar="DIR",
        help="folder for <stem>-signals.md and .json, or <stem>-timeline.md "
        "(default: the first path's folder, or the folder given); - prints the report instead",
    )
    ap.add_argument("--json", help="write the full results to this file instead")
    ap.add_argument(
        "--timeline",
        action="store_true",
        help=(
            "print a one-line-per-event timeline instead: "
            "the person, the agent's text, calls, failures"
        ),
    )
    ap.add_argument(
        "--around",
        type=int,
        metavar="N",
        help="with --timeline, keep only the N events before each of the person's messages",
    )
    ap.add_argument(
        "--prompts",
        action="store_true",
        help=(
            "write <stem>-prompts.md instead: each prompt the person typed with what it cost and "
            "changed, the prompts written for subagents, "
            "and the prompting references for the models used"
        ),
    )
    ap.add_argument(
        "--width", type=int, default=2000, help="with --prompts, characters of each prompt to show"
    )
    a = ap.parse_args()
    if a.timeline and a.prompts:
        ap.error("give either --timeline or --prompts, not both")
    utf8_stdio()
    files = expand(a.paths, a.with_subagents)
    require_files(files)
    kind = "timeline" if a.timeline else "prompts" if a.prompts else "signals"
    md = report_path(a.out, a.paths[0], kind)
    js = a.json or (
        report_path(a.out, a.paths[0], "signals", ".json") if md and kind == "signals" else None
    )
    reports = []
    with report_to(md):
        if a.prompts:
            mains = [f for f in files if "/subagents/" not in f]
            for f in mains:
                subs = [s for s in files if s.startswith(f[:-6] + "/subagents/")]
                print(render_prompts(f, subs, a.width) + "\n")
        elif a.timeline:
            for f in files:
                print(f"## {os.path.basename(f)}\n" + timeline(f, a.around) + "\n")
        else:
            for f in files:
                r = analyse(f)
                reports.append(r)
                print(render(r, a.top) + "\n")
            if len(reports) > 1:
                print(render_cross(reports, a.top))
    if js and kind == "signals":
        with open(js, "w", encoding="utf-8") as fh:
            json.dump(
                reports,
                fh,
                indent=1,
                default=lambda o: dict(o) if isinstance(o, Counter) else str(o),
            )
    for path in (md, js if kind == "signals" else None):
        if path:
            print(f"wrote {path}")


if __name__ == "__main__":
    sys.exit(main())
