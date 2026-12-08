"""Tests for reading_view.py.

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

import reading_view  # noqa: E402

IMAGE_MD = """---
source: ab12.png
model: some-model
original-bytes: 1234
created: 2026-11-08T08:00:00
---

![A whiteboard roadmap with three quarterly columns.](img/ab12.png)

## Long description

A whiteboard lists information architecture work, usability launches and team membership.

## Text in the image

```text
information architecture
inteemation architecture
Team membership
Resource ownership review
ok
```
"""

ENTRY_1 = """---
source: Journal.json
entry_created: "2019-04-15T06:05:27Z"
tags: ["career"]
pinned: false
---

# Roadmap planning

We planned the roadmap. [Photo ab12.png](../photos/251108-ab12/251108-ab12.md)
"""

ENTRY_2 = """---
source: Journal.json
entry_created: "2020-01-01T00:00:00Z"
tags: []
---

# Second entry

Nothing attached. See [the docs](https://example.com/docs).
"""


def quiet(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(argv)
    return code, out.getvalue(), err.getvalue()


class ReadingViewCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.material = self.tmp / "material"
        (self.material / "notes").mkdir(parents=True)
        (self.material / "notes" / "readme.md").write_text("# Readme\n\nPlain markdown item.\n")
        self.docs = self.tmp / "documented"
        files = {
            "photos/251108-ab12/251108-ab12.md": IMAGE_MD,
            "251108-Journal/2019-04-15-A.md": ENTRY_1,
            "251108-Journal/2020-01-01-B.md": ENTRY_2,
        }
        for rel, text in files.items():
            p = self.docs / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        items = [
            {"id": "i-journal", "path": "Journal.json"},
            {"id": "i-readme", "path": "notes/readme.md"},
            {"id": "i-pdf", "path": "pdfs/x.pdf"},
            {"id": "i-photo", "path": "photos/ab12.png"},
        ]
        self.inv = self.tmp / "inventory.json"
        self.inv.write_text(json.dumps({"items": items}))
        self.cov = self.tmp / "coverage.json"
        self.coverage = {
            "material": str(self.material),
            "docs": str(self.docs),
            "items": {
                "i-journal": {
                    "path": "251108-Journal/2019-04-15-A.md",
                    "root": "docs",
                    "all": ["251108-Journal/2020-01-01-B.md", "251108-Journal/2019-04-15-A.md"],
                },
                "i-readme": {"path": "notes/readme.md", "root": "material"},
                "i-photo": {"path": "photos/251108-ab12/251108-ab12.md", "root": "docs"},
            },
            "missing": [],
            "excluded": {"i-pdf": {"path": "pdfs/x.pdf"}},
        }
        self.cov.write_text(json.dumps(self.coverage))
        self.out = self.tmp / "reading"

    def run_view(self, *extra):
        self.meta = self.tmp / "metadata.tsv"
        argv = [
            str(self.inv),
            str(self.cov),
            "--out",
            str(self.out),
            "--meta-out",
            str(self.meta),
            "--keep-fields",
            "tags,entry_created",
            *extra,
        ]
        return quiet(reading_view.main, argv)

    def view(self) -> str:
        return "\n".join(p.read_text() for p in sorted(self.out.glob("batch-*.md")))

    def dropped(self) -> list[dict]:
        with (self.out / "dropped-ocr.tsv").open() as f:
            return list(csv.DictReader(f, delimiter="\t"))

    def test_keeps_only_named_fields(self):
        code, _out, err = self.run_view()
        self.assertEqual(code, 0, err)
        v = self.view()
        self.assertIn('entry_created: "2019-04-15T06:05:27Z"', v)
        self.assertIn('tags: ["career"]', v)
        self.assertNotIn("tags: []", v)
        for noise in ("original-bytes", "model:", "source:", "pinned", "2026-11-08"):
            self.assertNotIn(noise, v)

    def test_image_link_keeps_alt_text_only(self):
        self.run_view()
        v = self.view()
        self.assertIn("[image: A whiteboard roadmap with three quarterly columns.]", v)
        self.assertNotIn("img/ab12.png", v)

    def test_link_to_another_item_names_its_id(self):
        self.run_view()
        v = self.view()
        self.assertIn("[Photo ab12.png → i-photo]", v)
        self.assertIn("[the docs](https://example.com/docs)", v)

    def test_ocr_keeps_only_new_lines(self):
        self.run_view()
        v = self.view()
        self.assertIn("> Resource ownership review", v)
        dropped = {r["line"]: r["score"] for r in self.dropped()}
        self.assertIn("information architecture", dropped)
        self.assertIn("inteemation architecture", dropped)  # misspelled by OCR, still matched
        self.assertIn("Team membership", dropped)
        self.assertEqual(dropped["ok"], "short")
        self.assertNotIn("Resource ownership review", dropped)

    def test_linking_entry_counts_as_context(self):
        self.coverage["items"]["i-photo"]["path"] = "photos/251108-ab12/251108-ab12.md"
        img = self.docs / "photos/251108-ab12/251108-ab12.md"
        img.write_text(IMAGE_MD.replace("Resource ownership review", "Roadmap planning"))
        self.run_view()
        self.assertIn("Roadmap planning", {r["line"] for r in self.dropped()})

    def test_linked_item_follows_first_linking_part(self):
        self.run_view()
        v = self.view()
        order = [
            v.index(s)
            for s in ("# Roadmap planning", "## i-photo", "# Second entry", "## i-readme")
        ]
        self.assertEqual(order, sorted(order))

    def test_linked_item_waits_for_a_later_linker(self):
        inv = json.loads(self.inv.read_text())
        inv["items"].insert(0, inv["items"].pop(3))  # the photo comes before the journal
        self.inv.write_text(json.dumps(inv))
        self.run_view()
        v = self.view()
        self.assertLess(v.index("# Roadmap planning"), v.index("## i-photo"))
        self.assertEqual(v.count("## i-photo"), 1)

    def test_block_list_field_is_kept(self):
        md = self.material / "notes" / "readme.md"
        md.write_text("---\ntags:\n  - career\n  - planning\n---\n\n# Readme\n")
        self.run_view()
        self.assertIn("tags: [career, planning]", self.view())

    def test_excluded_items_are_skipped_and_listed(self):
        self.run_view()
        index = json.loads((self.out / "index.json").read_text())
        self.assertEqual(index["excluded"], ["i-pdf"])
        self.assertNotIn("i-pdf", index["items"])
        self.assertEqual(set(index["items"]), {"i-journal", "i-readme", "i-photo"})

    def test_multi_part_item_numbers_each_part(self):
        self.run_view()
        v = self.view()
        self.assertIn("part: 1 of 2", v)
        self.assertIn("part: 2 of 2", v)

    def test_view_hides_paths_and_file_names(self):
        self.run_view()
        v = self.view()
        self.assertIn("## i-journal\n", v)
        for path in ("Journal.json", "251108-Journal", "notes/readme.md", "photos/"):
            self.assertNotIn(path, v)

    def test_meta_fields_go_to_metadata_only(self):
        code, _, err = self.run_view("--keep-fields", "entry_created", "--meta-fields", "tags")
        self.assertEqual(code, 0, err)
        self.assertNotIn("career", self.view())
        self.assertFalse((self.out / "metadata.tsv").exists())
        with self.meta.open() as f:
            rows = list(csv.DictReader(f, delimiter="\t"))
        self.assertEqual(
            [
                (r["item"], r["path"], r["part"], r["tags"])
                for r in rows
                if r["item"] == "i-journal"
            ],
            [
                ("i-journal", "Journal.json", "251108-Journal/2019-04-15-A.md", '["career"]'),
                ("i-journal", "Journal.json", "251108-Journal/2020-01-01-B.md", "[]"),
            ],
        )

    def test_meta_sections_leave_the_view(self):
        entry = self.docs / "251108-Journal/2020-01-01-B.md"
        entry.write_text(
            ENTRY_2
            + "\n**Key Achievements:**\nShipped it.\n\n**Relevant Tags:**\n#org\\_aws\n#project\\_x\n\n"
            + "After the tags.\n\n## Relevant Tags\n\n#group\\_y\n\n## Next\n\nKept.\n"
        )
        code, _, err = self.run_view("--meta-sections", "Relevant Tags")
        self.assertEqual(code, 0, err)
        v = self.view()
        for gone in ("Relevant Tags", "org\\_aws", "project\\_x", "group\\_y"):
            self.assertNotIn(gone, v)
        for kept in ("**Key Achievements:**", "Shipped it.", "After the tags.", "## Next", "Kept."):
            self.assertIn(kept, v)
        with self.meta.open() as f:
            rows = {r["part"]: r for r in csv.DictReader(f, delimiter="\t")}
        self.assertEqual(
            rows["251108-Journal/2020-01-01-B.md"]["Relevant Tags"],
            "#group\\_y #org\\_aws #project\\_x",
        )

    def test_hashtag_lines_leave_the_view(self):
        entry = self.docs / "251108-Journal/2020-01-01-B.md"
        entry.write_text(
            ENTRY_2 + "\nA #note in prose.\n\n#org\\_aws\n#project\\_x #y\n\n## Heading\n"
        )
        code, _, err = self.run_view("--hashtag-lines")
        self.assertEqual(code, 0, err)
        v = self.view()
        self.assertNotIn("org\\_aws", v)
        self.assertNotIn("project\\_x", v)
        self.assertIn("A #note in prose.", v)
        self.assertIn("## Heading", v)
        with self.meta.open() as f:
            rows = {r["part"]: r for r in csv.DictReader(f, delimiter="\t")}
        self.assertEqual(
            rows["251108-Journal/2020-01-01-B.md"]["hashtags"], "#org\\_aws #project\\_x #y"
        )

    def test_meta_out_inside_view_is_usage_error(self):
        argv = [
            str(self.inv),
            str(self.cov),
            "--out",
            str(self.out),
            "--meta-out",
            str(self.out / "m.tsv"),
        ]
        code, _, err = quiet(reading_view.main, argv)
        self.assertEqual(code, 2)
        self.assertIn("outside", err)

    def test_dropped_ocr_names_parts_by_number(self):
        self.run_view()
        self.assertEqual({r["part"] for r in self.dropped()}, {"1"})

    def test_field_both_kept_and_meta_is_usage_error(self):
        code, _, err = self.run_view("--meta-fields", "tags")
        self.assertEqual(code, 2)
        self.assertIn("tags", err)

    def test_batches_split_at_the_byte_limit(self):
        code, _, err = self.run_view("--batch-bytes", "300")
        self.assertEqual(code, 0, err)
        index = json.loads((self.out / "index.json").read_text())
        self.assertGreater(len(index["batches"]), 1)
        for b in index["batches"]:
            size = (self.out / b["file"]).stat().st_size
            self.assertTrue(size <= 300 or len(b["items"]) == 1, b)
        self.assertEqual(sorted(index["items"]), ["i-journal", "i-photo", "i-readme"])

    def test_rerun_removes_old_batches(self):
        self.run_view("--batch-bytes", "300")
        self.run_view()
        index = json.loads((self.out / "index.json").read_text())
        self.assertEqual(len(list(self.out.glob("batch-*.md"))), len(index["batches"]))

    def test_missing_items_refuse_to_run(self):
        self.coverage["missing"] = ["i-x"]
        self.cov.write_text(json.dumps(self.coverage))
        code, _, err = self.run_view()
        self.assertEqual(code, 2)
        self.assertIn("coverage.py", err)

    def test_bad_threshold_is_usage_error(self):
        code, _, _ = self.run_view("--threshold", "0")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
