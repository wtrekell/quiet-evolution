#!/usr/bin/env python3
"""PreToolUse hook: deny Bash and Monitor commands that delete files permanently or destroy macOS disks and backups.

Files (use trash instead):
    rm, unlink, shred, srm
    find ... -delete, find ... -exec/-execdir/-ok/-okdir rm (or any command above)
    rsync --delete*, --remove-source-files (a --dry-run or -n run passes; the user runs the real one with `! <command>`)
Irreversible (the user runs these themselves with `! <command>`):
    diskutil eraseDisk, eraseVolume, reformat, zeroDisk, randomDisk, secureErase, partitionDisk, deleteVolume,
             apfs deleteVolume/deleteContainer/eraseVolume/deleteVolumeGroup/deleteSnapshot,
             cs delete/deleteVolume, appleRAID delete
    tmutil delete, deletelocalsnapshots, deleteinprogress
    dd of=/dev/disk* or of=/dev/rdisk*
    osascript that empties the Trash (-e text or a script file), or runs `do shell script` with a command above
    mkfs*, newfs_* on /dev/disk*

Found in every command of a Bash or Monitor call: compound commands (&&, ||, ;, |, &, newlines, subshells,
process substitution <(...)), loop, if and brace bodies (do, then, else, {, !), $(...) and backtick substitutions,
VAR=x prefixes, binaries named by path (/bin/rm, ./rm, \\rm, GNU names such as grm and gfind), quoted words and line
continuations, wrappers (sudo, doas, env, env -S, command, builtin, exec, nohup, time, timeout, nice, xargs, setsid,
caffeinate, stdbuf, arch, ionice, chroot, busybox, uv run), shells run with -c (bash, sh, zsh, dash, ksh, csh, tcsh,
fish, su, also -lc), eval, here-strings fed to a shell, a heredoc whose body reaches a shell (fed straight to one,
sh <<EOF, or piped into one through cat or tee, cat <<EOF | sh), echo or printf piped into a shell, a command
named by a variable assigned earlier in the same command ($cmd after cmd=rm), the command run by find -exec, and
inline interpreter code (python -c, node -e, ruby -e, perl -e, php -r) that calls a deletion API or runs a
command above. rsync with --delete or --remove-source-files deletes too, as does any abbreviation of them
(--del..., --rem...), unless it is a dry run: -n, --dry-run or an abbreviation from --dry, or a short-option cluster
containing n such as -anc, among the options before the first operand or `--`. The word after an option that takes a
separate value (-e, -f, -T, --exclude, --rsh and the others in RSYNC_VALUED_LONG, or an abbreviation of one) is that
value, not an option, and so is the rest of a cluster after -e, -f, -T, -B, -M or -@. rmdir only removes an empty
directory, so it passes.
A heredoc fed to anything but a shell (python3 - <<EOF, cat > f <<EOF, git commit -F - <<EOF) is text, not commands.
So is a << inside quotes or a comment, and $(...) or backticks inside single quotes ('use `rm`'). A $'...' word is
decoded as bash decodes it (\\xHH, \\NNN octal, \\uHHHH, \\UHHHHHHHH, \\cX and the one-character escapes) before the
word is classified, so $'\\x72\\x6d' and eval $'rm\\x20-rf\\x20x' are seen as rm; any $'...' still turns the
scratchpad exception off for the whole call.
Digits that touch a redirect and follow whitespace or a separator (2>/dev/null, 1>f) are a file descriptor, not a
word; a digit apart from the redirect (rm x 2 >f) is an operand.

Scratchpad exception: rm, grm, unlink and gunlink pass when they have at least one path operand and every operand is
strictly below a session scratchpad, /private/tmp/claude-<uid>/<project>/<session uuid>/scratchpad/ (uid of the
running user), with at least one component after `scratchpad`. Any project and session count: the scratchpad's uuid
need not be the event's session_id. An operand is below when, as text, with `..`, `.` and repeated slashes normalised
and /tmp read as /private/tmp, it is such a path, either absolute or relative to a working directory at or below a
scratchpad. The working directory is the event's cwd, followed only through a leading plain `cd <dir> &&` whose dir
is absolute or starts with ./ or ../ (a bare name may resolve through CDPATH) and holds no backslash, quote,
expansion or glob. That cd holds until the next separator other than && (if the cd fails, what follows `;`, `||`,
`|`, `&` or a newline runs in the old directory) and ends at the closing parenthesis of the subshell it is in. Any
other cd, pushd, popd or chdir, a command that is or wraps one of them, eval, source, `.`, trap or alias, and a
command named by a variable make the working directory unknown for the rest of the command, and a relative operand
then denies. A shell run with -c, a heredoc or here-string fed to a shell, and inline interpreter code start with an
unknown working directory. An operand containing `$`, a backtick, `~`, `{`, a backslash or a quote character, a glob
in a directory component, or a glob as its first character denies; a glob in the last component below a scratchpad
(.../scratchpad/x/*.json) passes, except one that starts with a dot. The exception is off for the whole call when
the command holds `$'...'` quoting or a backslash-newline line continuation, and for an rm directly followed by `(`.
It is off when rm runs under a wrapper not known to keep the working directory (sudo, doas, chroot, busybox,
uv run, env with -C, --chdir or -S, xargs, parallel). The first operand ends the options, as in macOS rm, so a later word such as
-important is a file, not an option. One operand outside denies the command, and in a chain only the
rm commands that fail are named. Known limit: the check is on the text of the path, so a symlink is not followed
(not an operand that is a symlink, not a symlink in the middle of a path, not a symlinked working directory);
`rm link/x` with a link inside a scratchpad that points outside deletes outside. Never excepted: shred, srm,
find -delete, find -exec rm, xargs or parallel running rm (their operands come from elsewhere), inline interpreter
deletion.

Allowed: trash, git rm, and these words used only as arguments (grep rm, echo "rm -rf", man rm).
Script files, Makefiles and package.json scripts are not read, so `make clean` still runs.

Output: hookSpecificOutput.permissionDecision "deny" with what to do instead, or nothing.
On an internal error it denies if the input mentions any of the commands above or holds `$'`.
"""

