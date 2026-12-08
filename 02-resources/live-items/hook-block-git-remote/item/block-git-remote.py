"""PreToolUse hook on Bash: deny any command that runs git push or git pull in this project.

It reads the command line only. It follows separators (;, &&, ||, |, parentheses), variable
assignments, wrapper commands (env, command, exec, nohup, sudo, time, timeout, xargs), git's
global options (-C, -c, --git-dir and the others), bash/sh/zsh -c, eval, $(...) and backticks.
A command it cannot split denies when it mentions git with push or pull.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from collections.abc import Sequence

BLOCKED = {"push", "pull"}
WRAPPERS = {"env", "command", "builtin", "exec", "nohup", "sudo", "time", "timeout", "xargs"}
WRAPPER_VALUE_OPTIONS = {"-u", "--unset", "-C", "--chdir", "-g", "-s", "--signal", "-k", "-n"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
ASSIGN_RE = re.compile(r"^[A-Za-z_]\w*=")
DURATION_RE = re.compile(r"^\d+(\.\d+)?[smhd]?$")
SUBSTITUTION_RE = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")
FALLBACK_RE = re.compile(r"\bgit\b.*\b(push|pull)\b", re.DOTALL)
REASON = (
    "This project's hook .claude/hooks/block-git-remote.py denies git {verb}. "
    "Do not retry it in another form. Give the user the command to run themselves."
)


def git_verb(words: Sequence[str]) -> str | None:
    """Return the blocked subcommand of a git invocation's arguments, or None."""
    i = 0
    while i < len(words):
        word = words[i]
        if word in GIT_VALUE_OPTIONS:
            i += 2
        elif word.startswith("-"):
            i += 1
        else:
            return word if word in BLOCKED else None
    return None


def segment_verb(words: Sequence[str]) -> str | None:
    """Return the blocked git subcommand one simple command runs, or None."""
    i, wrapped = 0, False
    while i < len(words):
        word = words[i]
        if ASSIGN_RE.match(word) or word in WRAPPERS:
            wrapped = wrapped or word in WRAPPERS
            i += 1
        elif wrapped and word in WRAPPER_VALUE_OPTIONS:
            i += 2
        elif wrapped and (word.startswith("-") or DURATION_RE.match(word)):
            i += 1
        else:
            break
    if i >= len(words):
        return None
    name, rest = os.path.basename(words[i]), words[i + 1 :]
    if name == "git":
        return git_verb(rest)
    if name == "eval":
        return blocked(" ".join(rest))
    if name in SHELLS:
        for j, word in enumerate(rest[:-1]):
            if word.startswith("-") and not word.startswith("--") and "c" in word:
                return blocked(rest[j + 1])
    return None


def blocked(command: str) -> str | None:
    """Return the git subcommand (push or pull) the command would run, or None."""
    for match in SUBSTITUTION_RE.finditer(command):
        verb = blocked(match.group(1) or match.group(2) or "")
        if verb:
            return verb
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        match = FALLBACK_RE.search(command)
        return match.group(1) if match else None
    segment: list[str] = []
    for token in [*tokens, ";"]:
        if token and all(char in lexer.punctuation_chars for char in token):
            verb = segment_verb(segment)
            if verb:
                return verb
            segment = []
        else:
            segment.append(token)
    return None


def main() -> None:
    """Read the PreToolUse payload from stdin and print a deny decision when needed."""
    payload = json.load(sys.stdin)
    command = payload.get("tool_input", {}).get("command", "")
    verb = blocked(command) if isinstance(command, str) else None
    if verb:
        decision = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": REASON.format(verb=verb),
            }
        }
        print(json.dumps(decision))


if __name__ == "__main__":
    main()
