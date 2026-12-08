#!/usr/bin/env python3
"""Build every script-made session report for a folder of session folders.

Each session folder holds one Claude Code log, <stem>.jsonl, with its subagent logs in
<stem>/subagents/ (Claude Code's layout: agent-<id>.jsonl and agent-<id>.meta.json). For
each session it writes, beside the log:

  <stem>.md, agents/*.md               session file      (clean_session.py)
  <stem>-cost.md, -cost.json           cost report       (transcript_cost.py)
  <stem>-signals.md, -signals.json     signals report    (session_signals.py)
  <stem>-prompts.md                    prompts report    (session_signals.py --prompts)
  <stem>-timeline.md                   timeline          (session_signals.py --timeline)
  <stem>-agent-tasks.jsonl             task log          (task_log.py)

and, in the root folder:

  agent-tasks.jsonl                    every session's task log, in one file
  all-sessions-cost.md, .json          cost scorecard across every session (transcript_cost.py)
  build-reports.log                    one line per session: ok, or the steps that failed

The task log holds what the agent-task-log hook writes live: one record per main-session
turn (from each typed prompt to the next) and one per subagent log. The records come from
task_log.py in this folder, which the agent-task-log hook also imports, so the prompt
detection and token counting are the ones the live log uses. Logs that are not
Claude Code logs (Antigravity's) are skipped. The session-check and prompt-optimization
reports are written by a model from these files and are not made here. A rerun replaces
every report; no log is changed.

Usage:
    build_reports.py ROOT [-j JOBS] [--no-scorecard]
"""

import argparse
import concurrent.futures
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

import task_log as hook

HERE = os.path.dirname(os.path.abspath(__file__))


def is_claude_code(log):
    """False for a log whose records carry no sessionId (Antigravity's step records)."""
    return any(entry.get("sessionId") for entry in hook.read_entries(log))


def task_rows(log):
    """The hook's records for one session: each main turn, then each subagent run."""
    entries = hook.read_entries(log)
    sid = next((e["sessionId"] for e in entries if e.get("sessionId")), None)
    starts = [i for i, e in enumerate(entries) if hook.prompt_text(e) is not None]
    rows = []
    for n, start in enumerate(starts):
        turn = entries[start : starts[n + 1] if n + 1 < len(starts) else len(entries)]
        stamps = [e.get("timestamp") for e in turn if isinstance(e.get("timestamp"), str)]
        if not stamps:
            continue
        rows.append(
            {
                "session_id": sid,
                "agent": "main",
                "agent_id": None,
                "task": hook.prompt_text(turn[0]),
                "start": stamps[0],
                "end": stamps[-1],
                "duration_s": hook.seconds(stamps[0], stamps[-1]),
                **hook.tokens_since(turn, 0),
            }
        )
    for path in sorted(glob.glob(os.path.join(log[:-6], "subagents", "agent-*.jsonl"))):
        try:
            with open(path[:-6] + ".meta.json", encoding="utf-8") as f:
                meta = json.load(f)
        except (OSError, ValueError):
            meta = {}
        row = hook.record(
            {
                "hook_event_name": "SubagentStop",
                "agent_transcript_path": path,
                "session_id": sid,
                "agent_type": meta.get("agentType"),
                "agent_id": os.path.basename(path)[len("agent-") : -len(".jsonl")],
            }
        )
        if row:
            rows.append(row)
    return rows


def run(args):
    result = subprocess.run(
        [sys.executable, *args], capture_output=True, text=True, cwd=HERE, check=False
    )
    tail = (result.stderr or result.stdout).strip().splitlines()[-3:]
    return result.returncode == 0, " | ".join(tail)


def session_file(log, folder, stem):
    """Run clean_session.py into a scratch folder and keep only the files it renders. It keeps
    its copies of the logs there, so links to unrendered agents point at <stem>/subagents/,
    which is where this folder already holds them."""
    with tempfile.TemporaryDirectory() as tmp:
        ok, msg = run([os.path.join(HERE, "clean_session.py"), log, "--dest", tmp, "--name", stem])
        made = glob.glob(os.path.join(tmp, ".sessions", "*", stem + ".md"))
        if not made:
            return False, msg or "no session file written"
        out = os.path.dirname(made[0])
        shutil.copy2(made[0], os.path.join(folder, stem + ".md"))
        agents = os.path.join(out, "agents")
        if os.path.isdir(agents):
            dst = os.path.join(folder, "agents")
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(agents, dst)
        return ok, msg