import contextlib
import json
import os
import posixpath
import re
import shlex
import sys

FILE_CMDS = {"rm", "unlink", "shred", "srm", "grm", "gunlink", "gshred"}
SCRATCH_CMDS = {
    "rm",
    "unlink",
    "grm",
    "gunlink",
}  # pass when every operand is below a session scratchpad
SCRATCH_ROOT = (
    "/private/tmp/claude-%d" % os.getuid()
)  # holds <project>/<session uuid>/scratchpad for every session
GLOB_CHARS = "*?["
UNSAFE_OPERAND_CHARS = "$`~{\\\n'\""  # expansions and escapes whose result the hook can't see
# ANSI-C quoting or a line continuation: the words the hook reads may not be the words the shell runs
EXCEPTION_OFF_RE = re.compile(r"\$'|\\\n")
# a word that changes, or can later change, the shell's working directory; `.` counts only as the command
DIR_CHANGERS = {"cd", "pushd", "popd", "chdir", "eval", "source", "trap", "alias"}
# wrappers known to run their command in the same working directory (env too, without -C, --chdir or -S)
SAME_DIR_WRAPPERS = {
    "command",
    "exec",
    "nohup",
    "time",
    "nice",
    "timeout",
    "gtimeout",
    "setsid",
    "caffeinate",
    "stdbuf",
    "arch",
    "ionice",
}
ENV_SAME_DIR_OPTIONS = {"-i", "-0", "-v", "-", "--ignore-environment", "--null"}
# rsync options: those that delete, those whose value is the next word, and flags that are also the start of a
# valued option's name (openrsync, /usr/bin/rsync on macOS, accepts any unambiguous abbreviation of a long option)
RSYNC_DELETING = (
    "--del",
    "--delete",
    "--delete-before",
    "--delete-during",
    "--delete-delay",
    "--delete-after",
    "--delete-excluded",
    "--delete-missing-args",
    "--remove-source-files",
    "--remove-sent-files",
)
RSYNC_VALUED_SHORT = set("efTBM@")
RSYNC_VALUED_LONG = {
    "--rsh",
    "--exclude",
    "--include",
    "--filter",
    "--temp-dir",
    "--partial-dir",
    "--backup-dir",
    "--suffix",
    "--log-file",
    "--log-file-format",
    "--log-format",
    "--files-from",
    "--exclude-from",
    "--include-from",
    "--compare-dest",
    "--copy-dest",
    "--link-dest",
    "--rsync-path",
    "--out-format",
    "--password-file",
    "--bwlimit",
    "--max-size",
    "--min-size",
    "--max-alloc",
    "--timeout",
    "--port",
    "--address",
    "--chmod",
    "--chown",
    "--usermap",
    "--groupmap",
    "--iconv",
    "--info",
    "--debug",
    "--block-size",
    "--max-delete",
    "--modify-window",
    "--contimeout",
    "--sockopts",
    "--outbuf",
    "--remote-option",
    "--protocol",
    "--checksum-choice",
    "--compress-choice",
    "--compress-level",
    "--checksum-seed",
    "--skip-compress",
    "--stop-after",
    "--stop-at",
    "--time-limit",
    "--early-input",
    "--copy-as",
    "--read-batch",
    "--write-batch",
    "--only-write-batch",
    "--config",
    "--cc",
    "--zc",
    "--zl",
}
RSYNC_FLAGS_PREFIXING_VALUED = {"--partial", "--compress", "--checksum", "--backup", "--group"}
FIND_CMDS = {"find", "gfind"}
DISKUTIL_VERBS = {
    "erasedisk",
    "erasevolume",
    "reformat",
    "zerodisk",
    "randomdisk",
    "secureerase",
    "partitiondisk",
    "deletevolume",
}
DISKUTIL_SUB_VERBS = {
    "apfs": {
        "deletevolume",
        "deletecontainer",
        "erasevolume",
        "deletevolumegroup",
        "deletesnapshot",
    },
    "cs": {"delete", "deletevolume"},
    "corestorage": {"delete", "deletevolume"},
    "appleraid": {"delete"},
}
TMUTIL_VERBS = {"delete", "deletelocalsnapshots", "deleteinprogress"}
DD_DISK_RE = re.compile(r"^/dev/r?disk")
DISK_ARG_RE = re.compile(r"^/dev/r?disk")
MKFS_RE = re.compile(r"^(?:mkfs(?:\..+)?|newfs(?:_.+)?)$")
EMPTY_TRASH_RE = re.compile(
    r"empty\s+(?:the\s+)?trash|trash\s*\.\s*empty|delete\s+every\s+item\s+of\s+(?:the\s+)?trash",
    re.I,
)
SHELL_SCRIPT_RE = re.compile(r'do shell script\s+"((?:[^"\\]|\\.)*)"')
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "csh", "tcsh", "fish"}
RESERVED = {
    "do",
    "then",
    "else",
    "elif",
    "if",
    "while",
    "until",
    "!",
    "{",
}  # words before the command they introduce
FIND_EXEC = {"-exec", "-execdir", "-ok", "-okdir"}
# wrappers that run the rest of the line, and their options that take a value
WRAPPERS = {
    "sudo": set("ugCDhprtU"),
    "env": set("uCP"),
    "command": set(),
    "exec": set("a"),
    "nohup": set(),
    "time": set(),
    "nice": set("n"),
    "xargs": set("IJLnPEsR"),
    "doas": set("uC"),
    "builtin": set(),
    "timeout": set("sk"),
    "gtimeout": set("sk"),
    "setsid": set(),
    "caffeinate": set("tw"),
    "stdbuf": set("ioe"),
    "arch": set(),
    "ionice": set("cnp"),
    "chroot": set(),
    "busybox": set(),
    "parallel": set("jSNaI"),
}
WRAPPER_POSITIONALS = {
    "timeout": 1,
    "gtimeout": 1,
    "chroot": 1,
}  # arguments before the command it runs
UV_VALUED = {
    "--with",
    "--python",
    "-p",
    "--directory",
    "--project",
    "--env-file",
    "--package",
    "--group",
    "--extra",
    "--with-requirements",
    "--with-editable",
    "--index",
}
INLINE_FLAGS = (  # interpreter, short options whose value is inline code, long ones
    (re.compile(r"^python[\d.]*$"), "c", ()),
    (re.compile(r"^(?:node|bun)$"), "ep", ("--eval", "--print")),
    (re.compile(r"^ruby$"), "e", ()),
    (re.compile(r"^perl$"), "eE", ()),
    (re.compile(r"^php$"), "r", ()),
)
# deletion APIs in inline code
INLINE_DELETE_RE = re.compile(
    r"\bos\s*\.\s*(?:remove|unlink|rmdir|removedirs)\b|\b(?:rmtree|remove_tree)\b|\brimraf\b|\.\s*unlink\s*\(|\.\s*rmdir\s*\("
    r"|\b(?:unlink|rmdir|rm)Sync\b|\bfs\s*\.\s*(?:rm|rmdir|unlink)\b|\bFile\s*\.\s*delete\b"
    r"|\bFileUtils\s*\.\s*(?:rm\w*|remove\w*)|\bDir\s*\.\s*(?:rmdir|delete|unlink)\b|\bunlink\s*(?:[(\"'$@<]|q[qw]?\s*\W|glob\b)"
    r"|\brmdir\s*\(|\bfrom\s+os\s+import\s*\([^)]*\b(?:remove|unlink|rmdir|removedirs)\b"
    r"|\bfrom\s+os\s+import\b[^;\n]*\b(?:remove|unlink|rmdir|removedirs)\b"
    r"|__import__\s*\(\s*\"\"\s*\)\s*\.\s*(?:remove|unlink|rmdir|removedirs)\b"
)
# code that can run a command: its string literals are checked as commands
EXEC_RE = re.compile(
    r"subprocess|child_process|Open3|\bpty\b|`|%x|\bqx\b|\bos\s*\.\s*(?:system|popen|exec|spawn|posix_spawn)"
    r"|\b(?:system|exec\w*|spawn\w*|popen\w*|shell_exec|passthru)\s*\("
)
LITERAL_RE = re.compile(r"""'([^'\\\n]*)'|"([^"\\\n]*)\"""")
LIST_ARGS_RE = re.compile(
    r"\[\s*(?:(?:'[^'\n]*'|\"[^\"\n]*\")\s*,\s*)+(?:'[^'\n]*'|\"[^\"\n]*\")\s*\]"
)
VAR_RE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
SEPARATOR_MASK = {
    char: chr(0xE000 + i) for i, char in enumerate(";&|()<>")
}  # a separator that is only a word
UNMASK = {ord(mask): char for char, mask in SEPARATOR_MASK.items()}
LITERAL_SEPARATOR_RE = re.compile(r"""\\\\|\\([;&|()<>])|(?<!\S)(['"])([;&|()<>]+)\2(?!\S)""")
ANSI_C_RE = re.compile(r"\$'((?:[^'\\]|\\.)*)'", re.S)
# bash's one-character $'...' escapes, decoded so the word the shell runs is what gets checked
ANSI_C_ESCAPES = {
    "a": "\a",
    "b": "\b",
    "e": "\x1b",
    "E": "\x1b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
    "\\": "\\",
    "'": "'",
    '"': '"',
    "?": "?",
}
HEX_DIGITS = set("0123456789abcdefABCDEF")
FD_REDIRECT_RE = re.compile(
    r"(?<![^\s;&|()])\d+(?=[<>])"
)  # the 2 in `2>f`, a file descriptor, not a word
HEREDOC_RE = re.compile(r"""(?<!<)<<(-?)\s*(["']?)([\w.-]+)\2""")
SEPARATOR_CHARS = set(";&|()\n")
MID_WORD_HASH_RE = re.compile(r"(?<=[^\s;&|()<>])#")  # not a comment: $#, ${#x}, a#b, "#x"
ENV_ASSIGN_RE = re.compile(r"^\w+=")
SEGMENT_SPLIT_RE = re.compile(r"&&|\|\||[;&|\n()`]|\$\(")
TRIGGER_RE = re.compile(
    r"\b(?:g?rm|g?rmdir|g?unlink|g?shred|srm|diskutil|tmutil|dd|osascript|rsync|mkfs\S*|newfs\S*)\b"
    r"|-delete\b|rmtree|remove_tree|rimraf|rmSync|unlinkSync|File\s*\.\s*delete|FileUtils|\$'",
    re.I,
)
MAX_SCRIPT_BYTES = 1_000_000
MAX_DEPTH = 3


