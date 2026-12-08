#!/usr/bin/env python3
"""session_signals.py finds the evidence for rules, scripts and better tool choices.

Run from the skill directory: python3 -m unittest discover -s scripts/tests
"""

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import session_signals as ss  # noqa: E402


def asst(mid, *calls):
    return {
        "type": "assistant",
        "message": {
            "id": mid,
            "content": [
                {"type": "tool_use", "id": cid, "name": n, "input": i} for cid, n, i in calls
            ],
        },
    }


def user(text=None, results=(), **extra):
    content = (
        [
            {
                "type": "tool_result",
                "tool_use_id": cid,
                "content": body,
                **({"is_error": True} if err else {}),
            }
            for cid, body, err in results
        ]
        if results
        else text
    )
    return {"type": "user", "message": {"content": content}, **extra}


SCRIPT = (
    "python3 - <<'EOF'\nimport json\n"
    + "\n".join(f"x{i} = {i} * 2  # step" for i in range(30))
    + "\nEOF"
)


class Helpers(unittest.TestCase):
    def test_shape_strips_arguments(self):
        self.assertEqual(ss.shape("cd ~/x && grep -n 'a b' f.py | head -5"), "grep | head")
        self.assertEqual(ss.shape("git status --short; git log -3"), "git status | git log")

    def test_inline_body_and_fingerprint(self):
        body = ss.inline_body(SCRIPT)
        self.assertIn("x29", body)
        other = SCRIPT.replace("* 2", "* 3")
        self.assertEqual(ss.fingerprint(body), ss.fingerprint(ss.inline_body(other)))
        self.assertIsNone(ss.inline_body("ls -la"))

    def test_correction(self):
        self.assertTrue(ss.CORRECTION.search("no, don't use rm"))
        self.assertTrue(ss.CORRECTION.search("I said to use the script"))
        self.assertTrue(ss.CORRECTION.search("You've updated 1 piece, but omitted the others"))
        self.assertTrue(ss.CORRECTION.search("Your revision is inaccurate"))
        self.assertFalse(ss.CORRECTION.search("looks good, carry on"))


