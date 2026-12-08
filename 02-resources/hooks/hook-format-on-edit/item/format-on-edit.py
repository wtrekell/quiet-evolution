#!/usr/bin/env python3
"""PostToolUse hook (Edit|Write|MultiEdit, and Bash): format the file just written and report lint on the lines it
changed.

Bash: the files a command wrote are found with scratch-guard.py's write-target parser (redirect targets, -o and
--output values, tee, touch, the destination of cp, mv, ln, rsync and install, and sed -i and perl -i files, also
inside $(...), backticks and sh -c scripts). Each existing file inside the project gets the routes below as after a
Write, so Markdown is linted whole. A relative target resolves against the payload cwd. A write made from a
program's own code (python -c, node -e) or by a script the command runs is not seen.

Only files inside the session's project directory ($CLAUDE_PROJECT_DIR, else the payload cwd) are touched. A
relative file_path is resolved against the payload cwd. The file's project root is the nearest folder, from the
file upward and stopping at the project directory, holding pyproject.toml, ruff.toml, .ruff.toml, uv.lock or .git;
it is the project directory when none does.

Routes:
- Wikilink alias pipes, .md files, before markdownlint. In a table row (a line starting with `|`, outside fenced
  code blocks) `[[name|alias]]` and `[[name | alias]]` are rewritten to `[[name\\|alias]]`. A table parser reads
  the unescaped alias pipe as a cell separator, which splits the row in Obsidian.
- markdownlint, .md files: `markdownlint-cli2 --fix <file>` from the project directory, with ~/.markdownlint.jsonc
  as the base configuration when it exists. A project's own .markdownlint* or .markdownlint-cli2.* files override
  the base, and its `ignores` keep third-party copies untouched. The findings it could not fix, on the changed
  lines (the whole file for Write), come back as additionalContext. Prettier does not run on Markdown: it padded
  tables and rewrote Obsidian syntax.
- Prettier, every file but Markdown. It runs from the project directory, so its .prettierignore and nearest config apply
  (~/.prettierrc when the repo has none); a project that formats some files itself lists them in its own
  .prettierignore. --ignore-unknown skips file types Prettier doesn't format. The project's own
  node_modules/.bin/prettier is used when it has one, the Homebrew install otherwise.
- Ruff, .py files. Ruff is configured when the root's pyproject.toml has a [tool.ruff table, or ruff.toml or
  .ruff.toml exists. When it is configured and the root's uv.lock has name = "ruff", the hook runs
  `uv run --frozen ruff format <file>` and then `uv run --frozen ruff check --force-exclude <file>` in the root.
  When it is configured but not locked (or there is no uv.lock), ruff is skipped and additionalContext says so.
- Prose lint, .md files, on the changed lines (the whole file for Write). When the root has scripts/lint_prose.py
  and a uv.lock, it runs `uv run --frozen python scripts/lint_prose.py <file>` in the root; otherwise, or when
  that script fails to run, harper-lint.
- jq, .jsonl files, which Prettier does not format: `jq -nR 'inputs | fromjson | empty' <file>` parses each line
  on its own, so a value spread over lines, two values on one line or a blank line fails.
- ShellCheck, .sh and .bash files: `shellcheck -f gcc <file>`. ShellCheck doesn't support zsh, so .zsh files are
  not linted.
- Instruction style, **/CLAUDE.md, **/AGENTS.md and **/.claude/**/*.md: a changed line, outside fenced or inline
  code, with a bold span holding must, never, always, not, don't, only, important, critical or required, or with
  one of the all-caps words in SHOUTED_WORDS. The fixed list leaves acronyms such as JSON or CLI alone. Link
  targets, URLs and HTML comments are not read.

Output: a Prettier or markdownlint failure, a jq parse error, ShellCheck findings, a ruff format failure, ruff check
findings and a ruff that cannot run exit 2 with the message on stderr, so Claude sees it. markdownlint findings,
prose-lint findings, instruction-style findings and the ruff
skip note come back as additionalContext (on stderr with the errors when the hook exits 2). Anything else (missing
tools, a file outside the project) exits 0 silently.

File mode, for files changed from the shell (a heredoc script, sed -i), which never pass through the hook:
`python3 -I format-on-edit.py --files PATH [PATH ...]` runs the routes above on each path as after a Write (the whole
file is linted). The project directory is $CLAUDE_PROJECT_DIR, else the working directory; a path outside it is
reported as skipped. Output is plain text: one line per file saying what ran, with errors and findings below it.
Exit 0 when nothing failed; exit 2 when a path is missing or not a file, a formatter or jq reports an error, or ruff
check or ShellCheck has findings; exit 2 with a usage line when --files has no paths.
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

HOOK_EVENTS = ("Edit", "Write", "MultiEdit")
MARKDOWNLINT_BASE = os.path.expanduser("~/.markdownlint.jsonc")
MARKDOWNLINT_LINE_RE = re.compile(r"^\S.*?:(\d+)(?::\d+)? (?:error|warning) (.*)$")
GLOB_CHARS_RE = re.compile(r"([*?\[\]{}()])")
SCRATCH_GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scratch-guard.py")
MAX_FINDINGS = 20
LINT_TIMEOUT = 30
RUFF_TIMEOUT = 30
LINT_LINE_RE = re.compile(r"^.*?:(\d+):\d+: (.*)$")
ROOT_MARKERS = ("pyproject.toml", "ruff.toml", ".ruff.toml", "uv.lock", ".git")
RUFF_TABLE_RE = re.compile(r"^\s*\[tool\.ruff[\].]", re.MULTILINE)
RUFF_LOCKED_RE = re.compile(r'^name = "ruff"$', re.MULTILINE)
PROSE_SCRIPT = os.path.join("scripts", "lint_prose.py")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")
BOLD_WORD_RE = re.compile(
    r"(?<![\w'’])(must|never|always|not|don['’]t|only|important|critical|required)(?![\w'’])",
    re.IGNORECASE,
)
SHOUTED_WORDS = (
    "MUST",
    "NEVER",
    "ALWAYS",
    "IMPORTANT",
    "CRITICAL",
    "NOT",
    "DO",
    "DON'T",
    "ONLY",
    "REQUIRED",
)
SHOUTED_RE = re.compile(
    r"(?<![\w'’])(" + "|".join(w.replace("'", "['’]") for w in SHOUTED_WORDS) + r")(?![\w'’])"
)
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
CODE_SPAN_RE = re.compile(r"(`+)(?!`).*?(?<!`)\1(?!`)")
LINK_TARGET_RE = re.compile(r"\]\([^)]*\)|<?\b[a-z][a-z0-9+.-]*://[^\s>)]*>?", re.IGNORECASE)
COMMENT_RE = re.compile(r"<!--.*?(?:-->|$)")
WIKILINK_ALIAS_RE = re.compile(r"\[\[([^\]|\\]+?)\s*\\?\|\s*([^\]]+?)\]\]")


def inside(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root.rstrip("/") + "/")


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def project_root(path, project):
    """The nearest folder from the file up to the project directory that holds a root marker."""
    top = os.path.realpath(project)
    folder = os.path.dirname(os.path.realpath(path))
    while inside(folder, top):
        if any(os.path.exists(os.path.join(folder, marker)) for marker in ROOT_MARKERS):
            return folder
        if folder == top:
            break
        folder = os.path.dirname(folder)
    return top


def ruff_configured(root):
    if os.path.isfile(os.path.join(root, "ruff.toml")) or os.path.isfile(
        os.path.join(root, ".ruff.toml")
    ):
        return True
    return bool(RUFF_TABLE_RE.search(read_text(os.path.join(root, "pyproject.toml")) or ""))


def ruff_locked(root):
    return bool(RUFF_LOCKED_RE.search(read_text(os.path.join(root, "uv.lock")) or ""))


def run_ruff(root, path):
    """(errors, notes) for a .py file: ruff format then ruff check in the root, when ruff is configured."""
    if not ruff_configured(root):
        return [], []
    if not ruff_locked(root):
        return [], [
            f"ruff is configured in {root} but uv.lock does not lock it, so {path} was not formatted "
            "or checked. Add ruff to the project's dev dependencies to enable it."
        ]
    try:
        for args in (["format", path], ["check", "--force-exclude", path]):
            out = subprocess.run(
                ["uv", "run", "--frozen", "ruff", *args],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=RUFF_TIMEOUT,
            )
            if out.returncode:
                return [f"ruff {args[0]} on {path}:\n{out.stdout}{out.stderr}".rstrip()], []
    except (OSError, subprocess.TimeoutExpired) as error:
        return [f"ruff could not run on {path}: {error}"], []
    return [], []


def run_jq(path):
    """Errors for a .jsonl file with a line that is not valid JSON; none when jq is missing."""
    jq = shutil.which("jq")
    if not jq:
        return []
    try:
        out = subprocess.run(
            [jq, "-nR", "inputs | fromjson | empty", path],
            capture_output=True,
            text=True,
            timeout=LINT_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return [f"jq could not run on {path}: {error}"]
    return [f"jq found invalid JSONL in {path}:\n{out.stderr}".rstrip()] if out.returncode else []


def run_markdownlint(path, project):
    """(errors, [(line, finding)]) for a .md file after `markdownlint-cli2 --fix`: the findings it could not fix."""
    command = [shutil.which("markdownlint-cli2"), "--fix"]
    if os.path.isfile(MARKDOWNLINT_BASE):
        command += ["--config", MARKDOWNLINT_BASE]
    relative = os.path.relpath(path, os.path.realpath(project))
    command.append(
        GLOB_CHARS_RE.sub(r"\\\1", relative)
    )  # a path, not a glob, so the project's ignores still apply
    try:
        out = subprocess.run(
            command, cwd=project, capture_output=True, text=True, timeout=LINT_TIMEOUT
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return [f"markdownlint could not run on {path}: {error}"], []
    if out.returncode not in (0, 1):
        return [f"markdownlint failed on {path}:\n{out.stderr or out.stdout}".rstrip()], []
    findings = []
    for line in (out.stdout + out.stderr).splitlines():
        match = MARKDOWNLINT_LINE_RE.match(line)
        if match:
            findings.append((int(match.group(1)), f"line {match.group(1)}: {match.group(2)}"))
    return [], findings


def run_shellcheck(path):
    """Errors for a .sh or .bash file with ShellCheck findings; none when ShellCheck is missing."""
    shellcheck = shutil.which("shellcheck")
    if not shellcheck:
        return []
    try:
        out = subprocess.run(
            [shellcheck, "-f", "gcc", path], capture_output=True, text=True, timeout=LINT_TIMEOUT
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return [f"shellcheck could not run on {path}: {error}"]
    return (
        [f"shellcheck findings in {path}:\n{out.stdout}{out.stderr}".rstrip()]
        if out.returncode
        else []
    )


def escape_wikilink_pipes(text):
    """Text with the alias pipe of each wikilink in a table row escaped; fenced code blocks are left alone."""
    out, fence = [], None
    for line in text.splitlines(keepends=True):
        match = FENCE_RE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
        elif match:
            fence = match.group(1)
        elif line.lstrip().startswith("|"):
            out.append(
                WIKILINK_ALIAS_RE.sub(
                    lambda m: f"[[{m.group(1).strip()}\\|{m.group(2).strip()}]]", line
                )
            )
            continue
        out.append(line)
    return "".join(out)


def prettier_command(project):
    local = os.path.join(project, "node_modules", ".bin", "prettier")
    return local if os.access(local, os.X_OK) else shutil.which("prettier")


def changed_lines(path, tool_name, tool_input):
    """The 1-based line numbers the edit wrote, or None for the whole file."""
    if tool_name == "Write":
        return None
    edits = tool_input.get("edits") if tool_name == "MultiEdit" else [tool_input]
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return set()
    lines = set()
    for edit in edits or []:
        new = edit.get("new_string") or ""
        if not new.strip():
            continue
        start = text.find(new)
        while start != -1:
            first = text.count("\n", 0, start) + 1
            lines.update(range(first, first + new.count("\n") + 1))
            if not edit.get("replace_all"):
                break
            start = text.find(new, start + len(new))
    return lines


def run_lint(command, cwd):
    """Lint output lines, or None when the linter could not run or failed for a reason other than findings."""
    try:
        out = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=LINT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode not in (0, 1):
        return None
    return out.stdout.splitlines()


def prose_findings(path, root, lines):
    """(linter name, findings on the changed lines)."""
    output, name = None, "harper-lint"
    if (
        os.path.isfile(os.path.join(root, PROSE_SCRIPT))
        and os.path.isfile(os.path.join(root, "uv.lock"))
        and shutil.which("uv")
    ):
        output = run_lint(["uv", "run", "--frozen", "python", PROSE_SCRIPT, path], root)
        name = PROSE_SCRIPT
    if output is None:
        name = "harper-lint"
        harper = shutil.which("harper-lint")
        output = run_lint([harper, path], root) if harper else None
    if output is None:
        name = None
    found = []
    for line in output or []:
        match = LINT_LINE_RE.match(line)
        if match and (lines is None or int(match.group(1)) in lines):
            found.append(f"line {match.group(1)}: {match.group(2)}")
    return name, found


def is_instruction_file(path):
    for name in (path, os.path.realpath(path)):
        if os.path.basename(name) in ("CLAUDE.md", "AGENTS.md") or (
            name.endswith(".md") and "/.claude/" in name
        ):
            return True
    return False


def style_findings(path, lines):
    """Changed lines, outside code, with shouted or bolded rule words."""
    text = read_text(path)
    if text is None:
        return []
    found, fence, comment = [], None, False
    for number, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line
        if comment:  # an HTML comment is not shown to Claude, so it holds no rule
            if "-->" not in line:
                continue
            line, comment = line.split("-->", 1)[1], False
        match = FENCE_RE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
            continue
        if match:
            fence = match.group(1)
            continue
        if lines is not None and number not in lines:
            continue
        prose = COMMENT_RE.sub("", LINK_TARGET_RE.sub("]", CODE_SPAN_RE.sub("", line)))
        comment = "<!--" in line and "-->" not in line.split("<!--", 1)[1]
        words = []
        for bold in BOLD_RE.finditer(prose):
            words += BOLD_WORD_RE.findall(bold.group(1) or bold.group(2))
        words += SHOUTED_RE.findall(prose)
        if words:
            unique = sorted({w.replace("’", "'") for w in words})
            found.append(f"line {number}: " + ", ".join(unique))
    return found


def report(title, findings):
    shown = findings[:MAX_FINDINGS]
    more = (
        f"\n  ... and {len(findings) - MAX_FINDINGS} more" if len(findings) > MAX_FINDINGS else ""
    )
    return f"{title}:\n  " + "\n  ".join(shown) + more


def process(path, project, tool_name, tool_input):
    """Run the routes on one file inside the project: (errors, notes, names of what ran)."""
    shown = os.path.abspath(path)
    path = os.path.realpath(path)  # Prettier refuses a path that is a symbolic link
    root = project_root(path, project)

    errors, notes, ran = [], [], []
    if path.endswith(".md"):
        old = read_text(path)
        new = escape_wikilink_pipes(old) if old is not None else None
        if new is not None and new != old:
            try:
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(new)
            except OSError as error:
                errors.append(f"wikilink pipe escape could not write {path}: {error}")
    mdl_findings = []
    if path.endswith(".md") and shutil.which("markdownlint-cli2"):
        ran.append("markdownlint")
        mdl_errors, mdl_findings = run_markdownlint(path, project)
        errors += mdl_errors

    prettier = None if path.endswith(".md") else prettier_command(project)
    if prettier:
        ran.append("prettier")
        try:
            out = subprocess.run(
                [prettier, "--write", "--ignore-unknown", "--log-level", "warn", path],
                cwd=project,
                capture_output=True,
                text=True,
                timeout=60,
            )
            if out.returncode:
                errors.append(f"prettier failed on {path}:\n{out.stderr or out.stdout}".rstrip())
        except (OSError, subprocess.TimeoutExpired) as error:
            errors.append(f"prettier could not run on {path}: {error}")

    if path.endswith(".jsonl") and shutil.which("jq"):
        ran.append("jq")
        errors += run_jq(path)

    if path.endswith((".sh", ".bash")) and shutil.which("shellcheck"):
        ran.append("shellcheck")
        errors += run_shellcheck(path)

    if path.endswith(".py"):
        ruff_errors, ruff_notes = run_ruff(root, path)
        errors += ruff_errors
        notes += ruff_notes
        if ruff_configured(root):
            ran.append("ruff" if ruff_locked(root) else "ruff skipped (not locked)")

    if path.endswith(".md"):
        lines = changed_lines(path, tool_name, tool_input)
        shown_mdl = [f for n, f in mdl_findings if lines is None or n in lines]
        if shown_mdl:
            notes.append(
                report(
                    f"markdownlint findings it could not fix on the lines just written in {path}",
                    shown_mdl,
                )
            )
        name, findings = prose_findings(path, root, lines)
        if name:
            ran.append(name)
        if findings:
            notes.append(report(f"{name} findings on the lines just written in {path}", findings))
        if is_instruction_file(shown):
            ran.append("instruction style")
            style = style_findings(path, lines)
            if style:
                notes.append(
                    report(
                        f"Instruction-style findings on the lines just written in {path} (bold or all-caps rule words; "
                        "state the rule plainly and give its reason instead of emphasis)",
                        style,
                    )
                )
    return errors, notes, ran


def bash_write_targets(command):
    """The write targets of a Bash command, from scratch-guard.py's parser. The script is loaded by path because
    `python3 -I` leaves the hooks folder off sys.path; one parser keeps the two hooks in step."""
    spec = importlib.util.spec_from_file_location("scratch_guard", SCRATCH_GUARD)
    if spec is None or spec.loader is None:
        return []
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True  # keep __pycache__ out of the hooks folder
    spec.loader.exec_module(module)
    return module.bash_write_targets(command)


def bash_written_files(command, cwd, project):
    """Existing files inside the project that a Bash command wrote, each once, in command order."""
    try:
        targets = bash_write_targets(command)
    except (
        Exception
    ):  # an unparseable command formats nothing; scratch-guard reports parse problems itself
        return []
    found = []
    for target in targets:
        path = target if os.path.isabs(target) else os.path.join(cwd, target)
        path = os.path.realpath(path)
        if os.path.isfile(path) and inside(path, project) and path not in found:
            found.append(path)
    return found


def run_files(paths):
    """File mode: the routes on each path as after a Write, reported as plain text. Exit code for a shell."""
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    failed = False
    for given in paths:
        path = given if os.path.isabs(given) else os.path.join(os.getcwd(), given)
        if not os.path.exists(path):
            print(f"{given}: not found")
            failed = True
        elif not os.path.isfile(path):
            print(f"{given}: not a file")
            failed = True
        elif not inside(path, project):
            print(f"{given}: skipped, outside the project directory {project}")
        else:
            errors, notes, ran = process(path, project, "Write", {})
            print(
                f"{given}: "
                + (", ".join(ran) if ran else "nothing to run")
                + (" - failed" if errors else "")
            )
            for text in errors + notes:
                print("  " + text.replace("\n", "\n  "))
            failed = failed or bool(errors)
    return 2 if failed else 0


def main():
    if "--files" in sys.argv[1:]:
        paths = sys.argv[sys.argv.index("--files") + 1 :]
        if not paths:
            print("usage: format-on-edit.py --files PATH [PATH ...]", file=sys.stderr)
            return 2
        return run_files(paths)
    try:
        payload = json.loads(sys.stdin.read())
    except ValueError:
        return 0
    if not isinstance(payload, dict):
        return 0
    tool_name = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return 0
    cwd = payload.get("cwd") or ""
    project = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    if not project:
        return 0
    if tool_name == "Bash":
        command = tool_input.get("command")
        paths = (
            bash_written_files(command, cwd or project, project) if isinstance(command, str) else []
        )
        tool_name, tool_input = "Write", {}
    elif tool_name in HOOK_EVENTS:
        path = tool_input.get("file_path") or ""
        if path and not os.path.isabs(path):
            path = os.path.join(cwd or project, path)
        paths = [path] if path and os.path.isfile(path) and inside(path, project) else []
    else:
        paths = []
    errors, notes = [], []
    for path in paths:
        file_errors, file_notes, _ = process(path, project, tool_name, tool_input)
        errors += file_errors
        notes += file_notes

    if errors:
        print("\n\n".join(errors + notes), file=sys.stderr)
        return 2
    if notes:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": "\n\n".join(notes),
                    }
                }
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