def decode_ansi_c(text):
    """The inner text of a $'...' word with bash's escapes decoded (\\xHH, \\NNN octal, \\uHHHH, \\UHHHHHHHH, \\cX and
    the one-character escapes), so the hook classifies the word the shell actually runs."""
    out, i, n = [], 0, len(text)
    while i < n:
        char = text[i]
        if char != "\\" or i + 1 >= n:
            out.append(char)
            i += 1
            continue
        nxt = text[i + 1]
        if nxt in ANSI_C_ESCAPES:
            out.append(ANSI_C_ESCAPES[nxt])
            i += 2
        elif nxt == "x":
            j, digits = i + 2, ""
            while j < n and len(digits) < 2 and text[j] in HEX_DIGITS:
                digits += text[j]
                j += 1
            out.append(chr(int(digits, 16)) if digits else "\\x")
            i = j if digits else i + 2
        elif nxt in "01234567":
            j, digits = i + 1, ""
            while j < n and len(digits) < 3 and text[j] in "01234567":
                digits += text[j]
                j += 1
            out.append(chr(int(digits, 8) & 0xFF))
            i = j
        elif nxt in "uU":
            width = 4 if nxt == "u" else 8
            j, digits = i + 2, ""
            while j < n and len(digits) < width and text[j] in HEX_DIGITS:
                digits += text[j]
                j += 1
            if digits:
                with contextlib.suppress(ValueError, OverflowError):
                    out.append(chr(int(digits, 16)))
                i = j
            else:
                out.append("\\" + nxt)
                i += 2
        elif nxt == "c" and i + 2 < n:
            out.append(chr(ord(text[i + 2].upper()[0]) ^ 0x40))
            i += 3
        else:
            out.append("\\" + nxt)  # bash keeps an unknown escape as backslash plus the character
            i += 2
    return "".join(out)


