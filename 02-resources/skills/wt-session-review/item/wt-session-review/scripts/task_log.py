"""Task records from a Claude Code transcript.

Computes one record per finished main-session turn or subagent run: the full session ID, the agent
(`main` or the subagent's type and id), the task (the entire prompt that started it), the start and end
time, the duration in seconds and the token cost summed from the transcript.

A turn starts at the last user prompt (a message typed by the user, not a tool result or a system
reminder); a subagent run starts at its first message. A response is streamed into several transcript
lines that share a requestId; each request is counted once, with its largest usage. Standard library only.
"""

import json
from datetime import datetime

FIELDS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def read_entries(path):
    entries = []
    try:
        with open(path) as f:
            for line in f:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if isinstance(entry, dict):
                    entries.append(entry)
    except OSError:
        pass
    return entries


def prompt_text(entry):
    """The text of a user message that a person or a parent agent wrote; None for tool results and reminders."""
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


def task_start(entries, subagent):
    """Index of the entry that starts the task, and its text."""
    found = None
    for index, entry in enumerate(entries):
        text = prompt_text(entry)
        if text is not None:
            found = (index, text)
            if subagent:
                break
    return found


def tokens_since(entries, start):
    by_request = {}
    for position, entry in enumerate(entries[start:]):
        usage = (entry.get("message") or {}).get("usage")
        if entry.get("type") != "assistant" or not isinstance(usage, dict):
            continue
        key = entry.get("requestId") or f"line{position}"
        counts = {name: int(usage.get(name) or 0) for name in FIELDS}
        if key not in by_request or counts["output_tokens"] >= by_request[key]["output_tokens"]:
            by_request[key] = counts
    totals = {name: sum(counts[name] for counts in by_request.values()) for name in FIELDS}
    totals["total_tokens"] = sum(totals.values())
    return totals


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def seconds(start, end):
    try:
        return round((parse_time(end) - parse_time(start)).total_seconds(), 1)
    except (ValueError, AttributeError):
        return None


def record(data):
    event = data.get("hook_event_name")
    subagent = event == "SubagentStop"
    path = data.get("agent_transcript_path") if subagent else data.get("transcript_path")
    entries = read_entries(path) if path else []
    found = task_start(entries, subagent)
    if not found:
        return None
    index, text = found
    stamps = [e.get("timestamp") for e in entries[index:] if isinstance(e.get("timestamp"), str)]
    if not stamps:
        return None
    return {
        "session_id": data.get("session_id"),
        "agent": data.get("agent_type") or "unnamed" if subagent else "main",
        "agent_id": data.get("agent_id") if subagent else None,
        "task": text,
        "start": stamps[0],
        "end": stamps[-1],
        "duration_s": seconds(stamps[0], stamps[-1]),
        **tokens_since(entries, index),
    }
