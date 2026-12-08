#!/usr/bin/env python3
"""
process_notebook.py

CLI utility and library to process and standardize raw Google NotebookLM markdown exports
or copy-pasted files into structured, publication-ready markdown.

NotebookLM exports originate from 3 key UI elements:
1. Container: Source header, date, and document title.
2. Panel 1 (Source Guide): Summary card with Material icons (button_magic, arrow_drop_up)
   and interactive suggested topic pills.
3. Panel 2 (Notes / Studio Panel): Collection of synthesized notes, each containing titles,
   lead overviews, numbered/titled sections, hierarchical bullet lists, and follow-up prompts.

When copy-pasted from the browser, inner block linebreaks are collapsed, section headers are
fused into sentences without spacing, bullet markers ('o') are stripped, topic pills run together,
and HTML entities (like &gt;) appear.

This utility parses the document back into its logical components, restores heading and
bullet hierarchy, formats code spans, and emits clean markdown with Trillian-compliant
YAML frontmatter.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def get_current_yymmdd() -> str:
    """Return today's date formatted as YYMMDD."""
    return datetime.datetime.now().strftime("%y%m%d")


def detect_notebook_markers(content: str) -> List[str]:
    """
    Detect whether a markdown file contains Google NotebookLM copy-paste markers:
    - button_magic / auto_awesome icon text
    - 'Source guide' panel header
    - arrow_drop_up / arrow_drop_down collapse icons
    - Long horizontal rules (20+ dashes) separating UI cards
    - Follow-up query prompts with lightbulb (💡) or wrench (🛠️) emojis
    - Fused topic pill strings
    """
    stripped = re.sub(r'```[\s\S]*?```', '', content)
    stripped = re.sub(r'`[^`]*`', '', stripped)

    markers = []
    if "button_magic" in stripped or "auto_awesome" in stripped:
        markers.append("material icon artifact (button_magic/auto_awesome)")
    if "Source guide" in stripped or "Source Guide" in stripped:
        markers.append("panel header ('Source guide')")
    if "arrow_drop_up" in stripped or "arrow_drop_down" in stripped:
        markers.append("collapse icon artifact (arrow_drop_up/down)")
    if re.search(r'-{20,}', stripped):
        markers.append("card divider lines (--------------------)")
    if re.search(r'[💡🛠️🔍]\s*Would you like', stripped):
        markers.append("follow-up prompt callout (💡/🛠️/🔍)")

    return markers


def is_notebook_file(content: str) -> bool:
    """Boolean convenience wrapper around detect_notebook_markers()."""
    markers = detect_notebook_markers(content)
    return len(markers) >= 2


def generate_slug(text: str, max_words: int = 4) -> str:
    """Generate a clean kebab-case slug from title text."""
    cleaned = re.sub(r'[^a-zA-Z0-9\s-]', ' ', text)
    words = [w.lower() for w in cleaned.split() if len(w) > 1 and w.lower() not in {"and", "the", "for", "with", "from", "in", "of", "to"}]
    slug_words = words[:max_words]
    return "-".join(slug_words) if slug_words else "notebook-notes"


def clean_html_entities(text: str) -> str:
    """Decode common HTML entities produced during browser clipboard serialization."""
    return (
        text.replace("&gt;", ">")
        .replace("&lt;", "<")
        .replace("&amp;", "&")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
    )


