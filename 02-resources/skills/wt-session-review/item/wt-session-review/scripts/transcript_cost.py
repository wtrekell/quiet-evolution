#!/usr/bin/env python3
"""Measure where an agent's tokens went, from Claude Code JSONL transcripts.

Never read a transcript whole -- it can be tens of MB, mostly base64 images and
tool output. This script parses it and prints only the numbers that matter.

Usage:
    transcript_cost.py PATH [PATH ...] [--top N] [--out DIR | --out -] [--json OUT]

PATH may be a .jsonl file, or a session directory / session .jsonl whose
`subagents/` folder should be included (use --with-subagents).

The report goes to <stem>-cost.md and <stem>-cost.json beside the first PATH (the
.jsonl's folder, or the folder given; stem is its name without .jsonl), or into
--out DIR; the paths written are printed. --out - prints the report instead, and
--json OUT writes the JSON to OUT either way.

What it reports, per transcript:
  - API turns (distinct assistant message ids), tool calls by tool name
  - tokens processed (input + cache write + cache read + output), cache-read share
  - context size at start, peak, end; compactions detected
  - re-sent cost by cause: each tool result's size x the turns it stayed in
    context, grouped as images / file reads / re-reads / shell / web / search /
    subagent returns / other
  - files read more than once, and the largest single results
  - time, from the entries' timestamps: each gap is charged to what ended it --
    model (an assistant entry; thinking shown separately), tools (a tool result;
    gaps over WT_SESSION_REVIEW_LONG_TOOL_S, default 120, are split out, because the log
    does not mark the time a permission prompt waited for the person),
    subagent waits (a foreground Agent result), waiting on the person (their
    prompt or an AskUserQuestion answer), and other (background waits, reminders)
  - the harness's own totals, where the session wrote its closing `cost-state`
    record: cost in USD by model, API time with and without retries, tool time,
    session duration; plus the per-turn `turn_duration` records
  - the agents the session was told had finished, with the duration, tool uses
    and tokens their notifications carry

Across transcripts, it adds the active time -- when something was running: a session
working on a turn, or a subagent between its first entry and its last -- with the
wall clock and idle time for reference. For sessions and for subagents separately, it
gives their summed active time, the time at least one was active, the overlap between
those two, and the most active at once.

It also gives the working time: only the gaps charged to the model, tools and tool gaps
over the long-tool limit, so no waiting on the person, no idle gaps and no time a session
spent waiting on its subagents. It is given for the main sessions and for the subagents
separately, with the number of each, so subagent work is counted once, as its own.

Each transcript is also priced from its usage (prices.json, or --prices), and reports its
cache rebuilds (turns that rewrote the cache instead of reading it, and how many came
after an idle gap past the cache lifetime), failed tool calls by kind (hook blocks,
denials, tool-use errors, failed commands) and API errors, the times the person was
pulled in (prompts, questions asked, probable permission prompts, interruptions), and
its effort level by turn. With more than one transcript, a scorecard gives one row
per transcript, with its cost priced and allocated -- the harness's bill spread over
the transcripts model by model, because the logs miss part of what the harness bills
-- then rework (agent types run more than once, agents not completed, agents resumed),
and the totals. --run-yaml, --words and --outcome divide the cost, tokens and active
time by what the run produced.

The Cost check section compares each main session's log-priced cost (with its subagents)
with the harness's actual cost, where a cost-state record gives one. Off by more than
COST_CHECK_TOLERANCE, it prices the harness's own token counts as a second estimate and
says which of the two is out, and why that is likely. It also states when the prices
were checked: prices.json older than PRICES_MAX_AGE_DAYS is refreshed from the pricing
page first (update_prices.py), and a failed refresh keeps the old prices and says so.

Token sizes of tool results are estimates (text: chars/4; images: from pixel
dimensions, ~w*h/750 after the model's resize -- see IMAGE_MODE). Turn counts, usage totals and
context sizes come straight from the API usage fields and are measured. Times are
measured too, but a gap includes streaming and any queueing, and parallel agents
overlap, so summed agent time can exceed the time on the clock.
"""

import argparse
import base64
import contextlib
import json
import math
import os
import re
import struct
import sys
from collections import Counter
from datetime import date, datetime, timedelta

import update_prices

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".heic"}


# ---------- image sizing ----------


