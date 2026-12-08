"""Normalize a native Claude Code session log into a flat list of turns:
[{"role": "user"|"assistant", "time": "<ISO 8601>", "text": "..."}].

Kept: what the user typed (a slash command as "/name args", a shell command as
"! command"), answers to interactive questions, every text block the assistant wrote,
with consecutive blocks merged into one reply, and each tool call in place: its input,
any file-history backup it caused, and its result, with code and structured data in
fenced blocks. Dropped: thinking, injected framing (system reminders, command plumbing,
compaction summaries), and a slash command no reply followed (/clear).
"""

import json
import os
import re
from datetime import datetime, timezone


def to_local(iso_ts: str) -> str:
    if not iso_ts:
        return ""
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().strftime("%Y-%m-%d %H:%M %Z")


def read_jsonl(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(rec, dict):
                yield rec


# Tools whose calls are bookkeeping, or show up in the transcript some other way
# (answers, subagent links). Terminal exports leave these out of their action lines.
SILENT_TOOLS = {
    "AskUserQuestion",
    "ToolSearch",
    "TodoWrite",
    "TaskCreate",
    "TaskUpdate",
    "TaskList",
    "TaskGet",
    "TaskOutput",
    "Agent",
    "Task",
    "SendMessage",
    "SubagentHandback",
}
# Tools a native transcript shows some other way: answers as Q/A, subagent calls as links
# to the agent's own file, which holds its prompt and report.
SHOWN_ELSEWHERE = {"AskUserQuestion", "Agent", "Task", "SendMessage", "SubagentHandback"}
CD_PREFIX_RE = re.compile(r"""^cd ("[^"]*"|'[^']*'|\S+)\s*(&&|;)\s*""")


def clip(text, n=70) -> str:
    one = " ".join(str(text).strip().split("\n")[0].split())
    return one if len(one) <= n else one[: n - 1] + "…"


def code(text) -> str:
    return f"`` {text} ``" if "`" in text else f"`{text}`"


def short_path(path, cwd=None) -> str:
    path = str(path)
    if cwd and path.startswith(cwd.rstrip("/") + "/"):
        path = os.path.relpath(path, cwd)
    home = os.path.expanduser("~")
    if path.startswith(home + "/"):
        path = "~" + path[len(home) :]
    return code(path)


def action_label(name, inp, cwd=None, silent=SILENT_TOOLS) -> str:
    """A few words for one tool call, or "" for a call in silent."""
    if not name or name in silent:
        return ""
    inp = inp if isinstance(inp, dict) else {}
    target = inp.get("file_path") or inp.get("notebook_path") or inp.get("path")
    if name == "Bash":
        if inp.get("description"):
            return clip(inp["description"])
        return "ran " + code(clip(CD_PREFIX_RE.sub("", str(inp.get("command", "")).strip()), 60))
    if name == "Read" and target:
        return "read " + short_path(target, cwd)
    if name in ("Edit", "MultiEdit", "NotebookEdit") and target:
        return "edited " + short_path(target, cwd)
    if name == "Write" and target:
        return "wrote " + short_path(target, cwd)
    if name in ("Grep", "Glob") and inp.get("pattern"):
        return "searched for " + code(clip(inp["pattern"], 50))
    if name == "WebSearch" and inp.get("query"):
        return f'searched the web for "{clip(inp["query"], 60)}"'
    if name == "WebFetch" and inp.get("url"):
        return "fetched " + clip(inp["url"], 70)
    if name == "Skill" and inp.get("skill"):
        return "used skill " + code(str(inp["skill"]))
    if name == "ExitPlanMode":
        return "presented a plan"
    if name.startswith("mcp__"):
        server, _, tool = name[5:].partition("__")
        return f"called {code(tool or server)} ({server})"
    return "called " + code(name)


def actions_line(labels) -> str:
    """One line for a run of tool calls, repeats collapsed in first-seen order."""
    counts = {}
    for label in labels:
        counts[label] = counts.get(label, 0) + 1
    return "**Actions:** " + " · ".join(f"{k} ×{n}" if n > 1 else k for k, n in counts.items())


LANGS = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".jsx": "jsx",
    ".json": "json",
    ".md": "markdown",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "zsh",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".html": "html",
    ".css": "css",
    ".sql": "sql",
    ".xml": "xml",
    ".rb": "ruby",
    ".go": "go",
    ".rs": "rust",
    ".swift": "swift",
    ".java": "java",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".lua": "lua",
    ".ini": "ini",
    ".csv": "csv",
}