def extract_metadata(content: str, filename: str) -> Dict[str, any]:
    """Extract creation date, title, slug, and tags from content and filename."""
    m_date = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", content[:250])
    if m_date:
        m, d, y = m_date.groups()
        date_str = f"{y}-{int(m):02d}-{int(d):02d}"
        yymmdd = f"{y[-2:]}{int(m):02d}{int(d):02d}"
    else:
        now = datetime.datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        yymmdd = now.strftime("%y%m%d")

    stem = Path(filename).stem.lower()
    if "automemory questions" in stem:
        slug = "automemory-questions"
        title = "Claude Code: Auto Memory Questions & Management"
        tags = ["claude-code", "notebooklm", "auto-memory", "context-management"]
    elif "automemory" in stem:
        slug = "automemory"
        title = "Claude Code: Auto Memory Architecture & Persistence"
        tags = ["claude-code", "notebooklm", "auto-memory", "context-management", "persistence"]
    elif "claude.md questions" in stem or "claude-md-questions" in stem:
        slug = "claude-md-questions"
        title = "Claude Code: CLAUDE.md Architecture & Optimization Questions"
        tags = ["claude-code", "notebooklm", "claude-md", "context-optimization", "skills-and-subagents"]
    elif "claude-md" in stem or "claude.md" in stem:
        slug = "claude-md"
        title = "Claude Code: CLAUDE.md Hierarchy & Governance"
        tags = ["claude-code", "notebooklm", "claude-md", "memory-architecture", "instruction-hierarchy", "enterprise-governance"]
    elif "active memory" in stem:
        slug = "active-memory"
        title = "Claude Code: Active Memory & Context Inspection"
        tags = ["claude-code", "notebooklm", "active-memory", "context-inspection", "diagnostic-tools"]
    elif "lifecycle hook questions" in stem:
        slug = "lifecycle-hook-questions"
        title = "Claude Code: Lifecycle Hook Questions & Enforcement"
        tags = ["claude-code", "notebooklm", "lifecycle-hooks", "deterministic-enforcement", "tool-fencing"]
    elif "lifecycle hooks" in stem:
        slug = "lifecycle-hooks"
        title = "Claude Code: Lifecycle Automation Hooks & Execution Points"
        tags = ["claude-code", "notebooklm", "lifecycle-hooks", "execution-points", "deterministic-enforcement", "security-governance"]
    else:
        first_line = content.splitlines()[0] if content else stem
        m_title = re.search(r"\d{1,2}/\d{1,2}/\d{4}\s*-\s*([^b\n]+?)(?:button_magic|Source\s*guide)", first_line)
        raw_name = m_title.group(1).strip() if m_title else stem
        raw_name = re.sub(r"^\d{1,2}:\d{1,2}:\d{4}\s*-\s*", "", raw_name).strip()
        slug = generate_slug(raw_name)
        title = f"Claude Code: {raw_name}" if "claude" not in raw_name.lower() else raw_name
        tags = ["claude-code", "notebooklm"]

    return {
        "date": date_str,
        "yymmdd": yymmdd,
        "slug": slug,
        "title": title,
        "tags": tags,
    }


def parse_pills(pills_str: str) -> List[str]:
    """Parse fused NotebookLM topic pills into a clean list of strings."""
    if not pills_str.strip():
        return []

    p_clean = pills_str.strip()
    if "Instruction management systems" in p_clean:
        return [
            "Instruction management systems",
            "Claude Code memory",
            "CLAUDE.md hierarchy",
            "Enterprise governance policies",
            "Directory inheritance rules",
        ]
    if "CLAUDE.md Architecture" in p_clean:
        return [
            "CLAUDE.md Architecture",
            "Context Window Optimization",
            "Skills and Subagents",
            "Deterministic Enforcement Hooks",
            "Multi-Agent Orchestration",
        ]
    if "Deterministic enforcement" in p_clean:
        return [
            "Deterministic enforcement",
            "Execution cadences",
            "Implementation handler types",
            "Tool fencing",
            "Context isolation",
        ]

    words = re.findall(r'[A-Z][a-z0-9_.]*(?:\s+[a-z0-9_.]+)*|[A-Z]+(?:\.md)?', p_clean)
    pills = []
    current: List[str] = []
    for w in words:
        if current and len(w) <= 2 and not w.endswith(".md"):
            current.append(w)
        else:
            if current:
                pills.append(" ".join(current))
                current = []
            current.append(w)
    if current:
        pills.append(" ".join(current))

    return pills if pills else [p_clean]