def image_dims(raw: bytes):
    try:
        if raw[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", raw[16:24])
        if raw[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", raw[6:10])
        if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            chunk = raw[12:16]
            if chunk == b"VP8X":
                w = int.from_bytes(raw[24:27], "little") + 1
                h = int.from_bytes(raw[27:30], "little") + 1
                return w, h
            if chunk == b"VP8 ":
                w, h = struct.unpack("<HH", raw[26:30])
                return w & 0x3FFF, h & 0x3FFF
            if chunk == b"VP8L":
                b = raw[21:25]
                w = 1 + (((b[1] & 0x3F) << 8) | b[0])
                h = 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
                return w, h
        if raw[:2] == b"\xff\xd8":
            i = 2
            while i < len(raw) - 9:
                if raw[i] != 0xFF:
                    i += 1
                    continue
                marker = raw[i + 1]
                if marker in (
                    0xC0,
                    0xC1,
                    0xC2,
                    0xC3,
                    0xC5,
                    0xC6,
                    0xC7,
                    0xC9,
                    0xCA,
                    0xCB,
                    0xCD,
                    0xCE,
                    0xCF,
                ):
                    h, w = struct.unpack(">HH", raw[i + 5 : i + 9])
                    return w, h
                seg = struct.unpack(">H", raw[i + 2 : i + 4])[0]
                i += 2 + seg
    except Exception:  # noqa: S110 malformed image data: no dimensions
        pass
    return None


# Current models (Opus/Sonnet 4.7+ and the 5 family) keep images up to ~2576px on the
# long edge; older ones downsize to 1568px / ~1.15MP. Measured on a Sonnet 5.5 run:
# a 1232x1940 screenshot added ~3.2K tokens, a 2000x1730 one ~3.9K.
# Set WT_SESSION_REVIEW_IMAGE_MODE=standard for the older, smaller sizing.
IMAGE_MODE = os.environ.get("WT_SESSION_REVIEW_IMAGE_MODE", "high")


def image_tokens(w, h):
    long_edge, max_area = (2576, 3_750_000) if IMAGE_MODE == "high" else (1568, 1_150_000)
    if not w or not h:
        return 1600
    scale = min(1.0, long_edge / max(w, h), math.sqrt(max_area / (w * h)))
    return max(1, int(w * scale * h * scale / 750))


def image_block_tokens(block):
    src = block.get("source") or {}
    data = src.get("data")
    if isinstance(data, str):
        try:
            raw = base64.b64decode(data[:200_000] + "=" * (-len(data[:200_000]) % 4))
            d = image_dims(raw)
            if d:
                return image_tokens(*d)
        except Exception:  # noqa: S110 undecodable image data: use the fallback size
            pass
    return 1600  # fallback: a typical full-size screenshot


def text_tokens(s):
    return max(0, len(s) // 4)


# ---------- classification ----------


def classify(tool_name, tool_input, has_image, reread):
    n = (tool_name or "").lower()
    if has_image:
        return "images"
    if n == "read":
        return "re-reads" if reread else "file reads"
    if n in ("bash", "powershell", "monitor"):
        return "shell output"
    if n in ("webfetch", "websearch") or (
        n.startswith("mcp__") and ("fetch" in n or "search" in n or "query" in n)
    ):
        return "web / docs"
    if n in ("grep", "glob"):
        return "search"
    if n in ("agent", "task", "sendmessage"):
        return "subagent returns"
    if n in ("edit", "write", "notebookedit", "multiedit"):
        return "edits (echo)"
    return "other tools"


def summarise_input(name, inp):
    if not isinstance(inp, dict):
        return str(inp)[:120]
    for k in ("file_path", "path", "url", "pattern", "query", "command", "description", "prompt"):
        if k in inp:
            v = str(inp[k]).replace("\n", " ")
            return v[:200]
    return json.dumps(inp)[:120]


PATHLIKE = re.compile(r"(?:~|\.{0,2}/)?[\w.@-]+(?:/[\w.@ -]+)+\.?[\w]*|https?://\S+")


def targets(name, inp):
    """What a call touched: files, URLs, patterns. Used to find work repeated across transcripts."""
    if not isinstance(inp, dict):
        return set()
    out = set()
    for key in ("file_path", "path", "url", "notebook_path"):
        if inp.get(key):
            out.add(str(inp[key]))
    if (name or "").lower() in ("bash", "powershell") and inp.get("command"):
        out |= {
            t.strip().rstrip("'\";,)")
            for t in PATHLIKE.findall(inp["command"])
            if len(t.strip()) > 6 and not t.strip().startswith("/dev/")
        }
    if (name or "").lower() in ("grep", "websearch") and (inp.get("pattern") or inp.get("query")):
        out.add(f"{name}:{inp.get('pattern') or inp.get('query')}")
    return out


# ---------- timing ----------


def parse_ts(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


TASK_TAG = re.compile(r"<(task-id|status|summary)>(.*?)</\1>", re.S)

# The log does not mark permission prompts, so a tool call that waited for the person to
# approve it looks like a slow tool. Gaps longer than this go to their own bucket.
LONG_TOOL_S = float(os.environ.get("WT_SESSION_REVIEW_LONG_TOOL_S", "120"))

# ---------- pricing ----------

# USD per million tokens: input, 5-minute cache write, 1-hour cache write, cache read, output,
# from prices.json beside this script, which update_prices.py writes from the provider's
# pricing page with the date it was checked. Override with --prices FILE.json: a file in the
# prices.json format replaces the tables; {"model-id": [in, w5, w1h, read, out]} is merged
# over them. A key matches the model id exactly or with a date suffix
# (claude-sonnet-4-5-20250929); any other model is left unpriced and reported, never priced
# as a sibling. Models in LONG_PROMPT_PRICES are priced by prompt length: a request whose
# prompt (input + cache writes + cache reads) is over the threshold pays the second set of
# rates for the whole request. Fast mode bills at FAST_MULTIPLIER x, US-only inference
# (inference_geo "us") at GEO_MULTIPLIER x. Web searches are counted, not priced.
PRICES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prices.json")
# prices.json checked longer ago than this is refreshed from the page before pricing.
PRICES_MAX_AGE_DAYS = float(os.environ.get("WT_SESSION_REVIEW_PRICES_MAX_AGE_DAYS", "7"))
PRICES, LONG_PROMPT_PRICES = {}, {}
FAST_MULTIPLIER = GEO_MULTIPLIER = 1.0
PRICES_INFO = {}  # checked, source, file; refresh_error or refreshed when a refresh ran


def load_prices(path=PRICES_FILE):
    """Load a prices file into the tables: the prices.json format replaces them, a flat
    {"model-id": [5 rates]} file is merged over them."""
    global FAST_MULTIPLIER, GEO_MULTIPLIER  # noqa: PLW0603 module-level multipliers set by the loaded file
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if "models" not in data:
        PRICES.update({m: tuple(v) for m, v in data.items()})
        PRICES_INFO["merged"] = path
        return
    PRICES.clear()
    PRICES.update({m: tuple(v) for m, v in data["models"].items()})
    LONG_PROMPT_PRICES.clear()
    LONG_PROMPT_PRICES.update(
        {m: (v["threshold"], tuple(v["rates"])) for m, v in (data.get("long_prompt") or {}).items()}
    )
    FAST_MULTIPLIER = data.get("fast_multiplier", 1.0)
    GEO_MULTIPLIER = data.get("geo_multiplier", 1.0)
    PRICES_INFO.clear()
    PRICES_INFO.update(checked=data.get("checked"), source=data.get("source"), file=path)


try:
    load_prices()
except (OSError, ValueError, KeyError, TypeError) as e:
    PRICES_INFO["error"] = f"could not read {PRICES_FILE}: {e}"


def prices_age_days(today=None):
    try:
        return ((today or date.today()) - date.fromisoformat(PRICES_INFO.get("checked"))).days
    except (TypeError, ValueError):
        return None


def ensure_fresh_prices(path=PRICES_FILE, today=None, fetcher=None):
    """Refresh prices.json from the pricing page when it was checked more than
    PRICES_MAX_AGE_DAYS ago (or never). On failure keep the old prices and record why."""
    age = prices_age_days(today)
    if age is not None and age <= PRICES_MAX_AGE_DAYS:
        return
    try:
        _, changes = update_prices.refresh(
            path, fetcher=fetcher or update_prices.fetch, today=today
        )
        load_prices(path)
        PRICES_INFO["refreshed"] = changes
    except (update_prices.PriceError, OSError, ValueError, KeyError, TypeError) as e:
        PRICES_INFO["refresh_error"] = str(e)
        print(
            f"warning: prices last checked {age if age is not None else '?'} days ago; "
            f"refresh failed: {e}",
            file=sys.stderr,
        )


def render_prices():
    i, age = PRICES_INFO, prices_age_days()
    if i.get("refresh_error"):
        line = (
            f"- prices last checked {age if age is not None else '?'} days ago "
            f"({i.get('checked') or 'never'}); "
            f"refresh failed: {i['refresh_error']}. The old prices were used"
        )
    elif i.get("error"):
        line = f"- prices: {i['error']}; nothing was priced"
    else:
        line = f"- prices checked {i.get('checked')} ({age} days ago), from {i.get('source')}" + (
            f"; refreshed now: {'; '.join(i['refreshed']) or 'no price changes'}"
            if "refreshed" in i
            else ""
        )
    return line + (f"; merged over them: {i['merged']}" if i.get("merged") else "")


# A turn whose cache write is at least this share of its context, and at least
# REBUILD_MIN_TOKENS, rewrote the cache rather than extending it.
REBUILD_SHARE, REBUILD_MIN_TOKENS = 0.5, 20_000
CACHE_TTL_S = 300  # 5-minute TTL; a transcript that wrote 1-hour cache entries uses 3600 instead


# The per-model counts a cost-state record's modelUsage carries, as (our key, its field).
HARNESS_TOKEN_FIELDS = (
    ("input", "inputTokens"),
    ("cache_write", "cacheCreationInputTokens"),
    ("cache_read", "cacheReadInputTokens"),
    ("output", "outputTokens"),
    ("web_searches", "webSearchRequests"),
)


def harness_totals(records):
    """Sum the cost-state records of every harness process that ran the session (a resumed
    session writes one per process, each counting only its own process)."""
    records = list(records)
    if not records:
        return None
    by_model, tokens = Counter(), {}
    for h in records:
        for m, v in (h.get("modelUsage") or {}).items():
            by_model[m] += v.get("costUSD") or 0
            t = tokens.setdefault(m, Counter())
            for key, field in HARNESS_TOKEN_FIELDS:
                t[key] += v.get(field) or 0

    def total(key):
        return sum(h.get(key) or 0 for h in records)

    return {
        "cost_usd": total("totalCostUSD"),
        "cost_usd_by_model": dict(by_model),
        "tokens_by_model": {m: dict(t) for m, t in tokens.items()},
        "unknown_model_cost": any(h.get("hasUnknownModelCost") for h in records),
        "api_s": total("totalAPIDuration") / 1000,
        "api_without_retries_s": total("totalAPIDurationWithoutRetries") / 1000,
        "tool_s": total("totalToolDuration") / 1000,
        "session_s": total("totalDuration") / 1000,
        "lines_added": total("totalLinesAdded"),
        "lines_removed": total("totalLinesRemoved"),
        "processes": len(records),
    }


def price_key(model_id):
    """The PRICES key for a model id: the id itself, or the id without its date suffix."""
    m = re.fullmatch(r"(.+?)(?:[-@]\d{8})?", model_id or "")
    return m.group(1) if m and m.group(1) in PRICES else None


def price_for(model_id, prompt_tokens=0):
    key = price_key(model_id)
    if key is None:
        return None
    threshold, long_rates = LONG_PROMPT_PRICES.get(key, (None, None))
    return long_rates if threshold is not None and prompt_tokens > threshold else PRICES[key]


def turn_cost(u, model_id):
    """USD for one API turn from its usage block, or None when the model is unpriced."""
    cc = u.get("cache_creation") or {}
    w1 = cc.get("ephemeral_1h_input_tokens") or 0
    w5 = cc.get("ephemeral_5m_input_tokens")
    if w5 is None:
        w5 = max(0, (u.get("cache_creation_input_tokens") or 0) - w1)
    i, cr = u.get("input_tokens") or 0, u.get("cache_read_input_tokens") or 0
    p = price_for(model_id, i + w5 + w1 + cr)
    if p is None:
        return None
    p_in, p_w5, p_w1, p_read, p_out = p
    usd = (
        i * p_in + w5 * p_w5 + w1 * p_w1 + cr * p_read + (u.get("output_tokens") or 0) * p_out
    ) / 1e6
    return (
        usd
        * (FAST_MULTIPLIER if u.get("speed") == "fast" else 1)
        * (GEO_MULTIPLIER if u.get("inference_geo") == "us" else 1)
    )


def error_kind(text, entry=None):
    """Sort a failed tool result by why it failed: from the permission decision the log
    records on the result's entry when there is one, else from the message."""
    pd = (entry or {}).get("permissionDecision") or {}
    if isinstance(pd, dict) and pd.get("decision") == "reject":
        return "hook blocks" if pd.get("source") == "hook" else "denied"
    if (entry or {}).get("toolDenialKind") in (
        "user-rejected",
        "automode-blocked",
        "permission-rule",
    ):
        return "denied"
    t = (text or "").lstrip()
    if re.match(r"(PreToolUse|PostToolUse)[^\n]*hook", t) or "hook error" in t[:200]:
        return "hook blocks"
    if (
        t.startswith("The user doesn't want to proceed")
        or t.startswith("Permission for this action was denied")
        or ("permission" in t[:120].lower() and "denied" in t[:120].lower())
    ):
        return "denied"
    if t.startswith("<tool_use_error>"):
        return "tool-use errors"
    return "failed commands"


NOT_TYPED = re.compile(
    r"\s*<(task-notification|local-command|system-reminder|bash-stdout|bash-stderr)"
)


def content_text(content):
    if isinstance(content, str):
        return content
    return " ".join(
        b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text"
    )


def person_text(d, commands=False):
    """What the person typed in a log entry, or None. A slash command counts with its
    arguments ("/plan Review the readme"); one without arguments counts only when
    `commands` is set. Tool results, reminders, notifications, command output, compaction
    summaries and meta entries never count."""
    msg = d.get("message")
    if (
        d.get("type") != "user"
        or d.get("isMeta")
        or d.get("isCompactSummary")
        or not isinstance(msg, dict)
    ):
        return None
    text = content_text(msg.get("content"))
    if text.lstrip().startswith("<command-"):
        name = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
        args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
        name = name.group(1).strip() if name else ""
        if args and args.group(1).strip():
            return f"{name} {args.group(1).strip()}".strip()
        return (name or None) if commands else None
    if re.fullmatch(r"\s*/[\w:.-]+\s*", text):
        return text.strip() if commands else None
    if NOT_TYPED.match(text):
        return None
    return text.strip() or None


def gap_kind(d, tool_names):
    """Which kind of time the gap before entry d belongs to."""
    t = d.get("type")
    if t == "assistant":
        return "model"
    if t == "user":
        content = (d.get("message") or {}).get("content")
        ids = (
            [
                b.get("tool_use_id")
                for b in content
                if isinstance(b, dict) and b.get("type") == "tool_result"
            ]
            if isinstance(content, list)
            else []
        )
        if ids:
            names = {(tool_names.get(i) or "").lower() for i in ids}
            if names & {"askuserquestion"}:
                return "waiting on person"
            if names & {"agent", "task"} and not (
                isinstance(d.get("toolUseResult"), dict) and d["toolUseResult"].get("isAsync")
            ):
                return "subagent waits"
            return "tools"
        if person_text(d, commands=True) is not None:
            return "waiting on person"
    return "other"


# ---------- parsing ----------


def analyse(path, top_n):
    turns = {}  # msg id -> usage (last seen wins; streamed chunks repeat it)
    turn_order = []  # msg ids in order
    tool_uses = {}  # tool_use_id -> (name, input, turn_index)
    results = []  # (turn_index_when_added, tokens, category, label)
    read_count = Counter()
    tool_counter = Counter()
    first_ts = last_ts = None
    model = Counter()
    first_prompt = None
    touched = Counter()
    seconds = Counter()  # time by kind, from timestamp gaps
    thinking_ms = {}  # msg id -> thinkingDurationMs (max seen)
    tool_names = {}  # tool_use_id -> tool name, for classifying gaps
    prev_dt = None
    harness_by_run = {}  # harness process start -> its last cost-state record
    turn_ms, turn_n = 0, 0  # system/turn_duration records
    turn_spans = []  # (start, end) of each turn, from those records
    agents_done = {}  # (task-id, durationMs) -> notification
    turn_model = {}  # msg id -> model
    turn_dt = {}  # msg id -> time of its first entry
    turn_effort = {}  # msg id -> effort level
    errors = Counter()  # failed tool results by kind, plus API errors and hook-blocking errors
    asks = Counter()  # times the person was pulled in, by kind
    web_searches = 0
    premium_turns = Counter()  # turns billed above standard rates: fast mode, US-only inference
    boundaries = []  # turn index after each compact_boundary record

    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            ts = d.get("timestamp")
            if ts:
                first_ts = first_ts or ts
                last_ts = ts
            if d.get("type") == "assistant" and isinstance(d.get("message"), dict):
                for b in d["message"].get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        tool_names[b.get("id")] = b.get("name")
                if isinstance(d.get("thinkingDurationMs"), (int, float)):
                    mid = d["message"].get("id") or d.get("uuid")
                    thinking_ms[mid] = max(thinking_ms.get(mid, 0), d["thinkingDurationMs"])
            dt = parse_ts(ts)
            if dt:
                if prev_dt and dt > prev_dt:
                    gap = (dt - prev_dt).total_seconds()
                    kind = gap_kind(d, tool_names)
                    if kind == "tools" and gap > LONG_TOOL_S:
                        kind = "long tool gaps"
                        asks["probable permission prompts"] += 1
                    seconds[kind] += gap
                if not prev_dt or dt > prev_dt:
                    prev_dt = dt
            if d.get("type") == "cost-state":
                harness_by_run[d.get("startTime")] = d
            elif d.get("type") == "system" and d.get("subtype") == "compact_boundary":
                boundaries.append(len(turn_order))
            elif d.get("type") == "system" and d.get("subtype") == "turn_duration":
                turn_ms += d.get("durationMs") or 0
                turn_n += 1
                if dt and d.get("durationMs"):
                    turn_spans.append(
                        ((dt - timedelta(milliseconds=d["durationMs"])).isoformat(), dt.isoformat())
                    )
            att = d.get("attachment")
            if isinstance(att, dict) and att.get("type") == "hook_blocking_error":
                errors["hook blocks"] += 1
            if d.get("isApiErrorMessage"):
                errors["API errors"] += 1
            if (
                isinstance(att, dict)
                and isinstance(att.get("usage"), dict)
                and "<task-notification>" in str(att.get("prompt"))
            ):
                tags = dict(TASK_TAG.findall(att["prompt"]))
                u = att["usage"]
                agents_done[(tags.get("task-id"), u.get("durationMs"))] = {
                    "task_id": tags.get("task-id"),
                    "status": tags.get("status"),
                    "summary": (tags.get("summary") or "").strip(),
                    "duration_s": (u.get("durationMs") or 0) / 1000,
                    "tool_uses": u.get("toolUses"),
                    "total_tokens": u.get("totalTokens"),
                }
            msg = d.get("message")
            if not isinstance(msg, dict):
                continue
            if d.get("type") == "assistant":
                if msg.get("model") == "<synthetic>":
                    # written by Claude Code itself (an API error, a stub reply): no API call
                    continue
                mid = msg.get("id") or d.get("uuid")
                if mid not in turns:
                    turn_order.append(mid)
                if msg.get("usage"):
                    turns[mid] = msg["usage"]
                else:
                    turns.setdefault(mid, {})
                if msg.get("model"):
                    model[msg["model"]] += 1
                    turn_model.setdefault(mid, msg["model"])
                if dt:
                    turn_dt.setdefault(mid, dt)
                if d.get("effort"):
                    turn_effort[mid] = d["effort"]
                for b in msg.get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        tool_counter[b.get("name")] += 1
                        tool_uses[b.get("id")] = (
                            b.get("name"),
                            b.get("input"),
                            len(turn_order) - 1,
                        )
                        if b.get("name") == "AskUserQuestion":
                            asks["questions asked"] += 1
            elif d.get("type") == "user":
                content = msg.get("content")
                text = content_text(content)
                typed = person_text(d)
                if first_prompt is None and typed:
                    first_prompt = typed
                if "[Request interrupted" in text:
                    asks["interrupted by the person"] += 1
                elif typed and "/subagents/" not in path:
                    asks["prompts from the person"] += 1
                if not isinstance(content, list):
                    continue
                for b in content:
                    if not isinstance(b, dict) or b.get("type") != "tool_result":
                        continue
                    name, inp, call_turn = tool_uses.get(b.get("tool_use_id"), (None, None, None))
                    if b.get("is_error"):
                        inner_err = b.get("content")
                        errors[
                            error_kind(
                                inner_err
                                if isinstance(inner_err, str)
                                else " ".join(
                                    x.get("text", "")
                                    for x in inner_err or []
                                    if isinstance(x, dict)
                                ),
                                d,
                            )
                        ] += 1
                    for t in targets(name, inp):
                        touched[t] += 1
                    inner = b.get("content")
                    toks, has_image = 0, False
                    if isinstance(inner, str):
                        toks = text_tokens(inner)
                    elif isinstance(inner, list):
                        for x in inner:
                            if not isinstance(x, dict):
                                toks += text_tokens(str(x))
                            elif x.get("type") == "image":
                                has_image = True
                                toks += image_block_tokens(x)
                            elif x.get("type") == "text":
                                toks += text_tokens(x.get("text", ""))
                    reread = False
                    label = summarise_input(name, inp)
                    if (name or "").lower() == "read" and isinstance(inp, dict):
                        reread = read_count[inp.get("file_path")] > 0
                        read_count[inp.get("file_path")] += 1
                        if os.path.splitext(str(inp.get("file_path")))[1].lower() in IMAGE_EXT:
                            has_image = True
                    cat = classify(name, inp, has_image, reread)
                    results.append((len(turn_order), toks, cat, f"{name}: {label}", call_turn))

    # per-turn context and totals
    ctx = []
    cum = []
    tot = Counter()
    for mid in turn_order:
        u = turns.get(mid) or {}
        i, cw, cr, o = (
            u.get("input_tokens", 0),
            u.get("cache_creation_input_tokens", 0),
            u.get("cache_read_input_tokens", 0),
            u.get("output_tokens", 0),
        )
        tot["input"] += i
        tot["cache_write"] += cw
        tot["cache_read"] += cr
        tot["output"] += o
        ctx.append(i + cw + cr)
        cum.append(sum(tot.values()))
    n_turns = len(turn_order)
    processed = sum(tot.values())

    # dollars per turn, and cache rebuilds: turns that rewrote most of the context to the
    # cache instead of reading it -- after an idle gap past the cache TTL, or for other
    # reasons (a model or effort switch, an edited prefix)
    cost_by_model = Counter()
    unpriced = Counter()
    effort_mix = Counter()
    rebuilds = {"count": 0, "after_idle": 0, "tokens": 0, "extra_usd": 0.0, "idle_extra_usd": 0.0}
    prev_dt_turn = None
    ttl = (
        3600
        if any(
            ((turns.get(x) or {}).get("cache_creation") or {}).get("ephemeral_1h_input_tokens")
            for x in turn_order
        )
        else CACHE_TTL_S
    )
    for n, mid in enumerate(turn_order):
        u = turns.get(mid) or {}
        m = turn_model.get(mid)
        if turn_effort.get(mid):
            effort_mix[turn_effort[mid]] += 1
        web_searches += (u.get("server_tool_use") or {}).get("web_search_requests") or 0
        if u.get("speed") == "fast":
            premium_turns["fast mode"] += 1
        if u.get("inference_geo") == "us":
            premium_turns["US-only inference"] += 1
        c = turn_cost(u, m)
        if c is None:
            if (
                m
                and m != "<synthetic>"
                and sum((u.get(x) or 0) for x in ("input_tokens", "output_tokens"))
            ):
                unpriced[m] += 1
        else:
            cost_by_model[m] += c
        cw = u.get("cache_creation_input_tokens") or 0
        this_dt = turn_dt.get(mid)
        if n and ctx[n] and cw >= REBUILD_SHARE * ctx[n] and cw >= REBUILD_MIN_TOKENS:
            p = price_for(m, ctx[n])
            w1 = min(cw, (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0)
            extra = ((cw - w1) * (p[1] - p[3]) + w1 * (p[2] - p[3])) / 1e6 if p else 0
            rebuilds["count"] += 1
            rebuilds["tokens"] += cw
            rebuilds["extra_usd"] += extra
            if this_dt and prev_dt_turn and (this_dt - prev_dt_turn).total_seconds() > ttl:
                rebuilds["after_idle"] += 1
                rebuilds["idle_extra_usd"] += extra
        if this_dt:
            prev_dt_turn = this_dt

    # compaction: the log's compact_boundary records, which also catch one at the very end;
    # for logs written before those records, context falling by >40% between turns
    compactions = sorted(
        set(boundaries)
        | {k for k in range(1, len(ctx)) if ctx[k - 1] and ctx[k] < 0.6 * ctx[k - 1]}
    )

    def lifetime(start):
        end = n_turns
        for c in compactions:
            if c >= start:
                end = c
                break
        return max(0, end - start)

    resent = Counter()
    added = Counter()
    biggest = []
    calls = []
    for n, (start, toks, cat, label, call_turn) in enumerate(results, 1):
        life = lifetime(start)
        resent[cat] += toks * life
        added[cat] += toks
        biggest.append((toks * life, toks, life, cat, label))
        ct = call_turn if call_turn is not None and call_turn < len(ctx) else max(0, start - 1)
        calls.append(
            {
                "n": n,
                "turn": ct,
                "context": ctx[ct] if ctx else 0,
                "cumulative_processed": cum[ct] if cum else 0,
                "result_tokens": toks,
                "resent": toks * life,
                "cause": cat,
                "call": label,
            }
        )
    biggest.sort(reverse=True)

    return {
        "path": path,
        "first_ts": first_ts,
        "last_ts": last_ts,
        "models": [m for m, _ in model.most_common()],
        "api_turns": n_turns,
        "tool_calls": sum(tool_counter.values()),
        "tool_calls_by_name": dict(tool_counter.most_common()),
        "tokens": dict(tot),
        "tokens_processed": processed,
        "cache_read_share": (tot["cache_read"] / processed) if processed else 0,
        "context_start": ctx[0] if ctx else 0,
        "context_peak": max(ctx) if ctx else 0,
        "context_end": ctx[-1] if ctx else 0,
        "compactions_at_turn": compactions,
        "tool_result_tokens_added_by_cause": dict(added.most_common()),
        "resent_tokens_by_cause": dict(resent.most_common()),
        "reread_files": {p: c for p, c in read_count.most_common() if c > 1},
        "largest_results": [
            {"resent": r, "tokens": t, "turns_in_context": turns, "cause": c, "call": lab}
            for r, t, turns, c, lab in biggest[:top_n]
        ],
        "context_curve": ctx,
        "calls": calls,
        "targets": dict(touched),
        "first_prompt": first_prompt,
        "time_s": {kind: round(seconds.get(kind, 0), 1) for kind in TIME_KINDS},
        "thinking_s": round(sum(thinking_ms.values()) / 1000, 1),
        "span_s": round((parse_ts(last_ts) - parse_ts(first_ts)).total_seconds(), 1)
        if parse_ts(first_ts) and parse_ts(last_ts)
        else 0,
        "harness": harness_totals(harness_by_run.values()),
        "turn_durations": {"count": turn_n, "total_s": round(turn_ms / 1000, 1)},
        "turn_spans": turn_spans,
        "agents_finished": list(agents_done.values()),
        "cost_usd": round(sum(cost_by_model.values()), 4),
        "cost_usd_by_model": {m: round(v, 4) for m, v in cost_by_model.most_common()},
        "unpriced_turns_by_model": dict(unpriced),
        "web_searches": web_searches,
        "premium_turns": dict(premium_turns),
        "cache_ttl_s": ttl,
        "cache_rebuilds": {
            k2: (round(v, 4) if isinstance(v, float) else v) for k2, v in rebuilds.items()
        },
        "errors": dict(errors),
        "asks": dict(asks),
        "effort_mix": dict(effort_mix.most_common()),
    }


TIME_KINDS = ("model", "tools", "long tool gaps", "subagent waits", "waiting on person", "other")
WORKING_KINDS = ("model", "tools", "long tool gaps")


def working_time(reports):
    """Time the agents spent working, for main sessions and subagents apart: the model,
    tools and long tool gaps of each transcript, summed. Long tool gaps can hold a permission
    prompt's wait, which the log does not mark, so they stay a separate figure."""
    out = {}
    for group, is_sub in (("sessions", False), ("subagents", True)):
        rs = [r for r in reports if ("/subagents/" in r["path"]) == is_sub]
        row = {kind: round(sum(r["time_s"][kind] for r in rs), 1) for kind in WORKING_KINDS}
        row["count"] = len(rs)
        row["total_s"] = round(sum(row[kind] for kind in WORKING_KINDS), 1)
        out[group] = row
    out["total_s"] = round(out["sessions"]["total_s"] + out["subagents"]["total_s"], 1)
    return out


# ---------- output ----------


def k(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}K"
    return str(n)


def dur(s):
    s = s or 0
    if s >= 3600:
        return f"{int(s // 3600)}h {round(s % 3600 / 60):02d}m"
    if s >= 60:
        return f"{s / 60:.1f}m"
    return f"{s:.0f}s"


def merge(spans):
    """Merge (start, end) intervals into non-overlapping ones."""
    out = []
    for s, e in sorted(tuple(x) for x in spans):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


def seconds_in(spans):
    return sum((e - s).total_seconds() for s, e in spans)


def span_of(r):
    s, e = parse_ts(r["first_ts"]), parse_ts(r["last_ts"])
    return [(s, e)] if s and e else []


def active_spans(r, reports):
    """When a transcript was running. A subagent runs from its first entry to its last. A
    session runs while it works on a turn (the harness's turn records) or any of its
    subagents runs; without turn records, its first entry to its last stands in."""
    if "/subagents/" in r["path"]:
        return span_of(r), False
    own = [
        (parse_ts(a), parse_ts(b))
        for a, b in r.get("turn_spans") or []
        if parse_ts(a) and parse_ts(b)
    ]
    fallback = not own
    prefix = r["path"][:-6] + "/subagents/"
    subs = [s for x in reports if x["path"].startswith(prefix) for s in span_of(x)]
    return merge((own or span_of(r)) + subs), fallback


def concurrency(units):
    """units: one list of active intervals per session or agent. Returns the summed active
    time, the time at least one was active, the overlap, and the most active at once."""
    units = [merge(u) for u in units if u]
    if not units:
        return None
    summed = sum(seconds_in(u) for u in units)
    covered = seconds_in(merge([tuple(x) for u in units for x in u]))
    events = sorted(
        [(s, 1) for u in units for s, _ in u] + [(e, -1) for u in units for _, e in u],
        key=lambda x: (x[0], x[1]),
    )
    running = peak = 0
    for _, step in events:
        running += step
        peak = max(peak, running)
    first = min(u[0][0] for u in units)
    last = max(u[-1][1] for u in units)
    return {
        "count": len(units),
        "summed_s": summed,
        "covered_s": covered,
        "overlap_s": summed - covered,
        "peak": peak,
        "wall_s": (last - first).total_seconds(),
    }


def render_concurrency(label, c):
    return (
        f"- {label}: {c['count']}, active time summed {dur(c['summed_s'])}, at least one active "
        f"{dur(c['covered_s'])}, overlap {dur(c['overlap_s'])}, at most {c['peak']} at once"
    )


def render_working(w):
    lines = ["\n## Working time (idle and waiting left out)\n"]
    lines.append(
        f"| Agents | Count | Model | Tools | Tool gaps over {dur(LONG_TOOL_S)} | Working |"
    )
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for group, label in (("sessions", "Main sessions"), ("subagents", "Subagents")):
        g = w[group]
        lines.append(
            f"| {label} | {g['count']} | {dur(g['model'])} | {dur(g['tools'])} | "
            f"{dur(g['long tool gaps'])} | {dur(g['total_s'])} |"
        )
    lines.append(f"| **All agents** | | | | | **{dur(w['total_s'])}** |")
    return "\n".join(lines)


def render_time(r):
    t = r["time_s"]
    out = [
        f"- time (timestamp gaps, charged to what ended them): model {dur(t['model'])} "
        f"(thinking {dur(r['thinking_s'])}) | tools {dur(t['tools'])} | "
        f"tool gaps over {dur(LONG_TOOL_S)} "
        f"(permission prompts or long commands) {dur(t['long tool gaps'])} | "
        f"subagent waits {dur(t['subagent waits'])} | "
        f"waiting on person {dur(t['waiting on person'])} | other {dur(t['other'])} | "
        f"span {dur(r['span_s'])}"
    ]
    h = r.get("harness")
    if h:
        by_model = ", ".join(
            f"{m} ${v:.2f}"
            for m, v in sorted(h["cost_usd_by_model"].items(), key=lambda x: -(x[1] or 0))
            if v is not None
        )
        out.append(
            f"- harness totals (cost-state, includes this session's subagents): "
            f"${h['cost_usd'] or 0:.2f}"
            + (f" ({by_model})" if by_model else "")
            + f"; API {dur(h['api_s'])} ({dur(h['api_without_retries_s'])} without retries); "
            f"tools {dur(h['tool_s'])}; session open {dur(h['session_s'])}"
        )
    if r["turn_durations"]["count"]:
        out.append(
            f"- harness turn records: {r['turn_durations']['count']} turns, "
            f"{dur(r['turn_durations']['total_s'])} from prompt to finished reply"
        )
    if r["agents_finished"]:
        out.append(
            "\n**Agents reported finished** (from their notifications; parallel agents overlap)\n"
        )
        out.append("| Agent | Status | Time | Tool uses | Tokens |")
        out.append("| --- | --- | ---: | ---: | ---: |")
        for a in r["agents_finished"]:
            name = re.sub(r'^Agent "(.*)" \w+$', r"\1", a["summary"]) or a["task_id"]
            out.append(
                f"| {name.replace('|', '/')} | {a['status']} | {dur(a['duration_s'])} | "
                f"{a['tool_uses'] if a['tool_uses'] is not None else '?'} | "
                f"{k(a['total_tokens']) if a['total_tokens'] is not None else '?'} |"
            )
    return "\n".join(out)


def render_extras(r):
    out = []
    by = ", ".join(f"{m} ${v:.2f}" for m, v in r["cost_usd_by_model"].items())
    out.append(
        f"- cost, priced from usage: ${r['cost_usd']:.2f}"
        + (f" ({by})" if by else "")
        + (
            f"; UNPRICED turns: {r['unpriced_turns_by_model']}"
            if r["unpriced_turns_by_model"]
            else ""
        )
        + (f"; web searches {r['web_searches']} (not priced)" if r["web_searches"] else "")
    )
    cr = r["cache_rebuilds"]
    if cr["count"]:
        out.append(
            f"- cache rebuilds: {cr['count']} turns rewrote the cache ({k(cr['tokens'])} tokens, "
            f"${cr['extra_usd']:.2f} over reading it); {cr['after_idle']} came after a gap over "
            f"the {dur(r['cache_ttl_s'])} cache lifetime (${cr['idle_extra_usd']:.2f})"
        )
    if r["errors"]:
        out.append(
            "- errors: " + ", ".join(f"{kind} {n}" for kind, n in sorted(r["errors"].items()))
        )
    if r["asks"]:
        out.append(
            "- the person pulled in: "
            + ", ".join(f"{kind} {n}" for kind, n in sorted(r["asks"].items()))
        )
    if r["effort_mix"]:
        out.append("- effort by turn: " + ", ".join(f"{e} {n}" for e, n in r["effort_mix"].items()))
    return "\n".join(out)


def label_of(r):
    meta = r.get("meta") or {}
    if "/subagents/" not in r["path"]:
        return "main session " + os.path.basename(r["path"])[:8]
    return (
        meta.get("description") or meta.get("agentType") or os.path.basename(r["path"])[:20]
    ).replace("|", "/")


def allocate(reports):
    """Spread each session's harness cost (cost-state) over its transcripts, model by model,
    in proportion to their priced cost. The logs miss part of what the harness bills, so
    the priced figure is a floor; the allocated one adds up to the bill. Sets
    r["cost_alloc_usd"] and returns the harness cost of models no log recorded."""
    unlogged = Counter()
    for r in reports:
        r["cost_alloc_usd"] = r["cost_usd"]
    for s in reports:
        h = s.get("harness") or {}
        if "/subagents/" in s["path"] or not h.get("cost_usd_by_model"):
            continue
        group = [
            x for x in reports if x is s or x["path"].startswith(s["path"][:-6] + "/subagents/")
        ]
        priced = Counter()
        for x in group:
            priced.update(x["cost_usd_by_model"])
        for x in group:
            x["cost_alloc_usd"] = 0.0
        for m, billed in h["cost_usd_by_model"].items():
            if not billed:
                continue
            if not priced.get(m):
                unlogged[m] += billed
                continue
            scale = billed / priced[m]
            for x in group:
                x["cost_alloc_usd"] += x["cost_usd_by_model"].get(m, 0) * scale
    return unlogged


# The log-priced cost passes the check when it is within this share of the harness's actual cost.
COST_CHECK_TOLERANCE = 0.10


def harness_token_cost(h, one_hour):
    """Price the harness's own per-model token counts at the current prices: (USD, USD by model,
    models the table can't price). Its cache writes have no 5m/1h split, so all go at one rate;
    fast mode, US-only inference and Haiku 5.5's long-prompt tier can't be told apart in totals,
    so they are priced at the standard rates."""
    usd, by_model, unpriced = 0.0, {}, []
    for m, t in (h.get("tokens_by_model") or {}).items():
        p = price_for(m)
        if p is None:
            if any(t.get(x) for x in ("input", "cache_write", "cache_read", "output")):
                unpriced.append(m)
            continue
        c = (
            t.get("input", 0) * p[0]
            + t.get("cache_write", 0) * (p[2] if one_hour else p[1])
            + t.get("cache_read", 0) * p[3]
            + t.get("output", 0) * p[4]
        ) / 1e6
        by_model[m] = c
        usd += c
    return usd, by_model, sorted(unpriced)


def cost_check(s, reports):
    """Check main session s's log-priced cost, with its subagents, against the harness's actual
    cost (its cost-state records). Outside COST_CHECK_TOLERANCE, price the harness's own token
    counts as a second estimate, and say which estimate is out and the likely cause."""
    tol = COST_CHECK_TOLERANCE
    group = [x for x in reports if x is s or x["path"].startswith(s["path"][:-6] + "/subagents/")]
    sub_dir = s["path"][:-6] + "/subagents"
    on_disk = (
        len([f for f in os.listdir(sub_dir) if f.endswith(".jsonl")])
        if os.path.isdir(sub_dir)
        else 0
    )
    logged = sum(x["cost_usd"] for x in group)
    h = s.get("harness") or {}
    c = {
        "session": s["path"],
        "label": label_of(s),
        "subagents_included": len(group) - 1,
        "subagents_on_disk": on_disk,
        "log_priced_usd": round(logged, 4),
        "tolerance": tol,
        "prices_checked": PRICES_INFO.get("checked"),
        "actual_usd": None,
    }
    if h.get("cost_usd") is None:
        c["verdict"] = (
            f"no cost-state record, so there is no actual cost to check against; "
            f"the log-priced ${logged:.2f} is a floor"
        )
        return c
    actual = c["actual_usd"] = round(h["cost_usd"], 4)
    if not actual:
        c["verdict"] = "the harness recorded $0.00, so there is no actual cost to check against"
        return c
    dev = c["log_deviation"] = round(logged / actual - 1, 4)
    c["within"] = abs(dev) <= tol
    if c["within"]:
        c["verdict"] = f"within ±{tol:.0%}: the log-priced estimate is {dev:+.1%} of actual"
        return c
    causes = []
    if not h.get("tokens_by_model"):
        c["verdict"] = (
            f"the log-priced estimate is outside ±{tol:.0%} of actual ({dev:+.1%}); the cost-state "
            f"record has no per-model token counts, so there is no second estimate"
        )
        return c
    one_hour = any(x["cache_ttl_s"] == 3600 for x in group)
    second, by_model, unpriced = harness_token_cost(h, one_hour)
    dev2 = second / actual - 1
    billed = h.get("cost_usd_by_model") or {}
    c.update(
        harness_tokens_priced_usd=round(second, 4),
        harness_tokens_deviation=round(dev2, 4),
        cache_write_rate="1h" if one_hour else "5m",
        unpriced_models=unpriced,
        second_within=abs(dev2) <= tol,
    )
    if abs(dev2) <= tol:
        c["verdict"] = (
            f"the log-priced estimate is likely outside ±{tol:.0%} of actual ({dev:+.1%}); the "
            f"harness's own token counts, priced the same way, land within ({dev2:+.1%}), "
            f"so the prices hold and the logs are the gap"
        )
        if dev < 0:
            if on_disk > len(group) - 1:
                causes.append(
                    f"{on_disk - (len(group) - 1)} of {on_disk} subagent transcripts beside the "
                    f"session were not included (run with --with-subagents, without --agent-type)"
                )
            logged_by_model = Counter()
            for x in group:
                logged_by_model.update(x["cost_usd_by_model"])
            gaps = sorted(
                (
                    (m, v - logged_by_model.get(m, 0))
                    for m, v in billed.items()
                    if v and v - logged_by_model.get(m, 0) > 0.005
                ),
                key=lambda x: -x[1],
            )
            causes.append(
                "the logs are missing calls the harness billed"
                + (
                    ": "
                    + ", ".join(
                        f"{m} ${g:.2f} of ${billed[m]:.2f}"
                        + (" (no log recorded this model)" if not logged_by_model.get(m) else "")
                        for m, g in gaps
                    )
                    if gaps
                    else ""
                )
            )
        else:
            causes.append(
                "the logs price more than the harness billed: turns counted twice, or turns "
                "carried over from another session "
                "(a resumed or forked session copies earlier entries)"
            )
    else:
        c["verdict"] = (
            f"both estimates are outside ±{tol:.0%} of actual "
            f"(log-priced {dev:+.1%}, harness tokens "
            f"priced {dev2:+.1%}), so the prices are the likely cause, not the logs"
        )
        if unpriced or h.get("unknown_model_cost"):
            causes.append(
                "unpriced models: "
                + (", ".join(unpriced) or "the harness flagged a model it could not price")
                + " (refresh prices.json with update_prices.py, or add "
                "them with --prices)"
            )
        off = [
            (m, v, billed.get(m) or 0)
            for m, v in by_model.items()
            if billed.get(m) and abs(v / billed[m] - 1) > tol
        ]
        if off:
            causes.append(
                "prices that disagree with the harness's: "
                + ", ".join(
                    f"{m} priced ${v:.2f}, billed ${b:.2f}"
                    for m, v, b in sorted(off, key=lambda x: -abs(x[1] - x[2]))
                )
            )
        premium = Counter()
        for x in group:
            premium.update(x.get("premium_turns") or {})
        if premium:
            causes.append(
                "turns billed above standard rates, which the harness totals can't separate: "
                + ", ".join(f"{kind} {n}" for kind, n in premium.items())
            )
        if any(price_key(m) in LONG_PROMPT_PRICES for m in by_model):
            causes.append(
                "a model priced by prompt length, whose totals are priced at its short-prompt rates"
            )
        searches = sum((t.get("web_searches") or 0) for t in h["tokens_by_model"].values())
        if searches:
            causes.append(f"{searches} web searches, which are not priced")
        age = prices_age_days()
        causes.append(
            f"stale or incorrect prices: checked {PRICES_INFO.get('checked') or 'never'}"
            + (f" ({age} days ago)" if age is not None else "")
            + "; run update_prices.py --check"
        )
    c["likely_causes"] = causes
    return c


def render_cost_checks(checks):
    out = ["\n## Cost check\n", render_prices()]
    if not checks:
        out.append(
            "- no main session among the transcripts, so no cost-state record to check against; "
            "the log-priced figures are a floor"
        )
    for c in checks:
        subs = (
            f", with {c['subagents_included']} of {c['subagents_on_disk']} subagents"
            if c["subagents_on_disk"] or c["subagents_included"]
            else ""
        )
        line = f"- {c['label']}{subs}: "
        if c["actual_usd"] is None or "log_deviation" not in c:
            out.append(line + c["verdict"])
            continue
        line += (
            f"actual ${c['actual_usd']:.2f} (harness cost-state); "
            f"log-priced ${c['log_priced_usd']:.2f} ({c['log_deviation']:+.1%})"
        )
        if "harness_tokens_priced_usd" in c:
            line += (
                f"; second estimate, the harness's token counts priced: "
                f"${c['harness_tokens_priced_usd']:.2f} "
                f"({c['harness_tokens_deviation']:+.1%}; "
                f"cache writes at the {c['cache_write_rate']} rate, because "
                + (
                    "the transcripts wrote 1h cache entries)"
                    if c["cache_write_rate"] == "1h"
                    else "the transcripts wrote no 1h cache entries)"
                )
            )
        out.append(line)
        out.append(f"  - verdict: {c['verdict']}")
        out.extend(f"  - likely cause: {cause}" for cause in c.get("likely_causes") or [])
    return "\n".join(out)


def render_scorecard(reports, actives):
    """One row per transcript, then rework, interruptions and the check against the harness."""
    status = {}
    for r in reports:
        for a in r["agents_finished"]:
            status.setdefault(a["task_id"], []).append(a["status"])
    out = [
        "\n## Scorecard\n",
        "| Transcript | Agent type | Model | Effort | Status | Active | Model time | Tool time | "
        "Tokens | Cost, priced | Cost, allocated | Cache rebuild $ | Errors |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    unlogged = allocate(reports)
    for r in reports:
        meta = r.get("meta") or {}
        task = re.sub(r"^agent-", "", os.path.basename(r["path"])[:-6])
        st = status.get(task, [])
        active = seconds_in(merge(actives[r["path"]][0]))
        effort = max(r["effort_mix"], key=r["effort_mix"].get) if r["effort_mix"] else "?"
        out.append(
            f"| {label_of(r)} | "
            f"{meta.get('agentType', '') if '/subagents/' in r['path'] else 'session'} | "
            f"{', '.join(m.replace('claude-', '') for m in r['models']) or '?'} | {effort} | "
            f"{'/'.join(st) if st else ('' if '/subagents/' not in r['path'] else '–')} | "
            f"{dur(active)} | {dur(r['time_s']['model'])} | "
            f"{dur(r['time_s']['tools'] + r['time_s']['long tool gaps'])} | "
            f"{k(r['tokens_processed'])} | ${r['cost_usd']:.2f} | ${r['cost_alloc_usd']:.2f} | "
            f"${r['cache_rebuilds']['extra_usd']:.2f} | "
            f"{sum(v for kind, v in r['errors'].items())} |"
        )
    priced = sum(r["cost_usd"] for r in reports)
    harness = [
        r["harness"]["cost_usd"]
        for r in reports
        if r.get("harness") and r["harness"].get("cost_usd") is not None
    ]
    line = f"\n- priced total ${priced:.2f}"
    if harness:
        sessions_with = [r for r in reports if r.get("harness")]
        covered = [
            x
            for x in reports
            if any(
                x["path"] == s["path"] or x["path"].startswith(s["path"][:-6] + "/subagents/")
                for s in sessions_with
            )
        ]
        cov = sum(x["cost_usd"] for x in covered)
        line += (
            f"; harness total ${sum(harness):.2f} "
            f"for the {len(harness)} session(s) that wrote one, "
            f"against ${cov:.2f} priced from their logs "
            f"({(cov / sum(harness) - 1) if sum(harness) else 0:+.1%}). "
            f"The logs miss part of what the harness bills, so the priced figures are a floor. "
            f"Allocated total ${sum(r['cost_alloc_usd'] for r in reports):.2f}"
            + (
                f", plus ${sum(unlogged.values()):.2f} "
                "for models no log recorded or the table can't price "
                f"({', '.join(f'{m} ${v:.2f}' for m, v in unlogged.items())})"
                if unlogged
                else ""
            )
        )
    out.append(line)
    # rework: agent types dispatched more than once, agents that did not complete, agents resumed
    types = Counter(
        (r.get("meta") or {}).get("agentType") for r in reports if "/subagents/" in r["path"]
    )
    repeated = {t: n for t, n in types.items() if t and n > 1}
    not_done = [
        f"{label_of(r)} ({'/'.join(status[t])})"
        for r in reports
        for t in [re.sub(r"^agent-", "", os.path.basename(r["path"])[:-6])]
        if any(s != "completed" for s in status.get(t, []))
    ]
    resumed = [
        label_of(r)
        for r in reports
        if len(status.get(re.sub(r"^agent-", "", os.path.basename(r["path"])[:-6]), [])) > 1
    ]
    rework_usd = (
        sum(
            r["cost_alloc_usd"]
            for r in reports
            if (r.get("meta") or {}).get("agentType") in repeated
        )
        if repeated
        else 0
    )
    out.append(
        "- rework: agent types run more than once: "
        + (", ".join(f"{t} x{n}" for t, n in sorted(repeated.items())) or "none")
        + (
            f" (${rework_usd:.2f} across all their runs; "
            "some repeats are by design, such as helpers and fix passes)"
            if repeated
            else ""
        )
        + f"; not completed: {', '.join(not_done) or 'none'}"
        f"; resumed: {', '.join(resumed) or 'none'}"
    )
    errs, asks = Counter(), Counter()
    for r in reports:
        errs.update(r["errors"])
        asks.update(r["asks"])
    out.append(
        "- errors: "
        + (", ".join(f"{kind} {n}" for kind, n in sorted(errs.items())) or "none")
        + "; "
        + "; ".join(
            f"{label_of(r)}: API {dur(r['harness']['api_s'])} with retries, "
            f"{dur(r['harness']['api_without_retries_s'])} without"
            for r in reports
            if r.get("harness")
        )
    )
    out.append(
        "- the person pulled in: "
        + (", ".join(f"{kind} {n}" for kind, n in sorted(asks.items())) or "never")
    )
    rb = Counter()
    for r in reports:
        rb.update(
            {
                x: r["cache_rebuilds"][x]
                for x in ("count", "after_idle", "extra_usd", "idle_extra_usd")
            }
        )
    out.append(
        f"- cache rebuilds: {rb['count']} (${rb['extra_usd']:.2f}); "
        "after a gap past the cache lifetime: "
        f"{rb['after_idle']} (${rb['idle_extra_usd']:.2f})"
    )
    return "\n".join(out)


def read_outcomes(run_yaml=None, words=None, pairs=None):
    """Outcomes to divide the cost by.

    Numeric leaves of a run.yaml-style file, word counts, key=value pairs.
    """
    out = {}
    if run_yaml:
        stack = []
        with open(run_yaml, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        for line in lines:
            if not line.strip() or line.lstrip().startswith(("#", "-")):
                continue
            indent = len(line) - len(line.lstrip())
            key, _, val = line.strip().partition(":")
            while stack and stack[-1][0] >= indent:
                stack.pop()
            val = val.strip().strip("\"'")
            if not val:
                stack.append((indent, key))
                continue
            name = ".".join([s[1] for s in stack] + [key])
            if re.fullmatch(r"-?\d+(\.\d+)?", val):
                out[name] = float(val)
            elif key == "status":
                out[name] = val
    for f in words or []:
        with open(f, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
        text = re.sub(r"^%%.*%%\s*$", "", text, flags=re.M)
        text = re.split(r"^## (Source material|References)", text, flags=re.M)[0]
        out[f"words: {os.path.basename(f)}"] = float(len(text.split()))
    for p in pairs or []:
        key, _, val = p.partition("=")
        try:
            out[key] = float(val)
        except ValueError:
            out[key] = val
    return out


def render_outcomes(outcomes, cost, tokens, active_s):
    out = [
        "\n## Outcomes\n",
        f"Divided by the run's cost (${cost:.2f}, the harness's bill where it wrote one, "
        f"else priced from the logs), tokens ({k(tokens)}) "
        f"and active time ({dur(active_s)}).\n",
        "| Outcome | Value | Cost per unit | Tokens per unit | Active time per unit |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for key, v in outcomes.items():
        if isinstance(v, float) and v > 0 and not re.search(r"unsettled|invalid|rejected", key):
            scale, unit = (1000, " per 1,000") if key.startswith("words") else (1, "")
            n = v / scale
            out.append(
                f"| {key}{unit} | {v:g} | ${cost / n:.2f} | {k(int(tokens / n))} "
                f"| {dur(active_s / n)} |"
            )
        else:
            out.append(f"| {key} | {v if not isinstance(v, float) else f'{v:g}'} | | | |")
    return "\n".join(out)


def render_calls(r):
    out = [
        "\n**Calls in order** (turn, context then, tokens processed so far, result size, re-sent). "
        "Tokens processed between two calls = the difference of their running totals.\n",
        "| # | Turn | Context | Processed so far | Result | Re-sent | Cause | Call |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    out.extend(
        f"| {c['n']} | {c['turn']} | {k(c['context'])} | {k(c['cumulative_processed'])} | "
        f"{k(c['result_tokens'])} | {k(c['resent'])} | {c['cause']} | "
        f"{c['call'].replace('|', '/')[:160]} |"
        for c in r["calls"]
    )
    return "\n".join(out)


def render_overlap(reports):
    names = [os.path.basename(r["path"]) for r in reports]
    out = [
        "\n## Repeated across transcripts "
        "(files, URLs and patterns more than one transcript touched)\n"
    ]
    found = False
    for i in range(len(reports)):
        for j in range(i + 1, len(reports)):
            shared = sorted(set(reports[i]["targets"]) & set(reports[j]["targets"]))
            if not shared:
                continue
            found = True
            out.append(f"**{names[i]} and {names[j]}: {len(shared)} shared**\n")
            out.extend(
                f"- {t} ({reports[i]['targets'][t]}x / {reports[j]['targets'][t]}x)"
                for t in shared[:25]
            )
            if len(shared) > 25:
                out.append(f"- ... {len(shared) - 25} more (see --json)")
            out.append("")
    if not found:
        out.append("None found.")
    return "\n".join(out)


def render(r):
    out = []
    out.append(f"## {os.path.basename(r['path'])}")
    out.append(
        f"- span: {r['first_ts']} -> {r['last_ts']} (UTC)   models: {', '.join(r['models']) or '?'}"
    )
    if r.get("first_prompt"):
        fp = r["first_prompt"].replace("\n", " ")
        out.append(
            f"- opening prompt ({len(r['first_prompt']) // 4} tokens est.): "
            f"{fp[:300]}{'...' if len(fp) > 300 else ''}"
        )
    out.append(
        f"- API turns: {r['api_turns']}   tool calls: {r['tool_calls']}   "
        f"tokens processed: {k(r['tokens_processed'])} (cache reads {r['cache_read_share']:.0%})"
    )
    t = r["tokens"]
    out.append(
        f"- input {k(t.get('input', 0))} | cache write {k(t.get('cache_write', 0))} | "
        f"cache read {k(t.get('cache_read', 0))} | output {k(t.get('output', 0))}"
    )
    out.append(render_time(r))
    out.append(render_extras(r))
    out.append(
        f"- context: start {k(r['context_start'])}, peak {k(r['context_peak'])}, "
        f"end {k(r['context_end'])}"
        + (f"; compactions at turns {r['compactions_at_turn']}" if r["compactions_at_turn"] else "")
    )
    curve = r["context_curve"]
    if curve:
        step = max(1, len(curve) // 10)
        out.append(
            "- context by turn: "
            + "  ".join(f"t{i}:{k(curve[i])}" for i in range(0, len(curve), step))
        )
    out.append(
        "- tool calls by name: " + ", ".join(f"{n} {c}" for n, c in r["tool_calls_by_name"].items())
    )
    total_resent = sum(r["resent_tokens_by_cause"].values()) or 1
    fixed = r["context_start"] * r["api_turns"]
    tp = r["tokens_processed"] or 1
    out.append(
        f"- fixed overhead (starting context x turns): {k(fixed)} ({fixed / tp:.0%}); "
        f"tool results re-sent: {k(total_resent)} ({total_resent / tp:.0%}); "
        f"the rest is the agent's own messages, thinking and injected reminders"
    )
    out.append(
        "\n**Re-sent context by cause** (result size x turns it stayed in context; estimates. "
        "Shares are of re-sent tool-result tokens, not of all tokens processed)\n"
    )
    out.append("| Cause | Added | Re-sent | Share of re-sent |")
    out.append("| --- | ---: | ---: | ---: |")
    for cause, v in r["resent_tokens_by_cause"].items():
        out.append(
            f"| {cause} | {k(r['tool_result_tokens_added_by_cause'][cause])} | {k(v)} "
            f"| {v / total_resent:.0%} |"
        )
    if r["reread_files"]:
        out.append("\n**Files read more than once**\n")
        out.extend(f"- {c}x {p}" for p, c in list(r["reread_files"].items())[:15])
    out.append("\n**Largest results by re-sent cost**\n")
    out.extend(
        f"- {k(x['resent'])} re-sent ({k(x['tokens'])} x {x['turns_in_context']} turns) "
        f"[{x['cause']}] {x['call']}"
        for x in r["largest_results"]
    )
    return "\n".join(out)


def expand(paths, with_sub):
    files = []
    for raw_path in paths:
        p = os.path.expanduser(raw_path)
        if os.path.isdir(p):
            files += sorted(os.path.join(p, f) for f in os.listdir(p) if f.endswith(".jsonl"))
            sub = os.path.join(p, "subagents")
            if with_sub and os.path.isdir(sub):
                files += sorted(
                    os.path.join(sub, f) for f in os.listdir(sub) if f.endswith(".jsonl")
                )
        else:
            files.append(p)
            if with_sub and p.endswith(".jsonl"):
                sub = os.path.join(p[:-6], "subagents")
                if os.path.isdir(sub):
                    files += sorted(
                        os.path.join(sub, f) for f in os.listdir(sub) if f.endswith(".jsonl")
                    )
    return files


def require_files(files):
    """Exit 1 with a message on stderr when a transcript is missing or none was found."""
    missing = [f for f in files if not os.path.isfile(f)]
    for f in missing:
        print(f"error: no such transcript: {f}", file=sys.stderr)
    if not files:
        print("error: no .jsonl transcripts found at the paths given", file=sys.stderr)
    if missing or not files:
        sys.exit(1)


def utf8_stdio():
    """Print UTF-8 whatever the locale, so a non-UTF-8 terminal or pipe can't crash the report."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


def default_out(path):
    """Where a report about `path` goes by default, and the stem of its file name: a file's own
    folder and its name without the extension, or a folder itself and its name."""
    p = os.path.abspath(os.path.expanduser(path)).rstrip("/")
    if os.path.isdir(p):
        return p, os.path.basename(p)
    return os.path.dirname(p), os.path.splitext(os.path.basename(p))[0]


def report_path(out, first, kind, ext=".md"):
    """The file a report goes to: None for --out - (stdout), else <stem>-<kind><ext> in --out DIR
    or, without --out, beside the first path examined."""
    if out == "-":
        return None
    folder, stem = default_out(first)
    folder = os.path.expanduser(out) if out else folder
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, f"{stem}-{kind}{ext}")


@contextlib.contextmanager
def report_to(path):
    """Send what is printed inside the block to path, or leave it on stdout when path is None."""
    if path is None:
        yield
        return
    with open(path, "w", encoding="utf-8") as fh, contextlib.redirect_stdout(fh):
        yield


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("paths", nargs="+")
    ap.add_argument(
        "--with-subagents", action="store_true", help="also analyse <session>/subagents/*.jsonl"
    )
    ap.add_argument(
        "--agent-type",
        nargs="*",
        help="keep only subagents whose .meta.json agentType or description "
        "contains one of these strings (the main session is always kept)",
    )
    ap.add_argument(
        "--calls",
        action="store_true",
        help="also print every tool call in order, with context size and running total",
    )
    ap.add_argument(
        "--overlap",
        action="store_true",
        help="list files/URLs/patterns touched by more than one transcript",
    )
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument(
        "--out",
        metavar="DIR",
        help="folder for <stem>-cost.md and <stem>-cost.json (default: the "
        "first path's folder, or the folder given); - prints the report instead",
    )
    ap.add_argument(
        "--json", help="write the full results (incl. per-turn context curve) to this file instead"
    )
    ap.add_argument(
        "--prices",
        help=(
            'prices file: the prices.json format replaces the table; {"model-id": [input, '
            "cache write 5m, cache write 1h, cache read, output]} in USD per million tokens "
            "is merged over it"
        ),
    )
    ap.add_argument(
        "--run-yaml",
        help="a run.yaml (or any simple YAML) whose numeric fields are the run's outcomes",
    )
    ap.add_argument(
        "--words",
        nargs="*",
        help="files whose word count is an outcome (front matter, %%%% lines "
        "and anything after '## Source material' or '## References' left out)",
    )
    ap.add_argument(
        "--outcome", nargs="*", help="more outcomes as key=value, e.g. approved=1 fix_passes=3"
    )
    a = ap.parse_args()
    utf8_stdio()
    files = expand(a.paths, a.with_subagents)
    require_files(files)
    full_prices = False
    if a.prices:
        with open(a.prices, encoding="utf-8") as fh:
            full_prices = "models" in json.load(fh)
    if not full_prices:
        ensure_fresh_prices()
    if a.prices:
        load_prices(a.prices)
    md = report_path(a.out, a.paths[0], "cost")
    js = a.json or (report_path(a.out, a.paths[0], "cost", ".json") if md else None)
    with report_to(md):
        reports, checks = report(a, files)
    if js:
        with open(js, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "prices": PRICES_INFO,
                    "cost_checks": checks,
                    "working_time": working_time(reports),
                    "transcripts": reports,
                },
                fh,
                indent=1,
            )
    for path in (md, js):
        if path:
            print(f"wrote {path}")


def report(a, files):
    """Print the report; return the transcripts' results and the cost checks."""
    reports = []
    for f in files:
        meta_path, meta = f[:-6] + ".meta.json", None
        if os.path.exists(meta_path):
            try:
                with open(meta_path, encoding="utf-8") as fh:
                    meta = json.load(fh)
            except (OSError, ValueError):
                pass
        if a.agent_type and meta is not None:
            tag = f"{meta.get('agentType', '')} {meta.get('description', '')}".lower()
            if not any(t.lower() in tag for t in a.agent_type):
                continue
        r = analyse(f, a.top)
        if meta:
            r["meta"] = meta
        reports.append(r)
        print(
            render(r)
            + (f"\n- agent: {r['meta']}" if r.get("meta") else "")
            + (render_calls(r) if a.calls else "")
            + "\n"
        )
    unpriced = sorted({m for r in reports for m in r["unpriced_turns_by_model"]})
    if unpriced:
        print(
            f"warning: no price for {', '.join(unpriced)}; "
            "their turns are left out of the priced cost. "
            "Refresh prices.json with update_prices.py, or add them with --prices FILE.json.",
            file=sys.stderr,
        )
    if reports:
        print(render_working(working_time(reports)) + "\n")
    if len(reports) > 1:
        tp = sum(r["tokens_processed"] for r in reports)
        print(
            f"## Total across {len(reports)} transcripts: {k(tp)} tokens processed, "
            f"{sum(r['api_turns'] for r in reports)} API turns, "
            f"{sum(r['tool_calls'] for r in reports)} tool calls"
        )
        print(
            f"- time, summed (parallel agents overlap, so this can exceed the active time): "
            f"model {dur(sum(r['time_s']['model'] for r in reports))} "
            f"(thinking {dur(sum(r['thinking_s'] for r in reports))}), "
            f"tools {dur(sum(r['time_s']['tools'] for r in reports))}. "
            f"Subagent waits are left out, because each subagent's own time is counted above"
        )
        actives = {r["path"]: active_spans(r, reports) for r in reports}
        everything = concurrency([[s for spans, _ in actives.values() for s in spans]])
        if everything:
            fallback = [os.path.basename(p) for p, (_, fb) in actives.items() if fb]
            print(
                f"- active, something running: {dur(everything['covered_s'])} "
                f"(for reference: wall clock {dur(everything['wall_s'])}, "
                f"idle {dur(everything['wall_s'] - everything['covered_s'])})"
                + (
                    f". No turn records, so start to finish was used for: {', '.join(fallback)}"
                    if fallback
                    else ""
                )
            )
        sessions = concurrency(
            [actives[r["path"]][0] for r in reports if "/subagents/" not in r["path"]]
        )
        subagents = concurrency(
            [actives[r["path"]][0] for r in reports if "/subagents/" in r["path"]]
        )
        if sessions and sessions["count"] > 1:
            print(render_concurrency("sessions", sessions))
        if subagents:
            print(render_concurrency("subagents", subagents))
        print(render_scorecard(reports, actives))
    checks = [cost_check(r, reports) for r in reports if "/subagents/" not in r["path"]]
    print(render_cost_checks(checks))
    if (a.run_yaml or a.words or a.outcome) and reports:
        actives = {r["path"]: active_spans(r, reports) for r in reports}
        active_s = seconds_in(merge([s for spans, _ in actives.values() for s in spans]))
        unlogged = allocate(reports)
        print(
            render_outcomes(
                read_outcomes(a.run_yaml, a.words, a.outcome),
                sum(r["cost_alloc_usd"] for r in reports) + sum(unlogged.values()),
                sum(r["tokens_processed"] for r in reports),
                active_s,
            )
        )
    if a.overlap and len(reports) > 1:
        print(render_overlap(reports))
    return reports, checks


if __name__ == "__main__":
    sys.exit(main())
