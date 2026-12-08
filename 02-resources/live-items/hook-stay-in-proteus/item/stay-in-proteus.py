"""PreToolUse hook: deny any change outside this repository from a session inside it.

Denies:
- Write, Edit, MultiEdit and NotebookEdit on a path outside the repository.
- Shell commands (Bash, and Monitor through the Bash matcher) that change something outside it:
  cd or pushd out of it; a redirection (>, >>, &>) to an outside file; rm, rmdir, trash, mv,
  mkdir, touch, chmod, chown, chgrp, chflags, xattr, tee, truncate, unlink or shred, sed -i or
  perl -i with an outside path; cp, ln, install, rsync, scp or ditto to an outside destination;
  dd of= an outside file; tar -C or unzip -d to an outside folder; find with -delete, -exec,
  -execdir or -ok on an outside folder; and git on an outside repository (-C, --git-dir,
  --work-tree or an outside path argument) unless the subcommand only reads.
- Every MCP tool, and the Agent, Task and Workflow tools.
Reading outside the repository is allowed. A write target the hook cannot resolve (a variable
other than HOME, a command substitution) is denied. It reads the command line only: a script or
an interpreter that writes outside the repository is not seen.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUBAGENT_TOOLS = {"Agent", "Task", "Workflow"}
FILE_TOOLS = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path"}
FILE_TOOLS["NotebookEdit"] = "notebook_path"
SHELL_TOOLS = {"Bash", "Monitor"}

WRAPPERS = {"env", "command", "builtin", "exec", "nohup", "sudo", "time", "timeout", "nice"}
WRAPPER_VALUE_OPTIONS = {"-u", "--unset", "-C", "--chdir", "-g", "-s", "--signal", "-k", "-n"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
ANY_ARGUMENT = {
    "rm",
    "rmdir",
    "trash",
    "mv",
    "mkdir",
    "touch",
    "chmod",
    "chown",
    "chgrp",
    "chflags",
    "xattr",
    "tee",
    "truncate",
    "unlink",
    "shred",
}
LAST_ARGUMENT = {"cp", "ln", "install", "rsync", "scp", "ditto"}
IN_PLACE = {"sed", "perl"}
FIND_ACTIONS = {"-delete", "-exec", "-execdir", "-ok", "-okdir"}
GIT_READS = {
    "status",
    "log",
    "diff",
    "show",
    "ls-files",
    "ls-tree",
    "ls-remote",
    "rev-parse",
    "rev-list",
    "blame",
    "grep",
    "cat-file",
    "describe",
    "shortlog",
    "reflog",
    "show-ref",
    "for-each-ref",
    "merge-base",
    "name-rev",
    "check-ignore",
    "help",
    "version",
}
GIT_PATH_ARGUMENTS = {"clone", "init", "worktree", "submodule"}
URL_RE = re.compile(r"://|^[\w.-]+@[\w.-]+:")
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
DEVICES = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty"}
ASSIGN_RE = re.compile(r"^[A-Za-z_]\w*=")
DURATION_RE = re.compile(r"^\d+(\.\d+)?[smhd]?$")
SUBSTITUTION_RE = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")
HEREDOC_RE = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\1")
HOME_RE = re.compile(r"^(~(?=/|$)|\$HOME\b|\$\{HOME\})")
OUTSIDE_RE = re.compile(r"(?<![\w.-])(/|~|\$HOME|\$\{HOME\}|\.\.)")
REASON = (
    "This project's hook .claude/hooks/stay-in-proteus.py denies {what}. A session in proteus "
    "must not change anything outside it. Do not retry it in another form. Give the user the "
    "command to run themselves."
)


class Outside(Exception):
    """A command changes something outside the repository; the message says what."""


def resolve(word: str, cwd: Path) -> Path | None:
    """Return the absolute path a shell word names, or None when a variable hides it."""
    word = HOME_RE.sub(lambda _: str(Path.home()), word, count=1)
    if "$" in word or "`" in word:
        return None
    path = Path(word) if word.startswith("/") else cwd / word
    return Path(os.path.realpath(path))


def inside(path: Path) -> bool:
    """Whether a resolved path is the repository or below it (case-insensitive, as on APFS)."""
    root, target = str(ROOT).casefold(), str(path).casefold()
    return target == root or target.startswith(root + os.sep)


def check_target(word: str, cwd: Path, what: str) -> None:
    """Raise Outside when a path the command writes is outside the repository."""
    if word in DEVICES or word.startswith("/dev/fd/"):
        return
    path = resolve(word, cwd)
    if path is None:
        raise Outside(f"{what} {word}, a path it cannot resolve")
    if not inside(path):
        raise Outside(f"{what} {path}, which is outside proteus")


def positional(words: Sequence[str]) -> list[str]:
    """The words that are not options."""
    return [word for word in words if not word.startswith("-")]


def in_place(word: str) -> bool:
    """Whether a sed or perl option edits files in place (-i, a cluster such as -pi, --in-place)."""
    if word.startswith("--"):
        return word == "--in-place" or word.startswith("--in-place=")
    return word.startswith("-") and "i" in word


def edited_files(words: Sequence[str]) -> list[str]:
    """The files sed or perl edits: its arguments after the script, which -e or -f give or the
    first argument is."""
    files: list[str] = []
    scripted, skip = False, False
    for word in words:
        if skip:
            skip = False
        elif word in {"-e", "-f", "--expression", "--file"}:
            scripted, skip = True, True
        elif word and not word.startswith("-"):
            files.append(word)
    return files if scripted else files[1:]


def check_git(words: Sequence[str], cwd: Path) -> None:
    """Raise Outside when git would change a repository or path outside this one."""
    i, repo = 0, cwd
    targets: list[str] = []
    while i < len(words):
        word = words[i]
        if word == "-C" and i + 1 < len(words):
            repo = resolve(words[i + 1], repo) or Path("/unresolved")
            targets.append(words[i + 1])
            i += 2
        elif word in GIT_VALUE_OPTIONS:
            if word in {"--git-dir", "--work-tree"} and i + 1 < len(words):
                targets.append(words[i + 1])
            i += 2
        elif word.startswith(("--git-dir=", "--work-tree=")):
            targets.append(word.split("=", 1)[1])
            i += 1
        elif word.startswith("-"):
            i += 1
        else:
            break
    if i >= len(words) or words[i] in GIT_READS:
        return
    subcommand = words[i]
    for word in targets:
        check_target(word, cwd, f"git {subcommand} in")
    if not inside(repo):
        raise Outside(f"git {subcommand} in {repo}, which is outside proteus")
    rest = words[i + 1 :]
    if subcommand in GIT_PATH_ARGUMENTS:
        for word in positional(rest):
            if not URL_RE.search(word):
                check_target(word, repo, f"git {subcommand} to")
    for j, word in enumerate(rest[:-1]):
        if word in {"-o", "--output", "--output-directory"}:
            check_target(rest[j + 1], repo, f"git {subcommand} {word}")


def check_simple(words: list[str], cwd: Path) -> Path:
    """Check one simple command; return the working directory after it."""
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
        return cwd
    name, rest = os.path.basename(words[i]), words[i + 1 :]
    args = positional(rest)
    if name in {"cd", "pushd"}:
        target = args[0] if args else "~"
        if target == "-":
            raise Outside(f"{name} -, a folder it cannot resolve")
        check_target(target, cwd, name)
        return resolve(target, cwd) or cwd
    if name == "git":
        check_git(rest, cwd)
    elif name == "eval":
        check_command(" ".join(rest), cwd)
    elif name in SHELLS:
        for j, word in enumerate(rest[:-1]):
            if word.startswith("-") and not word.startswith("--") and "c" in word:
                check_command(rest[j + 1], cwd)
                break
    elif name in ANY_ARGUMENT:
        for word in args:
            check_target(word, cwd, name)
    elif name in LAST_ARGUMENT and len(args) >= 2:
        check_target(args[-1], cwd, f"{name} to")
    elif name in IN_PLACE and any(in_place(word) for word in rest):
        for word in edited_files(rest):
            check_target(word, cwd, f"{name} -i on")
    elif name == "dd":
        for word in rest:
            if word.startswith("of="):
                check_target(word[3:], cwd, "dd of=")
    elif name in {"tar", "unzip"}:
        flag = "-C" if name == "tar" else "-d"
        for j, word in enumerate(rest[:-1]):
            if word in {flag, "--directory"}:
                check_target(rest[j + 1], cwd, f"{name} {flag}")
    elif name == "find" and FIND_ACTIONS & set(rest):
        for word in rest:
            if word.startswith("-") or word in {"!", "(", ")"}:
                break
            check_target(word, cwd, "find with -delete or -exec in")
    return cwd


def strip_heredocs(command: str) -> str:
    """Remove the bodies of heredocs, which are input to a command and not commands."""
    lines, kept, ending = command.split("\n"), [], None
    for line in lines:
        if ending is not None:
            if line.strip() == ending:
                ending = None
            continue
        kept.append(line)
        match = HEREDOC_RE.search(line)
        if match:
            ending = match.group(2)
    return "\n".join(kept)


def check_command(command: str, cwd: Path) -> None:
    """Raise Outside when a shell command changes something outside the repository."""
    command = strip_heredocs(command)
    for match in SUBSTITUTION_RE.finditer(command):
        check_command(match.group(1) or match.group(2) or "", cwd)
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError as error:
        if OUTSIDE_RE.search(command):
            raise Outside("a command it cannot parse that names a path outside proteus") from error
        return
    segment: list[str] = []
    redirect = False
    for token in [*tokens, ";"]:
        if token and all(char in lexer.punctuation_chars for char in token):
            if ">" in token:
                redirect = not token.endswith("&")
                continue
            if "<" in token:
                redirect = False
                continue
            cwd = check_simple(segment, cwd)
            segment = []
        elif redirect:
            check_target(token, cwd, "a redirection to")
            redirect = False
        else:
            segment.append(token)


def reason(payload: dict) -> str | None:
    """Return why the tool call is denied, or None when it may run."""
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}
    cwd = Path(payload.get("cwd") or ROOT)
    if tool.startswith("mcp__"):
        return f"the MCP tool {tool}"
    if tool in SUBAGENT_TOOLS:
        return f"the {tool} tool"
    try:
        if tool in FILE_TOOLS:
            check_target(str(tool_input.get(FILE_TOOLS[tool], "")), cwd, f"{tool} on")
        elif tool in SHELL_TOOLS:
            check_command(str(tool_input.get("command", "")), cwd)
    except Outside as outside:
        return str(outside)
    return None


def main() -> None:
    """Read the PreToolUse payload from stdin and print a deny decision when needed."""
    what = reason(json.load(sys.stdin))
    if what:
        decision = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": REASON.format(what=what),
            }
        }
        print(json.dumps(decision))


if __name__ == "__main__":
    main()
