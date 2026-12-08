"""Tests for inventory.py.

python3 -m unittest discover -s scripts/tests     (from the skill folder)
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import inventory  # noqa: E402


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = inventory.main(argv)
    return code, out.getvalue(), err.getvalue()


class InventoryCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "material"
        (self.root / "notes").mkdir(parents=True)
        (self.root / ".git").mkdir()
        (self.root / ".git" / "config").write_text("x")
        (self.root / "notes" / "a.md").write_text("# A\n")
        (self.root / "notes" / "b.md").write_text("# A\n")  # duplicate of a.md
        (self.root / "report.pdf").write_bytes(b"%PDF")
        (self.root / "photo.JPG").write_bytes(b"\xff\xd8")
        (self.root / "misc.xyz").write_text("?")
        (self.root / ".DS_Store").write_text("")
        os.symlink(self.root / "notes" / "a.md", self.root / "link.md")
        self.out = self.tmp / "work" / "inventory.json"

    def inventory(self) -> dict:
        code, _, err = run([str(self.root), "--out", str(self.out)])
        self.assertEqual(code, 0, err)
        return json.loads(self.out.read_text())

    def test_records_and_kinds(self):
        inv = self.inventory()
        kinds = {r["path"]: r["kind"] for r in inv["items"]}
        self.assertEqual(
            kinds,
            {
                "misc.xyz": "other",
                "notes/a.md": "markdown",
                "notes/b.md": "markdown",
                "photo.JPG": "image",
                "report.pdf": "document",
            },
        )
        for r in inv["items"]:
            self.assertRegex(r["id"], r"^i-[0-9a-f]{10}$")
            self.assertEqual(set(r), {"id", "path", "kind", "ext", "bytes", "modified", "sha256"})

    def test_design_and_font_kinds(self):
        (self.root / "mock.PSD").write_bytes(b"8BPS")
        (self.root / "flow.sketch").write_bytes(b"PK")
        (self.root / "face.ttf").write_bytes(b"\x00\x01")
        kinds = {r["path"]: r["kind"] for r in self.inventory()["items"]}
        self.assertEqual(kinds["mock.PSD"], "design")
        self.assertEqual(kinds["flow.sketch"], "design")
        self.assertEqual(kinds["face.ttf"], "font")

    def test_summary_counts(self):
        s = self.inventory()["summary"]
        self.assertEqual(s["items"], 5)
        self.assertEqual(s["by_kind"], {"document": 1, "image": 1, "markdown": 2, "other": 1})
        self.assertEqual(s["by_top_folder"], {".": 3, "notes": 2})
        self.assertEqual((s["duplicate_groups"], s["duplicate_items"]), (1, 2))
        self.assertEqual(s["skipped"], {"hidden": 2, "symlinks": 1})

    def test_ids_stable_across_runs_and_additions(self):
        first = {r["path"]: r["id"] for r in self.inventory()["items"]}
        (self.root / "notes" / "c.md").write_text("new")
        second = {r["path"]: r["id"] for r in self.inventory()["items"]}
        for path, id_ in first.items():
            self.assertEqual(second[path], id_)
        self.assertIn("notes/c.md", second)

    def test_output_is_deterministic(self):
        self.inventory()
        a = self.out.read_bytes()
        self.inventory()
        self.assertEqual(a, self.out.read_bytes())

    @unittest.skipIf(os.geteuid() == 0, "root can read anything")
    def test_unreadable_file_is_listed_not_dropped(self):
        locked = self.root / "locked.md"
        locked.write_text("secret")
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o644)
        inv = self.inventory()
        self.assertEqual([u["path"] for u in inv["unreadable"]], ["locked.md"])
        self.assertEqual(inv["summary"]["unreadable"], 1)

    def test_blind_copy_has_no_paths(self):
        blind = self.tmp / "work" / "inventory-blind.json"
        code, _, err = run([str(self.root), "--out", str(self.out), "--blind-out", str(blind)])
        self.assertEqual(code, 0, err)
        full = json.loads(self.out.read_text())
        text = blind.read_text()
        for r in full["items"]:
            self.assertNotIn(r["path"], text)
        self.assertNotIn(str(self.root), text)
        self.assertNotIn("by_top_folder", text)
        ids = [r["id"] for r in json.loads(text)["items"]]
        self.assertEqual(ids, [r["id"] for r in full["items"]])

    def test_refuses_blind_output_inside_folder(self):
        code, _, err = run(
            [str(self.root), "--out", str(self.out), "--blind-out", str(self.root / "b.json")]
        )
        self.assertEqual(code, 2)
        self.assertIn("outside", err)

    def test_refuses_output_inside_folder(self):
        code, _, err = run([str(self.root), "--out", str(self.root / "inventory.json")])
        self.assertEqual(code, 2)
        self.assertIn("outside", err)
        self.assertFalse((self.root / "inventory.json").exists())

    def test_folder_is_not_modified(self):
        before = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*"))
        self.inventory()
        after = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*"))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
