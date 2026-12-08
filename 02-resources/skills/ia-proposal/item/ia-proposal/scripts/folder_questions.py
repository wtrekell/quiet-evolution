#!/usr/bin/env python3
"""List the questions a body of material's folder names raise, before drafting.

    folder_questions.py <inventory.json> [--term WORD ...]

Reads the inventory that inventory.py wrote and prints, as markdown, the folder
facts only the person can explain. Every finding comes from paths and content
hashes, so no file is opened.

- Layouts that share content: top-level folders holding copies of each other.
- Same content under different names: the topmost folder pairs that share at
  least half their contents but whose names differ beyond numbering and plurals.
- Near-identical names: folder names that differ by a letter or two.
- Names that say nothing: folder names made only of generic words.
- Folders named with a term: folder names containing a word the person's goals
  or constraints use (--term, repeatable).
"""

from __future__ import annotations

import argparse
import difflib
import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True

GENERIC = {
    "project",
    "product",
    "misc",
    "miscellaneous",
    "other",
    "stuff",
    "untitled",
    "new",
    "folder",
    "file",
    "temp",
    "tmp",
    "old",
    "backup",
    "copy",
    "pending",
    "item",
    "thing",
}
MIN_SHARED = 5
MIN_OVERLAP = 0.5
MIN_SIMILARITY = 0.85


def name_key(name: str) -> str:
    """A folder name with numbering, version marks, punctuation and plurals removed."""
    s = name.lower()
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\b(v|ver|version|opt|option|part|draft|rev|r|m)\s*\.?\s*[\d.]+\b", " ", s)
    s = re.sub(r"[\d#_~\-–.,()&+]+", " ", s)
    s = re.sub(r"\b(\w{3,}?)s\b", r"\1", s)
    s = re.sub(r"\b[a-z]\b", " ", s)
    return " ".join(s.split())


def base(folder: str) -> str:
    return folder.rsplit("/", 1)[-1]


def within(outer: str, inner: str) -> bool:
    return inner == outer or inner.startswith(outer + "/")


def load(inventory: Path) -> tuple[dict[str, set[str]], dict[str, int]]:
    items = json.loads(inventory.read_text(encoding="utf-8"))["items"]
    contents: dict[str, set[str]] = defaultdict(set)
    files: Counter[str] = Counter()
    for r in items:
        parts = r["path"].split("/")[:-1]
        for i in range(len(parts)):
            folder = "/".join(parts[: i + 1])
            contents[folder].add(r["sha256"])
            files[folder] += 1
    return dict(contents), dict(files)


def shared_layouts(contents: dict[str, set[str]]) -> list[tuple[str, str, int]]:
    tops = sorted(f for f in contents if "/" not in f)
    pairs = []
    for a, b in itertools.combinations(tops, 2):
        n = len(contents[a] & contents[b])
        if n:
            pairs.append((a, b, n))
    return sorted(pairs, key=lambda p: (-p[2], p[0], p[1]))


def renamed(contents: dict[str, set[str]]) -> list[tuple[str, str, int, float]]:
    where: dict[str, set[str]] = defaultdict(set)
    for folder, hashes in contents.items():
        for h in hashes:
            where[h].add(folder)
    shared: Counter[tuple[str, str]] = Counter()
    for folders in where.values():
        for a, b in itertools.combinations(sorted(folders), 2):
            if not within(a, b):
                shared[(a, b)] += 1
    candidates = []
    for (a, b), n in shared.items():
        overlap = n / len(contents[a] | contents[b])
        if n >= MIN_SHARED and overlap >= MIN_OVERLAP:
            candidates.append((a.count("/") + b.count("/"), -n, a, b, overlap))
    candidates.sort()
    kept: list[tuple[str, str]] = []
    out = []
    for _, n, a, b, overlap in candidates:
        if any((within(x, a) and within(y, b)) or (within(x, b) and within(y, a)) for x, y in kept):
            continue
        kept.append((a, b))
        if name_key(base(a)) != name_key(base(b)):
            out.append((a, b, -n, round(overlap, 2)))
    return out


def near_names(folders: list[str]) -> list[tuple[str, str]]:
    by_key: dict[str, set[str]] = defaultdict(set)
    for f in folders:
        k = name_key(base(f))
        if k:
            by_key[k].add(base(f))
    keys = sorted(by_key)
    out = []
    for a, b in itertools.combinations(keys, 2):
        if a in b or b in a:
            continue
        if difflib.SequenceMatcher(None, a, b).ratio() >= MIN_SIMILARITY:
            out.append((sorted(by_key[a])[0], sorted(by_key[b])[0]))
    return out


def empty_names(files: dict[str, int]) -> list[tuple[str, int]]:
    out = []
    for f in sorted(files):
        words = name_key(base(f)).split()
        if words and all(w in GENERIC for w in words):
            out.append((f, files[f]))
    return out


def term_folders(files: dict[str, int], terms: list[str]) -> list[tuple[str, str, int]]:
    out = []
    for t in terms:
        out.extend((t, f, files[f]) for f in sorted(files) if t.lower() in base(f).lower())
    return out


def render(inventory: Path, terms: list[str]) -> str:
    contents, files = load(inventory)
    lines = ["# Folder questions", ""]

    def section(title: str, rows: list[str]) -> None:
        lines.extend([f"## {title}", ""])
        lines.extend(rows or ["None found."])
        lines.append("")

    section(
        "Layouts that share content",
        [f"- `{a}` and `{b}`: {n} shared contents" for a, b, n in shared_layouts(contents)],
    )
    section(
        "Same content under different names",
        [
            f"- `{a}` and `{b}`: {n} shared contents ({o:.0%} overlap)"
            for a, b, n, o in renamed(contents)
        ],
    )
    section("Near-identical names", [f"- `{a}` and `{b}`" for a, b in near_names(sorted(files))])
    section("Names that say nothing", [f"- `{f}`: {n} files" for f, n in empty_names(files)])
    if terms:
        section(
            "Folders named with a term",
            [f"- {t}: `{f}`: {n} files" for t, f, n in term_folders(files, terms)],
        )
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("inventory")
    ap.add_argument("--term", action="append", default=[], help="a word from the goals")
    a = ap.parse_args(argv)
    inventory = Path(a.inventory).expanduser()
    if not inventory.is_file():
        print(f"not a file: {inventory}", file=sys.stderr)
        return 2
    sys.stdout.write(render(inventory, a.term))
    return 0


if __name__ == "__main__":
    sys.exit(main())
