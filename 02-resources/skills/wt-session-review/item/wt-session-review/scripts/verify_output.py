"""Check the files clean_session.py just wrote, so the skill needn't have the model read them.

verify(out_dir, session_file, expected_turns, expected_agents, source_copy, agent_logs, source)
returns a list of problem strings; empty means the output passed. source_copy is the kept
session log or export (None when not kept); agent_logs is how many subagent logs were kept.
"""

import re
from pathlib import Path

from normalize_session import in_fence

TURN_HEADING_RE = re.compile(r"^## (User|Assistant)\b", re.M)
MD_LINK_RE = re.compile(r"\]\(([^)#\s]+\.(?:md|jsonl))(?:#[^)]*)?\)")
EXPORT_CHROME_RE = re.compile(r"^\s*[⏺⎿✻❯]", re.M)
# Lines this tool writes: subagent links, messages, reports, and an agent file's intro.
GENERATED_LINE_RE = re.compile(r"^(→ \*\*|← \*\*|Subagent, depth )")


def unfenced(text: str) -> str:
    """text without its fenced code blocks, which hold tool input and output, not structure."""
    lines = text.split("\n")
    return "\n".join(line for line, fenced in zip(lines, in_fence(lines)) if not fenced)


def broken_links(md_path: Path) -> list[str]:
    """Only links on lines this tool writes are checked. Links quoted in the conversation
    point into the original repo or another session and can't resolve here."""
    lines = unfenced(md_path.read_text(encoding="utf-8")).split("\n")
    return [
        f"{md_path.name}: link to missing file {target}"
        for line in lines
        if GENERATED_LINE_RE.match(line)
        for target in MD_LINK_RE.findall(line)
        if not (md_path.parent / target).resolve().is_file()
    ]


def verify(
    out_dir,
    session_file,
    expected_turns,
    expected_agents,
    source_copy=None,
    agent_logs=0,
    source="claude-code",
):
    out_dir, session_file = Path(out_dir), Path(session_file)
    problems = []
    if not session_file.is_file() or session_file.stat().st_size == 0:
        return [f"session file missing or empty: {session_file}"]
    text = session_file.read_text(encoding="utf-8")
    if not text.startswith("# "):
        problems.append("session file does not start with an H1 title")
    found = len(TURN_HEADING_RE.findall(unfenced(text)))
    if found != expected_turns:
        problems.append(f"session file has {found} turn headings, expected {expected_turns}")
    if source == "terminal" and EXPORT_CHROME_RE.search(unfenced(text)):
        problems.append("session file has lines starting with terminal-export glyphs (⏺ ⎿ ✻ ❯)")

    agent_files = sorted((out_dir / "agents").glob("*.md"))
    if len(agent_files) != expected_agents:
        problems.append(f"agents/ has {len(agent_files)} files, expected {expected_agents}")
    problems.extend(f"agents/{f.name} is empty" for f in agent_files if f.stat().st_size == 0)

    for f in [session_file, *agent_files]:
        problems += broken_links(f)

    if source_copy is not None:
        copy = Path(source_copy)
        if copy.parent.resolve() != out_dir.resolve() or copy.stem != session_file.stem:
            problems.append(f"session copy {copy.name} is not named after the session file")
        if not copy.is_file() or copy.stat().st_size == 0:
            problems.append(f"session copy missing or empty: {copy.name}")
        logs = len(list((out_dir / session_file.stem / "subagents").glob("agent-*.jsonl")))
        if logs != agent_logs:
            problems.append(
                f"{session_file.stem}/subagents/ has {logs} logs, expected {agent_logs}"
            )
    return problems
