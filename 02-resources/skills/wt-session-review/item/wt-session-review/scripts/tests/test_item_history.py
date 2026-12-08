"""Tests for item_history.py, on small item folders in a scratch directory."""

import contextlib
import io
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
import item_history as ih  # noqa: E402

SPEC = {"name": "my-repo", "terms": [], "paths": ["*/repositories/my-repo/*"], "exclude": []}
TSV_HEAD = "session\trelation\titem events\tchanges\treads\tmentions\tagents\tfirst\tlast\n"
SCRATCH_PATH = "/private/tmp/claude-501/x/scratchpad/a.md"
DEMO = "11101000-demo"  # the session folder the Digest tests capture, and so its row id


def change(path, action="modify", time="2026-11-10T10:00:00Z", cmd=""):
    return {
        "time": time,
        "action": action,
        "tool": "Edit",
        "path": path,
        "rel": os.path.basename(path),
        "line": 5,
        "log": "s.jsonl",
        "cmd": cmd,
    }


def row(rid, changes, session, shellw=(), reqs=("Update the notes",), kind="project"):
    return {
        "id": rid,
        "item": "my-repo",
        "kind": kind,
        "session": session,
        "relation": "changed",
        "first": "2026-11-10T10:00:00Z",
        "last": "2026-11-10T11:00:00Z",
        "transcript": "s.md",
        "changes": changes,
        "shellw": list(shellw),
        "reqs": list(reqs),
        "steps": ["Edit notes"],
    }


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def jsonl(items):
    return "".join(json.dumps(x) + "\n" for x in items)


