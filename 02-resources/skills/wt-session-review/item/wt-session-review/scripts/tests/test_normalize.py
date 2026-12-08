#!/usr/bin/env python3
"""Tests for normalize_session.py and clean_session.py on small synthetic transcripts.

Run from the skill directory: python3 -m unittest discover -s scripts/tests
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)
from normalize_session import parse_claude_code  # noqa: E402


def write_jsonl(records):
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
        for r in records:
            f.write(json.dumps(r) + "\n")
    return f.name


def cc_user(text, ts, **extra):
    return {"type": "user", "timestamp": ts, "message": {"role": "user", "content": text}, **extra}


def cc_assistant(text, ts, mid):
    return {
        "type": "assistant",
        "timestamp": ts,
        "message": {"id": mid, "role": "assistant", "content": [{"type": "text", "text": text}]},
    }


CC = [
    cc_user(
        "<local-command-caveat>caveat</local-command-caveat>", "2026-10-01T13:44:00Z", isMeta=True
    ),
    cc_user(
        "<command-name>/clear</command-name><command-message>clear</command-message>"
        "<command-args></command-args>",
        "2026-10-01T13:44:30Z",
    ),
    cc_user(
        "<command-message>article-discovery</command-message><command-name>/article-discovery"
        "</command-name><command-args>03-source/x</command-args>",
        "2026-10-01T13:45:00Z",
    ),
    cc_assistant("Starting.", "2026-10-01T13:45:10Z", "m1"),
    cc_user("<task-notification><task-id>a1</task-id></task-notification>", "2026-10-01T13:50:00Z"),
    cc_assistant("The agent finished.", "2026-10-01T13:50:05Z", "m2"),
    cc_user("<bash-input>open brief.md</bash-input>", "2026-10-01T14:00:00Z"),
    cc_user(
        "<bash-stdout>(Bash completed with no output)</bash-stdout><bash-stderr></bash-stderr>",
        "2026-10-01T14:00:01Z",
    ),
    cc_user("Approved", "2026-10-01T14:01:00Z"),
    cc_assistant("Going on.", "2026-10-01T14:01:05Z", "m3"),
    cc_user(
        "<command-name>/compact</command-name><command-args></command-args>", "2026-10-01T14:05:00Z"
    ),
    cc_user("<local-command-stdout>Compacted</local-command-stdout>", "2026-10-01T14:05:30Z"),
]


class ClaudeCode(unittest.TestCase):
    def setUp(self):
        self.path = write_jsonl(CC)
        self.turns = parse_claude_code(self.path)
        self.texts = [t["text"] for t in self.turns]

    def tearDown(self):
        os.unlink(self.path)

    def test_answered_slash_command_kept_verbatim(self):
        self.assertEqual(self.texts[0], "/article-discovery 03-source/x")

    def test_unanswered_slash_commands_dropped(self):
        self.assertNotIn("/clear", self.texts)
        self.assertNotIn("/compact", self.texts)

    def test_task_notification_dropped_but_splits_the_reply(self):
        self.assertFalse(any("task-notification" in t for t in self.texts))
        self.assertIn("Starting.", self.texts)
        self.assertIn("The agent finished.", self.texts)

    def test_shell_command_kept_and_its_output_dropped(self):
        self.assertIn("! open brief.md", self.texts)
        self.assertFalse(any("bash-stdout" in t or "Bash completed" in t for t in self.texts))

    def test_order(self):
        self.assertEqual(
            self.texts,
            [
                "/article-discovery 03-source/x",
                "Starting.",
                "The agent finished.",
                "! open brief.md",
                "Approved",
                "Going on.",
            ],
        )


def cc_tool(name, tool_id, inp, ts):
    return {
        "type": "assistant",
        "timestamp": ts,
        "message": {
            "role": "assistant",
            "content": [{"type": "tool_use", "id": tool_id, "name": name, "input": inp}],
        },
    }


def run_clean(*args, cwd=None):
    return subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "clean_session.py"), *args],
        capture_output=True,
        text=True,
        cwd=cwd,
    )


def read(path):
    with open(path) as fh:
        return fh.read()


class ClaudeCodeEdgeCases(unittest.TestCase):
    def parse(self, recs):
        path = write_jsonl(recs)
        try:
            return parse_claude_code(path)
        finally:
            os.unlink(path)

    def test_compaction_summary_is_not_a_user_turn(self):
        turns = self.parse(
            [
                cc_user("Start", "2026-10-01T10:00:00Z"),
                cc_assistant("Working.", "2026-10-01T10:01:00Z", "a"),
                cc_user(
                    "This session is being continued from a previous conversation...",
                    "2026-10-01T11:00:00Z",
                    isCompactSummary=True,
                    isVisibleInTranscriptOnly=True,
                ),
                cc_assistant("Picking up.", "2026-10-01T11:00:05Z", "b"),
            ]
        )
        self.assertEqual([t["text"] for t in turns], ["Start", "Working.", "Picking up."])

    def test_prompt_with_image_keeps_its_text(self):
        turns = self.parse(
            [
                {
                    "type": "user",
                    "timestamp": "2026-10-01T10:00:00Z",
                    "message": {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "What is wrong here?"},
                            {"type": "image", "source": {}},
                        ],
                    },
                },
                cc_assistant("The margin.", "2026-10-01T10:00:05Z", "a"),
            ]
        )
        self.assertEqual(turns[0]["text"], "What is wrong here?\n\n*[1 image attached]*")

    def test_tool_results_and_interruptions_do_not_split_a_reply(self):
        turns = self.parse(
            [
                cc_user("Go", "2026-10-01T10:00:00Z"),
                cc_assistant("One.", "2026-10-01T10:00:01Z", "a"),
                {
                    "type": "user",
                    "timestamp": "2026-10-01T10:00:02Z",
                    "message": {
                        "role": "user",
                        "content": [{"type": "tool_result", "content": "ok"}],
                    },
                },
                cc_assistant("Two.", "2026-10-01T10:00:03Z", "b"),
                {
                    "type": "user",
                    "timestamp": "2026-10-01T10:00:04Z",
                    "message": {
                        "role": "user",
                        "content": [{"type": "text", "text": "[Request interrupted by user]"}],
                    },
                },
            ]
        )
        self.assertEqual([t["text"] for t in turns], ["Go", "One.\n\nTwo."])


class Actions(unittest.TestCase):
    def parse(self, recs, links=None):
        path = write_jsonl(recs)
        try:
            return parse_claude_code(path, links)
        finally:
            os.unlink(path)

    def test_tool_calls_results_and_file_history_in_place(self):
        def tool(name, tid, inp, ts, uuid=None):
            return dict(cc_tool(name, tid, inp, ts), cwd="/r", sessionId="S", uuid=uuid)

        def result(tid, content, ts, err=False):
            return {
                "type": "user",
                "timestamp": ts,
                "message": {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tid,
                            "content": content,
                            "is_error": err,
                        }
                    ],
                },
            }

        def delta(uuid, path, backup, ts):
            return {
                "type": "file-history-delta",
                "messageId": uuid,
                "trackingPath": path,
                "timestamp": ts,
                "backup": {"backupFileName": backup, "version": 1, "backupTime": ts},
            }

        records = [
            cc_user("Fix it", "2026-10-01T10:00:00Z"),
            cc_assistant("Looking.", "2026-10-01T10:00:01Z", "a"),
            tool("Read", "t1", {"file_path": "/r/src/a.py"}, "2026-10-01T10:00:02Z"),
            tool(
                "Bash",
                "t2",
                {"command": "pytest -q", "description": "Run tests"},
                "2026-10-01T10:00:02Z",
            ),
            result("t1", "     1\tx = 1", "2026-10-01T10:00:03Z"),
            result("t2", [{"type": "text", "text": "1 failed"}], "2026-10-01T10:00:03Z", err=True),
            tool(
                "Edit",
                "t3",
                {"file_path": "/r/src/a.py", "old_string": "x = 1", "new_string": "x = 2"},
                "2026-10-01T10:00:04Z",
                uuid="u3",
            ),
            delta("u3", "src/a.py", "abc@v1", "2026-10-01T10:00:04Z"),
            result("t3", "updated", "2026-10-01T10:00:05Z"),
            tool(
                "Write",
                "t4",
                {"file_path": "/r/new.md", "content": "# New\n```py\nx\n```"},
                "2026-10-01T10:00:06Z",
                uuid="u4",
            ),
            delta("u4", "/r/new.md", None, "2026-10-01T10:00:06Z"),
            result("t4", '{"ok": true}', "2026-10-01T10:00:07Z"),
            tool("TodoWrite", "t5", {"todos": []}, "2026-10-01T10:00:08Z"),
            cc_assistant("Fixed.", "2026-10-01T10:00:09Z", "b"),
        ]
        # The backup path follows CLAUDE_CONFIG_DIR, and ~/.claude only when it is unset.
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": "/cfg"}):
            turns = self.parse(records)
        self.assertIn("backed up as `/cfg/file-history/S/abc@v1`", turns[1]["text"])
        with mock.patch.dict(os.environ):
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
            self.assertIn(
                "backed up as `~/.claude/file-history/S/abc@v1`", self.parse(records)[1]["text"]
            )
        self.assertEqual(len(turns), 2)
        text = turns[1]["text"]
        # Parallel calls: each result follows its own call, not the last one made.
        self.assertTrue(
            text.startswith(
                "Looking.\n\n**Tool use:** read `src/a.py` (`Read`)\n\n"
                "**Tool result:**\n\n```python\n     1\tx = 1\n```\n\n"
                "**Tool use:** Run tests (`Bash`)\n\n```bash\npytest -q\n```\n\n"
                "**Tool result (error):**\n\n```text\n1 failed\n```"
            ),
            text,
        )
        self.assertIn(
            "**Tool use:** edited `src/a.py` (`Edit`)\n\n```diff\n-x = 1\n+x = 2\n```\n\n"
            "**File history:** `src/a.py`, version 1, ",
            text,
        )
        self.assertIn("abc@v1`\n\n**Tool result:**\n\n```text\nupdated\n```", text)
        self.assertIn(
            "**Tool use:** wrote `new.md` (`Write`)\n\n````markdown\n# New\n```py\nx\n```\n````",
            text,
        )
        self.assertIn(
            ': new file, nothing to back up\n\n**Tool result:**\n\n```json\n{"ok": true}\n```', text
        )
        self.assertIn('**Tool use:** `TodoWrite`\n\n```json\n{\n  "todos": []\n}\n```', text)
        self.assertTrue(text.endswith("\n\nFixed."))

    def test_calls_shown_elsewhere_have_no_tool_block(self):
        turns = self.parse(
            [
                cc_user("Go", "2026-10-01T10:00:00Z"),
                cc_tool("Agent", "t1", {"description": "d", "prompt": "p"}, "2026-10-01T10:00:01Z"),
                {
                    "type": "user",
                    "timestamp": "2026-10-01T10:00:02Z",
                    "message": {
                        "role": "user",
                        "content": [
                            {"type": "tool_result", "tool_use_id": "t1", "content": "agent report"}
                        ],
                    },
                },
                cc_assistant("Done.", "2026-10-01T10:00:03Z", "a"),
            ]
        )
        self.assertEqual([t["text"] for t in turns], ["Go", "Done."])

    def test_reports_arriving_together_share_one_reply(self):
        links = {
            a: {"agent_id": a, "label": a.upper(), "href": f"agents/{a}.md"} for a in ("a1", "a2")
        }

        def report(a, ts):
            return cc_user(f'<agent-message from="{a}">\n[Subagent hand-back]\nok', ts, isMeta=True)

        turns = self.parse(
            [
                cc_user("Go", "2026-10-01T10:00:00Z"),
                cc_assistant("Started.", "2026-10-01T10:00:01Z", "a"),
                report("a1", "2026-10-01T10:05:00Z"),
                report("a2", "2026-10-01T10:05:01Z"),
                cc_assistant("Both done.", "2026-10-01T10:05:10Z", "b"),
            ],
            links,
        )
        self.assertEqual(
            [t["text"] for t in turns],
            [
                "Go",
                "Started.",
                "← **Report from** [A1](agents/a1.md)\n\n"
                "← **Report from** [A2](agents/a2.md)\n\nBoth done.",
            ],
        )


class Naming(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dest = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def session(self, *titles):
        recs = [
            dict(cc_user("Please do the thing", "2026-10-01T10:00:00Z"), sessionId="s1"),
            cc_assistant("Done.", "2026-10-01T10:00:05Z", "a"),
        ]
        recs += [
            {"type": k, ("aiTitle" if k == "ai-title" else "customTitle"): v} for k, v in titles
        ]
        return write_jsonl(recs)

    def folders(self):
        return os.listdir(os.path.join(self.dest, ".sessions"))

    def test_title_from_rename_then_claude_then_first_words(self):
        for titles, want in (
            ((("ai-title", "fix-the-thing"), ("custom-title", "My Name")), "my-name"),
            ((("ai-title", "fix-the-thing"),), "fix-the-thing"),
            ((), "please-do-the-thing"),
        ):
            with self.subTest(want=want):
                path = self.session(*titles)
                d = tempfile.mkdtemp(dir=self.dest)
                out = run_clean(path, "--dest", d)
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertTrue(os.listdir(os.path.join(d, ".sessions"))[0].endswith("-" + want))
                os.unlink(path)

    def test_rerun_after_title_change_renames_the_folder(self):
        path = self.session(("ai-title", "first-title"))
        self.assertEqual(run_clean(path, "--dest", self.dest).returncode, 0)
        with open(path, "a") as f:
            f.write(json.dumps({"type": "ai-title", "aiTitle": "second-title"}) + "\n")
        out = run_clean(path, "--dest", self.dest)
        self.assertEqual(out.returncode, 0, out.stderr)
        [folder] = self.folders()
        self.assertTrue(folder.endswith("-second-title"))
        self.assertEqual(
            sorted(os.listdir(os.path.join(self.dest, ".sessions", folder))),
            [folder[9:] + ".jsonl", folder[9:] + ".md"],
        )
        os.unlink(path)


class InvocationCut(unittest.TestCase):
    def test_session_ends_at_the_request_to_clean_it(self):
        recs = [
            cc_user("Do the work", "2026-10-01T10:00:00Z"),
            cc_assistant("Done.", "2026-10-01T10:01:00Z", "a"),
            cc_user("clean up this session", "2026-10-01T10:02:00Z"),
            cc_tool("Skill", "t1", {"skill": "wt-session-review"}, "2026-10-01T10:02:05Z"),
            cc_assistant("Running it.", "2026-10-01T10:02:10Z", "b"),
        ]
        path = write_jsonl(recs)
        self.assertEqual([t["text"] for t in parse_claude_code(path)], ["Do the work", "Done."])
        os.unlink(path)

    def test_mid_session_cleanup_keeps_the_rest(self):
        recs = [
            cc_user("clean the old one", "2026-10-01T10:00:00Z"),
            cc_tool("Skill", "t1", {"skill": "wt-session-review"}, "2026-10-01T10:00:05Z"),
            cc_assistant("Cleaned.", "2026-10-01T10:01:00Z", "a"),
            cc_user("Now something else", "2026-10-01T10:02:00Z"),
        ]
        path = write_jsonl(recs)
        self.assertEqual(len(parse_claude_code(path)), 3)
        os.unlink(path)


class Subagents(unittest.TestCase):
    """A session with one agent (depth 1) that starts a fork (depth 2), which starts a
    depth-3 agent that isn't rendered at the default depth."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = os.path.join(self.tmp.name, "proj")
        os.makedirs(base)
        self.session = os.path.join(base, "sess.jsonl")
        with open(self.session, "w") as f:
            for r in [
                cc_user("Research X", "2026-10-01T10:00:00Z"),
                cc_tool(
                    "Agent",
                    "tu1",
                    {"description": "Look into X", "prompt": "Find X", "name": "x"},
                    "2026-10-01T10:00:05Z",
                ),
                cc_tool(
                    "SendMessage",
                    "tu9",
                    {"to": "x", "summary": "also Y", "message": "Check Y too"},
                    "2026-10-01T10:01:00Z",
                ),
                cc_user(
                    'Another Claude session sent a message:\n<agent-message from="a1">\n'
                    "[Subagent hand-back]\nX is true",
                    "2026-10-01T10:05:00Z",
                    isMeta=True,
                ),
                cc_assistant("X is true.", "2026-10-01T10:05:10Z", "m"),
            ]:
                f.write(json.dumps(r) + "\n")
        sub = os.path.join(base, "sess", "subagents")
        os.makedirs(sub)

        def agent(aid, meta, recs):
            with open(os.path.join(sub, f"agent-{aid}.meta.json"), "w") as f:
                json.dump(meta, f)
            with open(os.path.join(sub, f"agent-{aid}.jsonl"), "w") as f:
                for r in recs:
                    f.write(json.dumps(r) + "\n")

        agent(
            "a1",
            {
                "agentType": "general-purpose",
                "description": "Look into X",
                "toolUseId": "tu1",
                "spawnDepth": 1,
            },
            [
                cc_user("Find X", "2026-10-01T10:00:06Z"),
                cc_assistant("Looking.", "2026-10-01T10:00:10Z", "s1"),
                cc_tool(
                    "Agent",
                    "tu2",
                    {"description": "Fork on X", "prompt": "Fork: dig"},
                    "2026-10-01T10:00:20Z",
                ),
                {
                    "type": "attachment",
                    "timestamp": "2026-10-01T10:01:01Z",
                    "attachment": {
                        "type": "queued_command",
                        "prompt": "Check Y too",
                        "origin": {"kind": "coordinator"},
                    },
                },
                cc_tool(
                    "SubagentHandback", "tu3", {"message": "X is true"}, "2026-10-01T10:04:00Z"
                ),
            ],
        )
        agent(
            "a2",
            {
                "agentType": "fork",
                "isFork": True,
                "description": "Fork on X",
                "toolUseId": "tu2",
                "parentAgentId": "a1",
                "spawnDepth": 2,
            },
            [
                cc_user("Find X", "2026-10-01T10:00:06Z"),
                cc_assistant("Inherited context.", "2026-10-01T10:00:10Z", "s1"),
                cc_tool(
                    "Agent",
                    "tu2",
                    {"description": "Fork on X", "prompt": "Fork: dig"},
                    "2026-10-01T10:00:20Z",
                ),
                {
                    "type": "user",
                    "timestamp": "2026-10-01T10:00:21Z",
                    "message": {
                        "role": "user",
                        "content": [{"type": "tool_result", "content": "fork started"}],
                    },
                },
                cc_tool(
                    "Agent",
                    "tu4",
                    {"description": "Deep dive", "prompt": "deeper"},
                    "2026-10-01T10:00:30Z",
                ),
                cc_assistant("Fork found X.", "2026-10-01T10:02:00Z", "f1"),
            ],
        )
        agent(
            "a3",
            {
                "agentType": "general-purpose",
                "description": "Deep dive",
                "toolUseId": "tu4",
                "parentAgentId": "a2",
                "spawnDepth": 3,
            },
            [
                cc_user("deeper", "2026-10-01T10:00:31Z"),
                cc_assistant("Deep.", "2026-10-01T10:01:00Z", "d1"),
            ],
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_layout_links_and_fork(self):
        dest = os.path.join(self.tmp.name, "out")
        out = run_clean(self.session, "--dest", dest, "--name", "research-x")
        self.assertEqual(out.returncode, 0, out.stderr)
        folder = os.path.join(dest, ".sessions", os.listdir(os.path.join(dest, ".sessions"))[0])
        name = os.path.basename(folder)[9:]
        self.assertRegex(os.path.basename(folder), r"^\d{8}-research-x$")
        main = read(os.path.join(folder, name + ".md"))
        self.assertIn("→ **Subagent:** [Look into X](agents/look-into-x.md)", main)
        self.assertIn("→ **Message to** [Look into X](agents/look-into-x.md): also Y", main)
        self.assertIn("← **Report from** [Look into X](agents/look-into-x.md)", main)
        a1 = read(os.path.join(folder, "agents", "look-into-x.md"))
        self.assertIn("started by [the main session](../" + name + ".md)", a1)
        self.assertIn("## Main agent", a1)
        self.assertIn("Check Y too", a1)
        self.assertIn("## Subagent report", a1)
        self.assertIn("[Fork on X](fork-on-x.md)", a1)
        fork = read(os.path.join(folder, "agents", "fork-on-x.md"))
        self.assertNotIn("Inherited context.", fork)
        self.assertIn("## Parent agent", fork)
        self.assertIn("Fork: dig", fork)
        self.assertIn(f"Deep dive (depth 3, [log](../{name}/subagents/agent-a3.jsonl))", fork)
        self.assertFalse(os.path.exists(os.path.join(folder, "agents", "deep-dive.md")))
        self.assertTrue(os.path.isfile(os.path.join(folder, name + ".jsonl")))
        # Subagent logs keep Claude Code's layout, so the cost and signal scripts read the copy.
        for aid in ("a1", "a2", "a3"):
            self.assertTrue(
                os.path.isfile(os.path.join(folder, name, "subagents", f"agent-{aid}.jsonl"))
            )
            self.assertTrue(
                os.path.isfile(os.path.join(folder, name, "subagents", f"agent-{aid}.meta.json"))
            )
        self.assertFalse(list(Path(folder, "agents").glob("*.jsonl")))
        # A rerun replaces the output instead of refusing.
        self.assertEqual(
            run_clean(self.session, "--dest", dest, "--name", "research-x").returncode, 0
        )

    def test_rename_moves_agent_logs_and_reports(self):
        with open(self.session) as f:
            recs = [{**json.loads(line), "sessionId": "sid-rename"} for line in f]
        with open(self.session, "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in recs)
        dest = os.path.join(self.tmp.name, "out")
        self.assertEqual(
            run_clean(self.session, "--dest", dest, "--name", "old-name").returncode, 0
        )
        sessions = os.path.join(dest, ".sessions")
        old = os.path.join(sessions, os.listdir(sessions)[0])
        Path(old, "old-name-cost.md").write_text("report")
        out = run_clean(self.session, "--dest", dest, "--name", "new-name")
        self.assertEqual(out.returncode, 0, out.stderr)
        [folder] = os.listdir(sessions)
        names = sorted(os.listdir(os.path.join(sessions, folder)))
        self.assertEqual(
            names, ["agents", "new-name", "new-name-cost.md", "new-name.jsonl", "new-name.md"]
        )
        self.assertTrue(
            os.path.isfile(
                os.path.join(sessions, folder, "new-name", "subagents", "agent-a1.jsonl")
            )
        )


class Destination(unittest.TestCase):
    def setUp(self):
        self.path = write_jsonl(CC)

    def tearDown(self):
        os.unlink(self.path)

    def test_dest_gets_a_sessions_folder(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_clean(self.path, "--dest", d, "--name", "t").returncode, 0)
            self.assertTrue(os.path.isdir(os.path.join(d, ".sessions")))

    def test_missing_dest_is_created(self):
        with tempfile.TemporaryDirectory() as d:
            dest = os.path.join(d, "a", "b")
            out = run_clean(self.path, "--dest", dest, "--name", "t")
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertTrue(os.path.isdir(os.path.join(dest, ".sessions")))

    def test_dest_named_sessions_is_used_as_is(self):
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, ".sessions")
            self.assertEqual(run_clean(self.path, "--dest", target, "--name", "t").returncode, 0)
            self.assertFalse(os.path.exists(os.path.join(target, ".sessions")))

    def test_dest_from_environment_without_dest(self):
        sys.path.insert(0, SCRIPTS)
        from clean_session import DEST_ENV, sessions_root

        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {DEST_ENV: d}):
            self.assertEqual(sessions_root(None), Path(d).resolve() / ".sessions")

    def test_current_directory_without_dest_or_environment(self):
        sys.path.insert(0, SCRIPTS)
        from clean_session import DEST_ENV, sessions_root

        env = {k: v for k, v in os.environ.items() if k != DEST_ENV}
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(sessions_root(None), Path.cwd().resolve() / ".sessions")

    def test_headings_in_tool_output_are_not_demoted_or_counted(self):
        sys.path.insert(0, SCRIPTS)
        from clean_session import demote_headings
        from verify_output import unfenced

        text = "## Mine\n\n````text\n```\n## User — inside\n```\n````\n## After"
        self.assertEqual(
            demote_headings(text),
            "#### Mine\n\n````text\n```\n## User — inside\n```\n````\n#### After",
        )
        self.assertNotIn("## User", unfenced(text))

    def test_headings_inside_turns_are_demoted(self):
        recs = [
            cc_user("Go", "2026-10-01T10:00:00Z"),
            cc_assistant("## Findings\n\n```\n# not a heading\n```", "2026-10-01T10:00:05Z", "m"),
        ]
        path = write_jsonl(recs)
        with tempfile.TemporaryDirectory() as d:
            run_clean(path, "--dest", d, "--name", "t")
            root = os.path.join(d, ".sessions")
            folder = os.path.join(root, os.listdir(root)[0])
            body = read(os.path.join(folder, os.path.basename(folder)[9:] + ".md"))
            self.assertIn("#### Findings", body)
            self.assertIn("# not a heading", body)
        os.unlink(path)

    def test_rejects_non_kebab_name(self):
        self.assertNotEqual(
            run_clean(self.path, "--dest", "/nonexistent", "--name", "Not Kebab").returncode, 0
        )

    def test_rejects_non_numeric_drop_without_a_traceback(self):
        out = run_clean(self.path, "--dest", "/nonexistent", "--drop", "1,x")
        self.assertEqual(out.returncode, 2)
        self.assertIn("--drop", out.stderr)
        self.assertNotIn("Traceback", out.stderr)

    def test_utf8_output_under_a_non_utf8_locale(self):
        recs = [
            cc_user("Go — now…", "2026-10-01T10:00:00Z"),
            cc_assistant("Done — “quoted” ✓", "2026-10-01T10:00:05Z", "m"),
        ]
        path = write_jsonl(recs)
        env = dict(os.environ, LC_ALL="en_US.ISO8859-1", LANG="en_US.ISO8859-1", PYTHONUTF8="0")
        env.pop("PYTHONIOENCODING", None)
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run(
                [
                    sys.executable,
                    os.path.join(SCRIPTS, "clean_session.py"),
                    path,
                    "--dest",
                    d,
                    "--name",
                    "t",
                ],
                capture_output=True,
                env=env,
            )
            self.assertEqual(out.returncode, 0, out.stderr.decode("utf-8", "replace"))
            root = os.path.join(d, ".sessions")
            folder = os.path.join(root, os.listdir(root)[0])
            with open(
                os.path.join(folder, os.path.basename(folder)[9:] + ".md"), encoding="utf-8"
            ) as fh:
                body = fh.read()
            self.assertIn("Go — now…", body)
            self.assertIn("Done — “quoted” ✓", body)
        os.unlink(path)