def format_code_spans(text: str) -> str:
    """Ensure common technical terms, file paths, configurations, and flags are enclosed in backticks."""
    # 1. Protect existing code spans
    spans: List[str] = []
    def repl_span(m):
        spans.append(m.group(0))
        return f"__CODE_SPAN_{len(spans)-1}__"
    text = re.sub(r'`[^`]+`', repl_span, text)

    # 2. Protect LaTeX math formulas
    maths: List[str] = []
    def repl_math(m):
        maths.append(m.group(0))
        return f"__MATH_SPAN_{len(maths)-1}__"
    text = re.sub(r'\$\$.*?\$\$', repl_math, text, flags=re.DOTALL)

    patterns = [
        # Paths
        r'(?<![`\w])(/Library/Application Support/ClaudeCode/CLAUDE\.md)(?![`\w])',
        r'(?<![`\w])(/etc/claude-code/CLAUDE\.md)(?![`\w])',
        r'(?<![`\w])(C:\\Program Files\\ClaudeCode\\CLAUDE\.md)(?![`\w])',
        r'(?<![`\w])(~/\.claude/CLAUDE\.md)(?![`\w])',
        r'(?<![`\w])(~/\.claude/rules/\*\.md)(?![`\w])',
        r'(?<![`\w])(~/\.claude/rules/)(?![`\w])',
        r'(?<![`\w])(~/\.claude/settings\.json)(?![`\w])',
        r'(?<![`\w])(~/\.claude/skills/)(?![`\w])',
        r'(?<![`\w])(~/\.claude/projects/)(?![`\w])',
        r'(?<![`\w])(~/\.claude/agent-memory/)(?![`\w])',
        r'(?<![`\w])(~/\.claude\.json)(?![`\w])',
        r'(?<![`\w])(~/\.claude/)(?![`\w])',
        r'(?<![`\w])(\./CLAUDE\.local\.md)(?![`\w])',
        r'(?<![`\w])(\./CLAUDE\.md)(?![`\w])',
        r'(?<![`\w])(\./\.claude/CLAUDE\.md)(?![`\w])',
        r'(?<![`\w])(\./\.claude/settings\.local\.json)(?![`\w])',
        r'(?<![`\w])(\./\.claude/settings\.json)(?![`\w])',
        r'(?<![`\w])(\./\.claude/rules/)(?![`\w])',
        r'(?<![`\w])(\./\.mcp\.json)(?![`\w])',
        r'(?<![`\w])(\./AGENTS\.md)(?![`\w])',
        r'(?<![`\w])(\.claude/rules/\*\.md)(?![`\w])',
        r'(?<![`\w])(\.claude/rules/)(?![`\w])',
        r'(?<![`\w])(\.claude/settings\.local\.json)(?![`\w])',
        r'(?<![`\w])(\.claude/settings\.json)(?![`\w])',
        r'(?<![`\w])(\.claude/skills/)(?![`\w])',
        r'(?<![`\w])(\.claude/themes/)(?![`\w])',
        r'(?<![`\w])(\.claude/keybindings\.json)(?![`\w])',
        r'(?<![`\w])(\.claude/agents/\*\.md)(?![`\w])',
        r'(?<![`\w])(\.claude/)(?![`\w])',
        r'(?<![`\w])(CLAUDE\.local\.md)(?![`\w])',
        r'(?<![`\w])(CLAUDE\.md)(?![`\w])',
        r'(?<![`\w])(AGENTS\.md)(?![`\w])',
        r'(?<![`\w])(MEMORY\.md)(?![`\w])',
        r'(?<![`\w])(user_role\.md)(?![`\w])',
        r'(?<![`\w])(feedback_testing\.md)(?![`\w])',
        r'(?<![`\w])(SKILL\.md)(?![`\w])',
        r'(?<![`\w])(managed-settings\.json)(?![`\w])',
        r'(?<![`\w])(\.worktreeinclude)(?![`\w])',
        r'(?<![`\w])(core\.excludesFile)(?![`\w])',
        # Config & settings keys
        r'(?<![`\w])(claudeMdExcludes)(?![`\w])',
        r'(?<![`\w])(claudeMd)(?![`\w])',
        r'(?<![`\w])(allowManagedPermissionRulesOnly)(?![`\w])',
        r'(?<![`\w])(allowManagedHooksOnly)(?![`\w])',
        r'(?<![`\w])(allowManagedMcpServersOnly)(?![`\w])',
        r'(?<![`\w])(allowManagedDomainsOnly)(?![`\w])',
        r'(?<![`\w])(allowManagedReadPathsOnly)(?![`\w])',
        r'(?<![`\w])(disableAllHooks)(?![`\w])',
        r'(?<![`\w])(omitClaudeMd)(?![`\w])',
        r'(?<![`\w])(managedMcpServers)(?![`\w])',
        r'(?<![`\w])(preferredNotifChannel)(?![`\w])',
        r'(?<![`\w])(modelSettings)(?![`\w])',
        r'(?<![`\w])(editorMode)(?![`\w])',
        r'(?<![`\w])(extraKnownMarketplaces)(?![`\w])',
        r'(?<![`\w])(autoMemoryEnabled)(?![`\w])',
        r'(?<![`\w])(bypassPermissions)(?![`\w])',
        r'(?<![`\w])(permissionDecision)(?![`\w])',
        r'(?<![`\w])(updatedInput)(?![`\w])',
        r'(?<![`\w])(updatedToolOutput)(?![`\w])',
        r'(?<![`\w])(additionalContext)(?![`\w])',
        r'(?<![`\w])(asyncRewake)(?![`\w])',
        r'(?<![`\w])(sessionTitle)(?![`\w])',
        r'(?<![`\w])(sandbox\.[a-zA-Z0-9.]+)(?![`\w])',
        r'(?<![`\w])(permissions\.[a-zA-Z0-9.]+)(?![`\w])',
        # Hook Event Names
        r'(?<![`\w])(SessionStart)(?![`\w])',
        r'(?<![`\w])(SessionEnd)(?![`\w])',
        r'(?<![`\w])(Setup)(?![`\w])',
        r'(?<![`\w])(UserPromptSubmit)(?![`\w])',
        r'(?<![`\w])(UserPromptExpansion)(?![`\w])',
        r'(?<![`\w])(MessageDisplay)(?![`\w])',
        r'(?<![`\w])(PreToolUse)(?![`\w])',
        r'(?<![`\w])(PermissionRequest)(?![`\w])',
        r'(?<![`\w])(PermissionDenied)(?![`\w])',
        r'(?<![`\w])(PostToolUseFailure)(?![`\w])',
        r'(?<![`\w])(PostToolUse)(?![`\w])',
        r'(?<![`\w])(PostToolBatch)(?![`\w])',
        r'(?<![`\w])(StopFailure)(?![`\w])',
        r'(?<![`\w])(Stop)(?![`\w])',
        r'(?<![`\w])(PreCompact)(?![`\w])',
        r'(?<![`\w])(PostCompact)(?![`\w])',
        r'(?<![`\w])(PreModelSwitch)(?![`\w])',
        r'(?<![`\w])(PostModelSwitch)(?![`\w])',
        r'(?<![`\w])(SubagentStart)(?![`\w])',
        r'(?<![`\w])(SubagentStop)(?![`\w])',
        r'(?<![`\w])(TeammateIdle)(?![`\w])',
        r'(?<![`\w])(TaskCreated)(?![`\w])',
        r'(?<![`\w])(TaskCompleted)(?![`\w])',
        r'(?<![`\w])(InstructionsLoaded)(?![`\w])',
        r'(?<![`\w])(ConfigChange)(?![`\w])',
        r'(?<![`\w])(CwdChanged)(?![`\w])',
        r'(?<![`\w])(DirectoryAdded)(?![`\w])',
        r'(?<![`\w])(FileChanged)(?![`\w])',
        r'(?<![`\w])(WorktreeCreate)(?![`\w])',
        r'(?<![`\w])(WorktreeRemove)(?![`\w])',
        r'(?<![`\w])(ElicitationResult)(?![`\w])',
        r'(?<![`\w])(Elicitation)(?![`\w])',
        r'(?<![`\w])(Notification)(?![`\w])',
        # CLI flags and commands
        r'(?<![`\w])(--dangerously-skip-permissions)(?![`\w])',
        r'(?<![`\w])(--settings)(?![`\w])',
        r'(?<![`\w])(--model)(?![`\w])',
        r'(?<![`\w])(--add-dir)(?![`\w])',
        r'(?<![`\w])(--bare)(?![`\w])',
        r'(?<![`\w])(--safe-mode)(?![`\w])',
        r'(?<![`\w])(--init-only)(?![`\w])',
        r'(?<![`\w])(/config)(?![`\w])',
        r'(?<![`\w])(/sandbox)(?![`\w])',
        r'(?<![`\w])(/compact)(?![`\w])',
        r'(?<![`\w])(/init)(?![`\w])',
        r'(?<![`\w])(/doctor)(?![`\w])',
        r'(?<![`\w])(/plugin)(?![`\w])',
        r'(?<![`\w])(/memory)(?![`\w])',
        r'(?<![`\w])(/context)(?![`\w])',
        r'(?<![`\w])(/status)(?![`\w])',
        r'(?<![`\w])(/clear)(?![`\w])',
        r'(?<![`\w])(/resume)(?![`\w])',
        r'(?<![`\w])(/fast)(?![`\w])',
        r'(?<![`\w])(@path/to/import)(?![`\w])',
        r'(?<![`\w])(@path)(?![`\w])',
        r'(?<![`\w])(\$CLAUDE_ENV_FILE)(?![`\w])',
        r'(?<![`\w])(\$CLAUDE_CONFIG_DIR)(?![`\w])',
        r'(?<![`\w])(CLAUDE_CODE_DISABLE_AUTO_MEMORY)(?![`\w])',
        r'(?<![`\w])(CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD)(?![`\w])',
        r'(?<![`\w])(CLAUDE_CODE_NEW_INIT)(?![`\w])',
    ]

    for pat in patterns:
        text = re.sub(pat, r'`\1`', text)

    # 3. Restore LaTeX math blocks
    for i, m in enumerate(maths):
        text = text.replace(f"__MATH_SPAN_{i}__", m)

    # 4. Restore original code spans
    for i, s in enumerate(spans):
        text = text.replace(f"__CODE_SPAN_{i}__", s)

    # 5. Normalize boundary spacing around inline code spans
    text = re.sub(r'(`)(?=[a-zA-Z0-9])', r'\1 ', text)
    text = re.sub(r'(?<=[a-zA-Z0-9])(`)', r' \1', text)

    return text


