"""Tests for coverage.py.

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

import coverage  # noqa: E402
import inventory  # noqa: E402


def quiet(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(argv)
    return code, out.getvalue(), err.getvalue()


def described(source: str, body: str = "A description of the item.\n") -> str:
    return f"---\nsource: {source}\ncreated: 2026-11-08T00:00:00\n---\n\n{body}"


class CoverageCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "material"
        for rel, data in {
            "notes.md": b"# Notes\n",
            "data.json": b"{}\n",
            "MyReport.pdf": b"%PDF",
            "photos/ab12.png": b"\x89PNG",
            "photos/old/ab12.png": b"\x89PNG old",
            "book.xlsx": b"PK",
        }.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        self.work = self.tmp / "work"
        self.inv = self.work / "inventory.json"
        code, _, err = quiet(inventory.main, [str(self.root), "--out", str(self.inv)])
        self.assertEqual(code, 0, err)
        self.docs = self.work / "documented"
        self.docs.mkdir()
        self.out = self.work / "coverage.json"
        self.ids = {r["path"]: r["id"] for r in json.loads(self.inv.read_text())["items"]}

    def doc(self, rel: str, text: str):
        p = self.docs / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def run_check(self):
        code, out, _ = quiet(
            coverage.main, [str(self.inv), "--docs", str(self.docs), "--out", str(self.out)]
        )
        return code, out, json.loads(self.out.read_text()) if self.out.exists() else None

    def cover_all(self):
        self.doc("251108-my-report/251108-my-report.md", described("MyReport.pdf"))
        self.doc("photos/251108-ab12/251108-ab12.md", described("ab12.png"))
        self.doc("photos/old/251108-ab12/251108-ab12.md", described('"ab12.png"'))
        self.doc("book.md", described("book.xlsx"))
        self.doc("251108-data/251108-data.md", described("data.json"))

    def test_all_covered_by_source(self):
        self.cover_all()
        code, out, cov = self.run_check()
        self.assertEqual(code, 0, out)
        self.assertEqual(cov["missing"], [])
        self.assertEqual(cov["items"][self.ids["notes.md"]]["root"], "material")
        self.assertEqual(
            cov["items"][self.ids["MyReport.pdf"]]["path"],
            "251108-my-report/251108-my-report.md",
        )
        self.assertIn("6 of 6 items", out)

    def test_excluded_items_need_no_markdown_version(self):
        self.cover_all()
        shutil.rmtree(self.docs / "251108-my-report")
        ex = self.work / "excluded.txt"
        ex.write_text("# the person excluded reports\n\n*.pdf\n")
        code, out, _ = quiet(
            coverage.main,
            [str(self.inv), "--docs", str(self.docs), "--out", str(self.out), "--exclude", str(ex)],
        )
        cov = json.loads(self.out.read_text())
        self.assertEqual(code, 0, out)
        self.assertEqual(list(cov["excluded"]), [self.ids["MyReport.pdf"]])
        self.assertNotIn(self.ids["MyReport.pdf"], cov["items"])
        self.assertIn("5 of 5 items can be read as markdown, 1 excluded", out)

    def test_excluded_unreadable_item_does_not_block(self):
        self.cover_all()
        inv = json.loads(self.inv.read_text())
        inv["unreadable"] = [
            {"id": "i-locked", "path": "locked/secret.pdf", "error": "Permission denied"}
        ]
        self.inv.write_text(json.dumps(inv))
        ex = self.work / "excluded.txt"
        ex.write_text("locked/*\n")
        code, out, _ = quiet(
            coverage.main,
            [str(self.inv), "--docs", str(self.docs), "--out", str(self.out), "--exclude", str(ex)],
        )
        cov = json.loads(self.out.read_text())
        self.assertEqual(code, 0, out)
        self.assertEqual(cov["unreadable"], [])
        self.assertIn("i-locked", cov["excluded"])
        self.assertIn("6 of 6 items can be read as markdown, 1 excluded", out)

    def test_missing_exclude_file_is_usage_error(self):
        code, _, _ = quiet(
            coverage.main,
            [
                str(self.inv),
                "--docs",
                str(self.docs),
                "--out",
                str(self.out),
                "--exclude",
                str(self.work / "nope.txt"),
            ],
        )
        self.assertEqual(code, 2)

    def test_text_data_needs_a_markdown_version(self):
        self.cover_all()
        shutil.rmtree(self.docs / "251108-data")
        code, out, cov = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(cov["missing"], [self.ids["data.json"]])
        self.assertIn("no markdown version", out)

    def test_plain_text_version_does_not_count(self):
        self.cover_all()
        (self.docs / "book.md").unlink()
        self.doc("book.txt", described("book.xlsx"))
        code, _, cov = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(cov["missing"], [self.ids["book.xlsx"]])

    def test_same_name_in_two_folders_needs_two_text_versions(self):
        self.cover_all()
        shutil.rmtree(self.docs / "photos" / "old")
        code, _, cov = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(cov["missing"], [self.ids["photos/old/ab12.png"]])
        self.assertEqual(
            cov["items"][self.ids["photos/ab12.png"]]["path"],
            "photos/251108-ab12/251108-ab12.md",
        )

    def test_text_version_in_a_material_subfolder_does_not_cover_the_parent(self):
        self.cover_all()
        shutil.rmtree(self.docs / "photos" / "251108-ab12")
        self.doc("photos/old/other.md", described("ab12.png"))
        code, _, cov = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(cov["missing"], [self.ids["photos/ab12.png"]])

    def test_longer_source_name_does_not_match(self):
        self.cover_all()
        shutil.rmtree(self.docs / "251108-my-report")
        self.doc("251108-annual-myreport/x.md", described("AnnualMyReport.pdf"))
        code, _, cov = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(cov["missing"], [self.ids["MyReport.pdf"]])

    def test_image_links_only_do_not_count(self):
        self.cover_all()
        self.doc(
            "photos/251108-ab12/251108-ab12.md",
            described("ab12.png", "![](img/ab12.png)\n\n"),
        )
        code, _, cov = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(cov["missing"], [self.ids["photos/ab12.png"]])

    def test_description_beside_an_image_link_counts(self):
        self.cover_all()
        self.doc(
            "photos/251108-ab12/251108-ab12.md",
            described("ab12.png", "![A chart](img/ab12.png)\n\nThe chart shows two lines.\n"),
        )
        code, out, _ = self.run_check()
        self.assertEqual(code, 0, out)

    def test_missing_source_field_does_not_count(self):
        self.cover_all()
        self.doc("book.md", "---\ncreated: 2026-11-08T00:00:00\n---\n\nRows of figures.\n")
        code, _, cov = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(cov["missing"], [self.ids["book.xlsx"]])

    def test_no_frontmatter_does_not_count(self):
        self.cover_all()
        self.doc("book.md", "Rows of figures.\n")
        code, _, cov = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(cov["missing"], [self.ids["book.xlsx"]])

    def test_missing_docs_folder_is_usage_error(self):
        shutil.rmtree(self.docs)
        code, _, _ = quiet(
            coverage.main, [str(self.inv), "--docs", str(self.docs), "--out", str(self.out)]
        )
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
