"""Tests for read_check.py.

python3 -m unittest discover -s scripts/tests     (from the skill folder)
"""

from __future__ import annotations

import contextlib
import csv
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import read_check  # noqa: E402


def quiet(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(argv)
    return code, out.getvalue(), err.getvalue()


class ReadCheckCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cov = self.tmp / "coverage.json"
        self.cov.write_text(
            json.dumps(
                {
                    "items": {
                        "i-1": {"path": "a.md", "root": "material"},
                        "i-2": {"path": "b/c.md", "root": "docs"},
                    }
                }
            )
        )
        self.sheet = self.tmp / "content-inventory.csv"

    def write(self, rows, header=("id", "holds", "content_group", "audit", "terms")):
        with self.sheet.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    def run_check(self):
        return quiet(read_check.main, [str(self.cov), str(self.sheet)])

    def test_all_read_and_grouped(self):
        self.write([["i-1", "Notes on X", "g1", "", "x"], ["i-2", "A chart of Y", "g2", "", "y"]])
        code, out, _ = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertIn("2 of 2 items recorded as read", out)
        self.assertIn("2 of 2 items given a content group", out)

    def test_missing_row(self):
        self.write([["i-1", "Notes on X", "g1", "", "x"]])
        code, out, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("not read  i-2", out)
        self.assertNotIn("b/c.md", out)

    def test_empty_holds(self):
        self.write([["i-1", "Notes on X", "g1", "", "x"], ["i-2", "  ", "g2", "", "y"]])
        code, out, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("not read  i-2", out)

    def test_empty_content_group(self):
        self.write([["i-1", "Notes on X", "g1", "", "x"], ["i-2", "A chart of Y", " ", "", "y"]])
        code, out, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("no group  i-2", out)

    def test_row_for_excluded_item_is_allowed(self):
        cov = json.loads(self.cov.read_text())
        cov["excluded"] = {"i-9": {"path": "x.pdf"}}
        self.cov.write_text(json.dumps(cov))
        self.write(
            [
                ["i-1", "Notes", "g", "", ""],
                ["i-2", "Chart", "g", "", ""],
                ["i-9", "Excluded", "", "", ""],
            ]
        )
        code, out, _ = self.run_check()
        self.assertEqual(code, 0, out)

    def test_unknown_id(self):
        self.write(
            [
                ["i-1", "Notes", "g", "", ""],
                ["i-2", "Chart", "g", "", ""],
                ["i-9", "?", "g", "", ""],
            ]
        )
        code, out, _ = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("unknown   i-9", out)

    def lock_run(self, *extra):
        return quiet(read_check.main, [str(self.cov), str(self.sheet), *extra])

    def test_lock_passes_when_nothing_changed(self):
        groups = self.tmp / "content-groups.md"
        groups.write_text("# Groups\n")
        lock = self.tmp / "locks" / "A.json"
        self.write([["i-1", "Notes", "g1", "", ""], ["i-2", "Chart", "g2", "", ""]])
        code, out, _ = self.lock_run("--groups", str(groups), "--save-lock", str(lock))
        self.assertEqual(code, 0, out)
        code, out, _ = self.lock_run("--groups", str(groups), "--lock", str(lock))
        self.assertEqual(code, 0, out)
        self.assertIn("0 content groups changed", out)

    def test_lock_catches_a_changed_group(self):
        lock = self.tmp / "lock.json"
        self.write([["i-1", "Notes", "g1", "", ""], ["i-2", "Chart", "g2", "", ""]])
        self.lock_run("--save-lock", str(lock))
        self.write([["i-1", "Notes", "g1", "", "tag-x"], ["i-2", "Chart", "g1", "", ""]])
        code, out, _ = self.lock_run("--lock", str(lock))
        self.assertEqual(code, 1)
        self.assertIn("changed   i-2  'g2' -> 'g1'", out)
        self.assertNotIn("changed   i-1", out)  # other columns may change

    def test_lock_catches_a_changed_groups_file(self):
        groups = self.tmp / "content-groups.md"
        groups.write_text("# Groups\n")
        lock = self.tmp / "lock.json"
        self.write([["i-1", "Notes", "g1", "", ""], ["i-2", "Chart", "g2", "", ""]])
        self.lock_run("--groups", str(groups), "--save-lock", str(lock))
        groups.write_text("# Groups, revised after seeing the tags\n")
        code, out, _ = self.lock_run("--groups", str(groups), "--lock", str(lock))
        self.assertEqual(code, 1)
        self.assertIn("content-groups.md since the lock", out)

    def test_no_lock_saved_when_check_fails(self):
        lock = self.tmp / "lock.json"
        self.write([["i-1", "Notes", "g1", "", ""]])
        code, _, _ = self.lock_run("--save-lock", str(lock))
        self.assertEqual(code, 1)
        self.assertFalse(lock.exists())

    def test_missing_columns_is_usage_error(self):
        self.write([["i-1", "Notes"]], header=("id", "holds"))
        code, _, _ = self.run_check()
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
