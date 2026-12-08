#!/usr/bin/env python3
"""check_automation.py passes a clean setup and catches one defect per check.

Run from the skill directory: python3 -m unittest discover -s scripts/tests
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import ClassVar

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "check_automation.py")
FIXTURES = os.path.join(HERE, "fixtures")


def run(target, *args, home=os.path.join(FIXTURES, "home")):  # noqa: B008 constant path, evaluated once
    env = dict(os.environ, HOME=home)
    return subprocess.run(
        [sys.executable, "-I", SCRIPT, target, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )


def rows(res, kind):
    return [line.split("\t") for line in res.stdout.splitlines() if line.startswith(kind + "\t")]


def sandboxed():
    return sys.platform == "darwin" and shutil.which("sandbox-exec") is not None


class Clean(unittest.TestCase):
    def test_static_has_no_findings(self):
        res = run(os.path.join(FIXTURES, "clean"))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(rows(res, "FINDING"), [])
        self.assertIn("summary: 0 finding(s)", res.stdout)

    def test_run_has_no_findings_and_records_each_hook(self):
        res = run(os.path.join(FIXTURES, "clean"), "--run")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(len([r for r in rows(res, "RAN") if "payload(s)" in r[3]]), 3)
        self.assertIn("3 hook(s) run", res.stdout)

    def test_star_matcher_is_valid(self):
        res = run(os.path.join(FIXTURES, "star-matcher"))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(rows(res, "FINDING"), [])


class Defects(unittest.TestCase):
    CASES: ClassVar[dict] = {
        "bad-json": ("json", "does not parse"),
        "unknown-event": ("event", "PreTooluse: unknown hook event"),
        "unknown-event-frontmatter": ("event", "PostTooluse: unknown hook event"),
        "bad-regex": ("matcher", "'Bash(' is not a valid regex"),
        "missing-script": ("script-path", "missing.sh' does not exist"),
        "not-executable": ("executable", "is not executable"),
        "relative-path": (
            "relative-path",
            "'.claude/hooks/rel.py' depends on the working directory",
        ),
        "python-syntax": ("python-syntax", "line 1:"),
        "typescript-syntax": ("typescript-syntax", "ERR_UNSUPPORTED_TYPESCRIPT_SYNTAX"),
        "bad-permission": ("permission", 'malformed rule "Bash(git push"'),
        "bad-yaml-agent": ("frontmatter", "YAML does not parse"),
        "status-message": (
            "noise",
            "statusMessage 'Checking commands...' shows on every Bash call",
        ),
    }

    def test_each_defect_is_the_only_finding(self):
        for case, (check, message) in self.CASES.items():
            with self.subTest(case=case):
                res = run(os.path.join(FIXTURES, case))
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                found = rows(res, "FINDING")
                self.assertEqual(len(found), 1, res.stdout)
                self.assertEqual(found[0][2], check)
                self.assertIn(message, found[0][3])

    def test_shellcheck_error_is_found_or_reported_skipped(self):
        res = run(os.path.join(FIXTURES, "shellcheck-error"))
        if shutil.which("shellcheck"):
            self.assertEqual(res.returncode, 1, res.stdout)
            self.assertEqual([r[2] for r in rows(res, "FINDING")], ["shellcheck"])
        else:
            self.assertEqual(rows(res, "FINDING"), [])
            self.assertEqual(
                [r[2:] for r in rows(res, "SKIPPED")], [["shellcheck", "shellcheck not installed"]]
            )
            self.assertIn("1 skipped check(s)", res.stdout)

    def test_non_json_stdout_is_caught_only_with_run(self):
        target = os.path.join(FIXTURES, "run-non-json")
        self.assertEqual(rows(run(target), "FINDING"), [])
        res = run(target, "--run")
        self.assertEqual(res.returncode, 1, res.stdout)
        found = rows(res, "FINDING")
        self.assertEqual([r[2] for r in found], ["run"])
        self.assertIn("stdout is not JSON: checked it", found[0][3])

    def test_project_hook_acting_outside_its_project_is_caught(self):
        target = os.path.join(FIXTURES, "run-outside")
        settings = os.path.join(target, ".claude", "settings.json")
        with open(settings, encoding="utf-8") as fh:
            before = fh.read()
        res = run(target, "--run")
        with open(settings, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), before, "the project file was written")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        found = rows(res, "FINDING")
        self.assertEqual([r[2] for r in found], ["scope"], res.stdout)
        self.assertIn(".py: exit 2, lint: unused import", found[0][3])
        self.assertIn(".json: changed the file", found[0][3])
        if sandboxed():
            refused = [r for r in rows(res, "SKIPPED") if "project file .json" in r[3]]
            self.assertEqual(len(refused), 1, res.stdout)
            self.assertIn("which --run refuses", refused[0][3])

    def test_ask_reason_is_shown_for_sample_commits(self):
        res = run(os.path.join(FIXTURES, "run-ask"), "--run")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        ran = {r[3].split(":", 1)[0]: r[3] for r in rows(res, "RAN")}
        heredoc = ran["hooks.PreToolUse[0].hooks[0] (PreToolUse, heredoc commit)"]
        self.assertIn("ask: commit: git commit -m", heredoc)
        self.assertIn("Sample subject", heredoc)
        self.assertIn("4 payload(s), 2 silent pass(es)", " ".join(ran.values()))


class HookPractice(unittest.TestCase):
    def test_blocking_events_without_on_failure_block_fail_open(self):
        res = run(os.path.join(FIXTURES, "fail-open"))
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        found = rows(res, "FINDING")
        self.assertEqual({r[2] for r in found}, {"fail-open"}, res.stdout)
        # async, onFailure: block, PostToolUse, Stop and SubagentStop hooks are left out
        self.assertEqual(
            sorted((os.path.basename(r[1]), r[3].split(":")[0]) for r in found),
            [
                ("open.md", "hooks.PermissionRequest[0].hooks[0]"),
                ("settings.json", "hooks.PreToolUse[0].hooks[0]"),
                ("settings.json", "hooks.UserPromptSubmit[0].hooks[0]"),
            ],
        )

    def test_hook_script_without_a_test_is_untested(self):
        res = run(os.path.join(FIXTURES, "untested-hook"))
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        found = rows(res, "FINDING")
        self.assertEqual(
            [(os.path.basename(r[1]), r[2]) for r in found],
            [("no-test.py", "untested-hook")],
            res.stdout,
        )
        self.assertIn(
            "no test_no_test.py beside it or in tests/, and no tests/no-test-test.sh", found[0][3]
        )

    def test_user_hook_run_through_an_interpreter_resolves_to_its_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = os.path.join(tmp, "home")
            hooks = os.path.join(home, ".claude", "hooks")
            os.makedirs(hooks)
            for name in ("guard-me.py", "tested.py", "test_tested.py"):
                with open(os.path.join(hooks, name), "w") as fh:
                    fh.write("import sys\n")
            with open(os.path.join(home, ".claude", "settings.json"), "w") as fh:
                json.dump(
                    {
                        "hooks": {
                            "PostToolUse": [
                                {
                                    "hooks": [
                                        {
                                            "type": "command",
                                            "command": "python3 -I ~/.claude/hooks/guard-me.py",
                                        },
                                        {
                                            "type": "command",
                                            "command": "python3 -I ~/.claude/hooks/tested.py",
                                        },
                                    ]
                                }
                            ]
                        }
                    },
                    fh,
                )
            res = run(tmp, home=home)
        found = rows(res, "FINDING")
        self.assertEqual(
            [(r[1], r[2]) for r in found],
            [(os.path.join(hooks, "guard-me.py"), "untested-hook")],
            res.stdout,
        )

    def test_plugin_hooks_are_left_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = os.path.join(tmp, "home")
            plugin = os.path.join(tmp, "plugin")
            os.makedirs(os.path.join(home, ".claude", "plugins"))
            os.makedirs(os.path.join(plugin, "hooks"))
            with open(
                os.path.join(home, ".claude", "plugins", "installed_plugins.json"), "w"
            ) as fh:
                json.dump({"plugins": {"p@m": [{"installPath": plugin}]}}, fh)
            with open(os.path.join(plugin, "hooks", "guard.py"), "w") as fh:
                fh.write("import sys\n")
            with open(os.path.join(plugin, "hooks", "hooks.json"), "w") as fh:
                json.dump(
                    {
                        "hooks": {
                            "PreToolUse": [
                                {
                                    "matcher": "Bash",
                                    "hooks": [
                                        {
                                            "type": "command",
                                            "command": "python3 -I ${CLAUDE_PLUGIN_ROOT}/hooks/guard.py",
                                        }
                                    ],
                                }
                            ]
                        }
                    },
                    fh,
                )
            res = run(tmp, home=home)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(rows(res, "FINDING"), [])


class Unused(unittest.TestCase):
    def test_unregistered_hook_scripts_are_orphans_and_helpers_and_tests_are_not(self):
        res = run(os.path.join(FIXTURES, "orphan-hook"))
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        found = rows(res, "FINDING")
        self.assertEqual({r[2] for r in found}, {"orphan-hook"}, res.stdout)
        self.assertEqual(
            sorted(os.path.basename(r[1]) for r in found), ["check_edit.py", "stale.py"]
        )

    def exec_form_project(self, tmp, args):
        hooks = os.path.join(tmp, ".claude", "hooks")
        os.makedirs(hooks)
        with open(os.path.join(hooks, "fence.py"), "w") as fh:
            fh.write("import json, sys\njson.load(sys.stdin)\nprint(json.dumps({}))\n")
        with open(os.path.join(hooks, "test_fence.py"), "w") as fh:
            fh.write("import sys\n")
        with open(os.path.join(tmp, ".claude", "settings.json"), "w") as fh:
            json.dump(
                {
                    "hooks": {
                        "PreToolUse": [
                            {
                                "matcher": "*",
                                "hooks": [
                                    {
                                        "type": "command",
                                        "command": "python3",
                                        "args": args,
                                        "onFailure": "block",
                                    }
                                ],
                            }
                        ]
                    }
                },
                fh,
            )

    def test_hook_registered_in_exec_form_args_is_not_an_orphan(self):
        for extra in ((), ("--run",) if sandboxed() else ()):
            with tempfile.TemporaryDirectory() as tmp:
                self.exec_form_project(tmp, ["${CLAUDE_PROJECT_DIR}/.claude/hooks/fence.py"])
                res = run(tmp, *extra)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(rows(res, "FINDING"), [], res.stdout)

    def test_exec_form_args_that_are_not_strings_are_a_structure_finding(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.exec_form_project(tmp, [1])
            res = run(tmp)
        found = rows(res, "FINDING")
        self.assertEqual([r[2] for r in found], ["structure", "orphan-hook"], res.stdout)
        self.assertIn(".args is not a list of strings", found[0][3])

    def test_dead_skill_reference_is_listed_for_review_not_as_a_finding(self):
        res = run(os.path.join(FIXTURES, "dead-reference"))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        review = rows(res, "REVIEW")
        self.assertEqual(len(review), 1, res.stdout)
        self.assertEqual(review[0][2], "dead-reference")
        self.assertIn("`references/gone.md` resolves to no file", review[0][3])
        self.assertIn("1 to review", res.stdout)


class Definitions(unittest.TestCase):
    def findings(self, case):
        res = run(os.path.join(FIXTURES, case))
        return res, sorted((r[2], r[3]) for r in rows(res, "FINDING"))

    def test_valid_agent_and_skill_have_no_findings_or_reviews(self):
        res, found = self.findings("good-definitions")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(found, [])
        self.assertEqual(rows(res, "REVIEW"), [], res.stdout)

    def test_bad_agent_fields_model_and_tool_are_found(self):
        res, found = self.findings("bad-agent")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertEqual(
            [c for c, _ in found], ["agent-frontmatter", "agent-frontmatter", "tool-name"]
        )
        self.assertIn("model 'gpt-4'", found[0][1])
        self.assertIn("unknown field 'tool'", found[1][1])
        self.assertIn("tools: 'Grpe'", found[2][1])

    def test_bad_skill_fields_context_and_tool_are_found(self):
        res, found = self.findings("bad-skill")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertEqual(
            [c for c, _ in found], ["skill-frontmatter", "skill-frontmatter", "tool-name"]
        )
        self.assertIn("context 'forked'", found[0][1])
        self.assertIn("unknown field 'allowed_tools'", found[1][1])
        self.assertIn("allowed-tools: 'Raed'", found[2][1])

    def test_missing_and_manual_only_preloads_are_found(self):
        res, found = self.findings("skill-preload")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertEqual([c for c, _ in found], ["skill-preload", "skill-preload"])
        self.assertIn("'gone' is not a user or project skill", found[0][1])
        self.assertIn("'manual' sets disable-model-invocation", found[1][1])

    def test_inherited_tools_search_tools_and_long_skills_are_listed_for_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            agents = os.path.join(tmp, ".claude", "agents")
            skill = os.path.join(tmp, ".claude", "skills", "long")
            os.makedirs(agents)
            os.makedirs(skill)
            with open(os.path.join(agents, "all.md"), "w") as fh:
                fh.write("---\nname: all\ndescription: Inherits every tool.\n---\n")
            with open(os.path.join(agents, "search.md"), "w") as fh:
                fh.write(
                    "---\nname: search\ndescription: Searches.\ntools: Read, Grep, Glob\n---\n"
                )
            with open(os.path.join(skill, "SKILL.md"), "w") as fh:
                fh.write("---\nname: long\ndescription: Long.\n---\n" + "line\n" * 600)
            res = run(tmp)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(
            sorted(r[2] for r in rows(res, "REVIEW")),
            ["inherits-tools", "search-tools", "skill-length"],
            res.stdout,
        )


class Discovery(unittest.TestCase):
    def test_installed_plugin_hooks_are_checked_with_plugin_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = os.path.join(tmp, "home")
            plugin = os.path.join(tmp, "plugin")
            os.makedirs(os.path.join(home, ".claude", "plugins"))
            os.makedirs(os.path.join(plugin, "hooks"))
            with open(
                os.path.join(home, ".claude", "plugins", "installed_plugins.json"), "w"
            ) as fh:
                json.dump({"plugins": {"p@m": [{"installPath": plugin}]}}, fh)
            with open(os.path.join(plugin, "hooks", "hooks.json"), "w") as fh:
                json.dump(
                    {
                        "hooks": {
                            "Stop": [
                                {
                                    "hooks": [
                                        {
                                            "type": "command",
                                            "command": "${CLAUDE_PLUGIN_ROOT}/hooks/gone.sh",
                                        }
                                    ]
                                }
                            ]
                        }
                    },
                    fh,
                )
            res = run(tmp, home=home)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        found = rows(res, "FINDING")
        self.assertEqual([r[2] for r in found], ["script-path"])
        self.assertIn(os.path.join(plugin, "hooks", "gone.sh"), found[0][3])

    def test_user_scope_target_is_scanned_once(self):
        res = run(os.path.join(FIXTURES, "home"))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("1 file(s) scanned", res.stdout)


class Compare(unittest.TestCase):
    TARGET = os.path.join(FIXTURES, "compare")
    NEW = os.path.join(TARGET, ".claude", "hooks", "ask.py")
    OLD = os.path.join(TARGET, "old-ask.py")

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="automation-check-test-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        logs = os.path.join(
            self.home,
            ".claude",
            "projects",
            "".join(c if c.isalnum() else "-" for c in self.TARGET),
        )
        os.makedirs(logs)
        calls = [
            ("Bash", {"command": "git push origin main"}),
            ("Bash", {"command": "git push origin main"}),
            ("Read", {"file_path": "/x"}),
        ]
        with open(os.path.join(logs, "session.jsonl"), "w", encoding="utf-8") as fh:
            for name, tool_input in calls:
                fh.write(
                    json.dumps(
                        {
                            "type": "assistant",
                            "message": {
                                "content": [
                                    {
                                        "type": "tool_use",
                                        "id": "t",
                                        "name": name,
                                        "input": tool_input,
                                    }
                                ]
                            },
                        }
                    )
                    + "\n"
                )
        self.payloads = os.path.join(self.tmp, "payloads.jsonl")
        with open(self.payloads, "w", encoding="utf-8") as fh:
            fh.write(
                json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push --force"}})
                + "\n"
            )
            fh.write(json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "/x"}}) + "\n")

    def test_each_changed_payload_is_reported_and_unchanged_ones_are_not(self):
        res = run(
            self.TARGET,
            "--compare",
            self.OLD,
            self.NEW,
            "--payloads",
            self.payloads,
            home=self.home,
        )
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        changed = [r[3] for r in rows(res, "CHANGED")]
        self.assertEqual(len(changed), 2, res.stdout)
        self.assertIn(
            "session Bash: git push origin main): old exit 0, ask (push: git push origin main) → "
            "new exit 0, pass",
            changed[0],
        )
        self.assertIn("payloads line 1): old exit 0, ask", changed[1])
        # 4 samples, 1 distinct session Bash call, 1 payload line; the Read call and the Edit line don't match
        self.assertIn("6 payload(s) compared, 2 changed", res.stdout)

    def test_same_script_has_no_changes(self):
        res = run(self.TARGET, "--compare", self.NEW, self.NEW, home=self.home)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(rows(res, "CHANGED"), [])
        self.assertIn("1 hook(s) compared", res.stdout)

    def test_script_no_hook_runs_exits_2(self):
        res = run(self.TARGET, "--compare", self.NEW, self.OLD, home=self.home)
        self.assertEqual(res.returncode, 2)
        self.assertIn("no registered hook runs", res.stderr)


def linked_copy(fixture, tmp):
    """Copy a fixture to tmp/real and mirror it in tmp/linked with every file a symlink to its copy,
    as a dotfiles package links each file into place. Returns the linked folder."""
    real = os.path.join(tmp, "real")
    linked = os.path.join(tmp, "linked")
    shutil.copytree(os.path.join(FIXTURES, fixture), real)
    for dirpath, _, filenames in os.walk(real):
        rel = os.path.relpath(dirpath, real)
        os.makedirs(os.path.join(linked, rel), exist_ok=True)
        for name in filenames:
            os.symlink(os.path.join(dirpath, name), os.path.join(linked, rel, name))
    return linked


class Symlinked(unittest.TestCase):
    def test_untested_hook_is_found_when_files_are_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = run(linked_copy("untested-hook", tmp))
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        found = rows(res, "FINDING")
        self.assertEqual(
            [(os.path.basename(r[1]), r[2]) for r in found],
            [("no-test.py", "untested-hook")],
            res.stdout,
        )

    @unittest.skipUnless(sandboxed(), "needs sandbox-exec")
    def test_run_does_not_write_through_a_symlinked_project_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = linked_copy("run-outside", tmp)
            settings = os.path.join(tmp, "real", ".claude", "settings.json")
            with open(settings, encoding="utf-8") as fh:
                before = fh.read()
            res = run(target, "--run")
            with open(settings, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), before, "the linked project file was written")
        self.assertEqual([r[2] for r in rows(res, "FINDING")], ["scope"], res.stdout + res.stderr)


class Cli(unittest.TestCase):
    def test_missing_target_exits_2(self):
        res = run("/nonexistent/project")
        self.assertEqual(res.returncode, 2)
        self.assertIn("/nonexistent/project", res.stderr)
        self.assertNotIn("Traceback", res.stderr)


if __name__ == "__main__":
    unittest.main()
