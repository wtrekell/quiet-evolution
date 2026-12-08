"""Tests for build_reports.py's task log, log detection and folder run."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)
import build_reports as br  # noqa: E402


def line(**kw):
    return json.dumps(kw) + "\n"


def user(text, ts):
    return line(
        type="user", sessionId="s1", timestamp=ts, message={"role": "user", "content": text}
    )


def assistant(req, ts, out):
    usage = {
        "input_tokens": 10,
        "output_tokens": out,
        "cache_read_input_tokens": 0,
        "cache_creation_input_tokens": 0,
    }
    return line(
        type="assistant",
        sessionId="s1",
        timestamp=ts,
        requestId=req,
        message={
            "role": "assistant",
            "content": [{"type": "text", "text": "done"}],
            "usage": usage,
        },
    )


class TaskRows(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        folder = os.path.join(self.tmp.name, "01011000-demo")
        os.makedirs(folder)
        self.log = os.path.join(folder, "demo.jsonl")
        with open(self.log, "w", encoding="utf-8") as f:
            f.write(user("first task", "2026-11-01T10:00:00Z"))
            f.write(assistant("r1", "2026-11-01T10:00:05Z", 3))
            f.write(assistant("r1", "2026-11-01T10:00:06Z", 7))  # same request, larger usage wins
            f.write(user("<system-reminder>not a prompt</system-reminder>", "2026-11-01T10:00:07Z"))
            f.write(user("second task", "2026-11-01T10:01:00Z"))
            f.write(assistant("r2", "2026-11-01T10:01:30Z", 5))
        sub = os.path.join(folder, "demo", "subagents")
        os.makedirs(sub)
        with open(os.path.join(sub, "agent-abc.jsonl"), "w", encoding="utf-8") as f:
            f.write(user("subagent brief", "2026-11-01T10:00:01Z"))
            f.write(assistant("r3", "2026-11-01T10:00:04Z", 2))
        with open(os.path.join(sub, "agent-abc.meta.json"), "w", encoding="utf-8") as f:
            json.dump({"agentType": "Explore"}, f)

    def tearDown(self):
        self.tmp.cleanup()

    def test_one_record_per_turn_and_subagent(self):
        rows = br.task_rows(self.log)
        self.assertEqual([r["agent"] for r in rows], ["main", "main", "Explore"])
        first, second, sub = rows
        self.assertEqual(first["task"], "first task")
        self.assertEqual(
            (first["start"], first["end"]), ("2026-11-01T10:00:00Z", "2026-11-01T10:00:07Z")
        )
        self.assertEqual(first["output_tokens"], 7)
        self.assertEqual(second["duration_s"], 30.0)
        self.assertEqual(second["output_tokens"], 5)
        self.assertEqual(
            (sub["agent_id"], sub["task"], sub["session_id"]), ("abc", "subagent brief", "s1")
        )

    def test_antigravity_log_is_not_claude_code(self):
        path = os.path.join(self.tmp.name, "ag.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write(line(step_index=0, type="USER_INPUT", created_at="2026-11-01T10:00:00Z"))
        self.assertFalse(br.is_claude_code(path))
        self.assertTrue(br.is_claude_code(self.log))

    def test_folder_run_writes_every_report_and_the_log(self):
        result = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "build_reports.py"), self.tmp.name, "-j", "1"],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
            env={**os.environ, "WT_SESSION_REVIEW_PRICES_MAX_AGE_DAYS": "1000000"},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        folder = os.path.dirname(self.log)
        for name in (
            "demo.md",
            "demo-cost.md",
            "demo-signals.md",
            "demo-prompts.md",
            "demo-timeline.md",
            "demo-agent-tasks.jsonl",
        ):
            self.assertTrue(os.path.isfile(os.path.join(folder, name)), name)
        for name in ("agent-tasks.jsonl", "all-sessions-cost.md", "build-reports.log"):
            self.assertTrue(os.path.isfile(os.path.join(self.tmp.name, name)), name)
        with open(os.path.join(self.tmp.name, "build-reports.log"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "01011000-demo\tok\nall-sessions-cost\tok\n")


if __name__ == "__main__":
    unittest.main()
