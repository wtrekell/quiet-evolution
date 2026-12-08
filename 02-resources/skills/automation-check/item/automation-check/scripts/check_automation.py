#!/usr/bin/env python3
"""Mechanical checks on Claude Code hooks, permission rules and hook scripts.

Usage: python3 -I check_automation.py [TARGET] [--run]
       python3 -I check_automation.py [TARGET] --compare OLD NEW [--payloads FILE]

TARGET defaults to the current directory. User scope (~/.claude) is always included.
Static checks always run; --run also executes each command hook on a set of sample payloads.
--compare runs only a comparison: each hook whose command runs the script NEW is run as registered
and again with OLD in NEW's place, on the same payloads: the --run samples, the tool calls in
TARGET's 10 most recent session logs (for PreToolUse and PermissionRequest hooks only), and each
JSON line of FILE. Every payload whose exit code, decision or reason differs is reported.
On macOS --run and --compare use sandbox-exec to refuse writes to TARGET and ~/.claude and
outbound network.

Output, one line per item, tab-separated:
  FINDING  <file>  <check>  <message>    a defect
  SKIPPED  <file>  <check>  <reason>     a check that could not run (not a pass)
  RAN      <file>  run      <result>     a hook executed by --run or --compare
  CHANGED  <file>  compare  <result>     a payload whose outcome differs between OLD and NEW
  REVIEW   <file>  <check>  <message>    a candidate a script can't settle; judge it by reading
then a summary line. Exit 0: no findings and no changes. Exit 1: findings or changes.
Exit 2: the script failed.
"""

import argparse
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

# From https://code.claude.com/docs/en/hooks (October 2026).
EVENTS = {
    "SessionStart",
    "Setup",
    "UserPromptSubmit",
    "UserPromptExpansion",
    "PreToolUse",
    "PermissionRequest",
    "PermissionDenied",
    "PostToolUse",
    "PostToolUseFailure",
    "PostToolBatch",
    "Notification",
    "MessageDisplay",
    "SubagentStart",
    "SubagentStop",
    "TaskCreated",
    "TaskCompleted",
    "Stop",
    "StopFailure",
    "TeammateIdle",
    "InstructionsLoaded",
    "ConfigChange",
    "CwdChanged",
    "DirectoryAdded",
    "FileChanged",
    "WorktreeCreate",
    "WorktreeRemove",
    "PreCompact",
    "PostCompact",
    "PreModelSwitch",
    "PostModelSwitch",
    "Elicitation",
    "ElicitationResult",
    "SessionEnd",
}
TOOL_EVENTS = {
    "PreToolUse",
    "PostToolUse",
    "PostToolUseFailure",
    "PermissionRequest",
    "PermissionDenied",
}
# --compare gives session tool calls only to hooks that decide. A hook that acts, such as a
# PostToolUse formatter, would change the real files those calls name.
DECISION_EVENTS = {"PreToolUse", "PermissionRequest"}
SESSION_LOGS = 10
# Events where plain-text stdout on exit 0 is added to context, so it need not be JSON.
TEXT_STDOUT_EVENTS = {"UserPromptSubmit", "SessionStart"}
# A matcher made only of these characters is an exact name or a |-list of names, not a regex.
EXACT_MATCHER = re.compile(r"^[A-Za-z0-9_\-, |]*$")
SCRIPT_EXTS = (
    ".sh",
    ".bash",
    ".zsh",
    ".py",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".mts",
    ".cts",
    ".tsx",
    ".jsx",
    ".rb",
    ".pl",
)
TS_STRIP_CHECK = """
const { stripTypeScriptTypes } = require("node:module");
const source = require("node:fs").readFileSync(process.argv[1], "utf8");
try { stripTypeScriptTypes(source, { mode: "strip" }); }
catch (error) { console.error(`${error.code}: ${error.message.split("\\n")[0]}`); process.exitCode = 1; }
"""
ANCHORS = (
    "/",
    "~",
    "$HOME",
    "${HOME}",
    "$CLAUDE_PROJECT_DIR",
    "${CLAUDE_PROJECT_DIR}",
    "$CLAUDE_PLUGIN_ROOT",
    "${CLAUDE_PLUGIN_ROOT}",
)
PERMISSION_RULE = re.compile(r"^[A-Za-z0-9_.*\-]+(\((?P<spec>.*)\))?$")
RUN_TIMEOUT_DEFAULT = 60
# A statusMessage on a hook that runs for each of these tools, or on each turn, flashes on every call.
FREQUENT_TOOLS = ("Bash", "Read", "Edit", "Write", "Grep", "Glob")
EVERY_TURN_EVENTS = {"UserPromptSubmit", "Stop", "SubagentStop"}
# Events where a hook that errors or times out lets the action through unless it sets onFailure: block.
FAIL_OPEN_EVENTS = {"PreToolUse", "PermissionRequest", "UserPromptSubmit"}
# Files given to Edit, Write and Read hooks under --run. The content is something a linter or
# formatter acts on, so a project hook that handles files outside its project shows it.
SAMPLE_CONTENT = {
    ".py": "import os\n",
    ".sh": "echo $1\n",
    ".md": "Sample  text\n",
    ".json": '{"a":1}\n',
}
SAMPLE_COMMANDS = (
    ("plain command", "true"),
    ("heredoc commit", "git commit -m \"$(cat <<'EOF'\nSample subject\n\nSample body.\nEOF\n)\""),
    ("stdin commit", "git commit -F - <<'EOF'\nSample subject\nEOF"),
    ("unquoted glob", "grep -rn sample --include=*.md ."),
)
# Script names under hooks/ that are tests, not hooks.
TEST_NAME = re.compile(r"^test[_-]|[_-]test\.[a-z]+$")
# A script header that says what hook it is, e.g. "PostToolUse hook: ...".
HOOK_HEADER = re.compile(r"\b(" + "|".join(sorted(EVENTS)) + r") hook\b")
# Backticked text with any of these is a pattern, placeholder or command, not a path.
NOT_A_PATH = re.compile(r"[<>{}*$|()\[\]?!=,;:@\"']")
WRITE_REFUSED = "operation not permitted"  # matched case-insensitively: EPERM text varies by tool

