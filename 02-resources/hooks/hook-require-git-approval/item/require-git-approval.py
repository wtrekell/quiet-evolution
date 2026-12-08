#!/usr/bin/env python3
"""PreToolUse hook: ask before Claude puts work on its way to a remote, changes branch or throws away uncommitted work.

Asks for:
- Toward a remote: git commit, merge, rebase, pull, push, cherry-pick, revert and am, in a repository that has a
  remote. A push to a URL or path asks from any repository. A commit names the branch it lands on.
- Branches, in a repository that has a remote: creating a branch (branch <name>, checkout -b/-B/--orphan,
  switch -c/-C/--orphan), switching to one (checkout <branch>, switch <branch>), adding a worktree, and
  gh pr checkout. Work on a branch the user doesn't know about gets out of step with their other computers.
- GitHub writes: gh commands that create, change or delete something on GitHub, gh api calls that write, and git,
  GitHub and GitLab MCP tools that commit, push, merge, create, update, delete or comment.
- Discards: git reset --hard, clean, checkout or restore of working-tree files, checkout -f, switch -f or
  --discard-changes, stash drop and clear, branch -D, rm -f (not --cached), worktree remove --force and
  read-tree -u --reset, except under the temporary folders.
Everything else passes, including help, dry-run (commit, push, pull), --abort and --quit forms, and MCP tools that
read (get_, list_, search_, read_, view_, find_, show_, fetch_, download_) or whose server and tool names hold git
only inside another word (digit). A comment ends at its line.

Only the command line is read: cd, pushd, git -C, simple variables, subshells, $(...), backticks, bash -c, eval and
heredocs fed to a shell are followed, as are repositories git init, clone and worktree add make in the same command.
Script files are not opened.

The reason is one line saying what would happen: Commit to <repo> on <branch>: "<subject>", then push <repo> to
origin main. The branch is the one an earlier switch in the same command moves to, else the current one.
When the repository comes from a variable it cannot resolve (git -C "$r"), the reason names the -C argument as
written and, for a for loop over literal words in the same command, those words: Commit to the repository in "$r"
(one of a, b). With no -C argument to name it says "unknown repo".
On an internal error it asks if the input mentions git or gh.
"""

import json
import os
import re
import shlex
import subprocess
import sys

