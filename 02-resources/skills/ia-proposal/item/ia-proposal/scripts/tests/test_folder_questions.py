"""Tests for folder_questions.py.

python3 -m unittest discover -s scripts/tests     (from the skill folder)
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import folder_questions  # noqa: E402


def section(text: str, title: str) -> str:
    return text.split(f"## {title}\n", 1)[1].split("\n## ", 1)[0]


class FolderQuestionsCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        items = []

        def add(path: str, content: str) -> None:
            items.append({"path": path, "sha256": content})

        for i in range(6):
            add(f"01 - Safety Team/Incident/{i}.png", f"h{i}")
            add(f"Old Layout/05 - Systems Team/Incident/{i}.png", f"h{i}")
            add(f"01 - Safety Team/v{i % 2 + 1} Mocks/{i}.png", f"m{i}")
            add(f"Old Layout/05 - Systems Team/v{i % 2 + 1} Mocks/{i}.png", f"m{i}")
        for i in range(20):
            add(f"Old Layout/06 - Other Team/{i}.png", f"o{i}")
        add("01 - Safety Team/Thumbnails/a.png", "t1")
        add("01 - Safety Team/Thumbnmails/b.png", "t2")
        add("## - Project/a.png", "p1")
        add("01 - Safety Team/04 - High Fidelity/a.png", "f1")
        self.inv = self.tmp / "inventory.json"
        self.inv.write_text(json.dumps({"items": items}))

    def run_script(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = folder_questions.main([str(self.inv), *args])
        return code, out.getvalue()

    def test_layouts_that_share_content(self):
        _, text = self.run_script()
        self.assertIn(
            "`01 - Safety Team` and `Old Layout`: 12 shared contents",
            section(text, "Layouts that share content"),
        )

    def test_renamed_folder_reported_once_at_the_top(self):
        rows = section(self.run_script()[1], "Same content under different names")
        self.assertIn("`01 - Safety Team` and `Old Layout/05 - Systems Team`", rows)
        self.assertNotIn("Incident", rows)

    def test_numbering_and_versions_are_not_renames(self):
        rows = section(self.run_script()[1], "Near-identical names")
        self.assertIn("`Thumbnails` and `Thumbnmails`", rows)
        self.assertNotIn("Mocks", rows)

    def test_names_that_say_nothing(self):
        rows = section(self.run_script()[1], "Names that say nothing")
        self.assertIn("`## - Project`: 1 files", rows)
        self.assertNotIn("Safety", rows)

    def test_term_folders_only_with_a_term(self):
        _, text = self.run_script()
        self.assertNotIn("Folders named with a term", text)
        _, text = self.run_script("--term", "fidelity")
        self.assertIn(
            "- fidelity: `01 - Safety Team/04 - High Fidelity`: 1 files",
            section(text, "Folders named with a term"),
        )

    def test_missing_inventory(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(folder_questions.main([str(self.tmp / "none.json")]), 2)


if __name__ == "__main__":
    unittest.main()
