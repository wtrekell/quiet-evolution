"""Parse a raw Claude Code terminal export (the .md that /export or a pasted terminal
capture produces) into the same turns the native parsers return.

Every line that starts at column 0 opens a block, and its first character says what
the block is:

  ❯ text     what the user typed (continuation lines are indented)
  ! cmd      a shell command the user ran; its output, under ⎿, is dropped
  ⏺ Name(…)  a tool call: its output, indented under it, is dropped, and each run of
             calls between the agent's words becomes one "**Actions:**" line
  ⏺ text     the agent speaking: kept and reflowed
  ⏺ User answered Claude's questions:   becomes a **Q:**/**A:** user turn
  ⏺ Agent "…" finished · 7m             dropped; the agent's next words start a new turn
  ✻ …        end-of-turn status; "done [Day] h:mm AM" in it dates the reply
  ※ …        recap: dropped

Lines before the first ❯, ! or ⏺ are the startup banner. Indented summary lines ending
"(ctrl+o to expand)" are dropped wherever they fall.

A terminal export carries no date and only some turns carry a time (the "done" time on a
✻ line). The date comes from walking back from the file's modification time, which is
when the export was written: a named weekday is the most recent such day, and a time
later than the turn after it means the day before. A turn with no ✻ time gets none.
"""

import os
import re
from datetime import datetime, timedelta

from normalize_session import action_label, actions_line

TOOL_HEADER_RE = re.compile(r"^⏺ ([A-Za-z][\w .:-]*)\((.*?)\)?\s*$")
# Terminal tool names, as the native tool and the input key the argument fills.
EXPORT_TOOLS = {
    "Read": ("Read", "file_path"),
    "Update": ("Edit", "file_path"),
    "Edit": ("Edit", "file_path"),
    "Write": ("Write", "file_path"),
    "Bash": ("Bash", "command"),
    "Search": ("Grep", "pattern"),
    "Fetch": ("WebFetch", "url"),
    "Web Search": ("WebSearch", "query"),
    "Skill": ("Skill", "skill"),
}
AGENT_DONE_RE = re.compile(r'^⏺ Agent ".*" finished')
ANSWERED = "⏺ User answered Claude's questions:"
SUMMARY_RE = re.compile(r"^\s+\S.*\(ctrl\+o to expand\)\s*$")
DONE_RE = re.compile(
    r"done (?:(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) )?"
    r"(\d{1,2}):(\d{2}) ?([AP]M)"
)
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
BOX_CHARS = set("┌┬┐├┼┤└┴┘─│")
STRUCTURE_RE = re.compile(r"^(\s*)([-*•]|\d+[.)]|#{1,6}|>|```|\|)\s")


def blocks(lines):
    """Split into (marker, [lines]) at each non-blank column-0 line."""
    out, cur = [], None
    for line in lines:
        if line and not line[0].isspace():
            cur = [line]
            out.append(cur)
        elif cur is not None:
            cur.append(line)
    return out


def dedent(lines, n=2):
    return [ln[n:] if ln[:n].isspace() else ln.lstrip() for ln in lines]


def convert_box_table(rows):
    """Box-drawing table lines -> markdown table lines. A row whose cells are empty
    except where the row above continues is merged into that row."""
    # The lines between two border lines are one row, wrapped across terminal lines.
    groups, group = [], []
    for r in rows:
        s = r.strip()
        if s[:1] in "├┌└":
            if group:
                groups.append(group)
            group = []
        elif s.startswith("│"):
            group.append([c.strip() for c in s.strip("│").split("│")])
    if group:
        groups.append(group)
    if not groups:
        return []
    merged = []
    for g in groups:
        width = max(len(x) for x in g)
        merged.append([" ".join(x[i] for x in g if i < len(x) and x[i]) for i in range(width)])
    width = max(len(r) for r in merged)
    merged = [r + [""] * (width - len(r)) for r in merged]
    md = ["| " + " | ".join(merged[0]) + " |", "|" + "---|" * width]
    md += ["| " + " | ".join(r) + " |" for r in merged[1:]]
    return md


def reflow(lines, width=78):
    """Rejoin hard-wrapped text into paragraphs, keeping list items, headings, quotes and
    tables as their own lines, and converting box-drawing tables.

    width is the text width after the 2-column indent. A line is joined to the one
    before it only when that one was wrapped: its first word would not have fit on the
    line before. Short lines in a row (code, a YAML block) keep their breaks."""
    out, para, table = [], [], []

    def end_para():
        if para:
            out.append(" ".join(p.strip() for p in para) if len(para) > 1 else para[0].rstrip())
            para.clear()

    def end_table():
        if table:
            out.extend(convert_box_table(table))
            table.clear()

    for ln in lines:
        s = ln.strip()
        if s and s[0] in BOX_CHARS:
            end_para()
            table.append(s)
            continue
        end_table()
        if not s:
            end_para()
            if out and out[-1] != "":
                out.append("")
            continue
        m = STRUCTURE_RE.match(ln)
        if m:
            end_para()
            para.append(ln.rstrip())  # keeps its indent, so nested lists survive
            continue
        wrapped = bool(para) and len(para[-1].rstrip()) + 1 + len(s.split()[0]) > width - 1
        if para and not wrapped:
            end_para()  # the line before ended short: a real line break
        elif (
            para
            and STRUCTURE_RE.match(para[0])
            and len(ln) - len(ln.lstrip()) < len(para[0]) - len(para[0].lstrip())
        ):
            # back above the list item's indent: a new paragraph, even after a long line
            end_para()
        para.append(ln)
    end_para()
    end_table()
    return "\n".join(out).strip()


