#!/usr/bin/env python3
"""Size the inputs an agent workflow is about to consume, before it runs.

The cheapest saving is the one made before the run starts: a folder of 90
screenshots, 39 of them duplicates, costs tokens on every turn after an agent
views them. This script answers "how big is this, and what would it cost?"
without opening any file in the model's context.

Usage:
    input_inventory.py DIR [DIR ...] [--citations FILE ...] [--base-context 15000]
                       [--batch 15] [--exclude GLOB ...] [--out DIR | --out -] [--json OUT]

The report goes to <folder-name>-inventory.md in the first DIR, or into --out DIR; the
path written is printed, and the report itself is left out of the count. --out -
prints the report instead.

Reports:
  - files by kind (image / text / other), count and estimated tokens
  - byte-identical duplicates (by SHA-256), and the tokens they would waste
  - the largest files, and empty or unusually small/large text files
  - optional: citation count in one or more records (markdown links, paths, URLs)
  - a cost estimate for two ways of working through the material:
      per-unit  -- one turn per file/citation, everything kept in context
      batched   -- units handled by scripts in batches, images not viewed
    Estimates are reasoned, not measured: they use
      processed ~= turns x (base context + material loaded so far)
    with material loaded evenly across the turns.
"""

import argparse
import fnmatch
import hashlib
import json
import math
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transcript_cost import image_dims, image_tokens, report_path, report_to, utf8_stdio

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".heic"}
TEXT_EXT = {
    ".md",
    ".txt",
    ".yaml",
    ".yml",
    ".json",
    ".jsonl",
    ".csv",
    ".html",
    ".htm",
    ".xml",
    ".py",
    ".sh",
    ".js",
    ".ts",
    ".toml",
    ".rst",
    ".log",
    ".srt",
    ".vtt",
}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", ".obsidian"}


def k(n):
    return (
        f"{n / 1_000_000:.1f}M"
        if n >= 1_000_000
        else f"{n / 1_000:.0f}K"
        if n >= 1_000
        else str(int(n))
    )


def walk(dirs, excludes, skip=None):
    for raw_dir in dirs:
        d = os.path.expanduser(raw_dir)
        for root, subdirs, files in os.walk(d):
            subdirs[:] = [s for s in subdirs if s not in SKIP_DIRS]
            for f in files:
                p = os.path.join(root, f)
                rel = os.path.relpath(p, d)
                if (
                    f.startswith(".")
                    or any(fnmatch.fnmatch(rel, g) for g in excludes)
                    or (skip and os.path.abspath(p) == skip)
                ):
                    continue
                yield d, p


