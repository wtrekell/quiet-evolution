"""Tests for library_specs.py."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
sys.path.insert(0, SCRIPTS)
import library_specs as ls  # noqa: E402

README = """
#### `skills` / my-skill (2 versions, latest v2.0.0)

| Version | Date | Collection Path |
| :-- | :-- | :-- |
| v2.0.0 | 2026-11-06 | `skills/261106-133013/my-repo-my-skill_v2.0.0` |
| v1.0.0 | 2026-11-06 | `skills/261106-102006/my-repo-my-skill_v1.0.0` |

#### `agents` / my-skill (1 versions, latest v1.0.0)

| v1.0.0 | 2026-11-07 | `agents/261107-090000/my-repo-my-skill_v1.0.0` |

### Single-Version Items

| Category | Item | Version | Collection Path |
| :-- | :-- | :-- | :-- |
| `agents` | `my-repo-claude-md` | v1.0.0 | `agents/260827-101830/my-repo-claude-md_v1.0.0` |

## 4. Deleted Items

#### `skills` / gone (1 versions, latest v1.0.0)
| v1.0.0 | x | `skills/1/gone_v1.0.0` |
"""


class Library(unittest.TestCase):
    def test_lineages_stop_at_deleted_items(self):
        items = ls.lineages(README)
        self.assertEqual(
            sorted(items),
            [("agents", "my-repo-claude-md"), ("agents", "my-skill"), ("skills", "my-skill")],
        )
        self.assertEqual(len(items[("skills", "my-skill")]), 2)

    def test_item_types(self):
        cases = {
            ("agents", "rule-model-choice"): "rules",
            ("agents", "my-repo-claude-md"): "claude-md",
            ("agents", "my-repo-agents-md"): "agents-md",
            ("agents", "code-helper"): "subagents",
            ("hooks", "my-repo-settings"): "settings",
            ("hooks", "hook-commit-guard"): "hooks",
            ("skills", "notes"): "skills",
            ("role-prompts", "x"): "role-prompts",
        }
        for (category, name), kind in cases.items():
            self.assertEqual(ls.item_type(category, name), kind, name)

    def test_dotfiles_paths_link_into_home(self):
        linked = ls.linked("/r/my-repo/dotfiles/claude/.claude/rules/x.md")
        self.assertEqual(linked, os.path.join(os.path.expanduser("~"), ".claude/rules/x.md"))
        self.assertIsNone(ls.linked("/r/my-repo/.claude/rules/x.md"))

    def test_spec_terms_paths_and_type(self):
        rel = "hooks/1/h_v1.0.0"
        manifest = {rel: {"original_path": "/r/my-repo/dotfiles/claude/.claude/hooks"}}
        files = {rel: ["run-checks.py", "test_run_checks.py", "ORIGIN.txt"]}
        kind, spec = ls.spec("hooks", "hook-run-checks", [rel], manifest, files)
        self.assertEqual((kind, spec["terms"]), ("hooks", ["run-checks"]))
        self.assertEqual(spec["library"]["type"], "hooks")
        self.assertIn("*/hooks/run-checks.py", spec["paths"])
        self.assertIn("/r/my-repo/dotfiles/claude/.claude/hooks/test_run_checks.py", spec["paths"])
        home = os.path.join(os.path.expanduser("~"), ".claude/hooks/run-checks.py")
        self.assertIn(home, spec["paths"])
        self.assertNotIn("*/hooks/ORIGIN.txt", spec["paths"])
        _, rule = ls.spec("agents", "rule-python", [], {}, {})
        self.assertEqual(rule["terms"], [])  # a one-word name would match every mention of it

    def test_skill_matches_its_folder_anywhere(self):
        rel = "skills/1/s_v1.0.0"
        manifest = {rel: {"original_path": "/r/my-repo/skills/my-skill"}}
        _, spec = ls.spec("skills", "my-skill", [rel], manifest, {rel: ["SKILL.md"]})
        self.assertEqual(
            spec["paths"],
            ["*/skills/my-skill/*", "/r/my-repo/skills/my-skill", "/r/my-repo/skills/my-skill/*"],
        )

    def test_a_name_shared_by_two_types_gets_its_type(self):
        specs = ls.merge(ls.lineages(README), {}, {})
        self.assertEqual(
            sorted(specs), ["my-repo-claude-md", "my-skill-skill", "my-skill-subagent"]
        )
        self.assertEqual(specs["my-skill-skill"]["terms"], ["my-skill"])
        self.assertEqual(len(specs["my-skill-skill"]["library"]["versions"]), 2)

    def test_writes_one_flat_item_folder_per_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib, out = os.path.join(tmp, "lib"), os.path.join(tmp, "out")
            os.makedirs(os.path.join(lib, "skills/261106-102006/my-repo-my-skill_v1.0.0"))
            with open(os.path.join(lib, "README.md"), "w") as f:
                f.write(README)
            with open(os.path.join(lib, "manifest.json"), "w") as f:
                json.dump([{"rel_path": "skills/261106-102006/my-repo-my-skill_v1.0.0"}], f)
            result = subprocess.run(
                [sys.executable, "-I", os.path.join(SCRIPTS, "library_specs.py"), lib, out],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("3 items", result.stdout)
            self.assertEqual(
                sorted(os.listdir(out)),
                ["my-repo-claude-md", "my-skill-skill", "my-skill-subagent"],
            )
            with open(os.path.join(out, "my-repo-claude-md", "item.json")) as f:
                spec = json.load(f)
            self.assertEqual(
                (spec["name"], spec["library"]["type"]), ("my-repo-claude-md", "claude-md")
            )


if __name__ == "__main__":
    unittest.main()