def quiet(fn, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        fn(*args)
    return out.getvalue()


class ItemFolder(unittest.TestCase):
    """An item folder with item.json, sessions.tsv and a history/rows.json written directly."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, "my-repo")
        self.rows = [
            row("E0001", [change("/Users/x/Repositories/my-repo/notes.md")], "s1"),
            row("E0002", [change(SCRATCH_PATH)], "s2"),  # scratch only: left out
            row(
                "E0003",
                [change("/Users/x/Repositories/my-repo/b.md", time="2026-11-12T10:00:00Z")],
                "s3",
            ),
        ]
        self.write_item(SPEC)
        sessions = "".join(
            "%s\tchanged\t1\t1\t0\t0\t1\t2026-11-10T10:00:00Z\t2026-11-10T11:00:00Z\n" % s
            for s in ("s1", "s2", "s3")
        )
        write(os.path.join(self.dir, "sessions.tsv"), TSV_HEAD + sessions)
        self.summaries(
            "chunk-01",
            [
                {"id": "E0001", "summary": "Edited the notes."},
                {
                    "id": "E0003",
                    "summary": "Wrote b.md in /tmp/claude-501/-Users-x/"
                    "1bf42153-1a34-4edb-9f68-43d903891ffe/scratchpad/ first.",
                },
            ],
        )

    def tearDown(self):
        self.tmp.cleanup()

    def write_item(self, spec, rows=None):
        write(os.path.join(self.dir, "item.json"), json.dumps(spec))
        write(ih.hist(self.dir, "rows.json"), json.dumps({"rows": rows or self.rows}))

    def summaries(self, name, items):
        write(ih.hist(self.dir, "summaries", name + ".jsonl"), jsonl(items))

    def history(self):
        return ih.History(self.dir)

    def read(self, *parts):
        with open(os.path.join(self.dir, *parts)) as f:
            return f.read()


class Build(ItemFolder):
    def test_history_lists_settled_changes_and_leaves_out_scratch(self):
        out = quiet(ih.build, self.dir)
        self.assertIn("missing summaries 0 over 50 words 0 naming unlogged files 0", out)
        doc = self.read("history.md")
        self.assertTrue(doc.startswith("# my-repo: history\n"))
        self.assertIn("```mermaid", doc)
        self.assertIn("Edited the notes.", doc)
        self.assertIn("](sessions/s1/s.md)", doc)
        self.assertNotIn("sessions/s2/", doc)
        self.assertIn("3 captured sessions, 2 on the timeline; 1 not listed", doc)
        self.assertNotIn("claude-501", doc)  # a scratchpad path is shortened
        report = json.loads(self.read("history", "build-report.json"))
        self.assertEqual(report, {"missing": [], "over": [], "unlogged": []})

    def test_missing_summary_gets_a_fallback_and_is_reported(self):
        self.summaries("chunk-01", [])
        quiet(ih.build, self.dir)
        self.assertIn("Logged changes: 1 modify. Files: `notes.md`.", self.read("history.md"))
        report = json.loads(self.read("history", "build-report.json"))
        self.assertEqual(report["missing"], ["E0001", "E0003"])

    def test_summary_naming_a_file_outside_the_evidence_is_reported(self):
        h = self.history()
        r = h.rows[0]
        self.assertEqual(ih.unlogged_files(r, "Edited `notes.md` and `~/x/my-repo/notes.md`."), [])
        self.assertEqual(ih.unlogged_files(r, "Edited `other/plan.md`."), ["other/plan.md"])
        h.sums["E0001"] = "Edited `invented.md`."
        h.summary(r)
        self.assertEqual(h.unlogged, ["E0001"])

    def test_long_summary_is_cut_to_whole_sentences(self):
        h = self.history()
        h.sums["E0001"] = ("One two three four five six seven eight nine ten. " * 6).strip()
        s = h.summary(h.rows[0])
        self.assertLessEqual(ih.words(s), 50)
        self.assertTrue(s.endswith("."))
        self.assertEqual(h.over, ["E0001"])
        h.sums["E0001"] = "word " * 60
        self.assertTrue(h.summary(h.rows[0]).endswith("…"))

    def test_later_summary_files_override_earlier_ones(self):
        self.summaries("chunk-02", [{"id": "E0001", "summary": "Rewrote the notes."}])
        self.assertEqual(self.history().sums["E0001"], "Rewrote the notes.")

    def test_changes_within_keeps_only_matching_paths(self):
        rows = [
            row(
                "E0001",
                [
                    change("/Users/x/Repositories/my-repo/a.md"),
                    change("/Users/x/Repositories/my-repo-site/b.md"),
                ],
                "s1",
            )
        ]
        self.write_item({**SPEC, "changes_within": ["*/repositories/my-repo/*"]}, rows)
        (r,) = self.history().rows
        self.assertEqual([c["rel"] for c in r["changes"]], ["a.md"])

    def test_shell_only_rows(self):
        rows = [
            row("E0001", [], "s1", shellw=["Generate notes"]),
            row("E0002", [], "s2", shellw=["Write " + SCRATCH_PATH]),  # scratch only
            row("E0003", [], "s3", shellw=["Build"], reqs=["Deploy my-repo-site"]),
            row("E0004", [change(SCRATCH_PATH)], "s4", shellw=["Build"]),  # had a change
        ]
        self.write_item({**SPEC, "unrelated": ["my-repo-site"]}, rows)
        self.assertEqual([r["id"] for r in self.history().shown], ["E0001"])
        quiet(ih.build, self.dir)
        self.assertIn("_(shell commands only)_", self.read("history.md"))

    def test_library_item_counts_only_settled_changes_and_shows_versions(self):
        library = {"type": "skills", "versions": ["skills/261101-100000/my-skill_v1.0.0"]}
        library["versions"].append("skills/261115-100000/my-skill_v2.0.0")
        rows = [
            row("E0001", [change("/r/skills/my-skill/SKILL.md")], "s1", kind="library"),
            row("E0002", [], "s2", shellw=["Run it"], kind="library"),
        ]
        self.write_item({**SPEC, "name": "my-skill", "library": library}, rows)
        self.assertEqual([r["id"] for r in self.history().shown], ["E0001"])
        quiet(ih.build, self.dir)
        doc = self.read("history.md")
        self.assertIn("v1.0.0 in the item library :milestone, t1, 2026-11-01, 0d", doc)
        self.assertIn("v2.0.0 in the item library :milestone", doc)
        self.assertNotIn("not on record", doc)

    def test_long_timeline_is_split_by_month(self):
        rows = []
        for n in range(32):
            r = row("E%04d" % (n + 1), [change("/x/my-repo/a.md")], "s%d" % n)
            r["first"] = "2026-%02d-10T10:00:00Z" % (10 + n % 2)
            rows.append(r)
        self.write_item(SPEC, rows)
        quiet(ih.build, self.dir)
        doc = self.read("history.md")
        self.assertIn("  - [2026-10](#2026-10)", doc)
        self.assertIn("### 2026-11", doc)


class Origin(ItemFolder):
    def gantt(self, **keys):
        self.write_item({**SPEC, **keys})
        return self.history().gantt("t")

    def test_date(self):
        origin = {"date": "2026-11-01", "label": "First commit abc Set up", "note": "From git."}
        text, notes = self.gantt(origin=origin)
        self.assertIn("    First commit abc Set up :milestone, t1, 2026-11-01, 0d", text)
        self.assertIn("From git.", notes)

    def test_first_session(self):
        text, notes = self.gantt(origin={"first_session": "Built from nothing."})
        self.assertIn("Original version created in the first captured session", text)
        self.assertIn("Built from nothing.", notes)

    def test_folder_created_before_the_first_change(self):
        with mock_stat("2026-10-01"):
            text, notes = self.gantt(origin={"folder": self.tmp.name})
        self.assertIn(" created on this Mac :milestone, t1, 2026-10-01, 0d", text)
        self.assertTrue(any("was created on this Mac (2026-10-01)" in n for n in notes))

    def test_folder_created_after_the_first_change_does_not_count(self):
        with mock_stat("2026-12-01"):
            _, notes = self.gantt(origin={"folder": self.tmp.name})
        self.assertTrue(notes[0].startswith(ih.NO_ORIGIN + " The earliest state on record"))

    def test_note_and_no_note(self):
        _, notes = self.gantt(origin={"note": "The repository is gone."})
        self.assertTrue(notes[0].startswith("The repository is gone. The earliest state"))
        _, notes = self.gantt(origin={"note": ""})
        self.assertFalse(any("earliest state" in n for n in notes))
        _, notes = self.gantt()
        self.assertTrue(notes[0].startswith(ih.NO_ORIGIN))

    def test_milestones(self):
        milestone = {"date": "2026-11-02", "label": "First copy", "note": "Copied."}
        text, notes = self.gantt(milestones=[milestone])
        self.assertIn("    First copy :milestone, t1, 2026-11-02, 0d", text)
        self.assertIn("Copied.", notes)

    @unittest.skipUnless(shutil.which("git"), "git is not installed")
    def test_repo_first_commit(self):
        repo = os.path.join(self.tmp.name, "repo")
        os.makedirs(repo)
        env = {
            **os.environ,
            "GIT_AUTHOR_DATE": "2026-11-01T10:00:00+00:00",
            "GIT_COMMITTER_DATE": "2026-11-01T10:00:00+00:00",
        }
        who = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        for args in (["init", "-q"], [*who, "commit", "-q", "--allow-empty", "-m", "Start"]):
            subprocess.run(["git", "-C", repo, *args], env=env, check=True)
        text, notes = self.gantt(origin={"repo": repo})
        self.assertRegex(text, r"First commit \w+ Start :milestone, t1, 2026-11-01, 0d")
        self.assertRegex(
            notes[0], r"^The original version is the first commit of `.*repo` \(\w+, 1 commits"
        )


@contextlib.contextmanager
def mock_stat(date):
    real = ih.subprocess.run

    def fake(cmd, **kw):
        if cmd[0] == "stat":
            return subprocess.CompletedProcess(cmd, 0, stdout=date + "\n")
        return real(cmd, **kw)

    ih.subprocess.run = fake
    try:
        yield
    finally:
        ih.subprocess.run = real


class Digest(unittest.TestCase):
    """digest on one captured item: reads the capture files and the session's log."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, "my-repo")
        folder = os.path.join(self.dir, "sessions", "11101000-demo")
        write(os.path.join(self.dir, "item.json"), json.dumps(SPEC))
        write(
            os.path.join(self.dir, "sessions.tsv"),
            TSV_HEAD
            + "11101000-demo\tchanged\t3\t2\t0\t1\t1\t2026-11-10T10:00:00Z\t2026-11-10T10:05:00Z\n"
            + "11111000-read\tread\t1\t0\t1\t0\t1\t2026-11-11T10:00:00Z\t2026-11-11T10:00:00Z\n",
        )
        base = {"session": "11101000-demo", "agent": "main", "log": "s.jsonl", "item": True}
        path = "/Users/x/Repositories/my-repo/"
        events = [
            {
                **base,
                "line": 2,
                "time": "2026-11-10T10:01:00Z",
                "tool": "Bash",
                "action": "shell-write",
                "path": None,
                "certain": False,
                "command": "python3 gen.py my-repo",
            },
            {**base, "line": 3, "time": "2026-11-10T10:02:00Z", "tool": "Write"}
            | {"action": "create", "path": path + "a.md", "diff": False},
            # The same call twice is kept once.
            {**base, "line": 3, "time": "2026-11-10T10:02:00Z", "tool": "Write"}
            | {"action": "create", "path": path + "a.md", "diff": False},
            # No extension and never edited by a file tool: not a file.
            {**base, "line": 2, "time": "2026-11-10T10:01:00Z", "tool": "Bash"}
            | {"action": "modify", "path": path + "build", "certain": True},
            # A path holding a variable is not settled.
            {**base, "line": 4, "time": "2026-11-10T10:03:00Z", "tool": "Bash"}
            | {"action": "delete", "path": path + "$OLD", "certain": False},
        ]
        write(os.path.join(self.dir, "events.jsonl"), jsonl(events))
        log = [
            {"type": "user", "message": {"role": "user", "content": "Generate the notes"}},
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {
                            "type": "tool_use",
                            "name": "Bash",
                            "input": {"command": "python3 gen.py my-repo", "description": "Gen"},
                        }
                    ]
                },
            },
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}},
            {"type": "user", "isMeta": True, "message": {"content": "<system-reminder>x"}},
        ]
        write(os.path.join(folder, "s.jsonl"), jsonl(log))
        write(os.path.join(folder, "s.md"), "# session\n")

    def tearDown(self):
        self.tmp.cleanup()

    def summaries(self, name, items):
        write(ih.hist(self.dir, "summaries", name + ".jsonl"), jsonl(items))

    def test_digest_writes_rows_and_chunks(self):
        out = quiet(ih.digest, self.dir)
        self.assertIn("my-repo: 1 rows, 1 on the timeline", out)
        self.assertIn("1 entries to summarize in 1 chunks: chunk-01.md", out)
        with open(ih.hist(self.dir, "rows.json")) as f:
            (r,) = json.load(f)["rows"]
        self.assertEqual((r["id"], r["session"], r["transcript"]), (DEMO, DEMO, "s.md"))
        self.assertEqual([(c["action"], c["rel"]) for c in r["changes"]], [("create", "a.md")])
        self.assertEqual(
            (r["shellw"], r["reqs"], r["steps"]), (["Gen"], ["Generate the notes"], ["Gen"])
        )
        with open(ih.hist(self.dir, "digests", "chunk-01.md")) as f:
            text = f.read()
        self.assertIn("### %s\nitem: my-repo (project or repository)" % DEMO, text)
        self.assertIn("created: `a.md`", text)
        self.assertIn("- Generate the notes", text)

    def test_rerun_lists_only_rows_still_to_summarize(self):
        quiet(ih.digest, self.dir)
        self.summaries("chunk-01", [{"id": DEMO, "summary": "Created `a.md`."}])
        self.assertIn("0 entries to summarize in 0 chunks\n", quiet(ih.digest, self.dir))
        for bad in (
            "Created `a.md` in scratchpad.",
            "Created `plan.md`.",
            "Created `a.md` in /tmp/x.",
        ):
            self.summaries("chunk-01", [{"id": DEMO, "summary": bad}])
            self.assertIn(
                "1 entries to summarize in 1 chunks: chunk-02.md", quiet(ih.digest, self.dir)
            )
        self.summaries("chunk-02", [{"id": DEMO, "summary": "Created `a.md`."}])
        self.assertIn("0 entries", quiet(ih.digest, self.dir))

    def test_rerun_after_a_session_is_added_keeps_summaries_attached(self):
        quiet(ih.digest, self.dir)
        self.summaries("chunk-01", [{"id": DEMO, "summary": "Created `a.md`."}])
        early = "11091000-early"  # sorts before the summarized session
        with open(os.path.join(self.dir, "sessions.tsv"), "a") as f:
            f.write(
                "%s\tchanged\t1\t1\t0\t0\t1\t2026-11-09T10:00:00Z\t2026-11-09T10:05:00Z\n" % early
            )
        event = {
            "session": early,
            "agent": "main",
            "log": "s.jsonl",
            "item": True,
            "line": 1,
            "time": "2026-11-09T10:01:00Z",
            "tool": "Write",
            "action": "create",
            "path": "/Users/x/Repositories/my-repo/c.md",
            "diff": False,
        }
        with open(os.path.join(self.dir, "events.jsonl"), "a") as f:
            f.write(json.dumps(event) + "\n")
        self.assertIn("1 entries to summarize in 1 chunks: chunk-02.md", quiet(ih.digest, self.dir))
        with open(ih.hist(self.dir, "digests", "chunk-02.md")) as f:
            self.assertTrue(f.read().startswith("### %s\n" % early))
        quiet(ih.build, self.dir)
        with open(os.path.join(self.dir, "history.md")) as f:
            self.assertRegex(f.read(), r"\[`%s`\]\([^)]*\) \| Created `a.md`\. \|" % DEMO)

    def test_summary_matching_unrelated_is_redone(self):
        with open(os.path.join(self.dir, "item.json"), "w") as f:
            json.dump({**SPEC, "unrelated": ["my-repo-site"]}, f)
        self.summaries("chunk-01", [{"id": DEMO, "summary": "Created `a.md` for my-repo-site."}])
        self.assertIn("1 entries", quiet(ih.digest, self.dir))

    def test_command_line(self):
        script = os.path.join(SCRIPTS, "item_history.py")
        for command in ("digest", "build"):
            result = subprocess.run(
                [sys.executable, "-I", script, self.dir, command],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("missing summaries 1", result.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "history.md")))