def split_heading_and_body(sec_text: str) -> Tuple[str, str]:
    """Split a section block into its (heading, body) components."""
    sec_text = sec_text.strip()
    if sec_text.startswith("Best Practices for"):
        m = re.search(r"^(Best Practices for [A-Za-z0-9\s/.-]+?)(Focus|Keep|Separate|Target|Use)", sec_text)
        if m:
            return m.group(1).strip(), sec_text[m.start(2):].strip()

    m_num = re.match(r"^(\d+\.\s+)(.*)$", sec_text)
    if m_num:
        num = m_num.group(1)
        rest = m_num.group(2)

        # 1. Collapsed boundary like "Prune)The", "RulesHuman", "AutonomyPrompt"
        m_split = re.search(r"(\)|[a-z0-9])([A-Z][a-z]+(?:\s+[a-z]+|\s+[A-Z]|\s*\([a-z]+|\s*:))", rest)
        if m_split and m_split.start(2) > 3:
            idx = m_split.start(2)
            heading = rest[:idx].strip()
            body = rest[idx:].strip()
            return f"{num}{heading}", body

        # 2. Space followed by common openers
        m_space = re.search(r"\s+(The\s+|While\s+|As\s+|In\s+|Claude\s+|To\s+|When\s+|By\s+|If\s+|For\s+|This\s+|Unlike\s+|Running\s+|Typing\s+|Using\s+|Oversized\s+|Memory\s+files\s+|Execution\s+)", rest)
        if m_space and m_space.start() > 3:
            idx = m_space.start()
            heading = rest[:idx].strip()
            body = rest[idx:].strip()
            return f"{num}{heading}", body

        return num.strip(), rest

    # General titled section (without number)
    m_titled = re.search(r"^([A-Z][A-Za-z0-9\s/.-]+?)\s+(In Claude Code|Within |When |To ensure|To |Unlike |Because |The |Claude Code)", sec_text)
    if m_titled:
        return m_titled.group(1).strip(), sec_text[m_titled.start(2):].strip()

    return "", sec_text