def mask_separators(command):
    """The command with escaped (\\;) and lone quoted (';') separators replaced by private characters, so they stay
    words (find -exec rm {} \\;)."""

    def mask(match):
        if match.group(1):
            return SEPARATOR_MASK[match.group(1)]
        if match.group(3):
            return "".join(SEPARATOR_MASK[char] for char in match.group(3))
        return match.group(0)

    return LITERAL_SEPARATOR_RE.sub(mask, command)


def split_segments(command):
    """(words, separator after them, here-string) for each simple command, split on unquoted separators, without
    comments or redirection targets. The separator is None at the end; the here-string is the word after <<<."""
    command = FD_REDIRECT_RE.sub("", command)
    command = ANSI_C_RE.sub(
        lambda m: "'" + decode_ansi_c(m.group(1)).replace("'", "’") + "'", command
    )  # one word
    lexer = shlex.shlex(
        MID_WORD_HASH_RE.sub("\0", mask_separators(command)),
        posix=True,
        punctuation_chars="();<>|&\n",
    )
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except (
        ValueError
    ):  # unbalanced quotes: split the way the git hook does, erring toward finding commands
        parts = [*re.split(f"({SEGMENT_SPLIT_RE.pattern})", command), None]
        return [(parts[i].split(), parts[i + 1], None) for i in range(0, len(parts) - 1, 2)]
    found, words, skip, comment, here, herestring = [], [], False, False, False, None
    for (
        token
    ) in tokens:  # a "#" that starts a quoted word was masked as \0, so "#" here starts a comment
        if comment:
            if "\n" in token and set(token) <= SEPARATOR_CHARS:
                comment = False
                found.append((words, token, herestring))
                words, herestring = [], None
        elif skip:
            skip = False
            if here:
                herestring, here = token.replace("\0", "#").translate(UNMASK), False
        elif token and set(token) <= SEPARATOR_CHARS | {"<", ">"} and token.endswith("("):
            found.append(
                (words, token, herestring)
            )  # (, $( stays a separator; <( and >( start a command too
            words, herestring = [], None
        elif token and set(token) <= SEPARATOR_CHARS:
            found.append((words, token, herestring))
            words, herestring = [], None
        elif token and set(token) <= SEPARATOR_CHARS | {"<", ">"}:
            # the word after a redirection is a file name
            skip, here = True, token == "<<<"  # noqa: S105 a lexer token, not a password
        elif token.startswith("#"):
            comment = True
        else:
            words.append(token.replace("\0", "#").translate(UNMASK))
    found.append((words, None, herestring))
    return found


def segments(command):
    """Each simple command as a list of words."""
    return [words for words, _, _ in split_segments(command) if words]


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


