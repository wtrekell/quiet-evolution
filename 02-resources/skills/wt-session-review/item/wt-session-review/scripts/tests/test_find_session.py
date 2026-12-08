#!/usr/bin/env python3
"""find_session.py finds the current session and the newest session of a working directory.

Run from the skill directory: python3 -m unittest discover -s scripts/tests
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)
import find_session as fs  # noqa: E402

PAD = "x" * 600  # a log under 500 bytes is treated as empty


class Finder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = Path(tmp.name)
        self.projects = self.config / "projects"
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.config)})
        env.start()
        self.addCleanup(env.stop)

    def log(self, folder, name, records, mtime=None):
        d = self.projects / folder
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{name}.jsonl"
        p.write_text("\n".join(records), encoding="utf-8")
        if mtime:
            os.utime(p, (mtime, mtime))
        return p


class ConfigDir(Finder):
    def test_env_names_the_directory(self):
        self.assertEqual(fs.config_dir(), self.config)

    def test_default_is_dot_claude_in_home(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": ""}):
            self.assertEqual(fs.config_dir(), Path.home() / ".claude")

    def test_project_folder_name(self):
        self.assertEqual(fs.sanitize_cwd_to_project_dir("/Users/a.b/My_Repo"), "-Users-a-b-My-Repo")


class LatestForCwd(Finder):
    def test_no_projects_folder(self):
        self.assertIsNone(fs.find_claude_code_session("/work/repo"))

    def test_newest_log_in_the_project_folder_and_empty_logs_skipped(self):
        self.log("-work-repo", "old", [PAD], mtime=1000)
        new = self.log("-work-repo", "new", [PAD], mtime=2000)
        self.log("-work-repo", "empty", ["{}"], mtime=3000)
        self.log("-work-other", "newer", [PAD], mtime=4000)
        got = fs.find_claude_code_session("/work/repo")
        self.assertEqual(
            got,
            {
                "source": "claude-code",
                "session_id": "new",
                "transcript_path": str(new),
                "mtime": 2000,
            },
        )

    def test_without_the_project_folder_the_cwd_record_decides(self):
        cwd = "/work/repo"
        rec = json.dumps({"cwd": cwd, "pad": PAD})
        hit = self.log("renamed", "hit", ["not json", rec], mtime=1000)
        self.log(
            "renamed", "elsewhere", [json.dumps({"cwd": "/work/other", "pad": PAD})], mtime=2000
        )
        self.log("renamed", "no-cwd", [PAD], mtime=3000)
        (self.projects / "stray-file").write_text("x", encoding="utf-8")
        got = fs.find_claude_code_session(cwd)
        self.assertEqual(got["session_id"], "hit")
        self.assertEqual(got["transcript_path"], str(hit))

    def test_log_that_cannot_be_opened_is_skipped(self):
        cwd = "/work/repo"
        self.log("renamed", "hit", [json.dumps({"cwd": cwd, "pad": PAD})])
        with mock.patch.object(Path, "open", side_effect=OSError("no access")):
            self.assertIsNone(fs.find_claude_code_session(cwd))
        self.assertEqual(fs.find_claude_code_session(cwd)["session_id"], "hit")

    def test_no_log_for_the_cwd(self):
        self.log("renamed", "elsewhere", [json.dumps({"cwd": "/work/other", "pad": PAD})])
        self.assertIsNone(fs.find_claude_code_session("/work/repo"))


class Current(Finder):
    def test_no_session_id_in_the_environment(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
            self.assertIsNone(fs.find_current_session())

    def test_one_log_with_the_session_id(self):
        p = self.log("-work-repo", "abc", [PAD], mtime=1000)
        self.log("-work-repo", "other", [PAD])
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "abc"}):
            self.assertEqual(fs.project_logs("abc"), [p])
            self.assertEqual(
                fs.find_current_session(),
                {
                    "source": "claude-code",
                    "session_id": "abc",
                    "transcript_path": str(p),
                    "mtime": 1000,
                },
            )

    def test_missing_or_ambiguous_log_is_no_session(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "abc"}):
            self.projects.mkdir()
            self.assertIsNone(fs.find_current_session())
            self.log("-work-repo", "abc", [PAD])
            self.log("-work-copy", "abc", [PAD])
            self.assertIsNone(fs.find_current_session())


if __name__ == "__main__":
    unittest.main()
