#!/usr/bin/env python3
"""
process_perplexity.py

CLI utility and Python library to process and standardize raw Perplexity
Deep Research markdown and non-markdown export files (such as PDFs, DOCX, etc.).

Features:
- Processes a single file or an entire directory of files.
- Automatically converts non-markdown documents (PDF, DOCX, PPTX, XLSX, HTML, etc.)
  into clean markdown using `proteus to-md` before running the standardization pipeline.
- Intelligently detects Perplexity export files by fingerprinting vendor artifacts
  (logo headers, hidden citation spans, asterism dividers, <q> tags, turn-scoped footnotes,
  and numbered reference lists) and safely skips non-Perplexity markdown files in a
  directory unless --all is passed.
- Strips Perplexity logo image headers and hidden citation spans (<span style="display:none">...</span>).
- Transforms H1 prompts (# Prompt) into blockquotes (> ==**Prompt:**== ...) with support for
  nested quotes (<q>...</q>).
- Renumbers inline citations and footnote definitions to turn-scoped format: [^P_N]
  (where P is prompt turn index, N is sequential footnote index within that turn).
- Normalizes turn dividers (<div align="center">⁂</div>) and multi-turn separators (---).
- Preserves Proteus frontmatter metadata when converting document formats.
- Optionally renames files to standardized YYMMDD-<slug>.md format.
- Automatically formats output files with Prettier if available.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple, Dict, Optional

# File extensions supported by proteus to-md for conversion to markdown
PROTEUS_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".docm",
    ".dotx",
    ".odt",
    ".pptx",
    ".xlsx",
    ".xls",
    ".html",
    ".htm",
    ".eml",
    ".msg",
    ".txt",
}

PROTEUS_REPO_DIR = Path("/Users/trekell/Repositories/proteus")


def get_current_yymmdd() -> str:
    """Return today's date formatted as YYMMDD."""
    return datetime.datetime.now().strftime("%y%m%d")


def split_frontmatter(content: str) -> Tuple[str, str]:
    """
    If content begins with YAML frontmatter (---\\n...---\\n), separate it
    from the body content.
    Returns (frontmatter_block_including_trailing_newlines, remaining_body).
    """
    if content.startswith("---\n"):
        parts = content[4:].split("\n---\n", 1)
        if len(parts) == 2:
            frontmatter = f"---\n{parts[0]}\n---\n\n"
            body = parts[1]
            return frontmatter, body
    return "", content


def is_perplexity_file(content: str) -> bool:
    """
    Detect whether a markdown file is a raw/unprocessed Perplexity export by fingerprinting
    characteristic Perplexity markers outside of fenced code blocks:
    - Perplexity CDN logo image URL (r2cdn.perplexity.ai)
    - Perplexity turn asterism divider (<div align="center">⁂</div> or standalone ⁂)
    - Perplexity hidden citation spans (<span style="display:none">)
    - Perplexity follow-up quote tags (<q>...</q>)
    - Characteristic turn-scoped footnote indexing patterns ([^1_1], [^1_2], etc.)
    - Numbered citations (<u>[1]</u> or [1]) combined with numbered reference links at turn bottom
    """
    # Strip fenced code blocks and inline code spans to prevent false matches in docs/guides
    stripped = re.sub(r"```[\s\S]*?```", "", content)
    stripped = re.sub(r"`[^`]*`", "", stripped)

    if re.search(r'^\s*<img\s+src="https?://r2cdn\.perplexity\.ai', stripped, flags=re.MULTILINE | re.IGNORECASE):
        return True
    if re.search(r'^\s*<div\s+align="center">\s*⁂\s*</div>', stripped, flags=re.MULTILINE | re.IGNORECASE):
        return True
    if re.search(r'^\s*⁂\s*$', stripped, flags=re.MULTILINE):
        return True
    if re.search(r'^\s*<span\s+style="display:\s*none"\s*>', stripped, flags=re.MULTILINE | re.IGNORECASE):
        return True
    if re.search(r"<q>.*?</q>", stripped, flags=re.DOTALL | re.IGNORECASE):
        return True
    if re.search(r"\[\^\d+_\d+\]", stripped) and re.search(r"^\s*\[\^\d+_\d+\]:\s*https?://", stripped, flags=re.MULTILINE):
        return True
    if (
        re.search(r"(?:<u>)?\[\d+\](?:</u>)?", stripped)
        and re.search(r"^\s*\d+\.\s*(?:<u>)?https?://", stripped, flags=re.MULTILINE)
    ):
        return True
    return False