TOWARD_REMOTE = {"commit", "merge", "rebase", "pull", "push", "cherry-pick", "revert", "am"}
DISCARDING = {
    "reset",
    "clean",
    "checkout",
    "switch",
    "restore",
    "stash",
    "branch",
    "rm",
    "read-tree",
}
# git commands that are never aliases worth looking up
KNOWN = (
    TOWARD_REMOTE
    | DISCARDING
    | {
        "add",
        "apply",
        "archive",
        "bisect",
        "blame",
        "bundle",
        "cat-file",
        "check-ignore",
        "cherry",
        "clone",
        "config",
        "count-objects",
        "describe",
        "diff",
        "diff-files",
        "diff-index",
        "diff-tree",
        "difftool",
        "fetch",
        "for-each-ref",
        "format-patch",
        "fsck",
        "gc",
        "grep",
        "hash-object",
        "help",
        "init",
        "lfs",
        "log",
        "ls-files",
        "ls-remote",
        "ls-tree",
        "maintenance",
        "merge-base",
        "mergetool",
        "mv",
        "name-rev",
        "notes",
        "prune",
        "range-diff",
        "read-tree",
        "reflog",
        "remote",
        "repack",
        "rerere",
        "rev-list",
        "rev-parse",
        "rm",
        "shortlog",
        "show",
        "show-branch",
        "show-ref",
        "sparse-checkout",
        "status",
        "submodule",
        "symbolic-ref",
        "tag",
        "update-index",
        "update-ref",
        "var",
        "verify-commit",
        "version",
        "whatchanged",
        "worktree",
        "write-tree",
    }
)
STOPS = {"--abort", "--quit", "--show-current-patch", "--edit-todo"}
CONTINUES = {"--continue", "--skip"}
SHORT_VALUES = {
    "commit": "mFcCt",
    "merge": "mFsX",
    "rebase": "sXx",
    "pull": "sX",
    "push": "o",
    "cherry-pick": "mX",
    "revert": "mX",
    "checkout": "bB",
    "switch": "cC",
    "restore": "s",
    "clean": "e",
    "branch": "u",
    "stash": "m",
    "init": "b",
    "clone": "objuc",
    "worktree": "bB",
}
LONG_VALUES = {
    "commit": {
        "--message",
        "--file",
        "--author",
        "--date",
        "--template",
        "--reuse-message",
        "--reedit-message",
        "--fixup",
        "--squash",
        "--trailer",
        "--cleanup",
    },
    "merge": {"--message", "--file", "--strategy", "--strategy-option"},
    "rebase": {"--onto", "--exec", "--strategy", "--strategy-option"},
    "pull": {"--strategy", "--strategy-option"},
    "push": {"--push-option", "--receive-pack", "--repo"},
    "checkout": {"--orphan"},
    "switch": {"--create", "--force-create", "--orphan"},
    "restore": {"--source"},
    "init": {"--template", "--separate-git-dir", "--initial-branch", "--object-format"},
    "clone": {
        "--origin",
        "--branch",
        "--upload-pack",
        "--reference",
        "--depth",
        "--config",
        "--template",
        "--separate-git-dir",
        "--jobs",
        "--filter",
    },
}
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
WRAPPER_VALUES = {
    "env": {"-u", "--unset", "-C", "--chdir"},
    "sudo": {"-u", "-g", "-C", "-D", "-p", "-r", "-t", "-U"},
    "timeout": {"-s", "--signal", "-k", "--kill-after"},
    "gtimeout": {"-s", "--signal", "-k"},
    "nice": {"-n"},
    "exec": {"-a"},
    "command": set(),
    "builtin": set(),
    "nohup": set(),
    "caffeinate": {"-t", "-w"},
    "time": set(),
}
RESERVED = {"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "time"}
DECLARE = {"export", "declare", "local", "readonly", "typeset"}
TEMP_ROOTS = ("/tmp", "/private/tmp", "/var/folders", "/private/var/folders")  # noqa: S108 the temp roots this hook recognizes
PUNCTUATION = "();<>|&\n"
HEREDOC_RE = re.compile(r"(?<!<)<<(?!<)(-?)[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\2")
VAR_RE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
ASSIGN_RE = re.compile(r"^[A-Za-z_]\w*=")
PLACEHOLDER_RE = re.compile("\x01(\\d+)\x01")
URLISH_RE = re.compile(r"^[./~]|://|^[\w.-]+@[\w.-]+:|\.git$")
SUBJECT_LENGTH = 50
MAX_DEPTH = 4

GH_NOUNS = {
    "pr": "PR",
    "issue": "issue",
    "release": "release",
    "repo": "repo",
    "workflow": "workflow",
    "run": "run",
    "label": "label",
    "secret": "secret",
    "variable": "variable",
    "gist": "gist",
    "cache": "cache",
}
GH_WRITE_VERBS = {
    "create",
    "edit",
    "merge",
    "close",
    "reopen",
    "delete",
    "delete-asset",
    "comment",
    "review",
    "ready",
    "lock",
    "unlock",
    "transfer",
    "pin",
    "unpin",
    "rename",
    "archive",
    "unarchive",
    "sync",
    "upload",
    "fork",
    "develop",
    "set",
    "remove",
    "add",
    "cancel",
    "rerun",
    "enable",
    "disable",
}
GH_LOCAL_GROUPS = {"alias", "auth", "browse", "completion", "config", "extension", "help", "status"}
GH_TEMPLATES = {
    "comment": "Comment on {}",
    "ready": "Mark {} ready",
    "run": "Run {}",
    "checkout": "Check out {}",
}
# branch options that leave `git branch <name>` creating a branch rather than changing or listing one
BRANCH_CREATE_OPTIONS = {
    "-f",
    "--force",
    "-t",
    "--track",
    "--no-track",
    "-q",
    "--quiet",
    "--create-reflog",
    "--recurse-submodules",
}
GH_API_VALUES = {
    "-H",
    "--header",
    "-q",
    "--jq",
    "-t",
    "--template",
    "--hostname",
    "--cache",
    "-p",
    "--preview",
}
MCP_HOST_RE = re.compile(
    r"(?<![A-Za-z])[Gg][Ii][Tt]|(?<=[a-z])Git(?:Hub|Lab)"
)  # git, GitHub, GitLab; not digit
MCP_READ_RE = re.compile(r"^(?:get|list|search|read|view|find|show|fetch|download)_")
MCP_LOCAL_RE = re.compile(r"^git_(?:commit|push|merge|rebase|pull|reset|clean)$")
MCP_WRITE_RE = re.compile(
    r"(?:^|_)(?:create|update|delete|merge|push|add|remove|close|reopen|fork|comment|review"
    r"|assign|rerun|cancel|run|dismiss|lock|unlock|submit|edit|set|transfer|archive)(?:_|$)"
)
UNKNOWN_SUB_LINE = "Couldn't tell which git command this runs; approve only if it won't commit, push or discard work"
ERROR_LINE = (
    "Couldn't check this command; approve only if you meant to commit, push or discard work"
)


class Options:
    """A git subcommand's arguments: options by name (a value or True), positionals and the paths after --."""

    def __init__(self, sub, words):
        self.long, self.short, self.positional, self.paths, self.dashdash = {}, {}, [], [], False
        short_values, long_values = SHORT_VALUES.get(sub, ""), LONG_VALUES.get(sub, set())
        i = 0
        while i < len(words):
            word = words[i]
            if word == "--":
                self.paths, self.dashdash = words[i + 1 :], True
                break
            if word.startswith("--"):
                name, eq, value = word.partition("=")
                if not eq and name in long_values and i + 1 < len(words):
                    i, value, eq = i + 1, words[i + 1], "="
                self.long.setdefault(name, value if eq else True)
            elif word.startswith("-") and len(word) > 1:
                for j, char in enumerate(word[1:], 1):
                    if char in short_values:
                        value = word[j + 1 :]
                        if not value and i + 1 < len(words):
                            i, value = i + 1, words[i + 1]
                        self.short.setdefault(char, value)
                        break
                    self.short[char] = True
            else:
                self.positional.append(word)
            i += 1

    def has(self, *names):
        return any(
            name[1:] in self.short if len(name) == 2 else name in self.long for name in names
        )

    def value(self, *names):
        for name in names:
            value = self.short.get(name[1:]) if len(name) == 2 else self.long.get(name)
            if isinstance(value, str):
                return value
        return None


def run(args, cwd):
    try:
        return subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=3,
            env={**os.environ, "LC_ALL": "C"},
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def existing(directory):
    while not os.path.isdir(directory):
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        directory = parent
    return directory


def lookup(directory):
    """(top-level folder, remote names) of the repository a directory is in, ("", []) outside any, or None."""
    place = existing(directory)
    top = run(["git", "rev-parse", "--show-toplevel"], place) if place else None
    if top is None:
        return None
    if top.returncode:
        return ("", []) if "not a git repository" in top.stderr else None
    remotes = run(["git", "remote"], place)
    return (
        (top.stdout.strip(), remotes.stdout.split()) if remotes and not remotes.returncode else None
    )


def inside(path, root):
    return path == root or path.startswith(root.rstrip("/") + "/")


def in_temp(path):
    roots = {*TEMP_ROOTS, os.environ.get("TMPDIR") or "/tmp"}  # noqa: S108 default when TMPDIR is unset
    roots |= {os.path.realpath(root) for root in roots}
    return any(
        inside(candidate, root) for candidate in (path, os.path.realpath(path)) for root in roots
    )


def shorten(text, length=SUBJECT_LENGTH):
    return text if len(text) <= length else text[: length - 1].rstrip() + "…"


def items(names):
    return (
        shorten(names[0], 40) + (f" and {len(names) - 1} more" if len(names) > 1 else "")
        if names
        else ""
    )


def closing(text, i):
    """The index of the ) that closes the $( before i."""
    depth, quote = 1, None
    while i < len(text):
        char = text[i]
        if quote:
            if char == "\\" and quote == '"':
                i += 1
            elif char == quote:
                quote = None
        elif char == "\\":
            i += 1
        elif char in "'\"":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(text)


def prepare(text, subs):
    """The text with each $(...) and backtick substitution replaced by a placeholder (its text appended to subs),
    the file-descriptor number of each redirection dropped and a # inside a word masked, so shlex reads it as the
    shell does."""
    out, quote, prev, i = [], None, " ", 0
    while i < len(text):
        char = text[i]
        if quote == "'":
            out.append(char)
            quote = None if char == "'" else quote
            i += 1
            continue
        if char == "\\" and i + 1 < len(text):
            out.append(text[i : i + 2])
            prev, i = text[i + 1], i + 2
            continue
        if text.startswith("$(", i) or char == "`":
            end = (
                closing(text, i + 2)
                if char == "$"
                else (text.find("`", i + 1) % (len(text) + 1) or len(text))
            )
            subs.append(text[i + (2 if char == "$" else 1) : end])
            out.append(f"\x01{len(subs) - 1}\x01")
            prev, i = "\x01", end + 1
            continue
        if quote == '"':
            quote = None if char == '"' else quote
        elif char in "'\"":
            quote = char
        elif char == "#" and prev not in " \t\n;&|()":
            char = "\0"
        elif char == "#":  # a comment: dropped up to its newline, which still ends the command
            i = text.find("\n", i) % (len(text) + 1) or len(text)
            continue
        elif char.isdigit() and prev in " \t\n;&|()":
            end = i
            while end < len(text) and text[end].isdigit():
                end += 1
            if end < len(text) and text[end] in "<>":
                i = end
                continue
        out.append(char)
        prev, i = char, i + 1
    return "".join(out)


def tokenize(text):
    for suffix in ("", '"', "'"):  # a quote left open: read it as closed at the end
        lexer = shlex.shlex(text + suffix, posix=True, punctuation_chars=PUNCTUATION)
        lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, "#"
        try:
            return list(lexer)
        except ValueError:
            continue
    raise ValueError("unbalanced quotes")


def split_heredocs(text):
    """The text without heredoc bodies, and [text before <<, delimiter, body, used] for each heredoc."""
    lines, kept, docs, i = text.split("\n"), [], [], 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for match in HEREDOC_RE.finditer(line):
            tabs, tag = match.group(1) == "-", match.group(3)
            for end in range(i, len(lines)):
                if (lines[end].lstrip("\t") if tabs else lines[end]) == tag:
                    docs.append([line[: match.start()], tag, "\n".join(lines[i:end]), False])
                    i = end + 1
                    break
    return "\n".join(kept), docs


def feeds_shell(lead):
    """Whether the command a heredoc is fed to is a shell reading commands from it."""
    try:
        words = shlex.split(re.split(r"[;&|(]", lead)[-1])
    except ValueError:
        return False
    return (
        bool(words)
        and os.path.basename(words[0]) in SHELLS
        and shell_script(words[1:]) is None
        and not any(not word.startswith("-") for word in words[1:])
    )


def shell_script(args):
    """The command text a shell runs with -c, or None."""
    for i, word in enumerate(args):
        if word.startswith("--"):
            continue
        if word.startswith("-"):
            if "c" in word[1:]:
                return args[i + 1] if i + 1 < len(args) else None
            continue
        return None
    return None


def unwrap(head, args):
    """The words after a wrapper's own options (and timeout's duration)."""
    values = WRAPPER_VALUES[head]
    while args and args[0].startswith("-") and args[0] != "-":
        args = args[2:] if args[0] in values else args[1:]
    return args[1:] if head in ("timeout", "gtimeout") and args else args


def destination(ref):
    ref = ref.lstrip("+")
    ref = ref.split(":", 1)[1] if ":" in ref else ref
    return ref.removeprefix("refs/heads/")


def gh_api(words):
    method, fields, endpoint, i, from_file = None, [], None, 0, False
    while i < len(words):
        word = words[i]
        if word in ("-X", "--method") and i + 1 < len(words):
            method, i = words[i + 1].upper(), i + 1
        elif word.startswith("--method=") or (word.startswith("-X") and len(word) > 2):
            method = word.split("=", 1)[1].upper() if "=" in word else word[2:].upper()
        elif word in ("-f", "-F", "--field", "--raw-field", "--input") and i + 1 < len(words):
            fields.append(words[i + 1])
            from_file = from_file or word == "--input" or "=@" in words[i + 1]
            i += 1
        elif word.startswith(("--field=", "--raw-field=", "--input=")):
            fields.append(word.split("=", 1)[1])
            from_file = from_file or word.startswith("--input=") or "=@" in word
        elif word in GH_API_VALUES:
            i += 1
        elif not word.startswith("-") and endpoint is None:
            endpoint = word
        i += 1
    method = method or ("POST" if fields else "GET")
    if (
        method == "GET"
        or (endpoint or "").lstrip("/").startswith("search/")
        or (
            endpoint == "graphql"
            and not from_file
            and not any("mutation" in field for field in fields)
        )
    ):
        return None
    return f"{method} {endpoint or ''}".rstrip() + " (gh api)"


def mcp_line(tool_name, tool_input):
    server, _, action = tool_name[len("mcp__") :].partition("__")
    if not MCP_HOST_RE.search(server + " " + action):
        return None
    if MCP_READ_RE.match(action) or not (
        MCP_LOCAL_RE.match(action) if action.startswith("git_") else MCP_WRITE_RE.search(action)
    ):
        return None
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    target = "/".join(
        tool_input[key] for key in ("owner", "repo") if isinstance(tool_input.get(key), str)
    )
    return (
        action.replace("_", " ").capitalize()
        + (f" on {target}" if target else "")
        + f" ({server} MCP)"
    )


def one_line(lines):
    """The actions as one line: the first as it is, the rest joined with ', then ' and started lower-case."""
    rest = [line[0].lower() + line[1:] if line[1:2].islower() else line for line in lines[1:]]
    return ", then ".join(lines[:1] + rest)


class Check:
    """The actions in one Bash or Monitor command that need approval, each as one line."""

    def __init__(self, cwd):
        self.lines, self.heredocs, self.repos = [], [], {}
        self.variables = {"HOME": os.path.expanduser("~")}
        self.created, self.remoted = (
            set(),
            set(),
        )  # repositories git init and clone or remote add make here
        self.loops, self.unresolved = (
            {},
            None,
        )  # for-loop variables and their literal words; the -C word git can't resolve
        self.branches = {}  # repository top-level folder: the branch an earlier command here moves it to, or None

    def add(self, line):
        if line and line not in self.lines:
            self.lines.append(line)

    def scan(self, text, cwd, depth=0):
        if depth > MAX_DEPTH:
            return
        text, docs = split_heredocs(text.replace("\\\n", " "))
        self.heredocs += docs
        subs, start = [], cwd
        words, stack, skip = [], [], False
        for token in [*tokenize(prepare(text, subs)), ";"]:
            if token and set(token) <= set(PUNCTUATION):
                redirect = "<" in token or ">" in token
                if set(token) & set(";|()\n") or ("&" in token and not redirect):
                    cwd = self.simple(words, cwd, subs, depth)
                    words = []
                    for char in token:  # a subshell's cd ends with it
                        if char == "(":
                            stack.append(cwd)
                        elif char == ")" and stack:
                            cwd = stack.pop()
                skip = redirect and "(" not in token  # the word after a redirection is its target
                continue
            if skip:
                skip = False
                continue
            words.append(token.replace("\0", "#"))
        for lead, _, body, _ in docs:
            if feeds_shell(lead):
                self.scan(body, start, depth + 1)
        for sub in subs:
            self.scan(sub, start, depth + 1)

    def simple(self, words, cwd, subs, depth):
        """Check one simple command; return the directory the commands after it run in."""
        while words and words[0] in RESERVED:
            words = words[1:]
        if not words:
            return cwd
        if words[0] in DECLARE or all(ASSIGN_RE.match(word) for word in words):
            for word in words:
                if ASSIGN_RE.match(word):
                    name, _, value = word.partition("=")
                    self.variables[name] = self.expand(value, cwd, subs)
            return cwd
        if words[0] in ("cd", "pushd"):
            args = [arg for arg in words[1:] if arg not in ("-L", "-P", "-e", "-@", "--")]
            return self.resolve(
                cwd, self.expand(args[0], cwd, subs) if args else self.variables.get("HOME")
            )
        if words[0] == "popd":
            return None
        if words[0] == "for" and len(words) > 3 and words[2] == "in":
            self.loops[words[1]] = words[3:]
        self.command(words, cwd, subs, depth)
        return cwd

    def expand(self, word, cwd, subs):
        """The word with its variables and $(pwd) or $(git rev-parse --show-toplevel) filled in, or None."""
        for match in PLACEHOLDER_RE.finditer(word):
            inner = subs[int(match.group(1))].strip()
            state = self.repository(cwd) if inner == "git rev-parse --show-toplevel" else None
            value = cwd if inner == "pwd" else state[0] if state and state[0] else None
            if value is None:
                return None
            word = word.replace(match.group(0), value)
        for match in VAR_RE.finditer(word):
            name = match.group(1) or match.group(2)
            value = cwd if name == "PWD" else self.variables.get(name, os.environ.get(name))
            if value is None:
                return None
            word = word.replace(match.group(0), value)
        return word

    def resolve(self, cwd, target):
        if target is None or target == "-":
            return None
        if target == "~" or target.startswith("~/"):
            target = (self.variables.get("HOME") or os.path.expanduser("~")) + target[1:]
        if not os.path.isabs(target):
            if cwd is None:
                return None
            target = os.path.join(cwd, target)
        return os.path.normpath(target)

    def command(self, words, cwd, subs, depth):
        while True:
            while words and ASSIGN_RE.match(words[0]):
                if words[0].split("=", 1)[0] in ("GIT_DIR", "GIT_WORK_TREE"):
                    cwd = None
                words = words[1:]
            if not words:
                return
            if "$" in words[0]:  # a command named by a variable
                words = [self.expand(words[0], cwd, subs) or words[0], *words[1:]]
            head = os.path.basename(words[0])
            if head not in WRAPPER_VALUES:
                break
            words = unwrap(head, words[1:])
        if head in SHELLS:
            script = shell_script(words[1:])
            if script is not None:
                self.scan(script, cwd, depth + 1)
        elif head == "eval":
            self.scan(" ".join(words[1:]), cwd, depth + 1)
        elif head == "git":
            if any(self.variables.get(name) is not None for name in ("GIT_DIR", "GIT_WORK_TREE")):
                cwd = None
            self.git(words[1:], cwd, subs, depth)
        elif head == "gh":
            self.gh(words[1:], cwd)

    def repository(self, directory):
        """(top-level folder, remote names), ("", []) outside any repository, or None when it can't be known."""
        if directory is None:
            return None
        for roots, remotes in ((self.remoted, ["origin"]), (self.created, [])):
            root = next((root for root in roots if inside(directory, root)), None)
            if root:
                return root, remotes
        if directory not in self.repos:
            self.repos[directory] = lookup(directory)
        return self.repos[directory]

    def name(self, directory):
        state = self.repository(directory)
        if state and state[0]:
            return os.path.basename(state[0])
        if directory:
            return os.path.basename(directory.rstrip("/")) or directory
        return self.unresolved or "unknown repo"

    def describe(self, word):
        """What can be said of a -C argument that can't be resolved: as written, and the words of a for loop over it."""
        text = f'the repository in "{word}"'
        names = [match.group(1) or match.group(2) for match in VAR_RE.finditer(word)]
        values = self.loops.get(names[0]) if len(names) == 1 else None
        if values and not any("$" in value or PLACEHOLDER_RE.search(value) for value in values):
            text += f" (one of {', '.join(values)})"
        return text

    def git(self, args, cwd, subs, depth):
        i, directory, self.unresolved = 0, cwd, None
        while i < len(args) and args[i].startswith("-"):
            word = args[i]
            if word == "-C" and i + 1 < len(args):
                directory = self.resolve(directory, self.expand(args[i + 1], directory, subs))
                self.unresolved = self.describe(args[i + 1]) if directory is None else None
            elif word.split("=", 1)[0] in ("--git-dir", "--work-tree"):
                directory = None
            i += 2 if word in GIT_VALUE_OPTIONS else 1
        if i >= len(args):
            return
        sub, rest = args[i], args[i + 1 :]
        if "$" in sub or PLACEHOLDER_RE.search(sub):  # a subcommand from a variable or substitution
            sub = self.expand(sub, directory, subs) or sub
            if "$" in sub or PLACEHOLDER_RE.search(sub):
                self.add(UNKNOWN_SUB_LINE)
                return
        if sub not in KNOWN:
            self.alias(sub, rest, directory, subs, depth)
            return
        options = Options(sub, rest)
        if options.has("-h", "--help"):
            return
        if sub in ("init", "clone") and directory is not None:
            if sub == "init":
                target = options.positional[0] if options.positional else "."
                self.created.add(self.resolve(directory, target))
            elif options.positional:
                url = options.positional[0].rstrip("/")
                target = (
                    options.positional[1]
                    if len(options.positional) > 1
                    else os.path.basename(url).removesuffix(".git")
                )
                self.remoted.add(self.resolve(directory, target))
        elif sub == "remote" and rest[:1] == ["add"] and directory is not None:
            state = self.repository(directory)
            self.remoted.add(state[0] if state and state[0] else directory)
        elif sub == "worktree" and rest[:1] == ["add"] and directory is not None:
            positional, state = Options("worktree", rest[1:]).positional, self.repository(directory)
            if positional and state and state[0]:  # a new worktree shares its repository's remotes
                (self.remoted if state[1] else self.created).add(
                    self.resolve(directory, positional[0])
                )
            self.add(self.worktree(Options("worktree", rest[1:]), directory))
        elif sub == "worktree" and rest[:1] == ["remove"]:
            remove = Options("worktree", rest[1:])
            if remove.has("-f", "--force"):
                self.add(self.discard(sub, remove, rest, directory))
        elif sub in TOWARD_REMOTE:
            self.add(self.toward_remote(sub, options, directory, subs))
        elif sub in DISCARDING:
            if self.discards(sub, options) or (
                sub == "checkout" and self.path_checkout(options, directory)
            ):
                self.add(self.discard(sub, options, rest, directory))
            if sub in ("checkout", "switch", "branch"):
                self.add(self.branch_change(sub, options, directory))

    def has_remote(self, directory):
        """False only for a repository known to have no remote, or a folder outside any repository."""
        state = self.repository(directory)
        return state is None or bool(state[1])

    def current_branch(self, directory):
        """The branch commits in this folder land on, or None when it can't be told."""
        state = self.repository(directory)
        top = state[0] if state else None
        if not top:
            return None
        if top in self.branches:
            return self.branches[top]
        out = run(["git", "branch", "--show-current"], top) if os.path.isdir(top) else None
        return (out.stdout.strip() or None) if out and not out.returncode else None

    def moved(self, directory, branch):
        state = self.repository(directory)
        if state and state[0]:
            self.branches[state[0]] = branch

    def branch_change(self, sub, options, directory):
        """The line for creating or switching to a branch in a repository with a remote, or None."""
        positional, name = options.positional, None
        if sub == "branch":
            used = {f"-{char}" for char in options.short} | set(options.long)
            if (
                not positional
                or not used <= BRANCH_CREATE_OPTIONS
                or not self.has_remote(directory)
            ):
                return None
            return f"Create branch {positional[0]} in {self.name(directory)}"
        if sub == "checkout":
            new = options.value("-b", "-B", "--orphan")
            if new is None and (
                options.dashdash
                or len(positional) != 1
                or positional[0] == "."
                or options.has("-p", "--patch")
                or self.path_checkout(options, directory)
            ):
                return None
        else:
            new = options.value("-c", "-C", "--create", "--force-create", "--orphan")
            if new is None and not positional:
                return None
        if not self.has_remote(directory):
            return None
        name = self.name(directory)
        if new is not None:
            self.moved(directory, new)
            return f"Create branch {new} in {name} and switch to it"
        target = positional[0]
        self.moved(directory, None if target == "-" else target)
        return f"Switch {name} to " + ("the previous branch" if target == "-" else target)

    def worktree(self, options, directory):
        """The line for git worktree add in a repository with a remote, or None."""
        if not options.positional or directory is None or not self.has_remote(directory):
            return None
        path, new = options.positional[0], options.value("-b", "-B")
        state = self.repository(directory)
        if new is not None:
            self.branches[self.resolve(directory, path)] = new
        name = os.path.basename(state[0]) if state and state[0] else self.name(directory)
        return f"Add worktree {path} to {name}" + (f" on new branch {new}" if new else "")

    def alias(self, sub, rest, directory, subs, depth):
        if depth >= MAX_DEPTH or not re.fullmatch(r"[\w.-]+", sub):
            return
        place = existing(directory) if directory else None
        out = run(["git", "config", "--get", f"alias.{sub}"], place) if place else None
        alias = out.stdout.strip() if out and not out.returncode else ""
        if alias.startswith("!"):
            self.scan(alias[1:] + " " + shlex.join(rest), directory, depth + 1)
        elif alias:
            self.git(shlex.split(alias) + rest, directory, subs, depth + 1)

    def toward_remote(self, sub, options, directory, subs):
        if (
            (sub in ("merge", "rebase", "cherry-pick", "revert", "am") and options.has(*STOPS))
            or (sub in ("commit", "pull") and options.has("--dry-run"))
            or (sub == "push" and options.has("-n", "--dry-run"))
        ):
            return None
        explicit = sub == "push" and options.positional and URLISH_RE.search(options.positional[0])
        state = self.repository(directory)
        if state is not None and not state[1] and not explicit:
            return None
        name, positional = self.name(directory), options.positional
        note = (
            " (--no-verify)"
            if options.has("--no-verify") or (sub == "commit" and options.has("-n"))
            else ""
        )
        if options.has(*CONTINUES):
            return f"Continue {sub} in {name}"
        if sub == "commit":
            subject, branch = self.subject(options, directory, subs), self.current_branch(directory)
            line = f"Amend last commit in {name}" if options.has("--amend") else f"Commit to {name}"
            line += f" on {branch}" if branch else ""
            return line + (f': "{subject}"' if subject else "") + note
        if sub == "push":
            return self.push(options, name, state) + note
        if sub == "merge":
            return f"Merge {items(positional)} into {name}" if positional else f"Merge into {name}"
        if sub == "pull":
            return (
                f"Pull {' '.join(positional[:2])} into {name}"
                if positional
                else f"Pull into {name}"
            )
        if sub == "rebase":
            onto = options.value("--onto") or (positional[0] if positional else None)
            return f"Rebase {name} onto {onto}" if onto else f"Rebase {name}"
        if sub == "am":
            return f"Apply patches to {name}"
        what = positional[0] if len(positional) == 1 else f"{len(positional)} commits"
        return (
            f"Cherry-pick {what} into {name}"
            if sub == "cherry-pick"
            else f"Revert {what} in {name}"
        )

    def push(self, options, name, state):
        remote, refs = (
            (options.positional[0], options.positional[1:]) if options.positional else (None, [])
        )
        if options.has("-d", "--delete") or any(ref.lstrip("+").startswith(":") for ref in refs):
            names = [ref.lstrip("+:") for ref in refs]
            return f"Delete {items(names) or 'refs'} on {remote or 'the remote'}"
        force = options.has("-f", "--force", "--force-with-lease", "--force-if-includes") or any(
            ref.startswith("+") for ref in refs
        )
        what = (
            "tags"
            if options.has("--tags")
            else "all branches"
            if options.has("--all")
            else "as a mirror"
            if options.has("--mirror")
            else None
        )
        top, remotes = state if state else ("", [])
        branches = [destination(ref) for ref in refs]
        if "HEAD" in branches and top:
            out = run(["git", "branch", "--show-current"], top)
            current = out.stdout.strip() if out and not out.returncode else ""
            branches = [current if name == "HEAD" and current else name for name in branches]
        branch = items(branches) if refs else None
        if not refs and top:
            out = run(["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{push}"], top)
            ref = out.stdout.strip() if out and not out.returncode else ""
            upstream = next(
                (r for r in sorted(remotes, key=len, reverse=True) if ref.startswith(r + "/")), None
            )
            if remote is None or remote == upstream:
                remote = remote or upstream
                branch = ref[len(upstream) + 1 :] if upstream and not what else None
            if branch is None and not what:
                out = run(["git", "branch", "--show-current"], top)
                branch = out.stdout.strip() if out and not out.returncode else None
        target = " ".join(
            part for part in (shorten(remote, 40) if remote else None, branch) if part
        )
        return (
            ("Force-push" if force else "Push")
            + f" {name}"
            + (f" {what}" if what else "")
            + (f" to {target}" if target else "")
        )

    def subject(self, options, directory, subs):
        """The first line of a commit's message from -m, -F <file> or -F - (a heredoc), or None."""
        message, source = options.value("-m", "--message"), options.value("-F", "--file")
        if message is not None:
            match = PLACEHOLDER_RE.search(message)
            if match:
                tag = HEREDOC_RE.search(subs[int(match.group(1))])
                text = self.heredoc(tag.group(3)) if tag else None
            else:
                text = None if VAR_RE.search(message) else message
        elif source == "-":
            text = self.heredoc(None)
        elif source and directory:
            try:
                with open(self.resolve(directory, source), errors="replace") as handle:
                    text = "\n".join(
                        line for line in handle.read(65536).splitlines() if not line.startswith("#")
                    )
            except OSError:
                text = None
        else:
            text = None
        line = next((line.strip() for line in (text or "").splitlines() if line.strip()), None)
        return shorten(line) if line else None

    def heredoc(self, tag):
        """The body of the first unused heredoc with this delimiter, or for -F - the first opened by a commit."""
        unused = [doc for doc in self.heredocs if not doc[3] and (tag is None or doc[1] == tag)]
        doc = next(
            (doc for doc in unused if tag is not None or "commit" in doc[0]),
            unused[0] if unused else None,
        )
        if doc is None:
            return None
        doc[3] = True
        return doc[2]

    @staticmethod
    def path_checkout(options, directory):
        """`git checkout <file>` restores a file when the word is no commit but names a file or folder."""
        place = existing(directory) if directory else None
        if (
            len(options.positional) != 1
            or not place
            or options.has("-b", "-B", "-t", "--track", "-d", "--detach", "--orphan", "-l")
        ):
            return False
        word = options.positional[0]
        out = run(["git", "rev-parse", "--verify", "--quiet", word + "^{commit}"], place)
        return bool(out and out.returncode and os.path.exists(os.path.join(place, word)))

    @staticmethod
    def discards(sub, options):
        if sub == "reset":
            return options.has("--hard")
        if sub == "clean":
            return not options.has("-n", "--dry-run")
        if sub == "checkout":
            return (
                options.dashdash
                or "." in options.positional
                or len(options.positional) > 1
                or options.has("-f", "--force", "-p", "--patch", "--ours", "--theirs")
            )
        if sub == "switch":
            return options.has("-f", "--force", "--discard-changes")
        if sub == "restore":
            return not options.has("-S", "--staged") or options.has("-W", "--worktree")
        if sub == "stash":
            return options.positional[:1] in (["drop"], ["clear"])
        if sub == "rm":  # without -f, git rm refuses files with uncommitted changes
            return options.has("-f", "--force") and not options.has("--cached")
        if sub == "read-tree":
            return options.has("-u") and options.has("--reset")
        return options.has("-D") or (options.has("-d", "--delete") and options.has("-f", "--force"))

    def discard(self, sub, options, rest, directory):
        if directory is not None and in_temp(directory):
            return None
        state = self.repository(directory)
        if state is not None and (
            not state[0] or any(inside(directory, root) for root in self.created)
        ):
            return None
        name, positional = self.name(directory), options.positional
        if sub == "reset":
            if positional and positional[0] != "HEAD":
                return f"Reset {name} to {positional[0]} (reset --hard)"
            return f"Discard uncommitted changes in {name} (reset --hard)"
        if sub == "clean":
            flags = " ".join(word for word in rest if word.startswith("-"))
            return f"Delete untracked files in {name} (clean{' ' + flags if flags else ''})"
        if sub == "stash":
            if positional[0] == "clear":
                return f"Clear all stashes in {name}"
            return f"Drop {positional[1] if len(positional) > 1 else 'the latest stash'} in {name}"
        if sub == "branch":
            return f"Delete branch {items(positional)} in {name}"
        if sub == "worktree":
            return f"Delete worktree {positional[0] if positional else ''} and its uncommitted changes in {name}"
        if sub == "read-tree":
            return f"Discard uncommitted changes in {name} (read-tree -u --reset)"
        if sub == "rm":
            paths = positional + options.paths
            if len(paths) == 1:
                return (
                    f"Delete {shorten(paths[0], 40)} with its uncommitted changes in {name} (rm -f)"
                )
            return f"Delete {len(paths)} files with their uncommitted changes in {name} (rm -f)"
        if sub == "switch":
            flag = "--discard-changes" if options.has("--discard-changes") else "-f"
            return f"Discard uncommitted changes in {name} (switch {flag})"
        if options.has("-p", "--patch"):
            return f"Discard selected changes in {name} ({sub} -p)"
        if sub == "checkout" and not options.dashdash:
            if len(positional) > 1:
                paths = positional[1:]
            elif options.has("-f", "--force") and "." not in positional:
                return f"Discard uncommitted changes in {name} (checkout -f)"
            else:
                paths = positional
        else:
            paths = options.paths + ([] if sub == "checkout" else positional)
        what = (
            "all files"
            if not paths or "." in paths
            else shorten(paths[0], 40)
            if len(paths) == 1
            else f"{len(paths)} files"
        )
        return f"Discard changes to {what} in {name}"

    def gh(self, args, cwd):
        target, words, i = None, [], 0
        while i < len(args):
            word = args[i]
            if word in ("-R", "--repo") and i + 1 < len(args):
                target, i = args[i + 1], i + 2
                continue
            if word.startswith("--repo="):
                target = word.split("=", 1)[1]
            else:
                words.append(word)
            i += 1
        if not words or {"-h", "--help"} & set(words) or words[0] in GH_LOCAL_GROUPS:
            return
        group, verb = words[0], words[1] if len(words) > 1 else ""
        if group == "api":
            self.add(gh_api(words[1:]))
            return
        if not (
            verb in GH_WRITE_VERBS
            or (group == "workflow" and verb == "run")
            or (group == "pr" and verb == "checkout")
        ):
            return
        ident = words[2] if len(words) > 2 and not words[2].startswith("-") else None
        noun = GH_NOUNS.get(group, group)
        thing = (
            f"{noun} #{ident}"
            if ident and ident.isdigit() and group in ("pr", "issue")
            else f"{noun} {ident}"
            if ident
            else noun
        )
        state = self.repository(cwd)
        repo = target or (os.path.basename(state[0]) if state and state[0] else None)
        place = f" in {repo}" if repo and group != "repo" else ""
        title = next(
            (words[j + 1] for j in range(2, len(words) - 1) if words[j] in ("-t", "--title")), None
        ) or next((word.split("=", 1)[1] for word in words if word.startswith("--title=")), None)
        line = GH_TEMPLATES.get(verb, verb.capitalize() + " {}").format(thing) + place
        self.add(line + (f': "{shorten(title)}"' if title and verb == "create" else "") + " (gh)")


def ask(reason):
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": reason,
                }
            }
        )
    )


def main():
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
        tool_name, tool_input = payload.get("tool_name") or "", payload.get("tool_input") or {}
        lines = []
        if tool_name in ("Bash", "Monitor"):
            cwd = payload.get("cwd") or os.getcwd()
            check = Check(cwd)
            check.scan(tool_input.get("command") or "", cwd)
            lines = check.lines
        elif tool_name.startswith("mcp__"):
            lines = [line for line in [mcp_line(tool_name, tool_input)] if line]
        if lines:
            ask(one_line(lines))
    except Exception:  # fail toward asking
        if re.search(r"\bgit\b|\bgh\b", raw):
            ask(ERROR_LINE)
    sys.exit(0)


if __name__ == "__main__":
    main()
