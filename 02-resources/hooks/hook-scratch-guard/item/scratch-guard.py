#!/usr/bin/env python3
"""PreToolUse guard (Bash|Write|Edit|MultiEdit|NotebookEdit): keep scratch files out of /tmp.

Write, Edit, MultiEdit, NotebookEdit: denied when the file path resolves under /private/tmp (which /tmp links to)
       outside the session scratchpad root, /private/tmp/claude-<uid>/.
Bash:  denied when a write target is under /tmp or /private/tmp outside that root. Checked word by word, so a path
       that is only mentioned (a commit message, a grep pattern, the source of a cp) passes. Write targets are a
       redirect target, the value of -o, --output or --output-document, an operand of mkdir, touch or tee, the
       destination of cp, mv, ln, rsync or install, and the files edited by sed -i or --in-place and perl -i (not
       the sed script or the perl code). $(...), `...` and sh/bash/zsh -c scripts are checked too. Heredoc bodies
       are data and are skipped, except where the heredoc feeds sh, bash or zsh. Environment variables in a target
       are expanded.
A quoted or escaped > is a word, $(...) and backticks in single quotes are text, and a comment ends at its line.
-o names an output file except for ls, grep, rg, find, ssh, scp and similar.
Known gap: a write made from a program's own code (python -c "open(...)", node -e, perl code, sed's w command) is
not checked, nor a relative target written from a cwd under /tmp.
The system temp folder that mktemp and $TMPDIR use is /var/folders/ on macOS, so it is not affected.
Output: a deny decision as JSON on stdout, else nothing. Input that is not a tool event exits 2.
"""

import json
import os
import re
import shlex
import sys

UID = os.getuid()
TMP = re.compile(r"(?:/private)?/tmp(?!/claude-%d(?:/|$))(?:/|$)" % UID)
SCRATCHPAD = re.compile(r"/private/tmp/claude-%d(?:/|$)" % UID)
SEPARATOR = re.compile(r"[;&|()]+")
REDIRECT = re.compile(r"[&\d]*>+[|&]?")
SED_SUFFIX = re.compile(r"|\.[\w.~-]*")
HEREDOC_RE = re.compile(r"(?<!<)<<(?!<)(-?)\s*(['\"]?)([\w.-]+)\2")
MASK = {
    c: chr(0xE000 + i) for i, c in enumerate(";&|()<>")
}  # an operator character that is only a word
UNMASK = {ord(m): c for c, m in MASK.items()}
LITERAL_OPERATOR = re.compile(r"""\\([;&|()<>])|(?<!\S)(['"])([;&|()<>]+)\2(?!\S)""")
NO_OUTPUT_O = {
    "ls",
    "grep",
    "egrep",
    "fgrep",
    "rg",
    "ag",
    "find",
    "ssh",
    "scp",
    "sftp",
    "ps",
    "tar",
}  # -o is not a file
OUTPUT_FLAGS = {"-o", "--output", "--output-document"}
WGET_FLAGS = (
    "-o",
    "-O",
)  # wget -O FILE; elsewhere -O is a flag or an input (tar -O, git diff -O orderfile)
WRAPPER_VALUE_FLAGS = {
    "sudo": "-u -g -C -h -p -r -t -U -D -R -T",
    "doas": "-u -C",
    "nice": "-n",
    "env": "-u -C -S",
}
ALL_OPERANDS = {"mkdir", "touch", "tee"}
LAST_OPERAND = {"cp", "mv", "ln", "rsync", "install"}
SHELLS = {"sh", "bash", "zsh"}
SHELL_C_FLAG = re.compile(r"-[a-zA-Z]*c[a-zA-Z]*")
WRAPPERS = {"env", "command", "builtin", "exec", "time", "nohup", "sudo", "doas", "nice"}
FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
REASON = (
    "Scratch files go in the session scratchpad, /private/tmp/claude-%d/.../scratchpad as the system prompt "
    "names it, not in /tmp." % UID
)


def in_tmp(path):
    real = os.path.realpath(os.path.expanduser(path))
    return (real == "/private/tmp" or real.startswith("/private/tmp/")) and not SCRATCHPAD.match(
        real
    )


def resolved(target):
    """An absolute or ~ target with .., // and symlinks resolved, as for the file tools."""
    if target.startswith(("/", "~")):
        return os.path.realpath(os.path.expanduser(target))
    return target


def words(command):
    command = LITERAL_OPERATOR.sub(
        lambda m: "".join(MASK[c] for c in m.group(1) or m.group(3)),
        strip_comments(command.replace("\\\n", " ")),
    )
    lex = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    lex.commenters = ""
    try:
        return list(lex)
    except ValueError:
        return command.split()