def strip_perplexity_artifacts(text: str) -> str:
    """Strip Perplexity logo images, hidden citation spans, and extra whitespace."""
    # Strip perplexity logo image tag at the top or anywhere
    text = re.sub(
        r'<img\s+src="https?://r2cdn\.perplexity\.ai/[^"]*"\s*(?:style="[^"]*")?\s*/?>\s*\n*',
        "",
        text,
        flags=re.IGNORECASE,
    )

    # Strip hidden citation spans: <span style="display:none">[^1_13][^1_14]...</span>
    text = re.sub(
        r'<span\s+style="display:\s*none"\s*>[^<]*</span>\s*\n*',
        "",
        text,
        flags=re.IGNORECASE,
    )

    # Strip top logo image before the first prompt heading (e.g. extracted header image from PDF)
    first_h1 = text.find("# ")
    if first_h1 != -1:
        prefix = text[:first_h1]
        rest = text[first_h1:]
        prefix_clean = re.sub(r"!\[.*?\]\([^\)]+\)\s*", "", prefix)
        prefix_clean = re.sub(r"<img\s+[^>]*>\s*", "", prefix_clean, flags=re.IGNORECASE)
        text = prefix_clean.lstrip() + rest
    else:
        text = re.sub(r"^\s*!\[.*?\]\([^\)]+\)\s*\n*", "", text)

    return text.strip()


