#!/usr/bin/env python3
"""The helper functions of transcript_cost.py: image sizing, call classification, time
arithmetic, cost allocation, outcomes and the report sections built from them.

Run from the skill directory: python3 -m unittest discover -s scripts/tests
"""

import base64
import os
import struct
import sys
import tempfile
import unittest
from collections import Counter
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)
import transcript_cost as tc  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 100, 750)
T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)


def at(seconds):
    return T0 + timedelta(seconds=seconds)


def iso(seconds):
    return at(seconds).isoformat()


class Images(unittest.TestCase):
    def test_png_and_gif(self):
        self.assertEqual(tc.image_dims(PNG), (100, 750))
        self.assertEqual(tc.image_dims(b"GIF89a" + struct.pack("<HH", 320, 200)), (320, 200))

    def test_webp_variants(self):
        head = b"RIFF\x00\x00\x00\x00WEBP"
        vp8x = (
            head + b"VP8X" + b"\x00" * 8 + (99).to_bytes(3, "little") + (49).to_bytes(3, "little")
        )
        self.assertEqual(tc.image_dims(vp8x), (100, 50))
        vp8 = head + b"VP8 " + b"\x00" * 10 + struct.pack("<HH", 100, 50)
        self.assertEqual(tc.image_dims(vp8), (100, 50))
        # VP8L packs width-1 in 14 bits, then height-1 in 14 bits, low bits first
        vp8l = head + b"VP8L" + b"\x00" * 5 + bytes([99, 0x40, 12, 0])
        self.assertEqual(tc.image_dims(vp8l), (100, 50))

    def test_jpeg_size_is_read_from_the_frame_segment(self):
        app0 = b"\xff\xe0" + struct.pack(">H", 4) + b"\x00\x00"
        frame = b"\xff\xc0" + struct.pack(">H", 11) + b"\x08" + struct.pack(">HH", 50, 100)
        raw = b"\xff\xd8" + b"\x00" + app0 + frame + b"\x00" * 12
        self.assertEqual(tc.image_dims(raw), (100, 50))

    def test_unknown_or_cut_data_has_no_size(self):
        self.assertIsNone(tc.image_dims(b"not an image"))
        self.assertIsNone(tc.image_dims(b"\x89PNG\r\n\x1a\n"))

    def test_tokens(self):
        self.assertEqual(tc.image_tokens(0, 0), 1600)
        self.assertEqual(tc.image_tokens(750, 100), 100)
        # a large image is scaled down to the area limit: 3,750,000 px / 750
        self.assertAlmostEqual(tc.image_tokens(5152, 5152), 5000, delta=1)

    def test_block_tokens(self):
        block = {"source": {"data": base64.b64encode(PNG).decode()}}
        self.assertEqual(tc.image_block_tokens(block), 100)
        self.assertEqual(tc.image_block_tokens({}), 1600)
        self.assertEqual(tc.image_block_tokens({"source": {"data": "!!!!"}}), 1600)

    def test_text_tokens(self):
        self.assertEqual(tc.text_tokens("abcdefgh"), 2)


class Calls(unittest.TestCase):
    def test_classify(self):
        cases = [
            (("Read", {}, True, False), "images"),
            (("Read", {}, False, False), "file reads"),
            (("Read", {}, False, True), "re-reads"),
            (("Bash", {}, False, False), "shell output"),
            (("WebFetch", {}, False, False), "web / docs"),
            (("mcp__docs__query", {}, False, False), "web / docs"),
            (("Grep", {}, False, False), "search"),
            (("Agent", {}, False, False), "subagent returns"),
            (("Edit", {}, False, False), "edits (echo)"),
            (("mcp__todo__add", {}, False, False), "other tools"),
            ((None, None, False, False), "other tools"),
        ]
        for args, want in cases:
            with self.subTest(args=args):
                self.assertEqual(tc.classify(*args), want)

    def test_summarise_input(self):
        self.assertEqual(tc.summarise_input("X", "plain"), "plain")
        self.assertEqual(tc.summarise_input("Bash", {"command": "ls\n-la"}), "ls -la")
        self.assertEqual(tc.summarise_input("X", {"n": 1}), '{"n": 1}')

    def test_targets(self):
        self.assertEqual(tc.targets("Read", None), set())
        self.assertEqual(
            tc.targets("Read", {"file_path": "/a/b.md", "url": "https://x.test/p"}),
            {"/a/b.md", "https://x.test/p"},
        )
        got = tc.targets("Bash", {"command": "cat /work/repo/notes.md > /dev/null"})
        self.assertIn("/work/repo/notes.md", got)
        self.assertFalse([t for t in got if t.startswith("/dev/")])
        self.assertEqual(tc.targets("Grep", {"pattern": "TODO"}), {"Grep:TODO"})