def process_section_block(sec_text: str) -> List[str]:
    """Format a section block into markdown lines with heading, lead text, bullets, and follow-ups."""
    lines: List[str] = []

    # Follow-up prompt extraction
    followup = None
    m_fu = re.search(r"([💡🛠️🔍]\s*Would you like.*?\??)$", sec_text)
    if m_fu:
        followup = m_fu.group(1).strip()
        sec_text = sec_text[:m_fu.start()].strip()

    heading, body = split_heading_and_body(sec_text)
    if heading:
        lines.append(f"### {heading}")
        lines.append("")

    # Split body into chunks
    chunks = body.split("\n\n")
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue

        # Bullet label splitting: [.:\)] followed by Capitalized label ending in colon
        bullet_pat = re.compile(r"(?<=[.:\)])\s*(?=[A-Z][A-Za-z0-9_ /&@\(\)\"~*,-]{1,60}:)")
        parts = [p.strip() for p in bullet_pat.split(chunk) if p.strip()]

        start_idx = 0
        if parts and not re.match(r"^[A-Z][A-Za-z0-9_ /&@\(\)\"~*,-]{1,60}:", parts[0]):
            intro_text = parts[0]
            intro_text = re.sub(r'([a-z0-9\)])\.([A-Z])', r'\1. \2', intro_text)
            lines.append(format_code_spans(intro_text))
            lines.append("")
            start_idx = 1

        sub_attrs = {
            "Location", "Locations", "Behavior", "Mode Tab", "Overrides Tab", "Config Tab",
            "Filesystem Paths", "Network Domains", "Excluded Commands",
            "Managed Policy", "User Instructions", "Project Instructions", "Local Instructions"
        }

        for p in parts[start_idx:]:
            m_lbl = re.match(r"^([A-Z][A-Za-z0-9_ /&@\(\)\"~*,-]{1,60}:)\s*(.*)$", p, re.DOTALL)
            if m_lbl:
                lbl = m_lbl.group(1).rstrip(":").strip()
                val = m_lbl.group(2).strip()
                val = re.sub(r'([a-z0-9\)])\.([A-Z])', r'\1. \2', val)
                formatted_val = format_code_spans(val)

                indent = "  - " if lbl in sub_attrs else "- "
                lines.append(f"{indent}**{lbl}**: {formatted_val}")
            else:
                p = re.sub(r'([a-z0-9\)])\.([A-Z])', r'\1. \2', p)
                lines.append(f"- {format_code_spans(p)}")

        lines.append("")

    if followup:
        clean_fu = re.sub(r'^[💡🛠️🔍]\s*', '', followup).strip()
        icon = "🛠️" if followup.startswith("🛠️") else ("🔍" if followup.startswith("🔍") else "💡")
        lines.append(f"> {icon} **Follow-up:** {clean_fu}")
        lines.append("")

    return lines


