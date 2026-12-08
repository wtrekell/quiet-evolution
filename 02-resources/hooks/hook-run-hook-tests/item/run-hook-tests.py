#!/usr/bin/env python3
"""PostToolUse hook (Edit|Write|MultiEdit): run the tests of a hook script when it changes.

A hooks folder is ~/.claude/hooks or any <repo>/.claude/hooks. An edit to <name>.<ext> in a hooks folder runs
test_<name>.py (dashes become underscores) from that folder or its tests/, and tests/<name>-test.sh with bash from
the folder's root (the repository, or ~ for the user level). An edit to a test file of either form there runs that
file. An edit to ~/.claude/settings.json runs every test file of ~/.claude/hooks, since several tests check their
hook's registration there. Python tests run from their own folder. Test files run in parallel. Files with no test
file are ignored. Paths match whether they reach the folder through a symlink or not.

Whenever it runs a test of a user-level hook, it also compiles every hook script (*.py that is not a test) of
~/.claude/hooks under the macOS system Python (/usr/bin/python3, 3.9), because a hook that cannot start blocks every
call it is registered for. A test counts as user-level when its hooks folder is ~/.claude/hooks or a folder that a
symlink in ~/.claude/hooks points into, such as the dotfiles checkout that holds the real files. The compile writes no __pycache__. It is skipped when that Python does not exist;
SYSTEM_PYTHON overrides its path, for tests.

Output: failing tests exit 2 with the end of the test output on stderr, so Claude sees it at once.
Passing tests print nothing. HOOKS_DIR and SETTINGS_FILE override the user-level paths, for tests.
"""

import glob
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

CLAUDE = os.path.expanduser("~/.claude")
HOOKS = os.environ.get("HOOKS_DIR") or os.path.join(CLAUDE, "hooks")
SETTINGS = os.environ.get("SETTINGS_FILE") or os.path.join(CLAUDE, "settings.json")
SYSTEM_PYTHON = os.environ.get("SYSTEM_PYTHON") or "/usr/bin/python3"
COMPILE = "import py_compile, sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)"
PROJECT_HOOKS = os.path.join(".claude", "hooks")
SHELL_SUFFIX = "-test.sh"
TIMEOUT = 110
TAIL_LINES = 40


def forms(path):
    """The path as written (made absolute) and with symlinks resolved."""
    return dict.fromkeys((os.path.abspath(path), os.path.realpath(path)))


def is_test(name):
    return (name.startswith("test_") and name.endswith(".py")) or name.endswith(SHELL_SUFFIX)


def all_tests(hooks):
    tests = glob.glob(os.path.join(hooks, "test_*.py")) + glob.glob(
        os.path.join(hooks, "tests", "test_*.py")
    )
    return sorted(tests + glob.glob(os.path.join(hooks, "tests", "*" + SHELL_SUFFIX)))


def hooks_folder(directory):
    """The hooks folder that directory is, or is the tests/ folder of, else None."""
    user = forms(HOOKS)
    for folder in (
        directory,
        os.path.dirname(directory) if os.path.basename(directory) == "tests" else None,
    ):
        if folder and (folder in user or folder.endswith(os.sep + PROJECT_HOOKS)):
            return folder
    return None


def user_folders():
    """~/.claude/hooks in both forms, and every folder a symlink in it points into (its per-file symlinks' real
    folder), since an edit there changes a user-level hook."""
    folders = dict.fromkeys(forms(HOOKS))
    for entry in glob.glob(os.path.join(HOOKS, "*")):
        if os.path.islink(entry):
            folders[os.path.dirname(os.path.realpath(entry))] = None
    return folders


def tests_for(path):
    """(test file, hooks folder) pairs to run after an edit to path."""
    for form in forms(path):
        if form in forms(SETTINGS):
            return [(t, HOOKS) for t in all_tests(HOOKS)]
    for form in forms(path):
        directory, name = os.path.split(form)
        hooks = hooks_folder(directory)
        if not hooks:
            continue
        if is_test(name):
            return [(form, hooks)]
        if directory != hooks:
            return []
        stem = os.path.splitext(name)[0]
        test_name = "test_" + stem.replace("-", "_") + ".py"
        candidates = (
            os.path.join(hooks, test_name),
            os.path.join(hooks, "tests", test_name),
            os.path.join(hooks, "tests", stem + SHELL_SUFFIX),
        )
        return [(p, hooks) for p in candidates if os.path.isfile(p)]
    return []


def run_test(item):
    """None when the test file passes, else the failure text."""
    test, hooks = item
    if test.endswith(SHELL_SUFFIX):
        command, cwd = ["bash", test], os.path.dirname(os.path.dirname(hooks))
    else:
        command, cwd = [sys.executable, test], os.path.dirname(test)
    try:
        out = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT, cwd=cwd)
    except subprocess.TimeoutExpired:
        return f"{test} timed out after {TIMEOUT}s"
    except OSError as error:
        return f"{test} could not run: {error}"
    if out.returncode:
        tail = "\n".join((out.stdout + out.stderr).rstrip().splitlines()[-TAIL_LINES:])
        return f"{test} failed:\n{tail}"
    return None


def compile_failures(hooks):
    """One line per hook script in hooks that does not compile under the system Python; none when it is missing."""
    if not os.path.isfile(SYSTEM_PYTHON):
        return []
    failures = []
    with tempfile.TemporaryDirectory() as scratch:
        for script in sorted(glob.glob(os.path.join(hooks, "*.py"))):
            if is_test(os.path.basename(script)):
                continue
            try:
                out = subprocess.run(
                    [
                        SYSTEM_PYTHON,
                        "-I",
                        "-B",
                        "-c",
                        COMPILE,
                        script,
                        os.path.join(scratch, "out.pyc"),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
            except (subprocess.TimeoutExpired, OSError) as error:
                failures.append(f"{script} could not be compiled under {SYSTEM_PYTHON}: {error}")
                continue
            if out.returncode:
                error = out.stderr.strip().splitlines()[-1:] or ["unknown error"]
                failures.append(f"{script} does not compile under {SYSTEM_PYTHON}: {error[0]}")
    return failures


def main():
    try:
        payload = json.loads(sys.stdin.read())
    except ValueError:
        return 0
    if not isinstance(payload, dict) or not isinstance(payload.get("tool_input") or {}, dict):
        return 0
    path = (payload.get("tool_input") or {}).get("file_path") or ""
    if not path or not isinstance(path, str):
        return 0
    tests = tests_for(path)
    with ThreadPoolExecutor(max_workers=max(1, len(tests))) as pool:
        failures = [f for f in pool.map(run_test, tests) if f]
    user = user_folders()
    if any(not user.keys().isdisjoint(forms(hooks)) for _, hooks in tests):
        failures += compile_failures(HOOKS)
    if failures:
        print(
            "Hook tests failed after editing " + path + ":\n\n" + "\n\n".join(failures),
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
