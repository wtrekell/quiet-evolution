#!/usr/bin/env python3
"""update_prices.py reads the pricing page's model table, and refuses a page it can't read.

Run from the skill directory: python3 -m unittest discover -s scripts/tests
Nothing here touches the network: the page is the saved excerpt beside this file.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)
import update_prices as up  # noqa: E402

EXCERPT = os.path.join(HERE, "pricing_page_excerpt.md")


def page():
    with open(EXCERPT, encoding="utf-8") as fh:
        return fh.read()


class Parse(unittest.TestCase):
    def test_real_page_table(self):
        p = up.parse(page())
        self.assertEqual(len(p["models"]), 20)
        self.assertEqual(p["models"]["claude-opus-5-5"], [4.0, 5.0, 8.0, 0.2, 20.0])
        # footnote markers stripped from the price cells
        self.assertEqual(p["models"]["claude-fable-5-1"], [10.0, 12.5, 20.0, 0.25, 50.0])
        self.assertEqual(p["models"]["claude-sonnet-5"], [2.0, 2.5, 4.0, 0.2, 10.0])
        # parentheticals stripped from the names
        for mid in ("claude-mythos-5-1", "claude-opus-4-1", "claude-opus-4", "claude-haiku-3-5"):
            self.assertIn(mid, p["models"])
        self.assertTrue(all(" " not in m and "retired" not in m for m in p["models"]))
        # the two Haiku 5.5 rows: base rates, and the tier over 100,000 tokens
        self.assertEqual(p["models"]["claude-haiku-5-5"], [0.1, 0.125, 0.2, 0.01, 0.5])
        self.assertEqual(
            p["long_prompt"],
            {"claude-haiku-5-5": {"threshold": 100_000, "rates": [0.5, 0.625, 1.0, 0.05, 2.5]}},
        )
        self.assertEqual(p["fast_multiplier"], 2.0)
        self.assertEqual(p["geo_multiplier"], 1.1)

    def test_model_ids(self):
        self.assertEqual(up.model_id("Claude Opus 5.5"), "claude-opus-5-5")
        self.assertEqual(
            up.model_id("Claude Mythos 5 ([limited availability](https://x.example/a))"),
            "claude-mythos-5",
        )
        self.assertEqual(
            up.model_id("Claude Haiku 5.5 (for prompts up to 100,000 tokens)"), "claude-haiku-5-5"
        )

    def test_too_few_models_is_a_failure(self):
        text = page()
        lines = text.splitlines()
        first = next(i for i, ln in enumerate(lines) if ln.startswith("| Claude Fable 5.1"))
        short = "\n".join(lines[: first + 3] + lines[first + 21 :])
        with self.assertRaisesRegex(up.PriceError, "only 3 models"):
            up.parse(short)

    def test_changed_columns_are_a_failure(self):
        with self.assertRaisesRegex(up.PriceError, "no '1h cache write' column"):
            up.parse(page().replace("1h cache writes", "Long cache writes"))

    def test_missing_table_is_a_failure(self):
        with self.assertRaisesRegex(up.PriceError, "no model table"):
            up.parse("# Pricing\n\nNothing here.")

    def test_multipliers_the_page_doesnt_state_are_kept(self):
        text = page().split("### Data residency pricing")[0]
        new = up.build(
            {"fast_multiplier": 3.0, "geo_multiplier": 1.5}, up.parse(text), "2026-01-01"
        )
        self.assertEqual((new["fast_multiplier"], new["geo_multiplier"]), (3.0, 1.5))

    def test_bad_url_is_a_price_error(self):
        with self.assertRaises(up.PriceError):
            up.fetch("not a url")


class Cli(unittest.TestCase):
    def setUp(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        self.prices = os.path.join(d, "prices.json")
        up.refresh(self.prices, text=page())
        with open(self.prices, encoding="utf-8") as fh:
            self.before = fh.read()

    def run_script(self, *args):
        return subprocess.run(
            [
                sys.executable,
                os.path.join(SCRIPTS, "update_prices.py"),
                "--prices",
                self.prices,
                *args,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def edit(self, change):
        data = json.loads(self.before)
        change(data)
        with open(self.prices, "w", encoding="utf-8") as fh:
            json.dump(data, fh)

    def test_check_matches(self):
        res = self.run_script("--check", "--page", EXCERPT)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("matches", res.stdout)

    def test_check_reports_differences_and_writes_nothing(self):
        def change(d):
            d["models"]["claude-opus-5-5"] = [1, 1, 1, 1, 1]
            d["models"]["claude-opus-0"] = [1, 1, 1, 1, 1]
            del d["models"]["claude-haiku-3-5"]

        self.edit(change)
        with open(self.prices, encoding="utf-8") as fh:
            edited = fh.read()
        res = self.run_script("--check", "--page", EXCERPT)
        self.assertEqual(res.returncode, 1, res.stderr)
        self.assertIn(
            "changed claude-opus-5-5: [1, 1, 1, 1, 1] -> [4.0, 5.0, 8.0, 0.2, 20.0]", res.stdout
        )
        self.assertIn("removed claude-opus-0", res.stdout)
        self.assertIn("added claude-haiku-3-5", res.stdout)
        with open(self.prices, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), edited)

    def test_update_writes_todays_date(self):
        from datetime import date

        self.edit(lambda d: d.update(checked="2000-01-01"))
        res = self.run_script("--page", EXCERPT)
        self.assertEqual(res.returncode, 0, res.stderr)
        with open(self.prices, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(data["checked"], date.today().isoformat())
        self.assertIn("no price changes", res.stdout)
        self.assertEqual(os.stat(self.prices).st_mode & 0o777, 0o644)

    def test_update_through_a_link_writes_the_target(self):
        link = os.path.join(os.path.dirname(self.prices), "linked.json")
        os.symlink(self.prices, link)
        self.edit(lambda d: d.update(checked="2000-01-01"))
        res = subprocess.run(
            [
                sys.executable,
                os.path.join(SCRIPTS, "update_prices.py"),
                "--prices",
                link,
                "--page",
                EXCERPT,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(os.path.islink(link))
        with open(self.prices, encoding="utf-8") as fh:
            self.assertNotEqual(json.load(fh)["checked"], "2000-01-01")

    def test_unreadable_page_exits_2_and_leaves_the_file(self):
        bad = os.path.join(os.path.dirname(self.prices), "bad.md")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("<html>Service unavailable</html>")
        res = self.run_script("--page", bad)
        self.assertEqual(res.returncode, 2)
        self.assertEqual(len(res.stderr.strip().splitlines()), 1)
        self.assertIn("left unchanged", res.stderr)
        self.assertNotIn("Traceback", res.stderr)
        with open(self.prices, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), self.before)


if __name__ == "__main__":
    unittest.main()