class Analyse(unittest.TestCase):
    def run_log(self, entries):
        fd, p = tempfile.mkstemp(suffix=".jsonl")
        with os.fdopen(fd, "w") as fh:
            fh.write("\n".join(json.dumps(e) for e in entries))
        self.addCleanup(os.remove, p)
        return ss.analyse(p)

    def test_signals(self):
        r = self.run_log(
            [
                {
                    "type": "attachment",
                    "attachment": {
                        "type": "instructions",
                        "files": [
                            {"path": "/p/CLAUDE.md", "type": "Project", "content": "x" * 400}
                        ],
                    },
                },
                user("do the thing"),
                asst(
                    "m1",
                    ("c1", "Bash", {"command": "grep -n foo a.py"}),
                    ("c2", "Bash", {"command": SCRIPT}),
                ),
                user(results=[("c1", "ok", False), ("c2", "Exit code 1\nboom", True)]),
                asst(
                    "m2",
                    ("c3", "Bash", {"command": "grep -n bar b.py"}),
                    (
                        "c4",
                        "Agent",
                        {"subagent_type": "Explore", "prompt": "p" * 80, "description": "look"},
                    ),
                ),
                user(results=[("c3", "ok", False), ("c4", "r" * 40, False)]),
                asst("m3", ("c5", "Bash", {"command": "grep -c baz c.py"})),
                {
                    "type": "attachment",
                    "attachment": {
                        "type": "hook_success",
                        "hookName": "PreToolUse:Bash",
                        "command": "guard.py",
                        "exitCode": 0,
                        "stdout": '{"permissionDecision": "deny"}',
                    },
                },
                user("no, stop using grep for that"),
            ]
        )
        self.assertEqual(r["turns"], 3)
        self.assertEqual(r["instructions"]["/p/CLAUDE.md"]["resent"], 300)
        self.assertEqual(r["shapes"]["grep"], 3)
        self.assertEqual(len(r["scripts"]), 1)
        self.assertEqual(sum(r["errors"].values()), 1)
        self.assertEqual(r["agents"][0]["type"], "Explore")
        self.assertEqual(r["agents"][0]["return_tokens"], 10)
        self.assertEqual(r["hooks"]["PreToolUse:Bash  guard.py"]["deny"], 1)
        self.assertEqual(len(r["messages"]), 1)
        self.assertTrue(r["messages"][0]["correction"])
        self.assertIn("Repeated command shapes", ss.render(r, 5))

    def test_timeline_window(self):
        fd, p = tempfile.mkstemp(suffix=".jsonl")
        with os.fdopen(fd, "w") as fh:
            fh.write(
                "\n".join(
                    json.dumps(e)
                    for e in [
                        user("start"),
                        asst("m1", ("c1", "Bash", {"command": "ls", "description": "List files"})),
                        user(results=[("c1", "Exit code 1", True)]),
                        asst("m2", ("c2", "Read", {"file_path": "/a"})),
                        user(results=[("c2", "ok", False)]),
                        user("no, wrong file"),
                    ]
                )
            )
        self.addCleanup(os.remove, p)
        full = ss.timeline(p)
        self.assertIn("OPENING", full)
        self.assertIn("FAILED Bash", full)
        win = ss.timeline(p, around=1).splitlines()
        self.assertEqual([line.split()[1] for line in win if line != "…"], ["call", "PERSON"])

    def test_hook_blocking_error_names_its_command(self):
        r = self.run_log(
            [
                {
                    "type": "attachment",
                    "attachment": {
                        "type": "hook_blocking_error",
                        "hookName": "PostToolUse:Edit",
                        "blockingError": {"blockingError": "[fmt.sh]: failed", "command": "fmt.sh"},
                    },
                }
            ]
        )
        self.assertEqual(r["hooks"]["PostToolUse:Edit  fmt.sh"]["errors"], 1)

    def test_error_kinds_match_transcript_cost(self):
        r = self.run_log(
            [
                asst(
                    "m1",
                    ("c1", "Bash", {"command": "ls .git/hooks/x"}),
                    ("c2", "Bash", {"command": "rm x"}),
                ),
                user(
                    results=[
                        ("c1", "Exit code 1\nls: .git/hooks/x: No such file", True),
                        ("c2", "PreToolUse:Bash hook error: [guard.py]: Blocked", True),
                    ]
                ),
            ]
        )
        kinds = sorted(k.split("  ")[0] for k in r["errors"])
        self.assertEqual(kinds, ["failed commands", "hook blocks"])

    def test_slash_command_with_arguments_is_the_opening(self):
        entries = [
            user("<command-name>/clear</command-name>\n<command-args></command-args>"),
            user(
                "<command-name>/plan</command-name>\n<command-args>Review the readme</command-args>"
            ),
            asst("m1"),
            user("/compact"),
            user("<command-name>/compact</command-name>\n<command-args></command-args>"),
            user("<bash-stdout>ok</bash-stdout><bash-stderr></bash-stderr>"),
            user("no, wrong file"),
        ]
        r = self.run_log(entries)
        self.assertEqual([m["text"] for m in r["messages"]], ["no, wrong file"])
        lines = ss.timeline(r["path"]).splitlines()
        self.assertIn(
            "OPENING        /plan Review the readme",
            [ln.split(None, 1)[1] for ln in lines if ln != "…"],
        )

    def test_synthetic_entries_are_not_turns(self):
        r = self.run_log(
            [
                user("go"),
                asst("m1"),
                {
                    "type": "assistant",
                    "message": {"id": "s1", "model": "<synthetic>", "content": []},
                },
                asst("m2"),
            ]
        )
        self.assertEqual(r["turns"], 2)