def split_heredocs(command):
    """The command without heredoc bodies, and (text before the <<, text after the delimiter word on the same line,
    body) for each heredoc."""
    lines, kept, heredocs, i = command.split("\n"), [], [], 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for match in heredoc_operators(line):
            body = []
            while i < len(lines) and (
                lines[i].lstrip("\t") if match.group(1) else lines[i]
            ) != match.group(3):
                body.append(lines[i])
                i += 1
            i += 1
            heredocs.append((line[: match.start()], line[match.end() :], "\n".join(body)))
    return "\n".join(kept), heredocs


def shell_command(args):
    """The string a shell runs with -c (also in combined flags such as -lc), or None."""
    for i, word in enumerate(args):
        if word.startswith("-") and not word.startswith("--") and "c" in word[1:]:
            rest = [w for w in args[i + 1 :] if not w.startswith("-")]
            return rest[0] if rest else None
    return None


def strip_options(words, valued):
    """Drop leading options (and the values of options in `valued`) from a wrapper's arguments."""
    i = 0
    while i < len(words) and words[i].startswith("-") and words[i] != "-":
        if words[i] == "--":
            return words[i + 1 :]
        if words[i][-1] in valued and not words[i].startswith("--"):
            i += 1
        i += 1
    return words[i:]


def strip_uv_run(words):
    """The command `uv run [options] command` runs, or the words unchanged when they aren't uv run."""
    if os.path.basename(words[0]) != "uv" or words[1:2] != ["run"]:
        return words
    i = 2
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in UV_VALUED else 1
    return words[i:]


def read_text(path):
    try:
        if os.path.isfile(path) and os.path.getsize(path) <= MAX_SCRIPT_BYTES:
            with open(path, encoding="utf-8", errors="replace") as handle:
                return handle.read()
    except OSError:
        pass
    return None


def expand(word, variables):
    """A word with $x and ${x} replaced from earlier assignments, and whether every one was resolved."""
    resolved = True

    def value(match):
        nonlocal resolved
        name = match.group(1) or match.group(2)
        if name in variables:
            return variables[name]
        resolved = False
        return match.group(0)

    return VAR_RE.sub(value, word), resolved


def assign(words, variables):
    """Record the leading NAME=value words of a segment."""
    for word in words:
        if not ENV_ASSIGN_RE.match(word):
            break
        name, value = word.split("=", 1)
        variables[name] = expand(value, variables)[0]


def inline_code(head, args):
    """The code an interpreter runs from its command line (python3 -c, node -e, ruby -e, perl -e, php -r)."""
    flags = next(
        ((short, long) for pattern, short, long in INLINE_FLAGS if pattern.match(head)), None
    )
    if not flags:
        return []
    code = []
    for i, word in enumerate(args):
        following = args[i + 1] if i + 1 < len(args) else ""
        if word.startswith("--"):
            name, eq, value = word.partition("=")
            if name in flags[1]:
                code.append(value if eq else following)
        elif word.startswith("-"):
            at = next((j for j, char in enumerate(word[1:], 1) if char in flags[0]), None)
            if at is not None:
                code.append(word[at + 1 :] or following)
    return code


def code_actions(code, cwd, depth):
    """Blocked actions in inline interpreter code: a deletion API, or a command it can run (string and list literals)."""
    found = []
    if INLINE_DELETE_RE.search(
        LITERAL_RE.sub('""', code)
    ):  # a deletion API named in a string is text, not a call
        found.append(("file", f"inline code deletes files: {code[:200]}"))
    if EXEC_RE.search(code) and depth < MAX_DEPTH:
        joined = LIST_ARGS_RE.sub(
            lambda m: "'" + " ".join(a or b for a, b in LITERAL_RE.findall(m.group(0))) + "'", code
        )
        for match in LITERAL_RE.finditer(joined):
            found += check_command(match.group(1) or match.group(2), cwd, depth + 1)
    return found


def env_split_string(words):
    """Index of env's own -S option among its leading options and assignments, or None (`find -S` is not it)."""
    i = 1
    while i < len(words):
        word = words[i]
        if word.startswith("-S"):
            return i
        if word in ("-u", "-C", "-P"):
            i += 1
        elif not (word.startswith("-") or "=" in word):
            return None
        i += 1
    return None


def scratch_path(path, cwd):
    """The absolute, normalised path of a rm operand when it is strictly below a session scratchpad,
    <root>/<project>/<uuid>/scratchpad/, else None. Textual only: symlinks are not followed."""
    if not path or any(char in path for char in UNSAFE_OPERAND_CHARS):
        return None
    parts = path.split("/")
    if path[0] in GLOB_CHARS or any(char in part for part in parts[:-1] for char in GLOB_CHARS):
        return None
    if parts[-1].startswith(".") and any(char in parts[-1] for char in GLOB_CHARS):
        return None
    if not path.startswith("/"):
        if not cwd or not cwd.startswith("/"):
            return None
        path = cwd + "/" + path
    full = posixpath.normpath(re.sub(r"/+", "/", path))
    if full == "/tmp" or full.startswith("/tmp/"):  # noqa: S108 maps the /tmp symlink to its real path
        full = "/private" + full
    if not full.startswith(SCRATCH_ROOT + "/"):
        return None
    below = full[len(SCRATCH_ROOT) + 1 :].split(
        "/"
    )  # project, uuid, "scratchpad", then at least one more
    if (
        len(below) < 4
        or below[2] != "scratchpad"
        or any(char in part for part in below[:3] for char in GLOB_CHARS)
    ):
        return None
    return full