class Latest(unittest.TestCase):
    def test_relative_cwd_finds_the_session(self):
        with tempfile.TemporaryDirectory() as home:
            proj = os.path.realpath(os.path.join(home, "work", "proj"))
            os.makedirs(proj)
            logs = os.path.join(home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", proj))
            os.makedirs(logs)
            with open(os.path.join(logs, "sid-1.jsonl"), "w") as f:
                f.write(
                    json.dumps(cc_user("Hello " + "x" * 600, "2026-10-01T10:00:00Z", cwd=proj))
                    + "\n"
                )
                f.write(json.dumps(cc_assistant("Hi.", "2026-10-01T10:00:05Z", "m")) + "\n")
            env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
            env["HOME"] = home
            for cwd_arg in (".", proj + "/"):
                out = subprocess.run(
                    [
                        sys.executable,
                        os.path.join(SCRIPTS, "clean_session.py"),
                        "--latest",
                        "--cwd",
                        cwd_arg,
                        "--list",
                    ],
                    capture_output=True,
                    text=True,
                    cwd=proj,
                    env=env,
                )
                self.assertEqual(out.returncode, 0, out.stderr)
                self.assertIn("sid-1.jsonl", out.stdout)


EXPORT = """ ▐▛███▜▌   Claude Code v2.1.232
  ▘▘ ▝▝    ~/repo

❯ /clear

❯ Make a table of every tool that the project uses for its build and test steps,
  and keep it short.                                                            

⏺ Read(notes.md)
  ⎿  Read 12 lines

  Read 1 file (ctrl+o to expand)

⏺ Here is the table, which lists every tool that the project uses for its build
  and test steps.

  ┌──────┬─────────┐
  │ Tool │ Version │
  ├──────┼─────────┤
  │ uv   │ 0.9     │
  └──────┴─────────┘

  model: opus
  color: cyan

✻ Worked for 25s · done 10:41 AM

⏺ User answered Claude's questions:
  ⎿  · Which format? → Markdown

⏺ Done.

✻ Baked for 2s · done 10:45 AM

※ recap: a table.
"""  # noqa: W291 the export pads lines with trailing spaces, as the terminal does


class TerminalExport(unittest.TestCase):
    def setUp(self):
        from parse_terminal_export import parse_terminal_export

        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(EXPORT.replace("⏺ User", "⏺ User"))
        self.path = f.name
        self.turns = parse_terminal_export(f.name)

    def tearDown(self):
        os.unlink(self.path)

    def test_turns(self):
        self.assertEqual(
            [t["role"] for t in self.turns], ["user", "assistant", "user", "assistant"]
        )
        self.assertEqual(
            self.turns[0]["text"],
            "Make a table of every tool that the project uses for its build and test steps, "
            "and keep it short.",
        )
        self.assertEqual(self.turns[2]["text"], "**Q:** Which format?\n**A:** Markdown")

    def test_reflow_table_and_short_lines(self):
        reply = self.turns[1]["text"]
        self.assertIn("lists every tool that the project uses for its build and test steps.", reply)
        self.assertIn("| Tool | Version |\n|---|---|\n| uv | 0.9 |", reply)
        self.assertIn("model: opus\ncolor: cyan", reply)
        self.assertTrue(reply.startswith("**Actions:** read `notes.md`\n\nHere is the table"))

    def test_export_is_moved_beside_the_session_file(self):
        with tempfile.TemporaryDirectory() as d:
            out = run_clean(self.path, "--dest", d)
            self.assertEqual(out.returncode, 0, out.stderr)
            root = os.path.join(d, ".sessions")
            [folder] = os.listdir(root)
            self.assertEqual(
                sorted(os.listdir(os.path.join(root, folder))),
                [folder[9:] + ".md", folder[9:] + ".txt"],
            )
            self.assertFalse(os.path.exists(self.path))
            open(self.path, "w").close()

    def test_list_item_wrapped_to_its_own_indent_is_rejoined(self):
        from parse_terminal_export import reflow

        lines = [
            "- Local: initialized git, default branch main, origin tracking remote, initial",
            "commit pushed",
            "- Files committed: README.md and .gitignore",
            "One note: a paragraph after the list.",
        ]
        self.assertEqual(
            reflow(lines, 78),
            "- Local: initialized git, default branch main, origin tracking "
            "remote, initial commit pushed\n- Files committed: README.md and .gitignore\n"
            "One note: a paragraph after the list.",
        )

    def test_wrapped_nested_item_does_not_swallow_a_line_above_its_indent(self):
        from parse_terminal_export import reflow

        lines = [
            "  - a nested item that runs right up to the edge of the terminal width ok",
            "Next paragraph.",
        ]
        self.assertEqual(
            reflow(lines, 78),
            "- a nested item that runs right up to the edge of the "
            "terminal width ok\nNext paragraph.",
        )

    def test_width_is_estimated_from_wrapped_lines(self):
        from parse_terminal_export import estimate_width

        wide = ["  " + "word " * 23 + "end"] * 3 + ["  short"]
        self.assertEqual(estimate_width(wide), len(wide[0]))
        self.assertEqual(estimate_width(["  one long line " + "x" * 90, "  short", "  short"]), 80)

    def test_times_from_done_lines(self):
        self.assertIsNone(self.turns[0]["time"])
        self.assertIn("T10:41:00", self.turns[1]["time"])
        self.assertIn("T10:45:00", self.turns[3]["time"])


class SessionCollision(unittest.TestCase):
    def make(self, sid):
        return write_jsonl([{**r, "sessionId": sid} for r in CC])

    def folders(self, d):
        return sorted(os.listdir(os.path.join(d, ".sessions")))

    def test_different_sessions_with_same_name_keep_separate_folders(self):
        a, b = self.make("aaaaaaaa-1111"), self.make("bbbbbbbb-2222")
        self.addCleanup(os.unlink, a)
        self.addCleanup(os.unlink, b)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(run_clean(a, "--dest", d, "--name", "t").returncode, 0)
            first = self.folders(d)
            out = run_clean(b, "--dest", d, "--name", "t")
            self.assertEqual(out.returncode, 0, out.stderr)
            both = self.folders(d)
            self.assertEqual(len(both), 2)
            self.assertTrue(any(f.endswith("-bbbbbbbb") for f in both))
            old = os.path.join(d, ".sessions", first[0], first[0][9:] + ".jsonl")
            self.assertIn("aaaaaaaa-1111", read(old))

    def test_same_session_rerun_reuses_its_folder(self):
        a = self.make("aaaaaaaa-1111")
        self.addCleanup(os.unlink, a)
        with tempfile.TemporaryDirectory() as d:
            run_clean(a, "--dest", d, "--name", "t")
            self.assertEqual(run_clean(a, "--dest", d, "--name", "t").returncode, 0)
            self.assertEqual(len(self.folders(d)), 1)


class VerifyOutput(unittest.TestCase):
    def setUp(self):
        from pathlib import Path

        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "agents").mkdir()
        (self.dir / "t" / "subagents").mkdir(parents=True)
        (self.dir / "t.jsonl").write_text("{}")
        (self.dir / "t" / "subagents" / "agent-a.jsonl").write_text("{}")
        (self.dir / "agents" / "a.md").write_text(
            "# A\n\nSubagent, depth 1, started by [back](../t.md).\n"
        )
        self.md = self.dir / "t.md"
        self.md.write_text(
            "# T\n\n## User\n\nhi\n\n## Assistant\n\n→ **Subagent:** [agent](agents/a.md)\n"
        )

    def run_verify(self, **kw):
        from verify_output import verify

        args = dict(
            expected_turns=2,
            expected_agents=1,
            source_copy=self.dir / "t.jsonl",
            agent_logs=1,
            source="claude-code",
        )
        args.update(kw)
        return verify(self.dir, self.md, **args)

    def test_clean_output_passes(self):
        self.assertEqual(self.run_verify(), [])

    def test_turn_count_mismatch(self):
        self.assertTrue(any("turn headings" in p for p in self.run_verify(expected_turns=3)))

    def test_broken_link(self):
        (self.dir / "agents" / "a.md").unlink()
        problems = self.run_verify(expected_agents=0)
        self.assertTrue(any("missing file agents/a.md" in p for p in problems))

    def test_links_quoted_from_the_conversation_are_not_checked(self):
        self.md.write_text(
            "# T\n\n## User\n\nsee [plan](pipeline-upgrade/UPDATE.md)\n\n"
            "## Assistant\n\n→ **Subagent:** [agent](agents/a.md)\n\n"
            "a link like `← **Report from** [X](agents/x.md)` from another session\n"
        )
        (self.dir / "agents" / "a.md").write_text(
            "# A\n\nSubagent, depth 1, started by [back](../t.md).\n\n[doc](README.md)\n"
        )
        self.assertEqual(self.run_verify(), [])

    def test_missing_agent_file(self):
        self.assertTrue(any("agents/ has" in p for p in self.run_verify(expected_agents=2)))

    def test_missing_session_copy(self):
        (self.dir / "t.jsonl").unlink()
        self.assertTrue(any("session copy" in p for p in self.run_verify()))
        self.assertEqual(self.run_verify(source_copy=None), [])

    def test_missing_agent_log(self):
        (self.dir / "t" / "subagents" / "agent-a.jsonl").unlink()
        self.assertTrue(any("logs, expected 1" in p for p in self.run_verify()))

    def test_empty_session_file(self):
        self.md.write_text("")
        self.assertTrue(any("empty" in p for p in self.run_verify()))

    def test_terminal_glyphs_only_flagged_for_terminal_source(self):
        self.md.write_text("# T\n\n## User\n\n⏺ hi\n\n## Assistant\n\n[agent](agents/a.md)\n")
        self.assertEqual(self.run_verify(), [])
        self.assertTrue(any("glyphs" in p for p in self.run_verify(source="terminal")))


if __name__ == "__main__":
    unittest.main()