class Prompts(unittest.TestCase):
    def session(self):
        import shutil

        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        p = os.path.join(d, "s.jsonl")

        def model(e, m):
            return {
                **e,
                "message": {
                    **e["message"],
                    "model": m,
                    "usage": {
                        "input_tokens": 10,
                        "cache_read_input_tokens": 90,
                        "output_tokens": 5,
                    },
                },
            }

        entries = [
            user("Write the plan", cwd="/proj"),
            model(
                asst(
                    "m1",
                    ("c1", "Write", {"file_path": "/proj/plan.md", "content": "x"}),
                    (
                        "c2",
                        "Agent",
                        {"description": "look", "prompt": "Find the tests", "model": "haiku"},
                    ),
                ),
                "claude-opus-5-5",
            ),
            model(asst("m1"), "claude-opus-5-5"),  # the same API turn, a second content record
            user(results=[("c1", "ok", False), ("c2", "boom", True)]),
            user("no, put the dates in the plan too"),
            model(asst("m2", ("c3", "Edit", {"file_path": "/proj/plan.md"})), "claude-opus-5-5"),
            user("[Request interrupted by user]"),
            user("looks good"),
        ]
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("\n".join(json.dumps(e) for e in entries))
        sub = os.path.join(d, "s", "subagents")
        os.makedirs(sub)
        with open(os.path.join(sub, "agent-a1.jsonl"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps(model(asst("x1"), "claude-haiku-5-5-20261007")) + "\n")
        return d, p, os.path.join(sub, "agent-a1.jsonl")

    def test_prompts_spans_and_feedback(self):
        _, p, _ = self.session()
        ps, ds, cwd = ss.prompts(p)
        self.assertEqual(cwd, "/proj")
        self.assertEqual([x["n"] for x in ps], [1, 2, 3])
        first, second = ps[0], ps[1]
        self.assertEqual(
            (first["turns"], first["calls"], first["tokens"], first["failures"]), (1, 2, 105, 1)
        )
        self.assertEqual(first["files"], ["/proj/plan.md"])
        self.assertTrue(first["next_correction"])
        self.assertTrue(second["correction"] and second["interrupted"])
        self.assertFalse(second["next_correction"])
        self.assertEqual(ds[0]["prompt"], "Find the tests")
        self.assertEqual(ds[0]["from"], 1)

    def test_model_reference_files(self):
        self.assertEqual(
            ss.model_reference("claude-opus-5-5"), "references/prompting/models/opus-5-5.md"
        )
        self.assertEqual(
            ss.model_reference("claude-haiku-5-5-20261007"),
            "references/prompting/models/haiku-5-5.md",
        )
        self.assertEqual(
            ss.model_reference("claude-mythos-5-2"), "references/prompting/models/fable-5-2.md"
        )
        self.assertIsNone(ss.model_reference("claude-opus-5"))
        self.assertIsNone(ss.model_reference("gpt-x"))

    def test_render_names_models_references_and_shared_files(self):
        _, p, sub = self.session()
        md = ss.render_prompts(p, [sub], 2000)
        self.assertIn("claude-opus-5-5 (main conversation, 2 API turns)", md)
        self.assertIn("claude-haiku-5-5-20261007 (1 subagent)", md)
        self.assertIn(
            "references/prompting/general.md, references/prompting/models/haiku-5-5.md, "
            "references/prompting/models/opus-5-5.md",
            md,
        )
        self.assertIn("- `plan.md`: P1, P2", md)
        self.assertIn("### D1 — look (general-purpose, model haiku, from P1)", md)


class Cli(unittest.TestCase):
    def run_script(self, *args):
        import subprocess

        return subprocess.run(
            [sys.executable, os.path.join(os.path.dirname(HERE), "session_signals.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def session(self):
        import shutil

        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        p = os.path.join(d, "abc.jsonl")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(
                "\n".join(
                    json.dumps(e) for e in [user("start"), asst("m1"), user("no, wrong file")]
                )
            )
        return d, p

    def test_report_and_json_go_beside_the_session_by_default(self):
        d, p = self.session()
        res = self.run_script(p)
        self.assertEqual(res.returncode, 0, res.stderr)
        md, js = os.path.join(d, "abc-signals.md"), os.path.join(d, "abc-signals.json")
        self.assertEqual(res.stdout.split(), ["wrote", md, "wrote", js])
        self.assertTrue(os.path.isfile(md) and os.path.isfile(js))

    def test_timeline_goes_to_its_own_file_or_stdout(self):
        d, p = self.session()
        out = os.path.join(d, "elsewhere")
        res = self.run_script(p, "--timeline", "--around", "2", "--out", out)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.split(), ["wrote", os.path.join(out, "abc-timeline.md")])
        self.assertEqual(sorted(os.listdir(d)), ["abc.jsonl", "elsewhere"])
        res = self.run_script(p, "--timeline", "--out", "-")
        self.assertIn("PERSON", res.stdout)
        self.assertNotIn("wrote", res.stdout)

    def test_prompts_goes_to_its_own_file(self):
        d, p = self.session()
        res = self.run_script(p, "--prompts")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.split(), ["wrote", os.path.join(d, "abc-prompts.md")])
        with open(os.path.join(d, "abc-prompts.md"), encoding="utf-8") as fh:
            self.assertIn("### P2", fh.read())
        self.assertNotEqual(self.run_script(p, "--prompts", "--timeline").returncode, 0)

    def test_missing_file_is_an_error_not_a_traceback(self):
        import subprocess

        res = subprocess.run(
            [
                sys.executable,
                os.path.join(os.path.dirname(HERE), "session_signals.py"),
                "/nonexistent/session.jsonl",
            ],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("/nonexistent/session.jsonl", res.stderr)
        self.assertNotIn("Traceback", res.stderr)


if __name__ == "__main__":
    unittest.main()
