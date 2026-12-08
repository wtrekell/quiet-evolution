"""The skill's scripts need nothing outside this skill folder but Python's standard library.

A script that imports a module from elsewhere, loads code by file path, or names a fixed
folder outside the skill (a Desktop folder, a repository, a collections tree, the hooks
folder) breaks once the skill is copied or that folder is gone. Claude Code's own logs under
~/.claude are the skill's input, not a dependency, so they are allowed.
"""

import ast
import importlib.util
import os
import sys
import sysconfig
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)
STDLIB = os.path.realpath(sysconfig.get_paths()["stdlib"])
# Fixed places outside the skill that a script must not read or write.
# "*/hooks/<file>" capture patterns in library_specs.py match item files, so the hooks
# folder is checked only through the hook file, which shares task_log.py with the skill.
OUTSIDE = ("Desktop", "Repositories/", "collections/", "hooks/agent-task-log")
LOCAL = {f[:-3] for f in os.listdir(SCRIPTS) if f.endswith(".py")}


def scripts():
    return sorted(os.path.join(SCRIPTS, f) for f in os.listdir(SCRIPTS) if f.endswith(".py"))


def is_stdlib(name):
    if name in sys.builtin_module_names:
        return True
    spec = importlib.util.find_spec(name)
    origin = spec and spec.origin
    if not origin or origin in ("built-in", "frozen"):
        return bool(spec)
    return os.path.realpath(origin).startswith(STDLIB) and "site-packages" not in origin


def problems(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), path)
    name = os.path.basename(path)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods = [node.module.split(".")[0]]
        else:
            mods = []
        out += [
            f"{name}:{node.lineno} imports {m}, which is neither in scripts/ nor the standard library"
            for m in mods
            if m not in LOCAL and not is_stdlib(m)
        ]
        if isinstance(node, ast.Attribute) and node.attr == "spec_from_file_location":
            out.append(f"{name}:{node.lineno} loads code by file path")
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value == "..":
                out.append(f"{name}:{node.lineno} builds a path to a parent folder")
            out += [
                f"{name}:{node.lineno} names {word!r}, a fixed place outside the skill"
                for word in OUTSIDE
                if word in node.value
            ]
    return out


class SelfContained(unittest.TestCase):
    def test_scripts_need_only_this_folder_and_the_standard_library(self):
        found = [p for path in scripts() for p in problems(path)]
        self.assertEqual(found, [], "\n" + "\n".join(found))

    def test_the_check_catches_each_kind_of_dependency(self):
        bad = (
            "import yaml\n"
            "import importlib.util\n"
            "importlib.util.spec_from_file_location('h', 'x.py')\n"
            "P = os.path.join(HERE, '..', 'hooks')\n"
            "ROOT = '~/Desktop/sessions/collections/'\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(bad)
        try:
            text = "\n".join(problems(f.name))
        finally:
            os.unlink(f.name)
        for expected in (
            "imports yaml",
            "by file path",
            "parent folder",
            "'Desktop'",
            "'collections/'",
        ):
            self.assertIn(expected, text)


if __name__ == "__main__":
    unittest.main()