class Helpers(unittest.TestCase):
    def test_text_helpers(self):
        self.assertEqual(ih.clean('a: "b" | c'), "a b c")
        self.assertEqual(ih.clean("x" * 80, 10), "…" + "x" * 9)
        self.assertEqual(ih.cut("abcdef", 3), "abc…")
        self.assertEqual(ih.plist(["a", "a", "b"]), "`a` ×2, `b`")
        many = ["d%d/f.md" % n for n in range(12)]
        self.assertEqual(ih.plist(many).count("1 files in"), 8)
        self.assertEqual(ih.anchor("2026-11 Notes"), "2026-11-notes")

    def test_versions_and_runs(self):
        self.assertEqual(ih.vdate("skills/261106-133013/name_v2.0.0"), "2026-11-06")
        self.assertIsNone(ih.vdate("skills/name_v2.0.0"))
        self.assertEqual(ih.vlabel("skills/261106-133013/name_v2.0.0"), "v2.0.0")
        days = [("2026-11-01", 1), ("2026-11-02", 2), ("2026-11-10", 1)]
        self.assertEqual(
            ih.runs(days), [["2026-11-01", "2026-11-02", 3], ["2026-11-10", "2026-11-10", 1]]
        )
        self.assertEqual(ih.runs(days, cap=1), [["2026-11-01", "2026-11-10", 4]])

    def test_cores_and_rel(self):
        cs = ih.cores({"paths": ["*/repositories/my-repo/*"], "terms": []})
        self.assertEqual(cs, ["repositories/my-repo"])
        self.assertEqual(ih.rel("/Users/x/Repositories/my-repo/a/b.md", cs), "a/b.md")
        self.assertEqual(ih.rel("/Users/x/other/c.md", cs), "~/other/c.md")
        self.assertEqual(ih.cores({"terms": ["my-skill"]}), ["/my-skill/"])

    def test_prompt_at_takes_the_last_prompt_before_the_line(self):
        prompts = [(1, "first"), (10, "second")]
        self.assertEqual(ih.prompt_at(prompts, 5), "first")
        self.assertEqual(ih.prompt_at(prompts, 10), "second")
        self.assertIsNone(ih.prompt_at(prompts, 0))

    def test_prompt_text(self):
        command = "<command-name>/review</command-name><command-args>all</command-args>"
        self.assertEqual(
            ih.prompt_text({"type": "user", "message": {"content": command}}), "/review all"
        )
        self.assertIsNone(ih.prompt_text({"type": "user", "message": {"content": "Caveat: x"}}))

    def test_kind_label(self):
        self.assertEqual(ih.kind_label(SPEC), "project or repository")
        self.assertEqual(ih.kind_label({"library": {"type": "skills"}}), "skill library item")


if __name__ == "__main__":
    unittest.main()