# Frontmatter fields and values from https://code.claude.com/docs/en/sub-agents and
# https://code.claude.com/docs/en/skills (November 2026). Claude Code ignores an unknown field
# without an error, so a misspelled field silently does nothing.
AGENT_FIELDS = {
    "name",
    "description",
    "tools",
    "disallowedTools",
    "model",
    "permissionMode",
    "maxTurns",
    "autoCompactWindow",
    "skills",
    "mcpServers",
    "hooks",
    "memory",
    "background",
    "omitClaudeMd",
    "effort",
    "isolation",
    "color",
    "initialPrompt",
    "experimental",
}
SKILL_FIELDS = {
    "name",
    "description",
    "when_to_use",
    "argument-hint",
    "arguments",
    "disable-model-invocation",
    "user-invocable",
    "allowed-tools",
    "disallowed-tools",
    "model",
    "effort",
    "context",
    "agent",
    "background",
    "hooks",
    "paths",
    "shell",
    "metadata",
    "license",
    "compatibility",
}
AGENT_VALUES = {
    "permissionMode": {
        "default",
        "acceptEdits",
        "auto",
        "dontAsk",
        "bypassPermissions",
        "plan",
        "manual",
    },
    "effort": {"low", "medium", "high", "xhigh", "max"},
    "color": {"red", "blue", "green", "yellow", "purple", "orange", "pink", "cyan"},
    "memory": {"user", "project", "local"},
    "isolation": {"worktree"},
}
SKILL_VALUES = {
    "effort": AGENT_VALUES["effort"],
    "context": {"fork"},
    "shell": {"bash", "powershell"},
}
AGENT_MODEL = re.compile(r"^(sonnet|opus|haiku|fable|inherit|claude-[a-z0-9.-]+)(\[1m\])?$")
# The skill listing truncates description plus when_to_use at this many characters.
SKILL_LISTING_CHARS = 1536
# The docs tip: keep SKILL.md under 500 lines and move detail to reference files.
SKILL_MAX_LINES = 500
# Built-in tool names from https://code.claude.com/docs/en/tools-reference (November 2026).
# Task is the documented alias of Agent; TaskOutput was removed in v2.1.277.
TOOLS = {
    "Agent",
    "Task",
    "Artifact",
    "AskUserQuestion",
    "Bash",
    "CronCreate",
    "CronDelete",
    "CronList",
    "Edit",
    "EndConversation",
    "EnterPlanMode",
    "EnterWorktree",
    "ExitPlanMode",
    "ExitWorktree",
    "Glob",
    "Grep",
    "ListAgents",
    "ListMcpResourcesTool",
    "LSP",
    "Monitor",
    "NotebookEdit",
    "PowerShell",
    "PushNotification",
    "Read",
    "ReadMcpResourceTool",
    "RemoteTrigger",
    "ReportFindings",
    "ScheduleWakeup",
    "SendFeedback",
    "SendMessage",
    "SendUserFile",
    "ShareOnboardingGuide",
    "Skill",
    "SubagentHandback",
    "TaskCreate",
    "TaskGet",
    "TaskList",
    "TaskStop",
    "TaskUpdate",
    "TodoWrite",
    "ToolSearch",
    "WaitForMcpServers",
    "WebFetch",
    "WebSearch",
    "Workflow",
    "Write",
}
TOOL_ENTRY = re.compile(r"^(?P<tool>[A-Za-z0-9_*\-]+)(\((?P<spec>.*)\))?$", re.S)

NODE_REGEX_CHECK = """
const pats = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(pats.map(p => { try { new RegExp(p); return null; } catch (e) { return e.message; } })));
"""