def estimate_width(lines, default=80):
    """Guess the terminal width when no padded input line gives it. Wrapped text leaves
    several lines within a word's length of the width, so the longest line is the width
    once a few others come close to it; otherwise fall back to the default."""
    lengths = sorted((len(ln.rstrip()) for ln in lines if ln.startswith("  ")), reverse=True)
    if len(lengths) >= 3 and lengths[2] >= lengths[0] - 12:
        return lengths[0]
    return default


def parse_answers(lines):
    text = " ".join(ln.strip() for ln in lines[1:])
    text = text.replace("⎿", " ")
    pairs = []
    for item in [x.strip() for x in text.split("·") if x.strip()]:
        q, _, a = item.rpartition(" → ")
        if q:
            pairs.append(f"**Q:** {' '.join(q.split())}\n**A:** {' '.join(a.split())}")
    return "\n\n".join(pairs)


def date_turns(turns, done_marks, mtime):
    """Fill each turn's time from the ✻ "done" time that ended it, dating backwards from
    the export's modification time."""
    anchor = datetime.fromtimestamp(mtime)
    later = anchor
    for idx in sorted(done_marks, reverse=True):
        day, hh, mm, ampm = done_marks[idx]
        hour = int(hh) % 12 + (12 if ampm == "PM" else 0)
        if day:
            back = (later.weekday() - WEEKDAYS.index(day)) % 7
            dt = (later - timedelta(days=back)).replace(
                hour=hour, minute=int(mm), second=0, microsecond=0
            )
            if dt > later:
                dt -= timedelta(days=7)
        else:
            dt = later.replace(hour=hour, minute=int(mm), second=0, microsecond=0)
            if dt > later:
                dt -= timedelta(days=1)
        turns[idx]["time"] = dt.astimezone().isoformat()
        later = dt


def parse_terminal_export(path: str):
    with open(path, encoding="utf-8") as f:
        # The CLI puts a no-break space after some markers; treat it as a space.
        lines = [ln.rstrip("\n").replace("\u00a0", " ") for ln in f]
    # User input lines are padded with spaces to the terminal width.
    padded = [len(ln) for ln in lines if ln.startswith("❯") and ln.endswith(" ")]
    width = (max(padded) if padded else estimate_width(lines)) - 2
    turns, done_marks = [], {}
    assistant = None  # lines of the open assistant turn
    acts = []  # tool calls since the assistant last spoke

    def flush_acts():
        nonlocal assistant
        if acts:
            assistant = assistant or []
            if assistant:
                assistant.append("")
            assistant.append(actions_line(acts))
            acts.clear()

    def close_assistant():
        nonlocal assistant
        flush_acts()
        if assistant:
            text = reflow(assistant, width)
            if text:
                turns.append({"role": "assistant", "time": None, "text": text})
        assistant = None

    started = False
    for blk in blocks(lines):
        head = blk[0]
        body = [ln for ln in blk[1:] if not SUMMARY_RE.match(ln)]
        if not started and head[0] not in "❯!⏺":
            continue  # startup banner
        started = True
        if head.startswith("❯"):
            close_assistant()
            first = head[1:].strip()
            rest = dedent([ln for ln in body if not ln.lstrip().startswith("⎿")])
            text = reflow([first, *rest], width)
            if text:
                turns.append(
                    {
                        "role": "user",
                        "time": None,
                        "text": text,
                        "command": "slash" if text.startswith("/") else None,
                    }
                )
        elif head.startswith("!"):
            close_assistant()
            turns.append({"role": "user", "time": None, "text": head.strip(), "command": "shell"})
        elif head.startswith(ANSWERED):
            close_assistant()
            text = parse_answers(blk)
            if text:
                turns.append({"role": "user", "time": None, "text": text})
        elif AGENT_DONE_RE.match(head):
            close_assistant()
        elif m := TOOL_HEADER_RE.match(head):
            name, key = EXPORT_TOOLS.get(m.group(1), (m.group(1), None))
            label = action_label(name, {key: m.group(2)} if key else {})
            if label:
                acts.append(label)
        elif head.startswith("⏺"):
            flush_acts()
            assistant = assistant or []
            if assistant:
                assistant.append("")
            assistant += [head[1:].strip(), *dedent(body)]
        elif head.startswith("✻"):
            close_assistant()
            m = DONE_RE.search(head)
            if m and turns and turns[-1]["role"] == "assistant":
                done_marks[len(turns) - 1] = m.groups()
        # ※ recaps and anything else at column 0: dropped
    close_assistant()

    # A slash command that got no reply isn't dialogue (/clear, a bare /plugin install).
    keep = [
        i
        for i, t in enumerate(turns)
        if not (
            t.get("command") == "slash"
            and (i + 1 >= len(turns) or turns[i + 1]["role"] != "assistant")
        )
    ]
    kept = [turns[i] for i in keep]
    marks = {keep.index(i): v for i, v in done_marks.items() if i in keep}
    date_turns(kept, marks, os.path.getmtime(path))
    for t in kept:
        t.pop("command", None)
    return kept