def simple_commands(tokens):
    """Yield (words, redirect targets) per simple command."""
    current, targets = [], []
    for i, token in enumerate(tokens):
        if SEPARATOR.fullmatch(token):
            if current or targets:
                yield current, targets
            current, targets = [], []
        elif REDIRECT.fullmatch(token):
            if i + 1 < len(tokens) and not SEPARATOR.fullmatch(tokens[i + 1]):
                targets.append(tokens[i + 1])
        elif not (i and REDIRECT.fullmatch(tokens[i - 1])):
            current.append(token)
    if current or targets:
        yield current, targets


def heredoc_operators(line):
    """The heredoc operators on one line that the shell reads as such: not inside quotes, not a here-string (<<<),
    not in a comment. $( ... ) inside double quotes is a command again."""
    found, stack, i = (
        [],
        [""],
        0,
    )  # "" a command, "(" a command inside parentheses, "'" or '"' a quoted string
    while i < len(line):
        char, top, nxt = line[i], stack[-1], line[i + 1 : i + 2]
        if char == "\\" and top != "'":
            i += 2
            continue
        if top == "'":
            if char == "'":
                stack.pop()
        elif char == "$" and nxt == "(" and top != "'":
            stack.append("(")
            i += 1
        elif top == '"':
            if char == '"':
                stack.pop()
        elif char in "'\"":
            stack.append(char)
        elif char == "(":
            stack.append("(")
        elif char == ")" and top == "(":
            stack.pop()
        elif char == "#" and (i == 0 or line[i - 1] in " \t;&|("):
            break
        elif line.startswith("<<<", i):
            i += 2  # a here-string
        elif line.startswith("<<", i):
            match = HEREDOC_RE.match(line, i)
            if match:
                found.append(match)
                i = match.end() - 1
        i += 1
    return found


def strip_comments(command):
    """The command without its comments (a # that starts a word, outside quotes), keeping each newline."""
    out, stack, i = [], [""], 0
    while i < len(command):
        char, top, nxt = command[i], stack[-1], command[i + 1 : i + 2]
        if char == "\\" and top != "'":
            out.append(command[i : i + 2])
            i += 2
            continue
        if top == "'":
            if char == "'":
                stack.pop()
        elif char == "$" and nxt == "(":
            stack.append("(")
            out.append(char)
            char, i = nxt, i + 1
        elif top == '"':
            if char == '"':
                stack.pop()
        elif char in "'\"":
            stack.append(char)
        elif char == "(":
            stack.append("(")
        elif char == ")" and top == "(":
            stack.pop()
        elif char == "#" and (i == 0 or command[i - 1] in " \t\n;&|("):
            end = command.find("\n", i)
            i = len(command) if end < 0 else end
            continue
        out.append(char)
        i += 1
    return "".join(out)


def strip_heredocs(command):
    """The command without its heredoc bodies, which are data, except where the heredoc feeds sh, bash or zsh."""
    out, pending = (
        [],
        [],
    )  # pending: (delimiter, strip leading tabs, keep body) per open heredoc, in order
    for line in command.split("\n"):
        if pending:
            delimiter, tabs, keep = pending[0]
            if (line.lstrip("\t") if tabs else line) == delimiter:
                pending.pop(0)
            elif keep:
                out.append(line)
            continue
        out.append(line)
        for m in heredoc_operators(line):
            before = SEPARATOR.split(line[: m.start()])[-1].split()
            pending.append(
                (
                    m.group(3),
                    bool(m.group(1)),
                    bool(before) and os.path.basename(before[0]) in SHELLS,
                )
            )
    return "\n".join(out)


def substitutions(command):
    """The commands run by $(...) and backtick substitutions that the shell expands: not those in single quotes, in
    $'...' or escaped. A single quote that never closes (an apostrophe) is not a quote."""
    found, i, double = [], 0, False
    while i < len(command):
        char = command[i]
        if char == "\\":
            i += 2
            continue
        if (char == "'" and not double) or (
            char == "$" and command[i + 1 : i + 2] == "'" and not double
        ):
            at = i + (2 if char == "$" else 1)
            while at < len(command) and command[at] != "'":
                at += 2 if char == "$" and command[at] == "\\" else 1
            if at < len(command):
                i = at + 1
                continue
        elif char == '"':
            double = not double
        elif char == "`":
            end = i + 1
            while end < len(command) and command[end] != "`":
                end += 2 if command[end] == "\\" else 1
            found.append(command[i + 1 : end])
            i = end
        elif char == "$" and command[i + 1 : i + 2] == "(" and command[i + 2 : i + 3] != "(":
            level, end = 1, i + 2
            while end < len(command) and level:
                level += {"(": 1, ")": -1}.get(command[end], 0)
                end += 1
            found.append(command[i + 2 : end - 1] if level == 0 else command[i + 2 :])
            i = end - 1
        i += 1
    return found