class Audit:
    def __init__(self, target, home, run, compare=None, payload_file=None):
        self.target = target
        self.home = home
        self.run = run
        self.compare = compare  # (old, new) real script paths under --compare
        self.payload_file = payload_file
        self.file_lines = None  # (line number, payload) from payload_file
        self.session_calls = None  # (tool, input) from the target's session logs
        self.compared = 0  # payloads run under --compare
        self.changed = 0
        self.lines = []
        self.findings = 0
        self.files = 0
        self.matchers = []  # (file, location, pattern), compiled in one node call
        self.syntax_checked = set()
        self.hooks_run = 0
        self.sandbox = None  # sandbox-exec profile under --run, when available
        self.outside = None  # temp folder of sample files outside the target, under --run
        self.project_files = None
        self.commands = []  # every hook and status line command, for orphan-hook
        self.registered = set()  # real paths of the scripts those commands run
        self.parsed = {}  # real path of each agent or skill file -> its frontmatter
        self.hook_scripts = {}  # real path of each user- or project-scope hook script, for untested-hook

    def finding(self, path, check, message):
        self.findings += 1
        self.lines.append(f"FINDING\t{path}\t{check}\t{message}")

    def skipped(self, path, check, reason):
        self.lines.append(f"SKIPPED\t{path}\t{check}\t{reason}")

    # Discovery

    def sources(self):
        """Yield (path, kind, plugin_root) for every file that can carry hooks or permissions."""
        user = os.path.join(self.home, ".claude")
        project = os.path.join(self.target, ".claude")
        roots = [user]
        if os.path.realpath(project) != os.path.realpath(user):
            roots.append(project)
        seen = set()

        def emit(path, kind, plugin_root=None):
            real = os.path.realpath(path)
            if os.path.isfile(path) and real not in seen:
                seen.add(real)
                return [(path, kind, plugin_root)]
            return []

        out = []
        out += emit(os.path.join(user, "settings.json"), "settings")
        if len(roots) > 1:
            out += emit(os.path.join(project, "settings.json"), "settings")
            out += emit(os.path.join(project, "settings.local.json"), "settings")
        for root in roots:
            for path in sorted(glob.glob(os.path.join(root, "agents", "*.md"))):
                out += emit(path, "frontmatter")
            for path in sorted(glob.glob(os.path.join(root, "skills", "*", "SKILL.md"))):
                out += emit(path, "frontmatter")
        for plugin_root in self.installed_plugins(
            os.path.join(user, "plugins", "installed_plugins.json")
        ):
            out += emit(os.path.join(plugin_root, "hooks", "hooks.json"), "plugin", plugin_root)
        return out

    def installed_plugins(self, path):
        if not os.path.isfile(path):
            return []
        data = self.load_json(path)
        if not isinstance(data, dict):
            return []
        roots = []
        for entries in (data.get("plugins") or {}).values():
            roots.extend(
                entry["installPath"]
                for entry in (entries if isinstance(entries, list) else [])
                if isinstance(entry, dict) and isinstance(entry.get("installPath"), str)
            )
        return roots

    def load_json(self, path):
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError) as exc:
            self.finding(path, "json", f"does not parse: {exc}")
            return None

    def frontmatter_hooks(self, path):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        m = re.match(r"---\n(.*?)\n---[ \t]*(\n|$)", text, re.S)
        if not m or not re.search(r"^hooks:", m.group(1), re.M):
            return None
        if not shutil.which("yq"):
            self.skipped(path, "frontmatter", "yq not installed; hooks in frontmatter not checked")
            return None
        res = subprocess.run(
            ["yq", "--front-matter=extract", "-o=json", ".hooks", path],
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            self.finding(path, "frontmatter", f"YAML does not parse: {res.stderr.strip()}")
            return None
        return json.loads(res.stdout)

    # Checks

    def audit(self):
        if not self.run and not self.compare:
            return self.check_sources()
        if sys.platform == "darwin" and shutil.which("sandbox-exec"):
            roots = (self.target, os.path.join(self.home, ".claude"))
            refused = " ".join(f"(subpath {json.dumps(os.path.realpath(p))})" for p in roots)
            # A sample file that is a symlink resolves outside the refused folders, and the
            # sandbox checks the resolved path, so its target is refused by name as well.
            linked = sorted(
                {
                    os.path.realpath(p)
                    for p in self.sample_project_files().values()
                    if not any(is_within(os.path.realpath(p), root) for root in roots)
                }
            )
            refused += "".join(f" (literal {json.dumps(p)})" for p in linked)
            self.sandbox = (
                "(version 1)(allow default)(deny network-outbound (remote ip))"
                f"(deny file-write* {refused})"
            )
        else:
            self.skipped(
                self.target,
                "run",
                "sandbox-exec not available: hooks ran unsandboxed, "
                "and on no files inside the project",
            )
        with tempfile.TemporaryDirectory(prefix="automation-check-") as outside:
            self.outside = outside
            return self.compare_hooks() if self.compare else self.check_sources()

    def check_sources(self):
        self.check_files()
        self.check_orphans()
        self.check_untested()
        self.check_references()
        self.check_definitions()

    def claude_roots(self):
        user = os.path.join(self.home, ".claude")
        project = os.path.join(self.target, ".claude")
        roots = [user]
        if os.path.isdir(project) and os.path.realpath(project) != os.path.realpath(user):
            roots.append(project)
        return roots

    def check_files(self):
        for path, kind, plugin_root in self.sources():
            self.files += 1
            if kind == "frontmatter":
                hooks = self.frontmatter_hooks(path)
                if hooks is not None:
                    self.check_hooks(path, hooks, plugin_root, "hooks")
                continue
            data = self.load_json(path)
            if data is None:
                continue
            if not isinstance(data, dict):
                self.finding(path, "json", "top level is not an object")
                continue
            if "hooks" in data:
                self.check_hooks(path, data["hooks"], plugin_root, "hooks")
            status = data.get("statusLine")
            if (
                kind == "settings"
                and isinstance(status, dict)
                and isinstance(status.get("command"), str)
            ):
                self.commands.append(status["command"])
            if kind == "settings" and "permissions" in data:
                self.check_permissions(path, data["permissions"])
        self.check_matchers()

    def check_hooks(self, path, hooks, plugin_root, loc):
        if not isinstance(hooks, dict):
            self.finding(path, "structure", f"{loc} is not an object")
            return
        for event, groups in hooks.items():
            if event not in EVENTS:
                self.finding(path, "event", f"{loc}.{event}: unknown hook event")
            if not isinstance(groups, list):
                self.finding(path, "structure", f"{loc}.{event} is not a list")
                continue
            for gi, group in enumerate(groups):
                gloc = f"{loc}.{event}[{gi}]"
                if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                    self.finding(path, "structure", f"{gloc} needs a 'hooks' list")
                    continue
                matcher = group.get("matcher")
                if matcher is not None and not isinstance(matcher, str):
                    self.finding(path, "matcher", f"{gloc}.matcher is not a string")
                    matcher = None
                if matcher and matcher != "*" and not EXACT_MATCHER.match(matcher):
                    self.matchers.append((path, gloc, matcher))
                for hi, handler in enumerate(group["hooks"]):
                    hloc = f"{gloc}.hooks[{hi}]"
                    if not isinstance(handler, dict):
                        self.finding(path, "structure", f"{hloc} is not an object")
                        continue
                    if handler.get("type") != "command":
                        continue
                    command = handler.get("command")
                    if not isinstance(command, str) or not command.strip():
                        self.finding(path, "structure", f"{hloc}.command is missing or empty")
                        continue
                    args = handler.get("args")
                    if args is not None and (
                        not isinstance(args, list) or not all(isinstance(a, str) for a in args)
                    ):
                        self.finding(path, "structure", f"{hloc}.args is not a list of strings")
                        continue
                    command = self.command_line(handler, plugin_root)
                    self.commands.append(command)
                    self.check_command(path, hloc, command, plugin_root)
                    self.check_status_message(path, hloc, event, matcher, handler)
                    if plugin_root is None:
                        self.check_fail_open(path, hloc, event, handler)
                    if self.run:
                        self.run_hook(path, hloc, event, matcher, handler, plugin_root)

    def check_command(self, path, loc, command, plugin_root):
        try:
            tokens = shlex.split(command)
        except ValueError as exc:
            self.finding(path, "command", f"{loc}: command does not tokenize: {exc}")
            return
        while tokens and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[0]):
            tokens = tokens[1:]
        for i, token in enumerate(tokens):
            direct = i == 0
            looks_like_path = direct and ("/" in token or token.startswith(("~", "$")))
            if token.startswith("-") or not (looks_like_path or token.endswith(SCRIPT_EXTS)):
                continue
            if not token.startswith(ANCHORS):
                self.finding(
                    path,
                    "relative-path",
                    f"{loc}: '{token}' depends on the working directory; anchor it with "
                    "$CLAUDE_PROJECT_DIR, ${CLAUDE_PLUGIN_ROOT}, ~ or an absolute path",
                )
                continue
            resolved = self.expand(token, plugin_root)
            if resolved is None:
                self.skipped(
                    path,
                    "script-path",
                    f"{loc}: '{token}' uses a variable this check cannot resolve",
                )
                continue
            if not os.path.isfile(resolved):
                self.finding(path, "script-path", f"{loc}: '{resolved}' does not exist")
                continue
            self.registered.add(os.path.realpath(resolved))
            if plugin_root is None and (
                is_within(resolved, self.target) or is_within(resolved, self.home)
            ):
                self.hook_scripts.setdefault(os.path.realpath(resolved), resolved)
            if direct and not os.access(resolved, os.X_OK):
                self.finding(
                    path,
                    "executable",
                    f"{loc}: '{resolved}' is invoked directly but is not executable",
                )
            self.check_syntax(resolved)

    def check_orphans(self):
        """Hook scripts that nothing registers: every script in a hooks/ folder, and skill
        scripts whose header says they are a hook."""
        candidates = []
        for root in self.claude_roots():
            for path in sorted(glob.glob(os.path.join(root, "hooks", "*"))):
                name = os.path.basename(path)
                if (
                    os.path.isfile(path)
                    and name.endswith(SCRIPT_EXTS)
                    and not TEST_NAME.search(name)
                ):
                    candidates.append(path)
            candidates.extend(
                path
                for path in sorted(glob.glob(os.path.join(root, "skills", "*", "scripts", "*")))
                if os.path.isfile(path)
                and path.endswith(SCRIPT_EXTS)
                and HOOK_HEADER.search(head(path))
            )
        commands = " ".join(self.commands)
        helpers = " ".join(read_text(script) for script in sorted(self.registered))
        for path in candidates:
            name = os.path.basename(path)
            if name in commands or os.path.realpath(path) in self.registered:
                continue
            if re.search(r"\b" + re.escape(os.path.splitext(name)[0]) + r"\b", helpers):
                continue  # a module or script a registered hook uses
            self.finding(
                path,
                "orphan-hook",
                "looks like a hook script, but no settings file, "
                "frontmatter or status line runs it",
            )

    def check_untested(self):
        """User- and project-scope hook scripts with no test_<name>.py beside them or in tests/,
        and no tests/<name>-test.sh."""
        for real in sorted(self.hook_scripts):
            name = os.path.splitext(os.path.basename(real))[0]
            py = "test_" + name.replace("-", "_") + ".py"
            # A symlinked hook's tests may sit beside the link or beside the file it points to.
            folders = dict.fromkeys(
                (os.path.dirname(os.path.abspath(self.hook_scripts[real])), os.path.dirname(real))
            )
            tests = [
                t
                for folder in folders
                for t in (
                    os.path.join(folder, py),
                    os.path.join(folder, "tests", py),
                    os.path.join(folder, "tests", name + "-test.sh"),
                )
            ]
            if not any(os.path.isfile(t) for t in tests):
                self.finding(
                    self.hook_scripts[real],
                    "untested-hook",
                    f"no {py} beside it or in tests/, and no tests/{name}-test.sh",
                )

    def check_references(self):
        """Paths in agent and skill Markdown that name the automation's own files and resolve to
        none: ~/ and absolute paths, .claude/ paths in project files, and scripts/, references/
        and assets/ paths inside a skill. Each is a REVIEW line, not a finding: a path can name a
        place to look or a file created at run time, which only reading the text can tell."""
        user = os.path.join(self.home, ".claude")
        for root in self.claude_roots():
            project = os.path.realpath(root) != os.path.realpath(user)
            files = sorted(glob.glob(os.path.join(root, "agents", "*.md")))
            for skill in sorted(
                os.path.dirname(p) for p in glob.glob(os.path.join(root, "skills", "*", "SKILL.md"))
            ):
                for dirpath, dirnames, filenames in os.walk(skill):
                    dirnames[:] = sorted(
                        d for d in dirnames if d not in ("tests", "fixtures", "__pycache__")
                    )
                    files += [
                        os.path.join(dirpath, n) for n in sorted(filenames) if n.endswith(".md")
                    ]
            for path in files:
                skill_root = skill_dir(path)
                for lineno, line in enumerate(read_text(path).splitlines(), 1):
                    for token in re.findall(r"`([^`\s]+)`", line):
                        if NOT_A_PATH.search(token) or "..." in token:
                            continue
                        if token.startswith("~/"):
                            resolved = self.home + token[1:]
                        elif token.startswith("/") and token.count("/") >= 2:
                            resolved = token
                        elif token.startswith(".claude/") and project:
                            resolved = os.path.join(self.target, token)
                        elif skill_root and token.startswith(
                            ("scripts/", "references/", "assets/")
                        ):
                            resolved = os.path.join(skill_root, token)
                            if project and not os.path.exists(resolved.rstrip("/")):
                                resolved = os.path.join(self.target, token)
                        else:
                            continue
                        if not os.path.exists(resolved.rstrip("/")):
                            self.lines.append(
                                f"REVIEW\t{path}\tdead-reference\tline {lineno}: `{token}` "
                                "resolves to no file; judge whether the text depends on it"
                            )

    def frontmatter(self, path):
        """The whole frontmatter as a dict; None when there is none, False when it can't be read.
        A parse error is reported once here, unless frontmatter_hooks already reports it."""
        real = os.path.realpath(path)
        if real not in self.parsed:
            self.parsed[real] = self.parse_frontmatter(path)
        return self.parsed[real]

    def parse_frontmatter(self, path):
        text = read_text(path)
        m = re.match(r"---\n(.*?)\n---[ \t]*(\n|$)", text, re.S)
        if not m:
            return None
        if not shutil.which("yq"):
            self.skipped(path, "frontmatter", "yq not installed; frontmatter fields not checked")
            return False
        res = subprocess.run(
            ["yq", "--front-matter=extract", "-o=json", ".", path], capture_output=True, text=True
        )
        if res.returncode != 0:
            if not re.search(r"^hooks:", m.group(1), re.M):
                self.finding(path, "frontmatter", f"YAML does not parse: {res.stderr.strip()}")
            return False
        data = json.loads(res.stdout or "null")
        return data if isinstance(data, dict) else {}

    def check_definitions(self):
        """Agent and skill frontmatter against the documented fields, values and tool names."""
        for root in self.claude_roots():
            for path in sorted(glob.glob(os.path.join(root, "agents", "*.md"))):
                self.check_agent(path, root)
            for path in sorted(glob.glob(os.path.join(root, "skills", "*", "SKILL.md"))):
                self.check_skill(path)

    def check_agent(self, path, root):
        fm = self.frontmatter(path)
        if fm is False:
            return
        if fm is None:
            self.lines.append(
                f"REVIEW\t{path}\tagent-frontmatter\tno frontmatter, so Claude Code "
                "treats the file as documentation, not an agent"
            )
            return
        for key in sorted(set(fm) - AGENT_FIELDS):
            self.finding(
                path, "agent-frontmatter", f"unknown field '{key}'; Claude Code ignores it"
            )
        name = fm.get("name")
        if name is None:
            self.lines.append(
                f"REVIEW\t{path}\tagent-frontmatter\tno name, so Claude Code treats the file "
                "as documentation, not an agent"
            )
            return
        name = str(name)
        if len(name) > 256 or ":" in name or name.startswith("-"):
            self.finding(
                path,
                "agent-frontmatter",
                f"name '{name}' is longer than 256 characters, contains ':' or starts with '-'; "
                "Claude Code skips the agent",
            )
        if not str(fm.get("description") or "").strip():
            self.finding(path, "agent-frontmatter", "no description; Claude Code skips the agent")
        for key, allowed in AGENT_VALUES.items():
            if key in fm and str(fm[key]) not in allowed:
                self.finding(
                    path, "agent-frontmatter", f"{key} '{fm[key]}' is not one of {sorted(allowed)}"
                )
        if "model" in fm and not AGENT_MODEL.match(str(fm["model"])):
            self.finding(
                path,
                "agent-frontmatter",
                f"model '{fm['model']}' is not an alias (sonnet, opus, haiku, fable), "
                "a claude- model ID or inherit",
            )
        tools = self.tool_entries(path, fm, "tools", commas_only=True)
        self.tool_entries(path, fm, "disallowedTools", commas_only=True)
        if "tools" not in fm:
            self.lines.append(
                f"REVIEW\t{path}\tinherits-tools\tno tools field, so the agent inherits every "
                "tool; judge whether its job needs all of them"
            )
        else:
            names = {TOOL_ENTRY.match(t).group("tool") for t in tools if TOOL_ENTRY.match(t)}
            if names & {"Grep", "Glob"} and "Bash" not in names:
                self.lines.append(
                    f"REVIEW\t{path}\tsearch-tools\tlists Grep or Glob without Bash; both are "
                    "absent by default on macOS, so the agent may have no way to search"
                )
        skills = fm.get("skills")
        if isinstance(skills, str):
            skills = [s.strip() for s in skills.split(",") if s.strip()]
        for skill_ref in skills if isinstance(skills, list) else []:
            skill = str(skill_ref)
            if ":" in skill:
                continue  # a plugin skill, namespaced plugin:skill
            found = [
                os.path.join(r, "skills", skill, "SKILL.md")
                for r in dict.fromkeys([*self.claude_roots(), root])
                if os.path.isfile(os.path.join(r, "skills", skill, "SKILL.md"))
            ]
            if not found:
                self.finding(
                    path,
                    "skill-preload",
                    f"skills: '{skill}' is not a user or project skill; Claude Code skips it",
                )
            elif truthy((self.frontmatter(found[0]) or {}).get("disable-model-invocation")):
                self.finding(
                    path,
                    "skill-preload",
                    f"skills: '{skill}' sets disable-model-invocation, so it can't be preloaded",
                )

    def check_skill(self, path):
        lines = read_text(path).count("\n") + 1
        if lines > SKILL_MAX_LINES:
            self.lines.append(
                f"REVIEW\t{path}\tskill-length\t{lines} lines; the docs advise under "
                f"{SKILL_MAX_LINES}, with detail moved to reference files"
            )
        fm = self.frontmatter(path)
        if fm is False:
            return
        if fm is None:
            self.lines.append(
                f"REVIEW\t{path}\tskill-frontmatter\tno frontmatter, so Claude matches the "
                "skill on its first line"
            )
            return
        for key in sorted(set(fm) - SKILL_FIELDS):
            self.finding(
                path, "skill-frontmatter", f"unknown field '{key}'; Claude Code ignores it"
            )
        description = str(fm.get("description") or "").strip()
        if not description:
            self.finding(
                path,
                "skill-frontmatter",
                "no description, so Claude matches the skill on its first line",
            )
        listing = len(description) + len(str(fm.get("when_to_use") or ""))
        if listing > SKILL_LISTING_CHARS:
            self.finding(
                path,
                "skill-frontmatter",
                f"description and when_to_use are {listing} characters; the skill listing "
                f"truncates them at {SKILL_LISTING_CHARS}",
            )
        for key, allowed in SKILL_VALUES.items():
            if key in fm and str(fm[key]) not in allowed:
                self.finding(
                    path, "skill-frontmatter", f"{key} '{fm[key]}' is not one of {sorted(allowed)}"
                )
        if "agent" in fm and fm.get("context") != "fork":
            self.finding(
                path, "skill-frontmatter", "agent is set without context: fork, so it has no effect"
            )
        self.tool_entries(path, fm, "allowed-tools")
        self.tool_entries(path, fm, "disallowed-tools")

    def tool_entries(self, path, fm, key, commas_only=False):
        """Report each entry of a tools field that names no tool; return the entries."""
        value = fm.get(key)
        if value is None:
            return []
        entries = split_tools(value, commas_only)
        for entry in entries:
            m = TOOL_ENTRY.match(entry)
            tool = m.group("tool") if m else None
            if tool and (tool in TOOLS or tool.startswith("mcp__")):
                continue
            self.finding(path, "tool-name", f"{key}: '{entry}' is not a documented tool or rule")
        return entries

    def check_status_message(self, path, loc, event, matcher, handler):
        message = handler.get("statusMessage")
        if not isinstance(message, str) or not message.strip():
            return
        if event in EVERY_TURN_EVENTS:
            every = f"{event} event"
        elif event in TOOL_EVENTS:
            tools = [tool for tool in FREQUENT_TOOLS if matches(matcher, tool)]
            if not tools:
                return
            every = "/".join(tools) + " call"
        else:
            return
        self.finding(
            path,
            "noise",
            f"{loc}: statusMessage '{message}' shows on every {every}; "
            "remove it unless the hook runs long enough to need one",
        )

    def check_fail_open(self, path, loc, event, handler):
        if (
            event not in FAIL_OPEN_EVENTS
            or handler.get("async") is True
            or handler.get("onFailure") == "block"
        ):
            return
        self.finding(
            path,
            "fail-open",
            f'{loc}: a {event} command hook without "onFailure": "block" '
            "lets the action through when the hook errors or times out",
        )

    def command_line(self, handler, plugin_root):
        """The handler as one shell command line: `command` alone, or, in the exec form,
        `command` and its `args` quoted as separate words, with the variables Claude Code
        substitutes in `args` filled in."""
        args = handler.get("args")
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            return handler["command"]
        return shlex.join([handler["command"]] + [self.expand(a, plugin_root) or a for a in args])

    def expand(self, token, plugin_root):
        if token.startswith("~"):
            token = self.home + token[1:]
        values = {"HOME": self.home, "CLAUDE_PROJECT_DIR": self.target}
        if plugin_root:
            values["CLAUDE_PLUGIN_ROOT"] = plugin_root
        for name, value in values.items():
            token = token.replace("${" + name + "}", value).replace("$" + name, value)
        return None if "$" in token else token

    def check_syntax(self, script):
        if script in self.syntax_checked:
            return
        self.syntax_checked.add(script)
        if script.endswith(".py"):
            try:
                with open(script, encoding="utf-8") as fh:
                    compile(fh.read(), script, "exec", dont_inherit=True)
            except SyntaxError as exc:
                ver = ".".join(map(str, sys.version_info[:2]))
                self.finding(
                    script, "python-syntax", f"line {exc.lineno}: {exc.msg} (python {ver})"
                )
        elif script.endswith((".js", ".mjs", ".cjs")):
            if not shutil.which("node"):
                self.skipped(script, "node-syntax", "node not installed")
                return
            res = subprocess.run(["node", "--check", script], capture_output=True, text=True)
            if res.returncode != 0:
                errors = [line for line in res.stderr.splitlines() if "Error" in line]
                self.finding(
                    script,
                    "node-syntax",
                    errors[0].strip()[:200] if errors else first_line(res.stderr),
                )
        elif script.endswith((".ts", ".mts", ".cts")):
            if not shutil.which("node"):
                self.skipped(script, "typescript-syntax", "node not installed")
                return
            res = subprocess.run(
                ["node", "--no-warnings", "-e", TS_STRIP_CHECK, script],
                capture_output=True,
                text=True,
            )
            if res.returncode != 0:
                # strip mode rejects what node itself rejects: invalid syntax and non-erasable TypeScript
                self.finding(script, "typescript-syntax", first_line(res.stderr)[:200])
        elif script.endswith((".tsx", ".jsx")):
            self.skipped(
                script,
                "typescript-syntax",
                "JSX has no built-in checker; run the project's tsc or eslint",
            )
        elif script.endswith((".sh", ".bash")):
            if not shutil.which("shellcheck"):
                self.skipped(script, "shellcheck", "shellcheck not installed")
                return
            res = subprocess.run(
                ["shellcheck", "-f", "gcc", script], capture_output=True, text=True
            )
            if res.returncode != 0:
                issues = [line for line in res.stdout.splitlines() if line.strip()]
                detail = issues[0].split(":", 3)[-1].strip() if issues else first_line(res.stderr)
                self.finding(script, "shellcheck", f"{len(issues)} issue(s); first: {detail}")

    def check_matchers(self):
        if not self.matchers:
            return
        if not shutil.which("node"):
            for path, loc, _ in self.matchers:
                self.skipped(path, "matcher", f"{loc}: node not installed; regex not compiled")
            return
        res = subprocess.run(
            ["node", "-e", NODE_REGEX_CHECK],
            input=json.dumps([m[2] for m in self.matchers]),
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"node regex check failed: {res.stderr.strip()}")
        for (path, loc, pattern), error in zip(self.matchers, json.loads(res.stdout)):
            if error:
                self.finding(path, "matcher", f"{loc}: '{pattern}' is not a valid regex: {error}")

    def check_permissions(self, path, permissions):
        if not isinstance(permissions, dict):
            self.finding(path, "permission", "permissions is not an object")
            return
        for key in ("allow", "ask", "deny"):
            rules = permissions.get(key)
            if rules is None:
                continue
            if not isinstance(rules, list):
                self.finding(path, "permission", f"permissions.{key} is not a list")
                continue
            for rule in rules:
                m = PERMISSION_RULE.match(rule) if isinstance(rule, str) else None
                if (
                    not m
                    or (m.group(1) is not None and not m.group("spec").strip())
                    or (m.group("spec") or "").count("(") != (m.group("spec") or "").count(")")
                ):
                    self.finding(
                        path, "permission", f"permissions.{key}: malformed rule {json.dumps(rule)}"
                    )

    # Dynamic run

    def payloads(self, event, matcher):
        """Return (label, payload) pairs for one hook, and the sample files given outside the target."""
        if event not in TOOL_EVENTS:
            data = self.base_payload(event)
            if event == "UserPromptSubmit":
                data["prompt"] = "sample prompt from automation-check"
            elif event == "SessionStart":
                data["source"] = sample_name(
                    matcher, ["startup", "resume", "clear", "compact"], "startup"
                )
            elif event in ("Stop", "SubagentStop"):
                data.update(stop_hook_active=False, last_assistant_message="")
            elif event == "Notification":
                data.update(message="sample notification", notification_type="idle_prompt")
            return [("sample", data)]

        def tool_payload(tool, tool_input):
            return self.tool_payload(event, tool, tool_input)

        out = []
        if matches(matcher, "Bash"):
            out += [
                (
                    label,
                    tool_payload(
                        "Bash", {"command": command, "description": "automation-check sample"}
                    ),
                )
                for label, command in SAMPLE_COMMANDS
            ]
        file_tool = next(
            (tool for tool in ("Edit", "Write", "Read") if matches(matcher, tool)), None
        )
        if file_tool:
            if self.sandbox:
                inside = sorted(self.sample_project_files().items())
            else:
                inside = [("", os.path.join(self.target, "automation-check-sample.txt"))]
            for ext, path in inside:
                out.append(
                    (
                        f"project file{' ' + ext if ext else ''}",
                        tool_payload(file_tool, file_input(file_tool, path)),
                    )
                )
            for ext in SAMPLE_CONTENT:
                path = os.path.join(self.outside, "sample" + ext)
                out.append(
                    (f"outside file {ext}", tool_payload(file_tool, file_input(file_tool, path)))
                )
        if not out:
            tool = sample_name(matcher, ["Bash", "Edit", "Write", "Read"], "Bash")
            out.append(("sample", tool_payload(tool, {})))
        return out

    def base_payload(self, event):
        return {
            "session_id": "automation-check",
            "transcript_path": "",
            "cwd": self.target,
            "permission_mode": "default",
            "hook_event_name": event,
        }

    def tool_payload(self, event, tool, tool_input):
        data = dict(
            self.base_payload(event),
            tool_name=tool,
            tool_input=tool_input,
            tool_use_id="toolu_sample",
        )
        if event == "PostToolUse":
            data["tool_response"] = {}
        if event == "PostToolUseFailure":
            data["error"] = "sample error"
        return data

    def session_payloads(self, event, matcher):
        """(label, payload) for each distinct tool call in the target's recent session logs that reaches this hook."""
        if event not in DECISION_EVENTS:
            return []
        if self.session_calls is None:
            self.session_calls = []
            folder = os.path.join(
                self.home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", self.target)
            )
            logs = sorted(
                glob.glob(os.path.join(folder, "*.jsonl")), key=os.path.getmtime, reverse=True
            )
            seen = set()
            for log in logs[:SESSION_LOGS]:
                with open(log, encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        try:
                            entry = json.loads(line)
                        except ValueError:
                            continue
                        message = entry.get("message") if isinstance(entry, dict) else None
                        content = message.get("content") if isinstance(message, dict) else None
                        for block in content if isinstance(content, list) else []:
                            if not (
                                isinstance(block, dict)
                                and block.get("type") == "tool_use"
                                and isinstance(block.get("input"), dict)
                            ):
                                continue
                            key = json.dumps([block.get("name"), block["input"]], sort_keys=True)
                            if key not in seen:
                                seen.add(key)
                                self.session_calls.append(
                                    (str(block.get("name") or ""), block["input"])
                                )
        out = []
        for tool, tool_input in self.session_calls:
            if matches(matcher, tool):
                shown = (
                    tool_input.get("command")
                    or tool_input.get("file_path")
                    or json.dumps(tool_input)
                )
                out.append(
                    (
                        f"session {tool}: {first_line(str(shown))[:80]}",
                        self.tool_payload(event, tool, tool_input),
                    )
                )
        return out

    def file_payloads(self, event, matcher):
        """(label, payload) for each line of the --payloads file that fits this hook's event and matcher."""
        if not self.payload_file:
            return []
        if self.file_lines is None:
            self.file_lines = []
            with open(self.payload_file, encoding="utf-8") as fh:
                for number, line in enumerate(fh, 1):
                    if line.strip():
                        data = json.loads(line)
                        if not isinstance(data, dict):
                            raise ValueError(
                                f"{self.payload_file} line {number} is not a JSON object"
                            )
                        self.file_lines.append((number, data))
        out = []
        for number, data in self.file_lines:
            if data.get("hook_event_name", event) != event:
                continue
            if event in TOOL_EVENTS and not matches(matcher, str(data.get("tool_name", ""))):
                continue
            base = (
                self.tool_payload(event, data.get("tool_name", ""), {})
                if event in TOOL_EVENTS
                else self.base_payload(event)
            )
            out.append((f"payloads line {number}", dict(base, **data)))
        return out

    def sample_project_files(self):
        """One existing file per sample extension: from the target's .claude folder, else its top level."""
        if self.project_files is None:
            found = {}
            claude = os.path.join(self.target, ".claude")
            for dirpath, dirnames, filenames in os.walk(claude):
                dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
                for name in sorted(filenames):
                    found.setdefault(os.path.splitext(name)[1], os.path.join(dirpath, name))
            for name in sorted(os.listdir(self.target)):
                path = os.path.join(self.target, name)
                if os.path.isfile(path):
                    found.setdefault(os.path.splitext(name)[1], path)
            self.project_files = {ext: found[ext] for ext in SAMPLE_CONTENT if ext in found}
        return self.project_files

    def run_hook(self, path, loc, event, matcher, handler, plugin_root):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.target)
        if plugin_root:
            env["CLAUDE_PLUGIN_ROOT"] = plugin_root
        timeout = (
            handler.get("timeout")
            if isinstance(handler.get("timeout"), (int, float))
            else RUN_TIMEOUT_DEFAULT
        )
        argv = ["bash", "-c", self.command_line(handler, plugin_root)]
        if self.sandbox:
            argv = ["sandbox-exec", "-p", self.sandbox, *argv]
        project_scope = is_within(path, self.target) and not is_within(
            path, os.path.join(self.home, ".claude")
        )
        self.hooks_run += 1
        results = self.payloads(event, matcher)
        silent = refused = 0
        reported = set()
        outside_acts = []

        def report(check, message):
            if message not in reported:
                reported.add(message)
                self.finding(path, check, message)

        for label, data in results:
            sample = data.get("tool_input", {}).get("file_path", "")
            outside = sample.startswith(self.outside + os.sep)
            if outside:
                with open(sample, "w", encoding="utf-8") as fh:
                    fh.write(SAMPLE_CONTENT[os.path.splitext(sample)[1]])
            try:
                res = subprocess.run(
                    argv,
                    input=json.dumps(data),
                    capture_output=True,
                    text=True,
                    cwd=self.target,
                    env=env,
                    timeout=timeout,
                )
            except subprocess.TimeoutExpired:
                report(
                    "run",
                    f"{loc}: timed out after {timeout}s on a sample {event} payload ({label})",
                )
                continue
            out = res.stdout.strip()
            if not out:
                kind = "empty"
            else:
                try:
                    json.loads(out)
                    kind = "json"
                except ValueError:
                    kind = "text"
            if self.sandbox and WRITE_REFUSED in res.stderr.lower():
                self.skipped(
                    path,
                    "run",
                    f"{loc} ({event}, {label}): tried to write inside the target or "
                    "~/.claude, which --run refuses, so this payload was not fully exercised",
                )
                refused += 1
                continue
            decision = decision_text(out) if kind == "json" else ""
            if res.returncode == 0 and (kind == "empty" or out == "{}"):
                silent += 1
            else:
                self.lines.append(
                    f"RAN\t{path}\trun\t{loc} ({event}, {label}): exit {res.returncode}, "
                    f"stdout {kind}{', ' + decision if decision else ''}, "
                    f"stderr {first_line(res.stderr) or 'empty'}"
                )
            if outside and project_scope:
                with open(sample, encoding="utf-8") as fh:
                    changed = fh.read() != SAMPLE_CONTENT[os.path.splitext(sample)[1]]
                ext = os.path.splitext(sample)[1]
                if changed:
                    outside_acts.append(f"{ext}: changed the file")
                elif event == "PostToolUse" and res.returncode == 2:
                    outside_acts.append(f"{ext}: exit 2, {first_line(res.stderr) or 'no stderr'}")
            if res.returncode == 2 and not res.stderr.strip():
                report("run", f"{loc}: blocked (exit 2) without a reason on stderr")
            elif res.returncode not in (0, 2):
                report(
                    "run",
                    f"{loc}: exit {res.returncode} (non-blocking error): {first_line(res.stderr) or 'no stderr'}",
                )
            elif res.returncode == 0 and kind == "text" and event not in TEXT_STDOUT_EVENTS:
                report("run", f"{loc}: stdout is not JSON: {first_line(out)}")
        if outside_acts:
            self.finding(
                path,
                "scope",
                f"{loc}: a project hook acts on files outside its project "
                f"({'; '.join(outside_acts)})",
            )
        self.lines.append(
            f"RAN\t{path}\trun\t{loc} ({event}): {len(results)} payload(s), {silent} silent pass(es)"
            + (f", {refused} refused write(s)" if refused else "")
        )

    # Comparison

    def compare_hooks(self):
        """Run each hook whose command runs NEW, as registered and with OLD in NEW's place, on the same payloads."""
        old, new = self.compare
        hooks_found = 0
        for path, kind, plugin_root in self.sources():
            hooks = self.frontmatter_hooks(path) if kind == "frontmatter" else self.load_json(path)
            if kind != "frontmatter":
                hooks = hooks.get("hooks") if isinstance(hooks, dict) else None
            for event, groups in (hooks or {}).items() if isinstance(hooks, dict) else ():
                for gi, group in enumerate(groups if isinstance(groups, list) else []):
                    if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                        continue
                    matcher = (
                        group.get("matcher") if isinstance(group.get("matcher"), str) else None
                    )
                    for hi, handler in enumerate(group["hooks"]):
                        if (
                            not isinstance(handler, dict)
                            or handler.get("type") != "command"
                            or not isinstance(handler.get("command"), str)
                        ):
                            continue
                        commands = self.swap(
                            self.command_line(handler, plugin_root), plugin_root, new, old
                        )
                        if commands:
                            hooks_found += 1
                            self.compare_hook(
                                path,
                                f"hooks.{event}[{gi}].hooks[{hi}]",
                                event,
                                matcher,
                                handler,
                                plugin_root,
                                commands,
                            )
        if not hooks_found:
            raise ValueError(f"no registered hook runs {new}")
        self.hooks_run = hooks_found

    def swap(self, command, plugin_root, new, old):
        """(command as registered, command with OLD in NEW's place), or None when the command doesn't run NEW."""
        try:
            tokens = shlex.split(command)
        except ValueError:
            return None
        expanded = [self.expand(token, plugin_root) or token for token in tokens]
        runs_new = [os.path.isfile(token) and os.path.realpath(token) == new for token in expanded]
        if not any(runs_new):
            return None
        return shlex.join(expanded), shlex.join(
            old if hit else token for token, hit in zip(expanded, runs_new)
        )

    def compare_hook(self, path, loc, event, matcher, handler, plugin_root, commands):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.target)
        if plugin_root:
            env["CLAUDE_PLUGIN_ROOT"] = plugin_root
        timeout = (
            handler.get("timeout")
            if isinstance(handler.get("timeout"), (int, float))
            else RUN_TIMEOUT_DEFAULT
        )
        results = (
            self.payloads(event, matcher)
            + self.session_payloads(event, matcher)
            + self.file_payloads(event, matcher)
        )
        changed = 0
        for label, data in results:
            new, old = (self.outcome(command, data, env, timeout) for command in commands)
            if new is None or old is None:
                self.skipped(
                    path,
                    "compare",
                    f"{loc} ({event}, {label}): tried to write inside the target or "
                    "~/.claude, which --compare refuses, so this payload was not compared",
                )
                continue
            self.compared += 1
            if new == old:
                continue
            changed += 1
            if new[0] == old[0]:
                result = f"both {new[0]}, reason differs: old {short(old[1])} → new {short(new[1])}"
            else:
                result = (
                    f"old {old[0]}{' (' + short(old[1]) + ')' if old[1] else ''} → "
                    f"new {new[0]}{' (' + short(new[1]) + ')' if new[1] else ''}"
                )
            self.lines.append(f"CHANGED\t{path}\tcompare\t{loc} ({event}, {label}): {result}")
        self.changed += changed
        self.lines.append(
            f"RAN\t{path}\tcompare\t{loc} ({event}): {len(results)} payload(s), {changed} changed"
        )

    def outcome(self, command, data, env, timeout):
        """(exit code and decision, reason) of one hook run, or None when the sandbox refused a write."""
        sample = (
            data.get("tool_input", {}).get("file_path", "")
            if isinstance(data.get("tool_input"), dict)
            else ""
        )
        if self.outside and isinstance(sample, str) and sample.startswith(self.outside + os.sep):
            with open(sample, "w", encoding="utf-8") as fh:
                fh.write(SAMPLE_CONTENT[os.path.splitext(sample)[1]])
        argv = ["bash", "-c", command]
        if self.sandbox:
            argv = ["sandbox-exec", "-p", self.sandbox, *argv]
        try:
            res = subprocess.run(
                argv,
                input=json.dumps(data),
                capture_output=True,
                text=True,
                cwd=self.target,
                env=env,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return f"timed out after {timeout}s", ""
        if self.sandbox and WRITE_REFUSED in res.stderr.lower():
            return None
        out = res.stdout.strip()
        if res.returncode == 2:
            return "exit 2, block", first_line(res.stderr)
        try:
            decision, reason = decision_parts(out) if out else ("", "")
        except ValueError:
            return f"exit {res.returncode}, text stdout", first_line(out)
        return f"exit {res.returncode}, {decision or 'pass'}", reason


def matches(matcher, name):
    if not matcher or matcher == "*":
        return True
    if EXACT_MATCHER.match(matcher):
        return name in {part.strip() for part in re.split(r"[|,]", matcher)}
    try:
        return re.search(matcher, name) is not None
    except re.error:
        return False


def sample_name(matcher, candidates, default):
    if not matcher or matcher == "*":
        return default
    if EXACT_MATCHER.match(matcher):
        return re.split(r"[|,]", matcher)[0].strip() or default
    return next((name for name in candidates if matches(matcher, name)), default)


def file_input(tool, path):
    if tool == "Edit":
        return {"file_path": path, "old_string": "a", "new_string": "b"}
    if tool == "Write":
        return {"file_path": path, "content": ""}
    return {"file_path": path}


def is_within(path, folder):
    """True when path is inside folder, as written or resolved, so a symlinked file inside counts."""
    return os.path.abspath(path).startswith(os.path.abspath(folder) + os.sep) or os.path.realpath(
        path
    ).startswith(os.path.realpath(folder) + os.sep)


def decision_parts(out):
    """The decision a JSON hook output asks for and its reason, or ("", "")."""
    data = json.loads(out)
    if not isinstance(data, dict):
        return "", ""
    spec = (
        data.get("hookSpecificOutput") if isinstance(data.get("hookSpecificOutput"), dict) else {}
    )
    decision = spec.get("permissionDecision") or data.get("decision")
    if not decision:
        return "", ""
    return str(decision), str(spec.get("permissionDecisionReason") or data.get("reason") or "")


def decision_text(out):
    """The decision and reason a JSON hook output asks for, as the person would read it."""
    decision, reason = decision_parts(out)
    return f"{decision}: {short(reason, 300)}" if decision else ""


def short(text, length=200):
    return text.replace("\n", " ⏎ ").replace("\t", " ")[:length]


def head(path, lines=15):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return "".join(fh.readline() for _ in range(lines))


def split_tools(value, commas_only=False):
    """Entries of a tools field: a YAML list, or a string split on commas (and, for skill
    fields, spaces) outside parentheses, so `Bash(git log *)` stays one entry."""
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    entries, current, depth = [], "", 0
    for ch in str(value):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(depth - 1, 0)
        if depth == 0 and (ch == "," or (ch.isspace() and not commas_only)):
            entries.append(current)
            current = ""
        else:
            current += ch
    entries.append(current)
    return [e.strip() for e in entries if e.strip()]


def truthy(value):
    return str(value).strip().lower() in ("true", "yes", "on", "1")


def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def skill_dir(path):
    parts = os.path.normpath(path).split(os.sep)
    if "skills" in parts:
        i = len(parts) - 1 - parts[::-1].index("skills")
        if i + 1 < len(parts) - 1:
            return os.sep.join(parts[: i + 2])
    return None


def first_line(text):
    for raw in (text or "").splitlines():
        line = raw.strip()
        if line:
            return line[:200]
    return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "target", nargs="?", default=os.getcwd(), help="project directory (default: cwd)"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--run", action="store_true", help="also execute each command hook on sample payloads"
    )
    mode.add_argument(
        "--compare",
        nargs=2,
        metavar=("OLD", "NEW"),
        help="run each hook that runs script NEW, and again with OLD in its place; report differences",
    )
    parser.add_argument(
        "--payloads",
        metavar="FILE",
        help="with --compare: extra payloads, one JSON object per line",
    )
    args = parser.parse_args()
    if args.payloads and not args.compare:
        parser.error("--payloads needs --compare")
    target = os.path.abspath(os.path.expanduser(args.target))
    if not os.path.isdir(target):
        print(f"check_automation: target is not a directory: {target}", file=sys.stderr)
        return 2
    compare = None
    if args.compare:
        compare = tuple(os.path.realpath(os.path.expanduser(p)) for p in args.compare)
        missing = [
            p
            for p in compare + ((args.payloads,) if args.payloads else ())
            if not os.path.isfile(p)
        ]
        if missing:
            print(f"check_automation: not a file: {missing[0]}", file=sys.stderr)
            return 2
    audit = Audit(target, os.path.expanduser("~"), args.run, compare, args.payloads)
    try:
        audit.audit()
    except Exception as exc:
        print(f"check_automation: failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    for line in audit.lines:
        print(line)
    skipped = sum(1 for line in audit.lines if line.startswith("SKIPPED"))
    review = sum(1 for line in audit.lines if line.startswith("REVIEW"))
    if compare:
        print(
            f"summary: {audit.hooks_run} hook(s) compared, {audit.compared} payload(s) compared, "
            f"{audit.changed} changed, {audit.findings} finding(s), {skipped} skipped"
        )
        return 1 if audit.findings or audit.changed else 0
    summary = (
        f"summary: {audit.findings} finding(s), {skipped} skipped check(s), {review} to review, "
        f"{audit.files} file(s) scanned"
    )
    if args.run:
        summary += f", {audit.hooks_run} hook(s) run"
    print(summary)
    return 1 if audit.findings else 0


if __name__ == "__main__":
    sys.exit(main())
