"""Locate a Claude Code session: the current one, or the most recent for a working directory.
Each finder returns {"source", "session_id", "transcript_path", "mtime"} or None."""
import json
import os
import re
from pathlib import Path


def config_dir() -> Path:
    """Claude Code's configuration folder: CLAUDE_CONFIG_DIR when set, else ~/.claude."""
    configured = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(configured).expanduser() if configured else Path.home() / ".claude"


def project_logs(session_id):
    """Logs named <session_id>.jsonl across project folders."""
    base = config_dir() / "projects"
    return sorted(base.glob(f"*/{session_id}.jsonl"))


def sanitize_cwd_to_project_dir(cwd: str) -> str:
    # Claude Code's folder name for a project: every character that isn't a letter or
    # digit becomes '-'. If this misses, the finder falls back to scanning every folder.
    return re.sub(r"[^A-Za-z0-9]", "-", cwd)


def find_claude_code_session(cwd: str):
    base = config_dir() / "projects"
    if not base.is_dir():
        return None
    candidate_dir = base / sanitize_cwd_to_project_dir(cwd)
    search_dirs = [candidate_dir] if candidate_dir.is_dir() else list(base.iterdir())

    best = None
    for d in search_dirs:
        if not d.is_dir():
            continue
        for jsonl in d.glob("*.jsonl"):
            if jsonl.stat().st_size < 500:
                continue  # near-empty (e.g. a bare /clear with no reply)
            # Confirm cwd match by peeking at the first few real records.
            matched = candidate_dir == d
            if not matched:
                try:
                    with jsonl.open(encoding="utf-8", errors="replace") as f:
                        for _ in range(10):
                            line = f.readline()
                            if not line:
                                break
                            try:
                                rec = json.loads(line)
                            except json.JSONDecodeError:
                                continue
                            if rec.get("cwd") == cwd:
                                matched = True
                                break
                except OSError:
                    continue
            if not matched:
                continue
            mtime = jsonl.stat().st_mtime
            if best is None or mtime > best["mtime"]:
                best = {
                    "source": "claude-code",
                    "session_id": jsonl.stem,
                    "transcript_path": str(jsonl),
                    "mtime": mtime,
                }
    return best


def find_current_session():
    """The session this command runs in, by the id Claude Code puts in the environment."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not sid:
        return None
    hits = project_logs(sid)
    if len(hits) != 1:
        return None
    return {"source": "claude-code", "session_id": sid, "transcript_path": str(hits[0]),
            "mtime": hits[0].stat().st_mtime}
