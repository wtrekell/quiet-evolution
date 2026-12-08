"""Find and normalize the subagent logs that belong to a Claude Code session.

Claude Code keeps each subagent's log beside the session, in
`<session-id>/subagents/agent-<id>.jsonl`, with a `.meta.json` that names the tool call
that started it (`toolUseId`), the agent that started it (`parentAgentId`, absent for
the main session's own agents), its depth (`spawnDepth`), and whether it is a fork
(`isFork`, whose log opens with a copy of its parent's context).
"""

import json
import re
from pathlib import Path

from normalize_session import (
    Turns,
    file_history,
    link_text,
    read_jsonl,
    strip_cc_noise,
    tool_call,
    tool_results,
)


def slug(text: str, limit: int = 60) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:limit].rstrip("-") or "agent"


def first_timestamp(path: Path) -> str:
    return next((r["timestamp"] for r in read_jsonl(path) if r.get("timestamp")), "")


def find_agents(session_path: str):
    """Every subagent log of the session, oldest first, each with a unique file stem
    taken from its description: [{"agent_id", "path", "meta", "depth", "parent",
    "stem", "start"}]."""
    sub = Path(session_path).with_suffix("") / "subagents"
    agents = []
    for meta_path in sorted(sub.glob("agent-*.meta.json")):
        log = meta_path.with_name(meta_path.name.replace(".meta.json", ".jsonl"))
        if not log.is_file():
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8", errors="replace"))
        except (OSError, json.JSONDecodeError):
            continue
        agents.append(
            {
                "agent_id": log.stem.removeprefix("agent-"),
                "path": str(log),
                "meta": meta,
                "depth": int(meta.get("spawnDepth") or 1),
                "parent": meta.get("parentAgentId"),
                "start": first_timestamp(log),
            }
        )
    agents.sort(key=lambda a: (a["start"], a["agent_id"]))
    used = {}
    for a in agents:
        base = slug(a["meta"].get("description") or a["meta"].get("agentType") or "agent")
        used[base] = used.get(base, 0) + 1
        a["stem"] = base if used[base] == 1 else f"{base}-{used[base]}"
    return agents


def parse_agent(agent, links=None):
    """Normalize one subagent log into turns. Roles: "caller" (the prompt it was given,
    and any message sent to it while it ran), "agent" (what it said), and "report" (its
    hand-back to the caller). links works as in normalize_session.agent_link_line, for
    the agents this one started or messaged."""
    links, names = links or {}, {}
    t = Turns()
    root = None  # the agent's starting directory: paths in actions are shown relative to it
    sid = None
    calls = {}  # assistant record uuid -> ids of the tool calls in it
    meta = agent["meta"]
    # A fork's log opens with a copy of its parent's context, up to and including the
    # call that started it; its own work begins after that call.
    start_id = meta.get("toolUseId") if meta.get("isFork") else None

    for rec in read_jsonl(agent["path"]):
        rtype, ts = rec.get("type"), rec.get("timestamp")
        content = (rec.get("message") or {}).get("content")
        root = root or rec.get("cwd")
        sid = sid or rec.get("sessionId")

        if start_id:
            for b in content if rtype == "assistant" and isinstance(content, list) else []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("id") == start_id:
                    start_id = None
                    t.add("caller", ts, str((b.get("input") or {}).get("prompt", "")))
            continue

        if rtype == "file-history-delta":
            file_history(t, rec, calls, sid, root, "agent")
        elif rtype == "attachment":
            att = rec.get("attachment") or {}
            prompt = str(att.get("prompt") or "")
            if att.get("type") != "queued_command" or not prompt:
                continue
            origin = att.get("origin") or {}
            if "<task-notification>" in prompt:
                t.close()  # a background task finished; not dialogue
            elif origin.get("kind") == "peer":
                # Another agent's message; a child's hand-back is in its own file.
                sender = str(origin.get("from", ""))
                who = link_text(links[sender]) if sender in links else f"agent `{sender}`"
                verb = "Report from" if "[Subagent hand-back]" in prompt else "Message from"
                t.say("agent", ts, f"← **{verb}** {who}")
            else:
                t.add("caller", ts, prompt)
        elif rtype == "user":
            # Tool results join their call; injected framing isn't dialogue.
            if isinstance(content, list):
                tool_results(t, content)
            elif (
                isinstance(content, str)
                and not rec.get("isMeta")
                and not rec.get("isCompactSummary")
            ):
                t.add("caller", ts, strip_cc_noise(content))
        elif rtype == "assistant" and isinstance(content, list):
            for b in content:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "tool_use":
                    calls.setdefault(rec.get("uuid"), []).append(b.get("id"))
                if b.get("type") == "text":
                    t.say("agent", ts, b.get("text", ""))
                elif b.get("type") == "tool_use" and b.get("name") == "SubagentHandback":
                    t.add("report", ts, str((b.get("input") or {}).get("message", "")))
                elif b.get("type") == "tool_use":
                    tool_call(t, "agent", ts, b, links, names, root)
    return t.finish()