def lang_for(path) -> str:
    return LANGS.get(os.path.splitext(str(path or ""))[1].lower(), "")


def fence(body, lang="") -> str:
    """body in a fenced code block whose fence is longer than any backtick run inside it."""
    body = str(body).rstrip("\n")
    runs = [len(m) for m in re.findall(r"`{3,}", body)]
    ticks = "`" * max([3] + [n + 1 for n in runs])
    return f"{ticks}{lang}\n{body}\n{ticks}"


FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def in_fence(lines):
    """For each line, True when it is part of a fenced code block (fence lines included).
    A fence closes only on a run of the same character at least as long as the opener."""
    flags, opener = [], None
    for line in lines:
        m = FENCE_RE.match(line)
        if opener is None:
            if m:
                opener = m.group(1)
            flags.append(opener is not None)
        else:
            flags.append(True)
            if (
                m
                and m.group(1)[0] == opener[0]
                and len(m.group(1)) >= len(opener)
                and not m.group(2).strip()
            ):
                opener = None
    return flags


def as_json(value) -> str:
    return fence(json.dumps(value, indent=2, ensure_ascii=False), "json")


def diff(old, new) -> str:
    lines = [f"-{x}" for x in str(old).split("\n")] + [f"+{x}" for x in str(new).split("\n")]
    return fence("\n".join(lines), "diff")


def tool_use_md(name, inp, cwd=None) -> str:
    """A tool call: a heading line naming what it did, then its input. Code goes in a
    block in its own language (a shell command, a written file, an edit as a diff); the
    input fields left over go in a JSON block."""
    inp = dict(inp) if isinstance(inp, dict) else {"input": inp}
    label = action_label(name, inp, cwd, silent=())
    out = [
        f"**Tool use:** {label} ({code(name)})"
        if label != "called " + code(name)
        else f"**Tool use:** {code(name)}"
    ]
    target = inp.get("file_path") or inp.get("notebook_path")
    if name == "Bash":
        inp.pop("description", None)
        out.append(fence(inp.pop("command", ""), "bash"))
    elif name == "Write" and "content" in inp:
        inp.pop("file_path", None)
        out.append(fence(inp.pop("content"), lang_for(target)))
    elif name == "Edit" and "old_string" in inp:
        inp.pop("file_path", None)
        out.append(diff(inp.pop("old_string"), inp.pop("new_string", "")))
    elif name == "MultiEdit" and isinstance(inp.get("edits"), list):
        inp.pop("file_path", None)
        out += [
            diff(e.get("old_string", ""), e.get("new_string", ""))
            for e in inp.pop("edits")
            if isinstance(e, dict)
        ]
    elif name == "NotebookEdit" and "new_source" in inp:
        inp.pop("notebook_path", None)
        out.append(
            fence(
                inp.pop("new_source"),
                "python" if inp.get("cell_type") != "markdown" else "markdown",
            )
        )
    elif name == "Read":
        inp.pop("file_path", None)
    if inp:
        out.append(as_json(inp))
    return "\n\n".join(out)


def tool_result_md(block, tool_name=None, tool_input=None) -> str:
    """A tool result: text in a fenced block (a file read in the file's language, JSON as
    JSON), images and tool references as notes."""
    content = block.get("content")
    if isinstance(content, str):
        items = [{"type": "text", "text": content}]
    elif isinstance(content, list):
        items = [b for b in content if isinstance(b, dict)]
    else:
        items = []
    head = "**Tool result (error):**" if block.get("is_error") else "**Tool result:**"
    out, texts = [head], []
    for b in items:
        if b.get("type") == "text":
            texts.append(b.get("text", ""))
        elif b.get("type") == "image":
            out.append("*[image]*")
        elif b.get("type") == "tool_reference":
            out.append("Loaded tool " + code(str(b.get("tool_name", ""))))
        else:
            out.append(as_json(b))
    text = "\n".join(texts)
    if text.strip():
        lang = ""
        if tool_name == "Read" and isinstance(tool_input, dict):
            lang = lang_for(tool_input.get("file_path"))
        else:
            try:
                if text.lstrip()[:1] in "{[":
                    json.loads(text)
                    lang = "json"
            except ValueError:
                pass
        out.insert(1, fence(text, lang or "text"))
    elif len(out) == 1:
        out.append("*(no output)*")
    return "\n\n".join(out)