class Gaps(unittest.TestCase):
    def result(self, **extra):
        content = [{"type": "tool_result", "tool_use_id": "a"}]
        return {"type": "user", "message": {"content": content}, **extra}

    def test_parse_ts(self):
        self.assertEqual(tc.parse_ts("2026-01-01T00:00:00Z"), T0)
        self.assertIsNone(tc.parse_ts(None))
        self.assertIsNone(tc.parse_ts("yesterday"))

    def test_gap_kind(self):
        self.assertEqual(tc.gap_kind({"type": "assistant"}, {}), "model")
        self.assertEqual(tc.gap_kind(self.result(), {"a": "AskUserQuestion"}), "waiting on person")
        self.assertEqual(tc.gap_kind(self.result(), {"a": "Agent"}), "subagent waits")
        background = self.result(toolUseResult={"isAsync": True})
        self.assertEqual(tc.gap_kind(background, {"a": "Agent"}), "tools")
        self.assertEqual(tc.gap_kind(self.result(), {"a": "Bash"}), "tools")
        typed = {"type": "user", "message": {"content": "do this"}}
        self.assertEqual(tc.gap_kind(typed, {}), "waiting on person")
        self.assertEqual(tc.gap_kind({"type": "system"}, {}), "other")


class Time(unittest.TestCase):
    def test_k_and_dur(self):
        self.assertEqual([tc.k(12), tc.k(2000), tc.k(1_500_000)], ["12", "2K", "1.5M"])
        self.assertEqual(
            [tc.dur(None), tc.dur(5), tc.dur(90), tc.dur(3725)], ["0s", "5s", "1.5m", "1h 02m"]
        )

    def test_merge(self):
        self.assertEqual(tc.merge([(7, 8), (2, 5), (1, 3)]), [[1, 5], [7, 8]])

    def test_concurrency(self):
        self.assertIsNone(tc.concurrency([[], []]))
        c = tc.concurrency([[(at(0), at(10))], [(at(5), at(15))]])
        self.assertEqual(
            c,
            {
                "count": 2,
                "summed_s": 20,
                "covered_s": 15,
                "overlap_s": 5,
                "peak": 2,
                "wall_s": 15,
            },
        )
        line = tc.render_concurrency("agents", c)
        self.assertIn("agents: 2, active time summed 20s", line)
        self.assertIn("overlap 5s, at most 2 at once", line)

    def test_active_spans(self):
        sub = {"path": "/x/s/subagents/agent-1.jsonl", "first_ts": iso(20), "last_ts": iso(40)}
        self.assertEqual(tc.active_spans(sub, [sub]), ([(at(20), at(40))], False))
        session = {
            "path": "/x/s.jsonl",
            "first_ts": iso(0),
            "last_ts": iso(100),
            "turn_spans": [(iso(0), iso(30))],
        }
        spans, fallback = tc.active_spans(session, [session, sub])
        self.assertEqual(spans, [[at(0), at(40)]])
        self.assertFalse(fallback)
        session["turn_spans"] = []
        spans, fallback = tc.active_spans(session, [session, sub])
        self.assertEqual(spans, [[at(0), at(100)]])
        self.assertTrue(fallback)

    def test_working_time_leaves_out_waiting_and_splits_subagents(self):
        def t(path, **kinds):
            return {
                "path": path,
                "time_s": {kind: kinds.get(kind.replace(" ", "_"), 0) for kind in tc.TIME_KINDS},
            }

        reports = [
            t(
                "/x/s.jsonl",
                model=100,
                tools=20,
                long_tool_gaps=150,
                subagent_waits=60,
                waiting_on_person=900,
                other=5000,
            ),
            t("/x/s/subagents/agent-1.jsonl", model=40, tools=10),
            t("/x/s/subagents/agent-2.jsonl", model=15, other=300),
        ]
        w = tc.working_time(reports)
        self.assertEqual(
            w["sessions"],
            {"model": 100, "tools": 20, "long tool gaps": 150, "count": 1, "total_s": 270},
        )
        self.assertEqual(w["subagents"]["count"], 2)
        self.assertEqual(w["subagents"]["total_s"], 65)
        self.assertEqual(w["total_s"], 335)
        out = tc.render_working(w)
        self.assertIn("| Main sessions | 1 |", out)
        self.assertIn("| Subagents | 2 |", out)

    def test_span_needs_both_ends(self):
        self.assertEqual(tc.span_of({"first_ts": iso(0), "last_ts": None}), [])


class Allocation(unittest.TestCase):
    def test_label(self):
        self.assertEqual(tc.label_of({"path": "/x/abcdefghij.jsonl"}), "main session abcdefgh")
        sub = {"path": "/x/s/subagents/agent-1.jsonl", "meta": {"description": "a|b"}}
        self.assertEqual(tc.label_of(sub), "a/b")

    def test_harness_cost_is_spread_by_priced_cost(self):
        session = {
            "path": "/x/s.jsonl",
            "cost_usd": 2.0,
            "cost_usd_by_model": {"m": 2.0},
            "harness": {"cost_usd_by_model": {"m": 10.0, "n": 3.0, "z": 0}},
        }
        sub = {
            "path": "/x/s/subagents/agent-1.jsonl",
            "cost_usd": 3.0,
            "cost_usd_by_model": {"m": 3.0},
        }
        other = {"path": "/x/t.jsonl", "cost_usd": 1.0, "cost_usd_by_model": {"m": 1.0}}
        unlogged = tc.allocate([session, sub, other])
        self.assertEqual(unlogged, Counter({"n": 3.0}))
        self.assertAlmostEqual(session["cost_alloc_usd"], 4.0)
        self.assertAlmostEqual(sub["cost_alloc_usd"], 6.0)
        self.assertEqual(other["cost_alloc_usd"], 1.0)


