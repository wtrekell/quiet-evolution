#!/usr/bin/env python3
"""input_inventory.py sizes a folder of inputs, and refuses one that isn't there.

Run from the skill directory: python3 -m unittest discover -s scripts/tests
"""

import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "input_inventory.py"
)


def run(*args):
    return subprocess.run(
        [sys.executable, SCRIPT, *args], capture_output=True, text=True, encoding="utf-8"
    )


class Cli(unittest.TestCase):
    def test_missing_dir_is_an_error(self):
        res = run("/nonexistent/inputs")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("/nonexistent/inputs", res.stderr)
        self.assertNotIn("Traceback", res.stderr)

    def test_counts_files_and_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("a.md", "b.md"):
                with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
                    fh.write("same text, café\n" * 20)
            res = run(d, "--out", "-")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("| text | 2 |", res.stdout)
        self.assertIn("byte-identical duplicates: 1 files in 1 groups", res.stdout)

    def test_report_goes_in_the_folder_and_is_not_counted(self):
        with tempfile.TemporaryDirectory() as parent:
            d = os.path.join(parent, "inputs")
            os.mkdir(d)
            with open(os.path.join(d, "a.md"), "w", encoding="utf-8") as fh:
                fh.write("text\n" * 20)
            first, second = run(d), run(d)
            report = os.path.join(d, "inputs-inventory.md")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(first.stdout.split(), ["wrote", report])
            with open(report, encoding="utf-8") as fh:
                text = fh.read()
            self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("| text | 1 |", text)


if __name__ == "__main__":
    unittest.main()
