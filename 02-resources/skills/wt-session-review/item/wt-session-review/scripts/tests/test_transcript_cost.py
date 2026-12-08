#!/usr/bin/env python3
"""transcript_cost.py prices, counts and times Claude Code transcripts correctly.

Run from the skill directory: python3 -m unittest discover -s scripts/tests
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
import transcript_cost as tc  # noqa: E402
import update_prices as up  # noqa: E402

EXCERPT = os.path.join(HERE, "pricing_page_excerpt.md")


def turn(mid, ctx, model="claude-opus-5-5", **usage):
    u = {
        "input_tokens": 2,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": ctx - 2,
        "output_tokens": 10,
        **usage,
    }
    return {"type": "assistant", "message": {"id": mid, "model": model, "usage": u, "content": []}}


def synthetic(mid):
    return {
        "type": "assistant",
        "message": {
            "id": mid,
            "model": "<synthetic>",
            "content": [{"type": "text", "text": "API Error"}],
        },
    }


def user(content, **extra):
    return {"type": "user", "message": {"role": "user", "content": content}, **extra}


class Log(unittest.TestCase):
    def write(self, entries):
        fd, p = tempfile.mkstemp(suffix=".jsonl")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("\n".join(json.dumps(e) for e in entries))
        self.addCleanup(os.remove, p)
        return p

    def run_script(self, *args, env=None):
        # a huge price age keeps the CLI from refreshing prices.json over the network
        return subprocess.run(
            [sys.executable, os.path.join(SCRIPTS, "transcript_cost.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "WT_SESSION_REVIEW_PRICES_MAX_AGE_DAYS": "1000000", **(env or {})},
        )


class Prices(unittest.TestCase):
    def test_rates_match_pricing_page(self):
        # platform.claude.com/docs/en/about-claude/pricing: Sonnet 5.5 cache hits are 0.05x input
        self.assertEqual(tc.price_for("claude-sonnet-5-5"), (2.00, 2.50, 4.00, 0.10, 10.00))
        self.assertEqual(tc.price_for("claude-opus-5-5"), (4.00, 5.00, 8.00, 0.20, 20.00))
        self.assertEqual(tc.price_for("claude-mythos-5"), (10.00, 12.50, 20.00, 1.00, 50.00))
        self.assertIsNotNone(tc.price_for("claude-haiku-5-5"))

    def test_dated_ids_match_and_unknown_models_stay_unpriced(self):
        self.assertEqual(
            tc.price_for("claude-sonnet-4-5-20250929"), tc.price_for("claude-sonnet-4-5")
        )
        self.assertEqual(tc.price_for("claude-opus-4-20250514")[0], 15.00)
        self.assertEqual(tc.price_for("claude-opus-4-5-20251101")[0], 5.00)
        # a model newer than the table must not be priced as its shorter-named sibling
        self.assertIsNone(tc.price_for("claude-opus-5-7"))
        self.assertIsNone(tc.price_for("claude-sonnet-5-9"))

    def test_haiku_5_5_long_prompt_tier(self):
        short = tc.turn_cost({"input_tokens": 50_000, "output_tokens": 0}, "claude-haiku-5-5")
        long_ = tc.turn_cost({"input_tokens": 200_000, "output_tokens": 0}, "claude-haiku-5-5")
        self.assertAlmostEqual(short, 50_000 * 0.10 / 1e6)
        self.assertAlmostEqual(long_, 200_000 * 0.50 / 1e6)

    def test_prices_come_from_prices_json_with_its_date(self):
        with open(tc.PRICES_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertRegex(data["checked"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(data["source"], up.SOURCE)
        self.assertEqual(tc.PRICES["claude-opus-5-5"], tuple(data["models"]["claude-opus-5-5"]))
        self.assertEqual(tc.PRICES_INFO["checked"], data["checked"])

    def test_us_inference_geo_costs_1_1x(self):
        u = {"input_tokens": 1_000_000, "output_tokens": 0}
        self.assertAlmostEqual(
            tc.turn_cost({**u, "inference_geo": "us"}, "claude-opus-5-5"),
            1.1 * tc.turn_cost({**u, "inference_geo": "global"}, "claude-opus-5-5"),
        )


class Refresh(unittest.TestCase):
    """The in-process refresh of a stale prices.json, on a copy, with the page injected."""

    def setUp(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        self.path = os.path.join(d, "prices.json")
        with open(tc.PRICES_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
        data["checked"] = "2000-01-01"
        data["models"]["claude-opus-5-5"] = [9, 9, 9, 9, 9]
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        tc.load_prices(self.path)
        self.addCleanup(tc.load_prices)  # back to the real prices.json
        with open(EXCERPT, encoding="utf-8") as fh:
            self.page = fh.read()

    def test_stale_prices_are_refreshed_before_pricing(self):
        tc.ensure_fresh_prices(self.path, fetcher=lambda: self.page)
        self.assertEqual(tc.PRICES["claude-opus-5-5"], (4.0, 5.0, 8.0, 0.2, 20.0))
        self.assertNotEqual(tc.PRICES_INFO["checked"], "2000-01-01")
        self.assertIn("changed claude-opus-5-5", "; ".join(tc.PRICES_INFO["refreshed"]))
        self.assertIn("refreshed now", tc.render_prices())

    def test_failed_refresh_keeps_the_old_prices_and_says_why(self):
        def down():
            raise up.PriceError("could not fetch the page: timed out")

        with open(self.path, encoding="utf-8") as fh:
            before = fh.read()
        import contextlib
        import io

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            tc.ensure_fresh_prices(self.path, fetcher=down)
        self.assertIn("refresh failed", err.getvalue())
        self.assertEqual(tc.PRICES["claude-opus-5-5"], (9, 9, 9, 9, 9))
        with open(self.path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), before)
        line = tc.render_prices()
        self.assertRegex(
            line, r"prices last checked \d+ days ago .*refresh failed: could not fetch the page"
        )

    def test_fresh_prices_are_not_refetched(self):
        from datetime import date

        def never():
            raise AssertionError("fetched")

        tc.ensure_fresh_prices(self.path, today=date(2000, 1, 3), fetcher=never)
        self.assertEqual(tc.PRICES["claude-opus-5-5"], (9, 9, 9, 9, 9))

    def test_max_age_is_set_by_env(self):
        res = subprocess.run(
            [sys.executable, "-c", "import transcript_cost as tc; print(tc.PRICES_MAX_AGE_DAYS)"],
            cwd=SCRIPTS,
            capture_output=True,
            text=True,
            env={**os.environ, "WT_SESSION_REVIEW_PRICES_MAX_AGE_DAYS": "30"},
        )
        self.assertEqual(res.stdout.strip(), "30.0", res.stderr)


def cost_state(cost, by_model):
    """A cost-state record.

    by_model maps a model to (costUSD, input, cache write, cache read, output).
    """
    return {
        "type": "cost-state",
        "startTime": 1,
        "totalCostUSD": cost,
        "modelUsage": {
            m: {
                "costUSD": c,
                "inputTokens": i,
                "cacheCreationInputTokens": w,
                "cacheReadInputTokens": r,
                "outputTokens": o,
                "webSearchRequests": 0,
            }
            for m, (c, i, w, r, o) in by_model.items()
        },
    }


class CostCheck(Log):
    """Main session + its subagent, priced from the logs and checked against the harness."""

    def session(self, main_turns, sub_turns, harness):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        main = os.path.join(d, "s1.jsonl")
        os.makedirs(os.path.join(d, "s1", "subagents"))
        with open(main, "w", encoding="utf-8") as fh:
            fh.write(
                "\n".join(
                    json.dumps(e)
                    for e in [user("go"), *main_turns] + ([harness] if harness else [])
                )
            )
        with open(
            os.path.join(d, "s1", "subagents", "agent-a1.jsonl"), "w", encoding="utf-8"
        ) as fh:
            fh.write("\n".join(json.dumps(e) for e in sub_turns))
        return main

    def check(self, main_turns, sub_turns, harness, with_sub=True):
        main = self.session(main_turns, sub_turns, harness)
        reports = [tc.analyse(f, 5) for f in tc.expand([main], with_sub)]
        return tc.cost_check(reports[0], reports)

    # 1M input tokens of Opus 5.5 is $4.00 in the main session, $4.00 more in the subagent.
    MAIN = (
        turn("m1", 1_000_000, input_tokens=1_000_000, cache_read_input_tokens=0, output_tokens=0),
    )
    SUB = (
        turn("a1", 1_000_000, input_tokens=1_000_000, cache_read_input_tokens=0, output_tokens=0),
    )

    def test_within_tolerance(self):
        c = self.check(
            self.MAIN, self.SUB, cost_state(8.4, {"claude-opus-5-5": (8.4, 2_000_000, 0, 0, 0)})
        )
        self.assertTrue(c["within"])
        self.assertIn("within ±10%", c["verdict"])
        self.assertNotIn("harness_tokens_priced_usd", c)
        self.assertIn("## Cost check", tc.render_cost_checks([c]))

    def test_logs_missing_calls_when_the_second_estimate_is_within(self):
        c = self.check(
            self.MAIN,
            self.SUB,
            cost_state(8.0, {"claude-opus-5-5": (8.0, 2_000_000, 0, 0, 0)}),
            with_sub=False,
        )
        self.assertFalse(c["within"])
        self.assertAlmostEqual(c["log_deviation"], -0.5)
        self.assertTrue(c["second_within"])
        self.assertIn("logs are the gap", c["verdict"])
        self.assertIn("1 of 1 subagent transcripts", " ".join(c["likely_causes"]))
        self.assertEqual(c["cache_write_rate"], "5m")

    def test_prices_blamed_and_unpriced_models_named_when_both_are_out(self):
        c = self.check(
            self.MAIN,
            self.SUB,
            cost_state(
                20.0,
                {
                    "claude-opus-5-5": (12.0, 2_000_000, 0, 0, 0),
                    "claude-opus-9-9": (8.0, 1_000_000, 0, 0, 0),
                },
            ),
        )
        self.assertFalse(c["second_within"])
        self.assertIn("prices are the likely cause", c["verdict"])
        causes = " ".join(c["likely_causes"])
        self.assertIn("unpriced models: claude-opus-9-9", causes)
        self.assertIn("claude-opus-5-5 priced $8.00, billed $12.00", causes)
        self.assertIn("stale or incorrect prices: checked", causes)

    def test_one_hour_cache_writes_price_the_harness_counts_at_the_1h_rate(self):
        main = [
            turn(
                "m1",
                1_000_000,
                input_tokens=0,
                cache_read_input_tokens=0,
                output_tokens=0,
                cache_creation_input_tokens=1_000_000,
                cache_creation={"ephemeral_1h_input_tokens": 1_000_000},
            )
        ]
        c = self.check(main, [], cost_state(20.0, {"claude-opus-5-5": (20.0, 0, 1_000_000, 0, 0)}))
        self.assertEqual(c["cache_write_rate"], "1h")
        self.assertAlmostEqual(c["harness_tokens_priced_usd"], 8.0)

    def test_no_cost_state_means_no_actual_and_a_floor(self):
        c = self.check(self.MAIN, self.SUB, None)
        self.assertIsNone(c["actual_usd"])
        self.assertIn("no actual cost to check against", c["verdict"])
        self.assertIn("is a floor", c["verdict"])


class Analyse(Log):
    def test_synthetic_entry_is_not_a_turn_or_a_compaction(self):
        r = tc.analyse(
            self.write([user("go"), turn("m1", 50_000), synthetic("s1"), turn("m2", 60_000)]), 5
        )
        self.assertEqual(r["api_turns"], 2)
        self.assertEqual(r["compactions_at_turn"], [])
        self.assertEqual(r["context_curve"], [50_000, 60_000])

    def test_compact_boundary_is_counted_even_at_the_end(self):
        r = tc.analyse(
            self.write(
                [
                    user("go"),
                    turn("m1", 200_000),
                    turn("m2", 210_000),
                    {
                        "type": "system",
                        "subtype": "compact_boundary",
                        "compactMetadata": {"trigger": "auto", "preTokens": 210_000},
                    },
                ]
            ),
            5,
        )
        self.assertEqual(r["compactions_at_turn"], [2])

    def test_compaction_found_by_boundary_and_drop_is_listed_once(self):
        r = tc.analyse(
            self.write(
                [
                    user("go"),
                    turn("m1", 200_000),
                    {"type": "system", "subtype": "compact_boundary"},
                    turn("m2", 20_000),
                ]
            ),
            5,
        )
        self.assertEqual(r["compactions_at_turn"], [1])

    def test_opening_prompt_is_the_persons_slash_command(self):
        r = tc.analyse(
            self.write(
                [
                    user("<local-command-caveat>Caveat</local-command-caveat>", isMeta=True),
                    user(
                        "<command-name>/clear</command-name>\n<command-message>clear</command-message>\n"
                        "<command-args></command-args>"
                    ),
                    user("<local-command-stdout>Enabled plan mode</local-command-stdout>"),
                    user(
                        "<command-name>/plan</command-name>\n<command-message>plan</command-message>\n"
                        "<command-args>Review the readme</command-args>"
                    ),
                    turn("m1", 10_000),
                    user("/compact"),
                    user("<task-notification><task-id>a</task-id></task-notification>"),
                ]
            ),
            5,
        )
        self.assertEqual(r["first_prompt"], "/plan Review the readme")
        self.assertEqual(r["asks"].get("prompts from the person"), 1)

    def test_task_notification_gap_is_not_waiting_on_the_person(self):
        d = user("<task-notification><task-id>a</task-id></task-notification>")
        self.assertEqual(tc.gap_kind(d, {}), "other")
        self.assertEqual(tc.gap_kind(user("please carry on"), {}), "waiting on person")

    def test_tool_result_with_non_dict_items(self):
        r = tc.analyse(
            self.write(
                [
                    {
                        "type": "assistant",
                        "message": {
                            "id": "m1",
                            "model": "claude-opus-5-5",
                            "usage": {"input_tokens": 5},
                            "content": [
                                {
                                    "type": "tool_use",
                                    "id": "c1",
                                    "name": "Bash",
                                    "input": {"command": "ls"},
                                }
                            ],
                        },
                    },
                    user(
                        [
                            {
                                "type": "tool_result",
                                "tool_use_id": "c1",
                                "content": ["plain string", {"type": "text", "text": "abcd"}],
                            }
                        ]
                    ),
                ]
            ),
            5,
        )
        self.assertEqual(r["tool_calls"], 1)

    def test_error_kind_uses_the_logged_permission_decision(self):
        hook = {
            "permissionDecision": {"decision": "reject", "source": "hook", "reasonType": "hook"},
            "toolDenialKind": "permission-rule",
        }
        rule = {
            "permissionDecision": {"decision": "reject", "source": "config", "reasonType": "rule"},
            "toolDenialKind": "permission-rule",
        }
        ran = {"permissionDecision": {"decision": "accept", "source": "hook", "reasonType": "hook"}}
        self.assertEqual(tc.error_kind("Blocked by the git gate: no", hook), "hook blocks")
        self.assertEqual(
            tc.error_kind("Permission to use Bash with command rm x has been denied", rule),
            "denied",
        )
        self.assertEqual(tc.error_kind("Exit code 1\nboom", ran), "failed commands")
        self.assertEqual(
            tc.error_kind("Permission to use Bash with command rm x has been denied"), "denied"
        )

    def test_invalid_utf8_line_is_skipped(self):
        p = self.write([turn("m1", 1000)])
        with open(p, "ab") as fh:
            fh.write(b'\n{"type": "user", "message": {"content": "bad \xff byte"}}\n')
        self.assertEqual(tc.analyse(p, 5)["api_turns"], 1)


class Cli(Log):
    def test_missing_file_is_an_error_not_a_traceback(self):
        res = self.run_script("/nonexistent/session.jsonl")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("/nonexistent/session.jsonl", res.stderr)
        self.assertNotIn("Traceback", res.stderr)

    def test_output_is_utf8_whatever_the_locale(self):
        p = self.write([user("go…"), turn("m1", 1000), turn("m2", 1200)])
        res = self.run_script(
            p,
            p,
            "--out",
            "-",
            env={"LC_ALL": "en_US.ISO8859-1", "LANG": "en_US.ISO8859-1", "PYTHONIOENCODING": ""},
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("go…", res.stdout)

    def test_report_goes_beside_the_session_by_default(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        p = os.path.join(d, "abc.jsonl")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("\n".join(json.dumps(e) for e in [user("go"), turn("m1", 1000)]))
        res = self.run_script(p)
        self.assertEqual(res.returncode, 0, res.stderr)
        md, js = os.path.join(d, "abc-cost.md"), os.path.join(d, "abc-cost.json")
        self.assertEqual(res.stdout.split(), ["wrote", md, "wrote", js])
        with open(md, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("## Cost check", text)
        self.assertIn("prices checked", text)
        with open(js, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(sorted(data), ["cost_checks", "prices", "transcripts", "working_time"])
        self.assertIn("no cost-state record", data["cost_checks"][0]["verdict"])

    def test_out_dir_and_json_override(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        p = self.write([user("go"), turn("m1", 1000)])
        out, js = os.path.join(d, "reports"), os.path.join(d, "x.json")
        res = self.run_script(p, "--out", out, "--json", js)
        self.assertEqual(res.returncode, 0, res.stderr)
        stem = os.path.basename(p)[:-6]
        self.assertTrue(os.path.isfile(os.path.join(out, f"{stem}-cost.md")))
        self.assertTrue(os.path.isfile(js))
        self.assertFalse(os.path.exists(os.path.join(out, f"{stem}-cost.json")))

    def test_flat_prices_file_is_merged(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        prices = os.path.join(d, "p.json")
        with open(prices, "w", encoding="utf-8") as fh:
            json.dump({"claude-opus-9-9": [1, 1, 1, 1, 1]}, fh)
        p = self.write([user("go"), turn("m1", 1000, model="claude-opus-9-9")])
        res = self.run_script(p, "--out", "-", "--prices", prices)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("UNPRICED", res.stdout)
        self.assertIn("merged over them", res.stdout)

    def test_unknown_model_is_flagged(self):
        p = self.write([user("go"), turn("m1", 1000, model="claude-opus-9-9")])
        res = self.run_script(p, "--out", "-")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("claude-opus-9-9", res.stderr)
        self.assertIn("UNPRICED", res.stdout)


if __name__ == "__main__":
    unittest.main()
