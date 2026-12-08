"""Tests for capture_item.py."""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import capture_item as ci  # noqa: E402

ITEM = ci.Item(
    {
        "name": "demo",
        "terms": ["demo-skill"],
        "paths": ["*/templates/demo/*"],
        "exclude": ["*/archive/*"],
    }
)


def line(**kw):
    return json.dumps(kw) + "\n"


class ShellActions(unittest.TestCase):
    def test_parses_removals_moves_copies_and_writes(self):
        acts = ci.shell_actions(
            "trash a.md b.md && mv -f old.md new.md; cp -R src dst | tee log.txt > out.txt"
        )
        self.assertIn(("delete", "a.md", True), acts)
        self.assertIn(("delete", "b.md", True), acts)
        self.assertIn(("move-from", "old.md", True), acts)
        self.assertIn(("move-to", "new.md", True), acts)
        self.assertIn(("copy-to", "dst", True), acts)
        self.assertIn(("modify", "log.txt", True), acts)
        self.assertIn(("modify", "out.txt", True), acts)

    def test_variables_and_sed_are_uncertain(self):
        self.assertIn(("delete", "$DIR/x", False), ci.shell_actions("rm $DIR/x"))
        self.assertIn(("modify", "f.md", False), ci.shell_actions("sed -i '' 's/a/b/' f.md"))

    def test_git_mv(self):
        self.assertIn(("move-to", "b", True), ci.shell_actions("git mv a b"))


class ShellUseOrWrite(unittest.TestCase):
    def test_running_the_item_is_use_and_editing_through_code_is_a_possible_write(self):
        self.assertIsNone(
            ci.WRITES_RE.search("python3 ~/skills/demo-skill/scripts/run.py --top 10")
        )
        self.assertIsNone(
            ci.WRITES_RE.search("python3 demo-skill/run.py 2>&1 | tail; ls demo-skill 2>/dev/null")
        )
        self.assertEqual(ci.shell_actions("grep x demo-skill/a 2>/dev/null >&2"), [])
        self.assertIsNotNone(
            ci.WRITES_RE.search("python3 -c \"open('demo-skill/x.md','w').write(s)\"")
        )
        self.assertIsNotNone(ci.WRITES_RE.search("perl -pi -e 's/a/b/' demo-skill/x.md"))


class TsvRows(unittest.TestCase):
    def test_multiline_command_stays_on_one_row(self):
        self.assertEqual(
            ci.row("s", "python3 - <<EOF\nimport re\tx\nEOF", 3),
            "s\tpython3 - <<EOF import re x EOF\t3\n",
        )


class ItemMatching(unittest.TestCase):
    def test_owns_by_pattern_and_term_but_not_excluded(self):
        self.assertTrue(ITEM.owns("/x/templates/demo/a.md"))
        self.assertTrue(ITEM.owns("/x/skills/demo-skill/SKILL.md"))
        self.assertFalse(ITEM.owns("/x/archive/demo-skill/SKILL.md"))
        self.assertFalse(ITEM.owns("/x/other.md"))


class Capture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def session(self, folder, stem, lines):
        os.makedirs(os.path.join(self.root, folder))
        with open(os.path.join(self.root, folder, stem + ".jsonl"), "w") as f:
            f.writelines(lines)

    def edit(self, n, path, original, new, cwd="/w"):
        return [
            line(
                type="assistant",
                sessionId="s",
                cwd=cwd,
                timestamp=f"2026-11-01T10:0{n}:00Z",
                message={
                    "content": [
                        {
                            "type": "tool_use",
                            "id": f"t{n}",
                            "name": "Edit",
                            "input": {"file_path": path, "old_string": "a", "new_string": new},
                        }
                    ]
                },
            ),
            line(
                type="user",
                sessionId="s",
                timestamp=f"2026-11-01T10:0{n}:01Z",
                toolUseResult={"filePath": path, "originalFile": original, "structuredPatch": []},
                message={"content": [{"type": "tool_result", "tool_use_id": f"t{n}"}]},
            ),
        ]

    def test_name_becomes_a_spec_that_later_runs_reuse(self):
        spec = ci.spec_for(os.path.join(self.root, "items"), "Agent Task Log")
        self.assertEqual(
            spec,
            {"name": "agent-task-log", "terms": ["Agent Task Log"], "paths": [], "exclude": []},
        )
        path = os.path.join(self.root, "items", "agent-task-log", "item.json")
        with open(path, "w") as f:
            json.dump({**spec, "paths": ["*/hooks/*task*"]}, f)
        self.assertEqual(
            ci.spec_for(os.path.join(self.root, "items"), "Agent Task Log")["paths"],
            ["*/hooks/*task*"],
        )

    def test_capture_relations_candidates_and_flags(self):
        self.session(
            "one",
            "one",
            self.edit(1, "/x/templates/demo/a.md", "uses helper.md", "b")
            + self.edit(2, "/x/settings.json", "{}", '"demo-skill"'),
        )
        self.session(
            "two",
            "two",
            [
                line(
                    type="user",
                    sessionId="s2",
                    timestamp="2026-11-02T10:00:00Z",
                    message={"content": "what does demo-skill do?"},
                )
            ],
        )
        self.session(
            "three",
            "three",
            [
                line(
                    type="assistant",
                    sessionId="s3",
                    cwd="/x/templates/demo",
                    timestamp="2026-11-03T10:00:00Z",
                    message={
                        "content": [
                            {
                                "type": "tool_use",
                                "id": "b1",
                                "name": "Bash",
                                "input": {"command": "trash a.md b.md"},
                            }
                        ]
                    },
                )
            ],
        )
        self.session(
            "four", "four", [line(type="user", sessionId="s4", message={"content": "unrelated"})]
        )
        sessions, events, contents, ag = ci.capture(self.root, ITEM)
        self.assertEqual(
            {k: ci.relation(v) for k, v in sessions.items()},
            {"one": "changed", "two": "mentioned", "three": "changed"},
        )
        cands = ci.candidates(sessions, contents, ITEM)
        self.assertEqual(cands[0][2], "/x/settings.json")
        self.assertIn("its content names a term", cands[0][3])
        with mock.patch.object(ci.subprocess, "run"):
            out = ci.write_outputs(
                self.root, os.path.join(self.root, "items"), ITEM, sessions, events, cands, ag
            )
        self.assertEqual(sorted(os.listdir(os.path.join(out, "sessions"))), ["one", "three", "two"])
        with open(os.path.join(out, "flags.tsv"), encoding="utf-8") as f:
            flags = f.read()
        self.assertIn("/x/templates/demo/b.md\tremoved; no logged content", flags)
        self.assertNotIn("/x/templates/demo/a.md", flags)  # its content is in session one's log
        kept, kept_events = ci.keep_changed(sessions, events)
        self.assertEqual(sorted(kept), ["one", "three"])
        self.assertEqual({e["session"] for e in kept_events}, {"one", "three"})


if __name__ == "__main__":
    unittest.main()