def in_scratchpad(args, cwd):
    """Whether rm, unlink and their GNU names have a path operand and every one is strictly below a session
    scratchpad. A relative operand counts only when the working directory is at or below a scratchpad."""
    operands, options = [], True
    for (
        word
    ) in args:  # BSD getopt: the first operand ends the options, so a later -x is a file named -x
        if options and word == "--":
            options = False
        elif not (options and word.startswith("-") and word != "-"):
            operands.append(word)
            options = False
    if not operands:
        return False
    if any(not word.startswith("/") for word in operands) and not (
        cwd and scratch_path(cwd + "/x", None)
    ):
        return False
    return all(scratch_path(word, cwd) for word in operands)


def follow_cd(words, cwd):
    """The working directory after `cd <dir>`, or None when it can't be known from the text. A bare name (cd build)
    may resolve through CDPATH, so only an absolute dir or one starting with ./ or ../ is followed."""
    args = words[1:]
    if words[0] != "cd" or len(args) != 1 or not args[0] or args[0].startswith("-"):
        return None
    target = args[0]
    if any(char in target for char in UNSAFE_OPERAND_CHARS + GLOB_CHARS):
        return None
    if target.startswith("/"):
        return posixpath.normpath(target)
    if not cwd or not (target in (".", "..") or target.startswith(("./", "../"))):
        return None
    return posixpath.normpath(cwd + "/" + target)


def changes_directory(words):
    """Whether a simple command is or wraps a command that changes, or can later change, the shell's working
    directory (cd, pushd, popd, chdir, eval, source, `.`, trap, alias), or is named by a variable."""
    if any(os.path.basename(word) in DIR_CHANGERS for word in words):
        return True
    while words and (
        ENV_ASSIGN_RE.match(words[0])
        or words[0] in RESERVED
        or os.path.basename(words[0]) in WRAPPERS
    ):
        head = os.path.basename(words[0])
        words = (
            words[1:]
            if head not in WRAPPERS
            else strip_options(words[1:], WRAPPERS[head])[WRAPPER_POSITIONALS.get(head, 0) :]
        )
        if words:
            words = strip_uv_run(words)
    return bool(words) and (words[0] == "." or "$" in words[0] or "`" in words[0])


def env_keeps_directory(words):
    """Whether `env ...` runs its command in the same working directory: only -i, -0, -v, -u NAME and assignments
    before the command."""
    i = 1
    while i < len(words):
        word = words[i]
        if word == "-u":
            i += 2
            continue
        if word.startswith("--unset=") or word in ENV_SAME_DIR_OPTIONS or ENV_ASSIGN_RE.match(word):
            i += 1
            continue
        return not word.startswith("-")
    return True


def check_words(words, cwd, depth, variables=None, scratch_ok=True):
    """Each blocked action in one simple command as (kind, description); kind is "file", "rsync" or "irreversible".
    scratch_ok is False where the scratchpad exception can't apply: the operands of rm come from somewhere else
    (find -exec, xargs), a wrapper may change the working directory, or the words may not be what the shell runs."""
    variables = variables or {}
    while words:
        while words and (ENV_ASSIGN_RE.match(words[0]) or words[0] in RESERVED):
            words = words[1:]
        if words[:1] == ["function"] and "{" in words:  # function name { body
            words = words[words.index("{") + 1 :]
        if not words:
            return []
        run = strip_uv_run(words)
        scratch_ok = (
            scratch_ok and run is words
        )  # uv run may change directory (--directory, UV_WORKING_DIRECTORY)
        words = run
        if not words:
            return []
        head = os.path.basename(words[0])
        if head == "env":
            index = env_split_string(words)
            if index is not None:
                text = words[index][2:] or (words[index + 1] if index + 1 < len(words) else "")
                return check_command(text, None, depth + 1, False)
            scratch_ok = scratch_ok and env_keeps_directory(words)
            words = strip_options(words[1:], WRAPPERS["env"])
        elif head == "command" and any(w in ("-v", "-V") for w in words[1:]):
            return []
        elif head in WRAPPERS:
            scratch_ok = scratch_ok and head in SAME_DIR_WRAPPERS
            words = strip_options(words[1:], WRAPPERS[head])[WRAPPER_POSITIONALS.get(head, 0) :]
        else:
            break
    if not words:
        return []
    if "$" in words[0]:  # a command named by a variable assigned earlier
        name, resolved = expand(words[0], variables)
        if resolved and name != words[0] and depth < MAX_DEPTH:
            return check_words(name.split() + words[1:], cwd, depth + 1, variables, scratch_ok)
    head, args = os.path.basename(words[0]), words[1:]
    desc = " ".join(words)[:300]
    lowered = [w.lower() for w in args if not w.startswith("-")]
    if head in SCRATCH_CMDS and scratch_ok and in_scratchpad(args, cwd):
        return []
    if head in FILE_CMDS:
        return [("file", desc)]
    if (head in SHELLS or head == "su") and shell_command(args) and depth < MAX_DEPTH:
        # a new shell may start elsewhere (su -, a login shell, BASH_ENV), so its working directory is unknown
        return check_command(shell_command(args), None, depth + 1, scratch_ok and head != "su")
    if head == "eval" and depth < MAX_DEPTH:
        return check_command(" ".join(args), cwd, depth + 1, scratch_ok)
    if head in FIND_CMDS:
        found = [("file", desc)] if "-delete" in args else []
        for i, word in enumerate(args):
            if word in FIND_EXEC:
                end = next((j for j in range(i + 1, len(args)) if args[j] in (";", "+")), len(args))
                found += [
                    (kind, f"{desc}  [runs: {sub}]")
                    for kind, sub in check_words(args[i + 1 : end], cwd, depth, variables, False)
                ]
        return found
    if head == "rsync" and rsync_deletes(args):
        return [] if rsync_dry_run(args) else [("rsync", desc)]
    if head == "diskutil" and lowered:
        verb = lowered[0]
        sub_verbs = DISKUTIL_SUB_VERBS.get(verb)
        if verb in DISKUTIL_VERBS or (sub_verbs and len(lowered) > 1 and lowered[1] in sub_verbs):
            return [("irreversible", desc)]
    if head == "tmutil" and lowered and lowered[0] in TMUTIL_VERBS:
        return [("irreversible", desc)]
    if head == "dd" and any(
        w.startswith("of=") and DD_DISK_RE.match(os.path.normpath(w[3:])) for w in args
    ):
        return [("irreversible", desc)]
    if MKFS_RE.match(head) and any(DISK_ARG_RE.match(os.path.normpath(w)) for w in args):
        return [("irreversible", desc)]
    if head == "osascript":
        texts = [" ".join(args)] + [
            read_text(os.path.join(cwd or os.getcwd(), os.path.expanduser(w))) or ""
            for w in args
            if not w.startswith("-")
        ]
        found = (
            [("irreversible", desc)] if any(EMPTY_TRASH_RE.search(text) for text in texts) else []
        )
        if depth < MAX_DEPTH:
            for text in texts:
                for match in SHELL_SCRIPT_RE.finditer(text):
                    found += check_command(
                        match.group(1).replace('\\"', '"'), None, depth + 1, scratch_ok
                    )
        return found
    found = []
    if depth < MAX_DEPTH:
        for code in inline_code(head, args):
            found += code_actions(code, None, depth)
    return found