def sed_targets(args):
    """The files sed -i or --in-place edits: the operands after the script, which is the first operand unless -e
    or -f gave it. A bare -i takes the next word as its suffix only when that word is empty or starts with a dot,
    as BSD sed's -i '' or -i .bak."""
    in_place, script_given, operands, i = False, False, [], 0
    while i < len(args):
        arg = args[i]
        i += 1
        if arg == "--":
            operands += args[i:]
            break
        if arg.startswith("--"):
            option, eq, _ = arg.partition("=")
            if option == "--in-place":
                in_place = True
            elif option in ("--expression", "--file", "--line-length"):
                script_given = script_given or option != "--line-length"
                if not eq:
                    i += 1
        elif arg.startswith("-") and arg != "-":
            for j, flag in enumerate(arg[1:], 2):
                if flag == "i":
                    in_place = True
                    if j == len(arg) and i < len(args) and SED_SUFFIX.fullmatch(args[i]):
                        i += 1
                    break
                if flag in "ef":
                    script_given = True
                    if j == len(arg):
                        i += 1
                    break
        else:
            operands.append(arg)
    if not in_place:
        return []
    return operands if script_given else operands[1:]


def perl_targets(args):
    """The files perl -i edits: the operands after its switches, less the program file when no -e or -E gave the
    code."""
    in_place, code_given, i = False, False, 0
    while i < len(args):
        arg = args[i]
        if arg == "--":
            i += 1
            break
        if not arg.startswith("-") or arg == "-":
            break
        i += 1
        for j, flag in enumerate(arg[1:], 2):
            if flag == "i":
                in_place = True
                break
            if flag in "eE":
                code_given = True
                if j == len(arg):
                    i += 1
                break
            if flag in "IMmFxCdD":
                break
    if not in_place:
        return []
    return args[i:] if code_given else args[i + 1 :]


def write_targets(cmd):
    """The paths a simple command writes to through its arguments, and any sh -c script it runs."""
    while cmd and (re.fullmatch(r"\w+=.*", cmd[0]) or os.path.basename(cmd[0]) in WRAPPERS):
        wrapper = os.path.basename(cmd[0]) if not re.fullmatch(r"\w+=.*", cmd[0]) else None
        cmd = cmd[1:]
        while wrapper and cmd and cmd[0].startswith("-"):
            takes_value = cmd[0] in WRAPPER_VALUE_FLAGS.get(wrapper, "").split()
            cmd = cmd[2 if takes_value else 1 :]
    if not cmd:
        return [], []
    name, args = os.path.basename(cmd[0]), cmd[1:]
    if name in SHELLS:
        for i, arg in enumerate(args[:-1]):
            if SHELL_C_FLAG.fullmatch(arg):
                return [], [args[i + 1]]
    if name == "eval" and args:
        return [], [" ".join(args)]
    if name == "sed":
        return sed_targets(args), []
    if name == "perl":
        return perl_targets(args), []
    targets, operands = [], []
    for i, arg in enumerate(args):
        option, _, value = arg.partition("=")
        if option in OUTPUT_FLAGS and value:
            targets.append(value)
        elif (
            (arg in OUTPUT_FLAGS or (name == "wget" and arg == "-O"))
            and i + 1 < len(args)
            and not (arg == "-o" and name in NO_OUTPUT_O)
        ):
            targets.append(args[i + 1])
        elif (
            len(arg) > 2
            and arg[:2] in (WGET_FLAGS if name == "wget" else ("-o",))
            and not arg.startswith("--")
        ):
            targets.append(arg[2:])
        elif name in LAST_OPERAND and option in ("-t", "--target-directory"):
            targets.append(value or (args[i + 1] if i + 1 < len(args) else ""))
        elif not arg.startswith("-"):
            operands.append(arg)
    if name in ALL_OPERANDS:
        targets += operands
    elif name in LAST_OPERAND and operands:
        targets.append(operands[-1])
    return targets, []


def bash_write_targets(command):
    """Every write target in a Bash command, including those in $(...), `...` and sh -c scripts, with environment
    variables expanded."""
    command = strip_heredocs(command)
    found = [t for inner in substitutions(command) for t in bash_write_targets(inner)]
    for cmd, targets in simple_commands(words(command)):
        paths, scripts = write_targets(cmd)
        found += (
            targets + paths + [t for s in scripts for t in bash_write_targets(s.translate(UNMASK))]
        )
    return [resolved(os.path.expandvars(t.translate(UNMASK))) for t in found if t]


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        print("hook input is not valid JSON", file=sys.stderr)
        return 2
    if not isinstance(data, dict) or not isinstance(data.get("tool_input") or {}, dict):
        print("hook input is not a tool event", file=sys.stderr)
        return 2
    tool = data.get("tool_name")
    args = data.get("tool_input") or {}
    denied = False
    if tool == "Bash":
        command = args.get("command")
        denied = isinstance(command, str) and any(TMP.match(t) for t in bash_write_targets(command))
    elif tool in FILE_TOOLS:
        path = args.get("file_path") or args.get("notebook_path") or ""
        denied = isinstance(path, str) and bool(path) and in_tmp(path)
    if denied:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": REASON,
                    }
                }
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