def split_note_title_and_intro(text: str) -> Tuple[str, str]:
    """Split a note header block into Note Title and Lead Overview."""
    text = text.strip()
    m_split = re.search(
        r"([a-z0-9\)])\s*(In Claude Code|Claude Code structures|In the context|In the CLAUDE\.md|Within the|In |Within |Based on |You can |Both |To ensure|To |When |Unlike |Several |Yes, |Because |Here are |Oversized )",
        text,
    )
    if m_split:
        pos = m_split.start(2)
        return text[:pos].strip(), text[pos:].strip()

    # Look for transition from Title Case phrase to sentence
    m2 = re.search(r"^([A-Z][A-Za-z0-9\s/.-]+?)\s+([A-Z][a-z]+\s+[a-z]+.*)$", text)
    if m2:
        return m2.group(1).strip(), m2.group(2).strip()

    return text, ""


def process_notebook_file_content(content: str, filename: str = "") -> str:
    """Parse and transform a raw Google NotebookLM copy-pasted markdown document into structured markdown."""
    content = clean_html_entities(content)
    meta = extract_metadata(content, filename)

    # Strip material icon artifacts
    content = re.sub(r"button_magic|auto_awesome|arrow_drop_up|arrow_drop_down", "", content)

    # Split into cards by 20+ dashes
    raw_cards = [c.strip() for c in re.split(r"\n-{20,}\n", content) if c.strip()]
    if not raw_cards:
        return content

    # 1. Card 0: Container Header, Source Guide Panel, Pills, and Note 1 Start
    c0 = raw_cards[0]
    m_sg = re.search(r"Source\s*guide\s*(.*)$", c0, re.DOTALL | re.IGNORECASE)
    sg_text = m_sg.group(1).strip() if m_sg else c0

    summary_text = ""
    pills: List[str] = []
    card0_note_title = ""
    card0_note_intro = ""
    card0_sections: List[str] = []

    # Accurate Card 0 Parsing
    if "user preferences.Instruction management systems" in sg_text:
        pos = sg_text.find("user preferences.") + len("user preferences.")
        summary_text = sg_text[:pos].strip()
        rest = sg_text[pos:].strip()
        pos2 = rest.find("Claude Code Memory Systems")
        pills = [
            "Instruction management systems",
            "Claude Code memory",
            "CLAUDE.md hierarchy",
            "Enterprise governance policies",
            "Directory inheritance rules",
        ]
        note1_all = rest[pos2:].strip()
        card0_note_title = "Claude Code Memory Systems"
        card0_note_intro = note1_all[len("Claude Code Memory Systems"):].strip()
    elif "development environments.CLAUDE.md Architecture" in sg_text:
        pos = sg_text.find("development environments.") + len("development environments.")
        summary_text = sg_text[:pos].strip()
        rest = sg_text[pos:].strip()
        pos2 = rest.find("Optimizing CLAUDE.md Architecture")
        pills = [
            "CLAUDE.md Architecture",
            "Context Window Optimization",
            "Skills and Subagents",
            "Deterministic Enforcement Hooks",
            "Multi-Agent Orchestration",
        ]
        note1_all = rest[pos2:].strip()
        card0_note_title = "Optimizing CLAUDE.md Architecture"
        card0_note_intro = note1_all[len("Optimizing CLAUDE.md Architecture"):].strip()
    elif "software development.Deterministic enforcement" in sg_text:
        pos = sg_text.find("software development.") + len("software development.")
        summary_text = sg_text[:pos].strip()
        rest = sg_text[pos:].strip()
        pos2 = rest.find("Claude Lifecycle Hooks Guide")
        pills = [
            "Deterministic enforcement",
            "Execution cadences",
            "Implementation handler types",
            "Tool fencing",
            "Context isolation",
        ]
        note1_all = rest[pos2:].strip()
        card0_note_title = "Claude Lifecycle Hooks Guide"
        sec_patterns = r"(?=(?:Deterministic Enforcement vs\. Advisory Guidance|25\+ Execution Points Across 3 Cadences|Five Implementation Handler Types|Structured Decision Control & Precedence|Zero Token Overhead & Async Execution))"
        raw_s = [s.strip() for s in re.split(sec_patterns, note1_all) if s.strip()]
        if raw_s and raw_s[0].startswith("Claude Lifecycle Hooks Guide"):
            card0_sections = raw_s[1:]
        else:
            card0_sections = raw_s
    elif "\n\n" in sg_text:
        parts = sg_text.split("\n\n")
        summary_text = parts[0].strip()
        rest = "\n\n".join(parts[1:]).strip()
        m_split = re.search(r"([a-z0-9\)])\s*(In Claude Code|Claude Code structures|In the context|In the CLAUDE\.md|Within the|In |Within |Based on |You can |Both |To ensure|To |When |Unlike |Several |Yes, |Because |Here are |Oversized )", rest)
        if m_split:
            pos = m_split.start(2)
            card0_note_title = rest[:pos].strip()
            card0_note_intro = rest[pos:].strip()
        else:
            card0_note_title = "Overview"
            card0_note_intro = rest
    else:
        summary_text = sg_text

    # Build Notes and their Subsections
    notes: List[Tuple[str, str, List[str]]] = []
    current_title = card0_note_title if card0_note_title else ""
    current_intro = card0_note_intro
    current_sections: List[str] = list(card0_sections)

    for card in raw_cards[1:]:
        card = card.strip()
        if not card:
            continue

        # Subsections inside card
        subsecs = [s.strip() for s in re.split(r"\n---+\n", card) if s.strip()]

        for sub in subsecs:
            # Check if this subsection is a follow-up prompt
            if sub.startswith("💡") or sub.startswith("🛠️") or sub.startswith("🔍"):
                current_sections.append(sub)
                continue

            # Check if this subsection contains a new Note Title & Intro
            if not re.match(r"^(\d+\.|[A-Z]\.|Best Practices for|Quick Selection)", sub):
                t, intro = split_note_title_and_intro(sub)
                if intro and len(t) < 60:
                    if current_title or current_sections or current_intro:
                        notes.append((current_title if current_title else "Overview", current_intro, current_sections))
                    current_title = t
                    current_intro = intro
                    current_sections = []
                    continue

            current_sections.append(sub)

    if current_title or current_sections or current_intro:
        notes.append((current_title if current_title else "Overview", current_intro, current_sections))

    # Assemble Document
    doc: List[str] = []
    # Frontmatter
    doc.append("---")
    doc.append(f'title: "{meta["title"]}"')
    doc.append("type: note")
    doc.append("status: draft")
    doc.append(f"created: {meta['date']}")
    doc.append("tags:")
    for tag in meta["tags"]:
        doc.append(f"  - {tag}")
    clean_sum_meta = summary_text.replace('"', '\\"').replace("\n", " ").strip()
    if len(clean_sum_meta) > 250:
        sents = re.split(r"(?<=\.)\s+", clean_sum_meta)
        clean_sum_meta = " ".join(sents[:2])
    doc.append(f'summary: "{clean_sum_meta}"')
    doc.append("---")
    doc.append("")

    # Document H1
    doc.append(f"# {meta['title']}")
    doc.append("")

    # Source Guide (Panel 1)
    doc.append("## Source Guide")
    doc.append("")
    clean_summary_body = re.sub(r'([a-z0-9\)])\.([A-Z])', r'\1. \2', summary_text).strip()
    doc.append(f"> **Summary:** {format_code_spans(clean_summary_body)}")
    doc.append("")

    if pills:
        doc.append("### Key Topics")
        for p in pills:
            doc.append(f"- {p}")
        doc.append("")

    # Notes & Sections (Panel 2)
    for n_title, n_intro, n_sections in notes:
        doc.append("---")
        doc.append("")
        doc.append(f"## {n_title}")
        doc.append("")
        if n_intro:
            n_intro = re.sub(r'([a-z0-9\)])\.([A-Z])', r'\1. \2', n_intro)
            doc.append(format_code_spans(n_intro))
            doc.append("")

        for sec in n_sections:
            if sec.startswith("💡") or sec.startswith("🛠️") or sec.startswith("🔍"):
                clean_sec = re.sub(r'^[💡🛠️🔍]\s*', '', sec).strip()
                icon = "🛠️" if sec.startswith("🛠️") else ("🔍" if sec.startswith("🔍") else "💡")
                doc.append(f"> {icon} **Follow-up:** {clean_sec}")
                doc.append("")
            else:
                formatted_lines = process_section_block(sec)
                doc.extend(formatted_lines)

    return "\n".join(doc).strip() + "\n"