def rsync_deletes(args):
    """Whether any word is a deleting rsync option or an abbreviation of one (--del, --delete-after, --rem)."""
    for word in args:
        name = word.partition("=")[0]
        if (
            name.startswith("--")
            and len(name) > 2
            and any(option.startswith(name) for option in RSYNC_DELETING)
        ):
            return True
    return False


def rsync_takes_value(name):
    """Whether a long rsync option (or an abbreviation of one) takes the next word as its value."""
    if name in RSYNC_VALUED_LONG:
        return True
    return name not in RSYNC_FLAGS_PREFIXING_VALUED and any(
        option.startswith(name) for option in RSYNC_VALUED_LONG
    )


def rsync_dry_run(args):
    """Whether rsync's options before the first operand or `--` include -n, --dry-run or an abbreviation of it from
    --dry, or a short-option cluster with n before any option that takes a value (-anc). Option values are skipped."""
    i = 0
    while i < len(args):
        word = args[i]
        i += 1
        if word == "--" or word == "-" or not word.startswith("-"):
            return False
        if word.startswith("--"):
            name, eq, _ = word.partition("=")
            if len(name) >= len("--dry") and "--dry-run".startswith(name):
                return True
            if not eq and rsync_takes_value(name):
                i += 1
            continue
        for at, char in enumerate(word[1:], 2):
            if char in RSYNC_VALUED_SHORT:
                i += at == len(word)  # the value is the rest of the cluster, or the next word
                break
            if char == "n":
                return True
    return False


def reads_stdin(words):
    """Whether a command is a shell reading commands from stdin."""
    while words and (ENV_ASSIGN_RE.match(words[0]) or os.path.basename(words[0]) in WRAPPERS):
        head = os.path.basename(words[0])
        words = (
            words[1:]
            if ENV_ASSIGN_RE.match(words[0])
            else strip_options(words[1:], WRAPPERS[head])[WRAPPER_POSITIONALS.get(head, 0) :]
        )
    return bool(words) and os.path.basename(words[0]) in SHELLS and shell_command(words[1:]) is None


def forwards_stdin(words):
    """Whether a command copies its stdin to its stdout, so a heredoc on it keeps flowing down a pipe (cat, tee)."""
    while words and (ENV_ASSIGN_RE.match(words[0]) or os.path.basename(words[0]) in WRAPPERS):
        head = os.path.basename(words[0])
        words = (
            words[1:]
            if ENV_ASSIGN_RE.match(words[0])
            else strip_options(words[1:], WRAPPERS[head])[WRAPPER_POSITIONALS.get(head, 0) :]
        )
    return bool(words) and os.path.basename(words[0]) in ("cat", "tee")