def file_tokens(path, ext, size):
    if ext in IMAGE_EXT:
        with open(path, "rb") as fh:
            dims = image_dims(fh.read(256_000))
        return ("image", image_tokens(*dims) if dims else 1600, dims)
    if ext in TEXT_EXT or ext == "":
        return ("text", size // 4, None)
    return ("other", 0, None)


CITE_PATTERNS = [
    re.compile(r"\[[^\]]+\]\(([^)]+)\)"),  # markdown links
    re.compile(r"\[\[([^\]]+)\]\]"),  # wikilinks
    re.compile(r"`([^`\s]+\.(?:md|txt|png|jpe?g|ya?ml|json|py|sh|html?))`"),  # backticked paths
    re.compile(r"(?<![(\[`])\bhttps?://\S+"),  # bare URLs
]


def count_citations(path):
    with open(os.path.expanduser(path), encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    found = []
    for pat in CITE_PATTERNS:
        found += pat.findall(text)
    return len(found), len(set(found))


def estimate(turns, base, material):
    # material grows linearly over the turns: sum_{t=1..T} (base + material * t/T)
    return int(turns * base + material * (turns + 1) / 2)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("dirs", nargs="+")
    ap.add_argument(
        "--citations", nargs="*", default=[], help="records whose citations the workflow will check"
    )
    ap.add_argument(
        "--cited-by",
        nargs="*",
        default=[],
        help="records (outline, brief, step record) whose text decides which files count as used; "
        "a file is used if its basename appears in any of them",
    )
    ap.add_argument(
        "--base-context",
        type=int,
        default=15000,
        help="context an agent starts with: system prompt, tools, briefing (default 15000)",
    )
    ap.add_argument(
        "--batch", type=int, default=15, help="units per turn when batched (default 15)"
    )
    ap.add_argument(
        "--exclude", nargs="*", default=[], help="glob(s), relative to each DIR, to leave out"
    )
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument(
        "--out",
        metavar="DIR",
        help="folder for <folder-name>-inventory.md (default: the first DIR); "
        "- prints the report instead",
    )
    ap.add_argument("--json", help="also write the full results to this file")
    a = ap.parse_args()
    utf8_stdio()
    missing = [
        p for p in a.dirs + a.citations + a.cited_by if not os.path.exists(os.path.expanduser(p))
    ]
    for p in missing:
        print(f"error: no such file or directory: {p}", file=sys.stderr)
    if missing:
        return 1
    md = report_path(a.out, a.dirs[0], "inventory")
    with report_to(md):
        report(a, md and os.path.abspath(md))
    if md:
        print(f"wrote {md}")


def report(a, skip):
    """Print the inventory, leaving the report's own file (skip) out of the count."""
    kinds = defaultdict(lambda: {"count": 0, "bytes": 0, "tokens": 0})
    by_hash = defaultdict(list)
    rows = []
    for root, p in walk(a.dirs, a.exclude, skip):
        ext = os.path.splitext(p)[1].lower()
        size = os.path.getsize(p)
        kind, toks, dims = file_tokens(p, ext, size)
        kinds[kind]["count"] += 1
        kinds[kind]["bytes"] += size
        kinds[kind]["tokens"] += toks
        with open(p, "rb") as fh:
            h = hashlib.sha256(fh.read()).hexdigest()
        by_hash[h].append(p)
        rows.append(
            {
                "path": os.path.relpath(p, root),
                "abs": p,
                "kind": kind,
                "bytes": size,
                "tokens": toks,
                "dims": dims,
                "hash": h,
            }
        )

    dup_groups = [v for v in by_hash.values() if len(v) > 1]
    tok_by_path = {r["abs"]: r for r in rows}
    dup_files = sum(len(g) - 1 for g in dup_groups)
    dup_tokens = sum(tok_by_path[p]["tokens"] for g in dup_groups for p in g[1:])
    dup_images = sum(1 for g in dup_groups for p in g[1:] if tok_by_path[p]["kind"] == "image")

    total_files = len(rows)
    material = sum(r["tokens"] for r in rows)
    img = kinds["image"]
    text_tokens = kinds["text"]["tokens"]

    print(f"# Input inventory: {', '.join(a.dirs)}\n")
    print("| Kind | Files | Size | Est. tokens if all loaded |")
    print("| --- | ---: | ---: | ---: |")
    for kind in ("image", "text", "other"):
        v = kinds[kind]
        print(f"| {kind} | {v['count']} | {v['bytes'] / 1e6:.1f} MB | {k(v['tokens'])} |")
    print(f"| **total** | **{total_files}** | | **{k(material)}** |\n")

    print(
        f"- byte-identical duplicates: {dup_files} files in {len(dup_groups)} groups "
        f"({dup_images} images), ~{k(dup_tokens)} tokens if loaded"
    )
    if img["count"]:
        print(f"- images average ~{k(img['tokens'] / img['count'])} tokens each when viewed")
    empties = [r["path"] for r in rows if r["kind"] == "text" and r["bytes"] < 50]
    if empties:
        print(
            f"- near-empty text files (<50 bytes): {len(empties)} -- e.g. {', '.join(empties[:5])}"
        )
    others = [r["path"] for r in rows if r["kind"] == "other"]
    if others:
        print(f"- files of other types (not sized): {len(others)} -- e.g. {', '.join(others[:5])}")

    print("\n**Largest files by estimated tokens**\n")
    for r in sorted(rows, key=lambda r: -r["tokens"])[: a.top]:
        dims = f" {r['dims'][0]}x{r['dims'][1]}" if r["dims"] else ""
        print(f"- {k(r['tokens'])} [{r['kind']}{dims}] {r['path']}")

    if dup_groups:
        print("\n**Duplicate groups (first kept, rest redundant)**\n")
        for g in sorted(dup_groups, key=len, reverse=True)[: a.top]:
            print(
                f"- {len(g)}x {os.path.basename(g[0])} -- also: "
                + ", ".join(os.path.basename(p) for p in g[1:4])
                + (" ..." if len(g) > 4 else "")
            )

    if a.cited_by:
        corpus = []
        for c in a.cited_by:
            with open(os.path.expanduser(c), encoding="utf-8", errors="replace") as fh:
                corpus.append(fh.read())
        corpus = "\n".join(corpus)
        used = [r for r in rows if os.path.basename(r["abs"]) in corpus]
        unused = [r for r in rows if r not in used]
        u_img = sum(1 for r in unused if r["kind"] == "image")
        print(f"\n**Used vs. present** (basename match against {len(a.cited_by)} record(s))\n")
        print(
            f"- cited: {len(used)} of {total_files} files; "
            f"uncited: {len(unused)} ({u_img} images), "
            f"~{k(sum(r['tokens'] for r in unused))} tokens if loaded"
        )
        for r in unused[: a.top]:
            print(f"  - uncited: {r['path']}")

    n_cites = 0
    if a.citations:
        print("\n**Citations to check**\n")
        for c in a.citations:
            n, u = count_citations(c)
            n_cites += u
            print(f"- {c}: {n} references, {u} distinct")

    # Cost scenarios
    units = total_files + n_cites
    per_unit_turns = units + 10
    per_unit = estimate(per_unit_turns, a.base_context, material)
    distinct_material = material - dup_tokens
    batched_turns = math.ceil(units / a.batch) + 10
    # scripts return summaries, not whole files; images not viewed
    batched_material = text_tokens * 0.25
    batched = estimate(batched_turns, a.base_context, batched_material)

    print("\n**Cost estimate for one agent working through all of it** (reasoned, not measured)\n")
    print(
        f"Units: {total_files} files + {n_cites} distinct citations = {units}. "
        f"Base context {k(a.base_context)}.\n"
    )
    print("| Way of working | Turns | Material in context | Tokens processed |")
    print("| --- | ---: | ---: | ---: |")
    print(
        f"| per-unit: one turn per file/citation, everything viewed | {per_unit_turns} | "
        f"{k(material)} | ~{k(per_unit)} |"
    )
    print(
        f"| per-unit, duplicates removed first | {per_unit_turns - dup_files} | "
        f"{k(distinct_material)} | "
        f"~{k(estimate(per_unit_turns - dup_files, a.base_context, distinct_material))} |"
    )
    print(
        f"| batched by script, images not viewed, summaries only | {batched_turns} | "
        f"{k(batched_material)} | ~{k(batched)} |"
    )
    print(
        "\nTreat these as orders of magnitude. "
        "The batched row is a floor: it assumes scripts return only "
        "summaries and no image is viewed. "
        "Calibrate against a measured run with transcript_cost.py."
    )

    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "kinds": kinds,
                    "files": rows,
                    "duplicate_groups": dup_groups,
                    "citations": n_cites,
                    "estimates": {"per_unit": per_unit, "batched": batched},
                },
                fh,
                indent=1,
            )


if __name__ == "__main__":
    sys.exit(main())