def slugify(text: str, max_words: int = 5) -> str:
    """Convert text into a clean kebab-case slug of up to max_words."""
    # Strip markdown syntax, tags, symbols
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[*_#=`~\[\]\(\)\"\'\?\!\:\,\.]", " ", text)
    words = [w.lower() for w in text.split() if w.isalnum()]

    # Filter common stop words if needed, or take the first max_words
    stop_words = {"i", "need", "to", "how", "a", "an", "the", "and", "or", "of", "in", "on", "at", "for", "with"}
    meaningful_words = [w for w in words if w not in stop_words]

    if len(meaningful_words) >= 2:
        selected_words = meaningful_words[:max_words]
    else:
        selected_words = words[:max_words]

    slug = "-".join(selected_words)
    return slug or "perplexity-research"


class Turn:
    def __init__(self, prompt_text: str, raw_body: str, prompt_index: int):
        self.prompt_text = prompt_text.strip()
        self.raw_body = raw_body.strip()
        self.prompt_index = prompt_index
        self.footnotes: Dict[str, str] = {}
        self.cleaned_body = ""
        self.formatted_prompt = ""


def parse_turns(content: str) -> List[Turn]:
    """
    Split markdown content into distinct prompt-response turns.
    Each turn starts with a top-level heading (# ...) or prompt blockquote.
    """
    lines = content.splitlines()
    turns_raw: List[Tuple[str, List[str]]] = []
    current_prompt: Optional[str] = None
    current_body_lines: List[str] = []

    for line in lines:
        h1_match = re.match(r"^#\s+(.+)$", line)
        prompt_bq_match = re.match(r"^>\s*==\*\*Prompt:\*\*=*\s*(.+)$", line)

        if h1_match:
            if current_prompt is not None:
                turns_raw.append((current_prompt, current_body_lines))
                current_body_lines = []
            current_prompt = h1_match.group(1).strip()
        elif prompt_bq_match:
            if current_prompt is not None:
                turns_raw.append((current_prompt, current_body_lines))
                current_body_lines = []
            current_prompt = prompt_bq_match.group(1).strip()
        else:
            current_body_lines.append(line)

    if current_prompt is not None:
        turns_raw.append((current_prompt, current_body_lines))
    elif current_body_lines:
        # No H1 found; whole text treated as single response
        turns_raw.append(("Research Query", current_body_lines))

    turns: List[Turn] = []
    for idx, (p_text, body_lines) in enumerate(turns_raw, start=1):
        raw_body = "\n".join(body_lines)
        turns.append(Turn(p_text, raw_body, idx))

    return turns


def format_prompt_block(prompt_text: str) -> str:
    """
    Format a prompt string into a standard blockquote with > ==**Prompt:**== header,
    handling nested <q>...</q> context quotes.
    """
    # Strip any existing prompt blockquote markers if re-processing
    prompt_text = re.sub(r"^(?:>\s*)?==\*\*Prompt:\*\*=*\s*", "", prompt_text).strip()

    # Check for <q>...</q> tags
    q_match = re.search(r"<q>(.*?)</q>", prompt_text, flags=re.DOTALL | re.IGNORECASE)
    if q_match:
        quoted_context = q_match.group(1).strip()
        user_directive = prompt_text[: q_match.start()] + prompt_text[q_match.end() :]
        user_directive = user_directive.strip()

        # Format quoted context as nested blockquote lines
        quoted_lines = [f"> > {line}" if line.strip() else "> >" for line in quoted_context.splitlines()]
        directive_lines = [f"> {line}" if line.strip() else ">" for line in user_directive.splitlines()]

        result = ["> ==**Prompt:**==", ">"]
        result.extend(quoted_lines)
        result.append(">")
        result.extend(directive_lines)
        return "\n".join(result)
    else:
        # Standard prompt: prefix with > ==**Prompt:**==
        lines = prompt_text.splitlines()
        first_line = lines[0] if lines else ""
        rest_lines = lines[1:] if len(lines) > 1 else []

        result = [f"> ==**Prompt:**== {first_line}"]
        for r_line in rest_lines:
            result.append(f"> {r_line}" if r_line.strip() else ">")
        return "\n".join(result)


def process_turn_citations(turn: Turn) -> Tuple[str, List[Tuple[str, str]]]:
    """
    Extract footnote definitions, renumber inline citations sequentially as [^P_N],
    and build standardized footnote list.
    Supports both standard Perplexity Markdown footnotes ([^1_1]: URL) and
    numbered PDF/export footnotes (1. <u>URL</u> or 1. URL).
    """
    body = turn.raw_body
    p_idx = turn.prompt_index

    footnote_defs: Dict[str, str] = {}

    # 1. Extract Style A footnote definitions: [^...]: URL or text
    def footnote_def_replacer_a(m):
        label = m.group(1)
        url_or_ref = m.group(2).strip()
        footnote_defs[label] = url_or_ref
        return ""

    body_clean = re.sub(
        r"^\s*\[\^([^\]]+)\]:\s*(.+)$",
        footnote_def_replacer_a,
        body,
        flags=re.MULTILINE,
    )

    # 2. Extract Style B numbered footnote definitions: 1. <u>URL</u> or 1. URL
    def footnote_def_replacer_b(m):
        label = m.group(1)
        url_or_ref = m.group(2).strip()
        url_or_ref = re.sub(r"</u>\s*$", "", url_or_ref).strip()
        footnote_defs[label] = url_or_ref
        return ""

    body_clean = re.sub(
        r"^\s*(\d+)\.\s+(?:<u>)?(https?://[^\s<]+(?:</u>)?)\s*$",
        footnote_def_replacer_b,
        body_clean,
        flags=re.MULTILINE,
    )

    # 3. Extract Style B markdown link footnote definitions: 1. [Title](URL)
    def footnote_def_replacer_b_md(m):
        label = m.group(1)
        url_or_ref = m.group(3).strip()
        footnote_defs[label] = url_or_ref
        return ""

    body_clean = re.sub(
        r"^\s*(\d+)\.\s+(?:<u>)?\[(.*?)\]\((https?://[^\)]+)\)(?:</u>)?\s*$",
        footnote_def_replacer_b_md,
        body_clean,
        flags=re.MULTILINE,
    )

    # Remove turn divider tags before rebuilding: <div align="center">⁂</div> or standalone ⁂
    body_clean = re.sub(
        r'<div\s+align="center">\s*⁂\s*</div>',
        "",
        body_clean,
        flags=re.IGNORECASE,
    )
    body_clean = re.sub(
        r"^\s*⁂\s*$",
        "",
        body_clean,
        flags=re.MULTILINE,
    )

    # Clean up excess trailing horizontal rules or newlines in body
    body_clean = re.sub(r"\n---\s*$", "", body_clean.strip()).strip()

    # Find all inline citation keys in order of appearance
    # Check for Style A ([^key]) first; if absent, check for Style B (<u>[N]</u> or [N])
    inline_keys_a = re.findall(r"\[\^([^\]]+)\]", body_clean)
    if inline_keys_a:
        inline_keys = inline_keys_a
        is_style_b = False
    else:
        inline_keys = re.findall(r"(?:<u>)?\[(\d+)\](?:</u>)?(?![(\:])", body_clean)
        is_style_b = bool(inline_keys)

    # Build mapping from old key to new key [^P_1], [^P_2]...
    key_mapping: Dict[str, str] = {}
    new_footnotes: List[Tuple[str, str]] = []
    counter = 1

    for old_key in inline_keys:
        if old_key not in key_mapping:
            new_key = f"{p_idx}_{counter}"
            key_mapping[old_key] = new_key

            # Find definition from extracted defs or default
            target_def = footnote_defs.get(old_key, f"https://example.com/source-{p_idx}-{counter}")
            new_footnotes.append((new_key, target_def))
            counter += 1

    # Also check if there were definitions not cited inline but defined
    for old_key, def_val in footnote_defs.items():
        if old_key not in key_mapping:
            new_key = f"{p_idx}_{counter}"
            key_mapping[old_key] = new_key
            new_footnotes.append((new_key, def_val))
            counter += 1

    # Replace inline citations with new keys
    if is_style_b:
        def inline_replacer_b(m):
            old_k = m.group(1)
            if old_k in key_mapping:
                return f"[^{key_mapping[old_k]}]"
            return m.group(0)

        processed_body = re.sub(r"(?:<u>)?\[(\d+)\](?:</u>)?(?![(\:])", inline_replacer_b, body_clean)
    else:
        def inline_replacer_a(m):
            old_k = m.group(1)
            if old_k in key_mapping:
                return f"[^{key_mapping[old_k]}]"
            return m.group(0)

        processed_body = re.sub(r"\[\^([^\]]+)\]", inline_replacer_a, body_clean)

    return processed_body.strip(), new_footnotes


def process_file_content(content: str) -> str:
    """Run full transformation pipeline on raw markdown content."""
    # 0. Separate YAML frontmatter if present
    frontmatter, body = split_frontmatter(content)

    # 1. Clean vendor artifacts
    cleaned_content = strip_perplexity_artifacts(body)

    # 2. Parse turns
    turns = parse_turns(cleaned_content)
    if not turns:
        return content

    # 3. Process each turn
    turn_outputs = []
    for turn in turns:
        formatted_prompt = format_prompt_block(turn.prompt_text)
        processed_body, footnotes = process_turn_citations(turn)

        turn_lines = [formatted_prompt, "", processed_body]

        if footnotes:
            turn_lines.extend(["", '<div align="center">⁂</div>', ""])
            for key, link in footnotes:
                turn_lines.append(f"[^{key}]: {link}")

        turn_outputs.append("\n".join(turn_lines).strip())

    final_markdown = frontmatter + "\n\n---\n\n".join(turn_outputs) + "\n"
    return final_markdown


def run_prettier(file_path: Path) -> bool:
    """Run prettier on the specified file if available."""
    try:
        res = subprocess.run(
            ["npx", "prettier", "--write", str(file_path)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return res.returncode == 0
    except Exception:
        return False


def run_proteus_to_md(target_path: Path, dry_run: bool = False) -> Tuple[int, List[Path], str]:
    """
    Run `proteus to-md` on target_path (a file or a directory), falling back to
    `uv run --directory /Users/trekell/Repositories/proteus proteus to-md` if `proteus`
    is not directly on PATH.
    Returns (exit_code, list_of_output_markdown_paths, error_message).
    """
    root = target_path if target_path.is_dir() else target_path.parent

    cmd = ["proteus", "to-md"]
    if dry_run:
        cmd.append("--dry-run")
    cmd.append(str(target_path))

    res: Optional[subprocess.CompletedProcess[str]] = None
    if shutil.which("proteus"):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True)
        except Exception:
            res = None

    if res is None:
        # Fallback to running via uv in the Proteus repository
        fallback_cmd = [
            "uv",
            "run",
            "--directory",
            str(PROTEUS_REPO_DIR),
            "proteus",
            "to-md",
        ]
        if dry_run:
            fallback_cmd.append("--dry-run")
        fallback_cmd.append(str(target_path))
        try:
            res = subprocess.run(fallback_cmd, capture_output=True, text=True)
        except Exception as e:
            return 1, [], f"Failed to execute proteus to-md fallback: {e}"

    if res.returncode != 0 and not dry_run:
        return res.returncode, [], res.stderr or res.stdout

    # Parse converted/planned markdown output file paths from proteus stdout
    # Lines match: " converted <src> -> <output_path>" or " planned <src> -> <output_path>"
    output_paths: List[Path] = []
    for line in res.stdout.splitlines():
        m = re.match(r"^\s*(?:converted|planned)\s+(.*?)\s+->\s+(.*)$", line)
        if m:
            rel_path = m.group(2).strip()
            output_paths.append((root / rel_path).resolve())

    # Fallback discovery if stdout parsing found nothing but conversion succeeded
    if not output_paths and not dry_run:
        if target_path.is_file():
            for cand_dir in root.iterdir():
                if cand_dir.is_dir() and (cand_dir / ".proteus.yaml").is_file():
                    for md in cand_dir.glob("*.md"):
                        if md.resolve() not in output_paths:
                            output_paths.append(md.resolve())

    return res.returncode, output_paths, res.stderr or ""


def process_file(
    input_path: Path,
    output_path: Optional[Path] = None,
    dry_run: bool = False,
    rename: bool = False,
    date_stamp: Optional[str] = None,
    prettier: bool = True,
    force: bool = False,
) -> Optional[Path]:
    """
    Process a single file (markdown or non-markdown document).
    If the file is a non-markdown document supported by Proteus, converts it
    via `proteus to-md` first, then standardizes the resulting markdown.
    Returns the Path to the written file, or None if dry run / skipped / error.
    """
    if not input_path.is_file():
        return None

    # Handle non-markdown document conversion via Proteus
    if input_path.suffix.lower() in PROTEUS_EXTENSIONS:
        print(f"Ingesting non-markdown document with proteus to-md: {input_path.name}")
        code, converted_paths, err = run_proteus_to_md(input_path, dry_run=dry_run)
        if code != 0 and not dry_run:
            print(f"Error converting {input_path} with proteus to-md: {err}", file=sys.stderr)
            return None

        if dry_run:
            target_md = converted_paths[0] if converted_paths else input_path.with_suffix(".md")
            print(f"[DRY-RUN] Document planned conversion -> {target_md}")
            print(f"[DRY-RUN] Would process converted markdown with process_perplexity")
            return target_md

        if not converted_paths or not converted_paths[0].is_file():
            print(f"Error: Converted markdown file not found for {input_path}", file=sys.stderr)
            return None

        print(f"Document converted successfully: {converted_paths[0]}")
        # Process the newly converted markdown file
        return process_file(
            converted_paths[0],
            output_path=output_path,
            dry_run=dry_run,
            rename=rename,
            date_stamp=date_stamp,
            prettier=prettier,
            force=True,  # Explicitly ingested document
        )

    if input_path.suffix.lower() != ".md":
        return None

    raw_text = input_path.read_text(encoding="utf-8")

    # Filter out non-Perplexity files unless explicitly forced
    if not force and not is_perplexity_file(raw_text):
        print(f"Skipping non-Perplexity file: {input_path.name} (use --all to force)")
        return None

    print(f"Processing: {input_path}")
    transformed_text = process_file_content(raw_text)

    # Determine destination file path
    if output_path is not None:
        target_file = output_path
    elif rename:
        date_prefix = date_stamp or get_current_yymmdd()
        stem = input_path.stem
        date_prefix_match = re.match(r"^(\d{6})-(.*)$", stem)

        # If file is inside a Proteus package directory (with .proteus.yaml) and
        # already has a valid YYMMDD prefix matching the package, preserve its name
        # to maintain bundle integrity unless date_stamp was explicitly overridden.
        if (input_path.parent / ".proteus.yaml").is_file() and date_prefix_match and not date_stamp:
            target_file = input_path
        else:
            if date_prefix_match:
                date_prefix = date_stamp or date_prefix_match.group(1)
                raw_slug = date_prefix_match.group(2)
            else:
                raw_slug = stem

            slug = slugify(raw_slug, max_words=5)
            new_filename = f"{date_prefix}-{slug}.md"
            target_file = input_path.parent / new_filename
    else:
        target_file = input_path

    if dry_run:
        print(f"[DRY-RUN] Would write transformed content to: {target_file}")
        print(f"[DRY-RUN] First 300 characters preview:\n{transformed_text[:300]}...\n")
        return target_file

    # Ensure parent directory exists
    target_file.parent.mkdir(parents=True, exist_ok=True)

    # Write transformed file
    target_file.write_text(transformed_text, encoding="utf-8")
    print(f"Successfully written: {target_file}")

    # Remove old file if renamed
    if rename and target_file != input_path and input_path.exists():
        input_path.unlink()
        print(f"Removed original file: {input_path}")

    # Format with prettier
    if prettier:
        prettier_success = run_prettier(target_file)
        if prettier_success:
            print(f"Prettier formatted: {target_file.name}")

    return target_file


def process_directory(
    dir_path: Path,
    dry_run: bool = False,
    rename: bool = False,
    date_stamp: Optional[str] = None,
    prettier: bool = True,
    force: bool = False,
) -> List[Path]:
    """
    Process all Perplexity markdown files in a directory, converting any
    non-markdown documents via `proteus to-md` first.
    """
    processed = []

    # 1. Discover non-markdown documents in dir_path (excluding original-archive/ and proteus bundles)
    non_md_candidates: List[Path] = []
    for item in sorted(dir_path.iterdir()):
        if item.is_file() and item.suffix.lower() in PROTEUS_EXTENSIONS:
            non_md_candidates.append(item)

    converted_mds: List[Path] = []
    if non_md_candidates:
        print(f"Found {len(non_md_candidates)} non-markdown document(s) in {dir_path}:")
        for doc in non_md_candidates:
            print(f"  - {doc.name}")
        for doc in non_md_candidates:
            code, outputs, err = run_proteus_to_md(doc, dry_run=dry_run)
            if code == 0 and outputs:
                converted_mds.extend(outputs)
            elif not dry_run:
                print(f"Warning: Failed to convert {doc.name} with proteus to-md: {err}", file=sys.stderr)

    # 2. Collect all candidate markdown files to process:
    # - Direct .md files in dir_path
    # - Converted .md files from proteus to-md
    # - .md files inside immediate child directories containing .proteus.yaml
    seen_paths = set()
    all_candidates: List[Path] = []

    for md_file in sorted(dir_path.glob("*.md")):
        if md_file.is_file() and md_file.resolve() not in seen_paths:
            seen_paths.add(md_file.resolve())
            all_candidates.append(md_file)

    for md_file in converted_mds:
        if md_file.resolve() not in seen_paths:
            seen_paths.add(md_file.resolve())
            all_candidates.append(md_file)

    for child in sorted(dir_path.iterdir()):
        if child.is_dir() and child.name != "original-archive" and (child / ".proteus.yaml").is_file():
            for md_file in sorted(child.glob("*.md")):
                if md_file.resolve() not in seen_paths:
                    seen_paths.add(md_file.resolve())
                    all_candidates.append(md_file)

    if not all_candidates:
        print(f"No markdown files or convertible documents found in directory: {dir_path}")
        return []

    print(f"Scanning {len(all_candidates)} candidate markdown file(s) in {dir_path}...")
    for file_path in all_candidates:
        is_freshly_converted = file_path in converted_mds
        res = process_file(
            file_path,
            dry_run=dry_run,
            rename=rename,
            date_stamp=date_stamp,
            prettier=prettier,
            force=force or is_freshly_converted,
        )
        if res:
            processed.append(res)

    print(f"Processed {len(processed)} Perplexity file(s) out of {len(all_candidates)} candidate(s).")
    return processed


def main():
    parser = argparse.ArgumentParser(
        description="Standardize and process Perplexity Deep Research markdown export files and non-markdown documents."
    )
    parser.add_argument(
        "target",
        type=Path,
        help="Target file (.md or non-markdown document like .pdf) or directory.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Optional destination file or directory.",
    )
    parser.add_argument(
        "--rename",
        "-r",
        action="store_true",
        help="Rename file to standardized {YYMMDD}-slug.md format.",
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="6-digit date prefix (YYMMDD). Defaults to current date.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without modifying or creating files.",
    )
    parser.add_argument(
        "--all",
        "-a",
        action="store_true",
        help="Force processing on all files, bypassing Perplexity fingerprint detection.",
    )
    parser.add_argument(
        "--no-prettier",
        action="store_true",
        help="Skip running Prettier formatting.",
    )

    args = parser.parse_args()
    target_path = args.target.resolve()

    if not target_path.exists():
        print(f"Error: Target path does not exist: {target_path}", file=sys.stderr)
        sys.exit(1)

    prettier = not args.no_prettier

    if target_path.is_file():
        if target_path.suffix.lower() == ".md" or target_path.suffix.lower() in PROTEUS_EXTENSIONS:
            process_file(
                target_path,
                output_path=args.output,
                dry_run=args.dry_run,
                rename=args.rename,
                date_stamp=args.date,
                prettier=prettier,
                force=args.all,
            )
        else:
            print(
                f"Error: Unsupported file format: {target_path.suffix}. "
                f"Supported: .md, {', '.join(sorted(PROTEUS_EXTENSIONS))}",
                file=sys.stderr,
            )
            sys.exit(1)
    elif target_path.is_dir():
        process_directory(
            target_path,
            dry_run=args.dry_run,
            rename=args.rename,
            date_stamp=args.date,
            prettier=prettier,
            force=args.all,
        )
    else:
        print(f"Error: Target path is neither a file nor a directory: {target_path}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