def file_history_md(rec, session_id, cwd=None) -> str:
    """A file-history-delta record: Claude Code saving a file before a tool changed it."""
    backup = rec.get("backup") or {}
    path = short_path(rec.get("trackingPath", ""), cwd)
    when = to_local_time(backup.get("backupTime") or rec.get("timestamp"))
    head = f"**File history:** {path}, version {backup.get('version', '?')}" + (
        f", {when}" if when else ""
    )
    name = backup.get("backupFileName")
    if not name:
        return head + ": new file, nothing to back up"
    where = os.path.join(
        os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"),
        "file-history",
        session_id or "",
        name,
    )
    return f"{head}, backed up as {short_path(where)}"


def to_local_time(iso_ts) -> str:
    if not iso_ts:
        return ""
    dt = datetime.fromisoformat(str(iso_ts).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().strftime("%H:%M:%S")


class Turns:
    """Builds the turn list. say() merges consecutive text from the same speaker into one
    turn; tool() places a tool call in the open turn, and history() and result() attach
    to it later by id; add() always starts a turn of its own. finish() returns the turns."""

    def __init__(self):
        self.turns = []
        self._open = None
        self._tools = {}

    def say(self, role, time, text):
        if not text.strip():
            return
        if self._open and self._open["role"] == role:
            self._open["parts"].append(text)
        else:
            self.close()
            self._open = {"role": role, "time": time, "parts": [text]}

    def tool(self, role, time, tool_id, md, name=None, inp=None):
        if not (self._open and self._open["role"] == role):
            self.close()
            self._open = {"role": role, "time": time, "parts": []}
        entry = {"use": md, "history": [], "result": None, "name": name, "input": inp}
        self._open["parts"].append(entry)
        if tool_id:
            self._tools[tool_id] = entry

    def history(self, tool_id, md) -> bool:
        entry = self._tools.get(tool_id)
        if entry is None:
            return False
        entry["history"].append(md)
        return True

    def result(self, block):
        entry = self._tools.get(block.get("tool_use_id"))
        if entry is not None and entry["result"] is None:
            entry["result"] = tool_result_md(block, entry["name"], entry["input"])

    def open_only(self, prefix) -> bool:
        """True when the open turn holds nothing but lines starting with prefix."""
        return bool(self._open) and all(
            isinstance(p, str) and p.startswith(prefix) for p in self._open["parts"]
        )

    def add(self, role, time, text, **extra):
        # Nothing to add (a tool result, bare plumbing) leaves the open turn open, so a
        # reply split by tool calls still reads as one.
        if not text.strip():
            return
        self.close()
        self.turns.append({"role": role, "time": time, "text": text.strip(), **extra})

    def close(self):
        if self._open and self._open["parts"]:
            self.turns.append(
                {
                    "role": self._open["role"],
                    "time": self._open["time"],
                    "parts": self._open["parts"],
                }
            )
        self._open = None

    def finish(self):
        """The turns, each tool call rendered with whatever attached to it since."""
        self.close()
        for t in self.turns:
            parts = t.pop("parts", None)
            if parts is not None:
                t["text"] = "\n\n".join(
                    p
                    if isinstance(p, str)
                    else "\n\n".join(
                        [p["use"], *p["history"]] + ([p["result"]] if p["result"] else [])
                    )
                    for p in parts
                )
        return self.turns


# Wrapper tags Claude Code injects around slash-command and hook plumbing. If stripping
# them leaves nothing, the record isn't something the user said.
CC_NOISE_TAG_RE = re.compile(
    r"<(local-command-caveat|local-command-stdout|command-name|command-message|"
    r"command-args|system-reminder|user-prompt-submit-hook|task-notification|"
    r"bash-stdout|bash-stderr)>.*?</\1>",
    re.DOTALL,
)
CC_COMMAND_NAME_RE = re.compile(r"<command-name>\s*(.*?)\s*</command-name>", re.DOTALL)
CC_COMMAND_ARGS_RE = re.compile(r"<command-args>\s*(.*?)\s*</command-args>", re.DOTALL)
CC_BASH_INPUT_RE = re.compile(r"<bash-input>\s*(.*?)\s*</bash-input>", re.DOTALL)
CC_AGENT_MESSAGE_RE = re.compile(r'<agent-message from="([^"]+)">')


def strip_cc_noise(text: str) -> str:
    return CC_NOISE_TAG_RE.sub("", text).strip()


def cc_typed_command(text: str) -> str:
    """A slash command or "!" shell command the user typed, as they typed it, or ""."""
    m = CC_COMMAND_NAME_RE.search(text)
    if m:
        name = "/" + m.group(1).strip().lstrip("/")
        a = CC_COMMAND_ARGS_RE.search(text)
        return f"{name} {a.group(1).strip()}".strip() if a else name
    m = CC_BASH_INPUT_RE.search(text)
    return "! " + m.group(1).strip() if m else ""


def cc_block_text(content) -> str:
    """The typed text of a user message stored as content blocks (one with a pasted image),
    or "" for tool results and interruption markers."""
    if any(b.get("type") == "tool_result" for b in content if isinstance(b, dict)):
        return ""
    texts = [
        b.get("text", "")
        for b in content
        if isinstance(b, dict)
        and b.get("type") == "text"
        and not b.get("text", "").startswith("[Request interrupted")
    ]
    images = sum(1 for b in content if isinstance(b, dict) and b.get("type") == "image")
    if not "".join(texts).strip():
        return ""
    note = [f"*[{images} image{'s' if images > 1 else ''} attached]*"] if images else []
    return "\n\n".join([strip_cc_noise(t) for t in texts] + note)


def format_question_answers(result) -> str:
    """Render an AskUserQuestion tool result as **Q:**/**A:** pairs, or "" if it isn't one."""
    if not isinstance(result, dict) or not isinstance(result.get("answers"), dict):
        return ""
    answers = result["answers"]
    annotations = result.get("annotations") or {}
    questions = [q.get("question") for q in result.get("questions") or [] if isinstance(q, dict)]
    # Keep the order the questions were asked in; pick up any answer not matched to one.
    ordered = [q for q in questions if q in answers] + [q for q in answers if q not in questions]
    pairs = []
    for q in ordered:
        pair = f"**Q:** {q}\n**A:** {answers[q]}"
        note = annotations.get(q)
        if isinstance(note, dict) and note.get("notes"):
            pair += f"\n**Notes:** {note['notes']}"
        pairs.append(pair)
    return "\n\n".join(pairs)


def is_clean_session(name: str) -> bool:
    return name.rsplit(":", maxsplit=1)[-1].lstrip("/") == "wt-session-review"


def link_text(target) -> str:
    if target.get("href"):
        return f"[{target['label']}]({target['href']})"
    return f"{target['label']} ({target.get('note') or 'log not rendered'})"


def agent_link_line(block, links, names):
    """The line that stands in for a tool call tied to a subagent, or "".

    links maps a tool_use id or an agent id to {"agent_id", "label", "href", "note"}
    (href None when that agent's log isn't rendered). names maps an Agent call's `name`
    to its agent id, so a SendMessage addressed by name still resolves."""
    name, inp = block.get("name"), block.get("input") or {}
    if name == "SendMessage":
        to = str(inp.get("to", ""))
        target = links.get(to) or links.get(names.get(to, ""))
        if not target:
            return ""
        what = inp.get("summary") or " ".join(str(inp.get("message", "")).split())[:120]
        return f"→ **Message to** {link_text(target)}: {what}"
    target = links.get(block.get("id", ""))
    if not target:
        return ""
    if inp.get("name"):
        names[str(inp["name"])] = target["agent_id"]
    kind = "Subagent" if name in ("Agent", "Task") else f"{name} subagent"
    return f"→ **{kind}:** {link_text(target)}"


def report_line(content, links):
    """For a subagent's injected hand-back, a line noting that it came back (its text is in
    the agent's own log), or ""."""
    m = CC_AGENT_MESSAGE_RE.search(content)
    if not m or not links.get(m.group(1)):
        return ""
    verb = "Report from" if "[Subagent hand-back]" in content else "Message from"
    return f"← **{verb}** {link_text(links[m.group(1)])}"


def tool_call(t, role, ts, block, links, names, cwd):
    """A subagent link line for a call tied to a subagent; nothing for a call shown some
    other way; otherwise the call itself, which its result and file history join later."""
    line = agent_link_line(block, links, names)
    name = block.get("name")
    if line:
        t.say(role, ts, line)
    elif name and name not in SHOWN_ELSEWHERE:
        t.tool(
            role,
            ts,
            block.get("id"),
            tool_use_md(name, block.get("input"), cwd),
            name,
            block.get("input"),
        )


def tool_results(t, content):
    for b in content:
        if isinstance(b, dict) and b.get("type") == "tool_result":
            t.result(b)


def file_history(t, rec, calls, session_id, cwd, role):
    """Attach a file-history-delta to the tool call in the record it names, or set it in
    the open turn when that call isn't shown."""
    md = file_history_md(rec, session_id, cwd)
    ids = calls.get(rec.get("messageId"), [])
    if not (ids and t.history(ids[-1], md)):
        t.say(role, rec.get("timestamp"), md)


def parse_claude_code(path: str, links=None):
    """links: see agent_link_line. With it, each tool call that started or messaged a
    subagent becomes a link line in the assistant's reply; without it those calls are
    dropped."""
    links, names = links or {}, {}
    t = Turns()
    root = None  # the session's starting directory: paths in actions are shown relative to it
    sid = None
    calls = {}  # assistant record uuid -> ids of the tool calls in it
    invoked_at = None  # index of the user turn that last invoked wt-session-review

    for rec in read_jsonl(path):
        rtype, ts = rec.get("type"), rec.get("timestamp")
        root = root or rec.get("cwd")
        sid = sid or rec.get("sessionId")
        if rtype == "file-history-delta":
            file_history(t, rec, calls, sid, root, "assistant")
            continue
        if rtype not in ("user", "assistant") or rec.get("isSidechain"):
            continue
        content = (rec.get("message") or {}).get("content")

        if rtype == "user":
            if rec.get("isMeta"):
                line = report_line(content, links) if isinstance(content, str) else ""
                if line:
                    # Reports arriving together share one reply with what follows them.
                    if not t.open_only("← "):
                        t.close()
                    t.say("assistant", ts, line)
                continue
            if rec.get("isCompactSummary"):
                t.close()  # /compact's summary of the session so far: not dialogue
                continue
            if isinstance(content, list):
                # Tool results join their call; answers to an interactive question are dialogue.
                tool_results(t, content)
                text = format_question_answers(rec.get("toolUseResult")) or cc_block_text(content)
                t.add("user", ts, text)
                continue
            if not isinstance(content, str):
                continue
            if "<task-notification>" in content:
                # A background task finished. Not dialogue, but whatever the assistant
                # says next is a new reply at a new time.
                t.close()
                continue
            typed = cc_typed_command(content)
            if typed:
                if is_clean_session(typed.split()[0]):
                    t.close()
                    invoked_at = len(t.turns)
                t.add("user", ts, typed, command="shell" if typed.startswith("!") else "slash")
            else:
                t.add("user", ts, strip_cc_noise(content))
            continue

        if not isinstance(content, list):
            continue
        for b in content:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text":
                t.say("assistant", ts, b.get("text", ""))
            elif b.get("type") == "tool_use":
                calls.setdefault(rec.get("uuid"), []).append(b.get("id"))
                if b.get("name") == "Skill" and is_clean_session(
                    str((b.get("input") or {}).get("skill", ""))
                ):
                    users = [i for i, x in enumerate(t.turns) if x["role"] == "user"]
                    invoked_at = users[-1] if users else len(t.turns)
                tool_call(t, "assistant", ts, b, links, names, root)
    turns = t.finish()
    # A session cleaned from inside itself ends at the request to clean it, provided the
    # user said nothing after. Otherwise the cleanup was mid-session and the rest is
    # still dialogue.
    if invoked_at is not None and not any(x["role"] == "user" for x in turns[invoked_at + 1 :]):
        turns = turns[:invoked_at]
    return drop_unanswered_commands(turns)


def drop_unanswered_commands(turns):
    """Drop a slash-command turn no assistant reply follows (/clear, or /compact whose
    only output was local). A "!" command is kept either way."""
    return [
        x
        for i, x in enumerate(turns)
        if not (
            x.get("command") == "slash"
            and (i + 1 >= len(turns) or turns[i + 1]["role"] != "assistant")
        )
    ]


PARSERS = {
    "claude-code": parse_claude_code,
}
