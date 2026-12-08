"""Tests for org_check.py.

python3 -m unittest discover -s scripts/tests     (from the skill folder)
"""

from __future__ import annotations

import contextlib
import csv
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import org_check  # noqa: E402

# Content groups: alpha holds i-1..i-4, beta holds i-5..i-8.
GROUPS = {f"i-{n}": ("alpha" if n <= 4 else "beta") for n in range(1, 9)}
# Tag `a` is exactly alpha; `half` and `x_y` cover half of beta; `wide` covers
# alpha and spills into beta; `odd` is on two items of each group. The folders
# follow the groups except i-4, which sits in the beta folder.
META = [
    ("i-1", "alpha/1.md", '["a", "wide"]', "#Odd"),
    ("i-2", "alpha/2.md", '["a", "wide"]', ""),
    ("i-3", "alpha/3.md", '["a", "wide"]', "#odd"),
    ("i-4", "beta/4.md", '["a", "wide"]', ""),
    ("i-5", "beta/5.md", '["half", "wide"]', "#odd #x\\_y"),
    ("i-6", "beta/6.md", '["half", "wide"]', "#x\\_y"),
    ("i-7", "beta/7.md", '["wide"]', "#odd"),
    ("i-8", "beta/8.md", "[]", ""),
]


def quiet(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = org_check.main(argv)
    return code, out.getvalue(), err.getvalue()


class OrgCheckCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.meta = self.tmp / "metadata.tsv"
        with self.meta.open("w", newline="") as f:
            w = csv.writer(f, delimiter="\t", lineterminator="\n")
            w.writerow(["item", "path", "part", "tags", "Relevant Tags"])
            for item, path, tags, section in META:
                w.writerow([item, path, path, tags, section])
        self.sheet = self.tmp / "content-inventory.csv"
        with self.sheet.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "holds", "content_group", "audit", "terms"])
            for item, group in GROUPS.items():
                w.writerow([item, "text", group, "", ""])
        self.out = self.tmp / "org-check.tsv"

    def run_check(self, *extra):
        return quiet(
            [str(self.meta), str(self.sheet), "--out", str(self.out), "--min-items", "2", *extra]
        )

    def verdicts(self) -> dict[tuple[str, str], dict]:
        with self.out.open() as f:
            return {(r["field"], r["term"]): r for r in csv.DictReader(f, delimiter="\t")}

    def test_verdicts(self):
        code, _out, err = self.run_check("--threshold", "0.75")
        self.assertEqual(code, 0, err)
        v = self.verdicts()
        self.assertEqual(v[("tags", "a")]["verdict"], "agrees")
        self.assertEqual(v[("tags", "half")]["verdict"], "splits")
        self.assertEqual(v[("tags", "wide")]["precision"], "0.57")
        self.assertEqual(v[("tags", "wide")]["verdict"], "merges")
        self.assertEqual(v[("Relevant Tags", "odd")]["verdict"], "scattered")
        self.assertEqual(v[("Relevant Tags", "x_y")]["verdict"], "splits")
        self.assertEqual(v[("folder", "alpha")]["verdict"], "agrees")
        self.assertEqual(v[("folder", "beta")]["verdict"], "agrees")
        self.assertEqual(v[("tags", "a")]["best_group"], "alpha")

    def test_group_with_no_agreeing_term_is_reported(self):
        _, out, _ = self.run_check("--threshold", "1")
        self.assertEqual(self.verdicts()[("folder", "beta")]["verdict"], "merges")
        self.assertIn("no agreeing term  beta  (4 items)", out)
        self.assertNotIn("no agreeing term  alpha", out)

    def test_path_terms(self):
        self.assertEqual(
            org_check.path_terms("photos/2024/261108-ab12.md"),
            {"folder": {"photos", "photos/2024"}, "name_prefix": {"261108"}},
        )

    def test_terms_of_formats(self):
        self.assertEqual(org_check.terms_of('["A", "b c"]'), {"a", "b c"})
        self.assertEqual(org_check.terms_of("#org\\_aws #Project"), {"org_aws", "project"})
        self.assertEqual(org_check.terms_of("x, Y"), {"x", "y"})
        self.assertEqual(org_check.terms_of("[x, y]"), {"x", "y"})
        self.assertEqual(org_check.terms_of(""), set())

    def test_items_without_a_group_are_ignored(self):
        with self.meta.open("a") as f:
            f.write('i-9\tbeta/9.md\tbeta/9.md\t["a"]\t\n')
        self.run_check("--threshold", "0.75")
        self.assertEqual(self.verdicts()[("tags", "a")]["items"], "4")

    def test_bad_threshold_is_usage_error(self):
        code, _, _ = self.run_check("--threshold", "0")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