class Outcomes(unittest.TestCase):
    def file(self, text, suffix):
        fd, p = tempfile.mkstemp(suffix=suffix)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.addCleanup(os.remove, p)
        return p

    def test_read_outcomes(self):
        run = self.file(
            "# a comment\nrun:\n  status: done\n  counts:\n    accepted: 3\n    name: x\n- item\n",
            ".yaml",
        )
        words = self.file(
            "---\ntitle: t\n---\none two three\n%% a note %%\n## References\nfour five\n", ".md"
        )
        got = tc.read_outcomes(run, [words], ["a=2", "b=x"])
        self.assertEqual(
            got,
            {
                "run.status": "done",
                "run.counts.accepted": 3.0,
                f"words: {os.path.basename(words)}": 3.0,
                "a": 2.0,
                "b": "x",
            },
        )

    def test_render_outcomes(self):
        out = tc.render_outcomes(
            {"words: a.md": 2000.0, "run.status": "done", "rejected": 2.0},
            cost=10,
            tokens=4000,
            active_s=120,
        )
        self.assertIn("| words: a.md per 1,000 | 2000 | $5.00 | 2K | 1.0m |", out)
        self.assertIn("| run.status | done | | | |", out)
        self.assertIn("| rejected | 2 | | | |", out)


class Sections(unittest.TestCase):
    def test_render_calls(self):
        call = {
            "n": 1,
            "turn": 2,
            "context": 1000,
            "cumulative_processed": 2000,
            "result_tokens": 10,
            "resent": 0,
            "cause": "c",
            "call": "Read: a|b",
        }
        out = tc.render_calls({"calls": [call]})
        self.assertIn("| 1 | 2 | 1K | 2K | 10 | 0 | c | Read: a/b |", out)

    def test_render_overlap(self):
        a = {"path": "/x/a.jsonl", "targets": Counter({"/f.md": 2, "/only-a": 1})}
        b = {"path": "/x/b.jsonl", "targets": Counter({"/f.md": 1})}
        out = tc.render_overlap([a, b])
        self.assertIn("**a.jsonl and b.jsonl: 1 shared**", out)
        self.assertIn("- /f.md (2x / 1x)", out)
        self.assertIn("None found.", tc.render_overlap([a, {"path": "/x/c.jsonl", "targets": {}}]))
        many = Counter({f"/f{n:02d}": 1 for n in range(30)})
        out = tc.render_overlap([{"path": "/x/a.jsonl", "targets": many}] * 2)
        self.assertIn("- ... 5 more (see --json)", out)

    def test_render_time(self):
        r = {
            "time_s": {kind: 10 for kind in tc.TIME_KINDS},
            "thinking_s": 4,
            "span_s": 60,
            "harness": {
                "cost_usd": 1.5,
                "cost_usd_by_model": {"m": 1.0, "n": 0.5, "none": None},
                "api_s": 30,
                "api_without_retries_s": 20,
                "tool_s": 5,
                "session_s": 90,
            },
            "turn_durations": {"count": 2, "total_s": 45},
            "agents_finished": [
                {
                    "summary": 'Agent "Find x" completed',
                    "task_id": "t1",
                    "status": "completed",
                    "duration_s": 30,
                    "tool_uses": None,
                    "total_tokens": 3000,
                }
            ],
        }
        out = tc.render_time(r)
        self.assertIn("model 10s (thinking 4s)", out)
        self.assertIn("$1.50 (m $1.00, n $0.50); API 30s (20s without retries)", out)
        self.assertIn("harness turn records: 2 turns, 45s", out)
        self.assertIn("| Find x | completed | 30s | ? | 3K |", out)

    def test_render_extras(self):
        r = {
            "cost_usd": 1.0,
            "cost_usd_by_model": {"m": 1.0},
            "unpriced_turns_by_model": {"x": 1},
            "web_searches": 2,
            "cache_rebuilds": {
                "count": 1,
                "tokens": 5000,
                "extra_usd": 0.5,
                "after_idle": 1,
                "idle_extra_usd": 0.25,
            },
            "cache_ttl_s": 300,
            "errors": {"denied": 1},
            "asks": {"questions asked": 1},
            "effort_mix": {"high": 2},
        }
        out = tc.render_extras(r)
        self.assertIn("$1.00 (m $1.00); UNPRICED turns: {'x': 1}; web searches 2", out)
        self.assertIn("1 turns rewrote the cache (5K tokens, $0.50 over reading it)", out)
        self.assertIn("1 came after a gap over the 5.0m cache lifetime ($0.25)", out)
        self.assertIn("- errors: denied 1", out)
        self.assertIn("- the person pulled in: questions asked 1", out)
        self.assertIn("- effort by turn: high 2", out)


if __name__ == "__main__":
    unittest.main()