def heredoc_reaches_shell(lead, tail):
    """Whether a heredoc body, read by the command just before its <<, reaches a shell running commands from stdin:
    that command is the shell (sh <<EOF, bash -s <<EOF), or forwards its stdin (cat, tee) down a pipe into one
    (cat <<EOF | sh). The command feeding a file write or an interpreter (cat > f <<EOF, python3 - <<EOF) does not."""
    lead_entries = split_segments(lead)
    if not lead_entries:
        return False
    owner = sum(1 for _, separator, _ in lead_entries if separator is not None)
    entries = split_segments(lead + tail)
    if owner >= len(entries):
        return False
    words, i = entries[owner][0], owner
    if not words:
        return False
    if reads_stdin(words):
        return True
    while forwards_stdin(words) and entries[i][1] and entries[i][1].startswith("|"):
        i += 1
        if i >= len(entries):
            return False
        words = entries[i][0]
        if reads_stdin(words):
            return True
    return False


def echoed_text(words):
    """The text echo or printf writes to stdout, or None for another command."""
    while words and (ENV_ASSIGN_RE.match(words[0]) or os.path.basename(words[0]) in WRAPPERS):
        head = os.path.basename(words[0])
        words = (
            words[1:]
            if ENV_ASSIGN_RE.match(words[0])
            else strip_options(words[1:], WRAPPERS[head])[WRAPPER_POSITIONALS.get(head, 0) :]
        )
    head, args = (os.path.basename(words[0]), words[1:]) if words else ("", [])
    if head == "echo":
        while args and re.match(r"^-[neE]+$", args[0]):
            args = args[1:]
    elif head == "printf":
        args = [re.sub(r"%[-#0 +]*\d*(?:\.\d+)?[sbdiqc]", " ", args[0]), *args[1:]] if args else []
    else:
        return None
    return " ".join(args).replace("\\n", "\n").replace("\\t", "\t")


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


def check_command(command, cwd, depth=0, scratch_ok=True):
    """Each blocked action in a command line. cwd is the working directory it starts in, None when unknown."""
    scratch_ok = scratch_ok and not EXCEPTION_OFF_RE.search(command)
    command, heredocs = split_heredocs(command.replace("\\\n", " "))
    found, variables = [], {}
    entries = split_segments(command)
    start, stack, leading, followed, moved = cwd, [], True, False, False
    for i, (words, next_separator, herestring) in enumerate(entries):
        separator = next_separator or ""
        if words:
            assign(words, variables)
            found += check_words(
                words, cwd, depth, variables, scratch_ok and not separator.startswith("(")
            )
            if depth < MAX_DEPTH:
                if herestring and reads_stdin(words):
                    found += check_command(herestring, None, depth + 1, scratch_ok)
                if (
                    separator.startswith("|")
                    and i + 1 < len(entries)
                    and reads_stdin(entries[i + 1][0])
                ):
                    text = echoed_text(words)  # echo or printf piped into a shell
                    if text:
                        found += check_command(text, None, depth + 1, scratch_ok)
            joiner = re.match(r"[^()]*", separator).group(0).rstrip("\n")
            if leading and words[0] == "cd":
                moved = True  # a plain cd (no assignment or keyword before it) is followed only when && joins it
                cwd = follow_cd(words, cwd) if joiner == "&&" else None
                followed = followed or cwd is not None
            else:
                leading = False
                if changes_directory(words):
                    cwd, moved = None, True
        for piece in re.findall(
            r"[()]|[^()]+", separator
        ):  # in order: `);` closes a subshell, then separates
            if piece == "(":
                stack.append((cwd, followed))
            elif piece == ")" and stack:
                cwd, followed = stack.pop()
            elif (
                piece == ")"
            ):  # a `)` with no `(` (a case pattern): the directory is no longer tracked
                cwd, moved = None, True
            elif followed and piece.rstrip("\n") != "&&":
                cwd = None  # the cd may have failed, and this runs either way
    if depth < MAX_DEPTH:
        stable = (
            None if moved or cwd != start else start
        )  # bodies and substitutions whose directory is known
        for lead, tail, body in heredocs:
            if heredoc_reaches_shell(lead, tail):
                found += check_command(body, None, depth + 1, scratch_ok)
        for inner in substitutions(command):
            found += check_command(inner, stable, depth + 1, scratch_ok)
    return found


def deny(found):
    lines = []
    if any(kind == "file" for kind, _ in found):
        lines.append(
            "Permanent deletion is blocked. Use `trash <paths>` instead (macOS /usr/bin/trash moves them "
            "to the Trash, where they can be recovered); for a find, use `find ... -exec trash {} +`."
        )
    if any(kind == "rsync" for kind, _ in found):
        lines.append(
            "rsync --delete and --remove-source-files delete files permanently. Run the same command with "
            "`--dry-run` first to review what it would do, then ask the user to run the real one with "
            "`! <command>`."
        )
    if any(kind == "irreversible" for kind, _ in found):
        lines.append(
            "This disk, Time Machine or empty-Trash operation can't be undone. Stop and ask the user to "
            "run it themselves with `! <command>`."
        )
    lines.append("Blocked:")
    lines.extend(f"  {desc}" for desc in dict.fromkeys(desc for _, desc in found))
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": "\n".join(lines),
                }
            }
        )
    )


def main():
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
        if payload.get("tool_name") in ("Bash", "Monitor"):
            cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else None
            found = check_command((payload.get("tool_input") or {}).get("command") or "", cwd)
            if found:
                deny(found)
    except Exception as error:  # fail toward denying
        if TRIGGER_RE.search(raw):
            deny([("file", f"the hook could not check this call ({error!r})")])
    sys.exit(0)


if __name__ == "__main__":
    main()