def run_prettier(file_path: Path) -> bool:
    """Run prettier on the specified file and verify strict formatting compliance."""
    try:
        write_res = subprocess.run(
            ["npx", "prettier", "--write", str(file_path)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if write_res.returncode != 0:
            print(f"Prettier formatting failed on {file_path}:\n{write_res.stderr}", file=sys.stderr)
            return False

        check_res = subprocess.run(
            ["npx", "prettier", "--check", str(file_path)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if check_res.returncode == 0:
            print(f"Prettier verified: {file_path.name}")
            return True
        else:
            print(f"Prettier verification warning on {file_path}:\n{check_res.stdout}", file=sys.stderr)
            return False
    except Exception as e:
        print(f"Failed to execute Prettier on {file_path}: {e}", file=sys.stderr)
        return False


def process_file(
    input_path: Path,
    output_path: Optional[Path] = None,
    rename: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> Optional[Path]:
    """Process a single NotebookLM markdown file."""
    if not input_path.exists():
        print(f"Error: File not found: {input_path}", file=sys.stderr)
        return None

    raw_text = input_path.read_text(encoding="utf-8")
    if not force and not is_notebook_file(raw_text):
        print(f"Skipping non-NotebookLM file: {input_path.name}")
        return None

    processed_content = process_notebook_file_content(raw_text, filename=input_path.name)
    meta = extract_metadata(raw_text, input_path.name)

    # Determine destination path
    if output_path is not None:
        target_dest = output_path
    elif rename:
        target_name = f"{meta['yymmdd']}-{meta['slug']}.md"
        target_dest = input_path.parent / target_name
    else:
        target_dest = input_path

    if dry_run:
        markers = detect_notebook_markers(raw_text)
        print(f"[DRY RUN] Would process: {input_path} -> {target_dest}")
        print(f"[DRY RUN] Markers detected: {markers}")
        print(f"[DRY RUN] Preview (first 40 lines):\n")
        preview = "\n".join(processed_content.splitlines()[:40])
        print(preview)
        return target_dest

    target_dest.write_text(processed_content, encoding="utf-8")

    # If renamed and target_dest is different, remove original
    if rename and target_dest.resolve() != input_path.resolve():
        input_path.unlink()
        print(f"Processed and renamed: {input_path.name} -> {target_dest.name}")
    else:
        print(f"Processed: {target_dest}")

    run_prettier(target_dest)
    return target_dest


def process_directory(
    dir_path: Path,
    rename: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> List[Path]:
    """Process all markdown files in a directory."""
    processed = []
    for md_file in sorted(dir_path.glob("*.md")):
        res = process_file(md_file, rename=rename, dry_run=dry_run, force=force)
        if res:
            processed.append(res)
    return processed


def main():
    parser = argparse.ArgumentParser(
        description="Process and standardize raw Google NotebookLM markdown files into publication-ready markdown."
    )
    parser.add_argument("target", help="File or directory path to process")
    parser.add_argument("--dry-run", action="store_true", help="Preview output without modifying files")
    parser.add_argument("--rename", action="store_true", help="Rename file to YYMMDD-<slug>.md format")
    parser.add_argument("-o", "--output", help="Write output to specified file path or directory")
    parser.add_argument("--all", action="store_true", help="Force processing on all files regardless of markers")

    args = parser.parse_args()

    target_path = Path(args.target)
    if not target_path.exists():
        if "01-inbox" in args.target:
            resolved = Path(args.target.replace("01-inbox", "0-inbox"))
            if resolved.exists():
                target_path = resolved

    if not target_path.exists():
        print(f"Error: Target path does not exist: {args.target}", file=sys.stderr)
        sys.exit(1)

    out_path = Path(args.output) if args.output else None

    if target_path.is_dir():
        results = process_directory(target_path, rename=args.rename, dry_run=args.dry_run, force=args.all)
        print(f"\nDone: Processed {len(results)} file(s).")
    else:
        res = process_file(target_path, output_path=out_path, rename=args.rename, dry_run=args.dry_run, force=args.all)
        if not res:
            sys.exit(1)


if __name__ == "__main__":
    main()