def build(log):
    folder, stem = os.path.dirname(log), os.path.basename(log)[:-6]
    failed = []
    ok, msg = session_file(log, folder, stem)
    # A log with no dialogue (prompts or metadata but no replies) has no session file to
    # write; clean_session.py says so and exits, which is the right outcome, not a failure.
    no_dialogue = not ok and msg.startswith("no dialogue found")
    if not ok and not no_dialogue:
        failed.append(f"session file: {msg}")
    cost = os.path.join(HERE, "transcript_cost.py")
    signals = os.path.join(HERE, "session_signals.py")
    steps = {
        "cost": [cost, log, "--with-subagents", "--top", "10"],
        "signals": [signals, log, "--with-subagents", "--top", "10"],
        "prompts": [signals, log, "--with-subagents", "--prompts"],
        "timeline": [signals, log, "--with-subagents", "--timeline"],
    }
    for name, args in steps.items():
        ok, msg = run(args)
        if not ok:
            failed.append(f"{name}: {msg}")
    try:
        rows = task_rows(log)
        with open(os.path.join(folder, stem + "-agent-tasks.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(row) + "\n" for row in rows)
    except (OSError, ValueError) as e:
        failed.append(f"task log: {e}")
    return failed, no_dialogue


def session_logs(root):
    """The one main log in each session folder under root."""
    for folder in sorted(glob.glob(os.path.join(root, "*", ""))):
        found = [
            f
            for f in glob.glob(os.path.join(folder, "*.jsonl"))
            if not f.endswith("-agent-tasks.jsonl")
        ]
        if len(found) == 1:
            yield found[0]


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("root")
    p.add_argument("-j", "--jobs", type=int, default=os.cpu_count())
    p.add_argument(
        "--no-scorecard", action="store_true", help="skip the cross-session cost scorecard"
    )
    a = p.parse_args()
    root = os.path.abspath(os.path.expanduser(a.root))
    logs, skipped = [], []
    for log in session_logs(root):
        (logs if is_claude_code(log) else skipped).append(log)
    lines, done = [], 0
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        for log, (failed, no_dialogue) in zip(logs, pool.map(build, logs)):
            done += 1
            name = os.path.basename(os.path.dirname(log))
            if failed:
                status = "FAILED\t" + "\t".join(failed)
            elif no_dialogue:
                status = "ok\tno dialogue: no session file"
            else:
                status = "ok"
            lines.append(f"{name}\t{status}")
            print(f"[{done}/{len(logs)}] {name}: {status.split(chr(9))[0]}", flush=True)
    lines += [
        f"{os.path.basename(os.path.dirname(s))}\tskipped\tnot a Claude Code log" for s in skipped
    ]
    with open(os.path.join(root, "agent-tasks.jsonl"), "w", encoding="utf-8") as out:
        for log in logs:
            path = log[:-6] + "-agent-tasks.jsonl"
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    shutil.copyfileobj(f, out)
    if not a.no_scorecard and logs:
        ok, msg = run(
            [os.path.join(HERE, "transcript_cost.py"), *logs, "--with-subagents", "--out", root]
        )
        stem = os.path.basename(logs[0])[:-6]
        for ext in (".md", ".json"):
            made = os.path.join(root, f"{stem}-cost{ext}")
            if os.path.isfile(made):
                os.replace(made, os.path.join(root, f"all-sessions-cost{ext}"))
        lines.append(f"all-sessions-cost\t{'ok' if ok else 'FAILED' + chr(9) + msg}")
    with open(os.path.join(root, "build-reports.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    bad = sum("\tFAILED" in line for line in lines)
    print(
        f"{len(logs)} sessions, {len(skipped)} skipped, {bad} with failures: see build-reports.log"
    )
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
