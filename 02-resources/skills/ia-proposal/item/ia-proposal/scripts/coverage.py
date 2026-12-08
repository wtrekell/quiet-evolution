#!/usr/bin/env python3
"""Check that every inventory item can be read as markdown before any draft starts.

    coverage.py <inventory.json> --docs <folder> --out <coverage.json>

Markdown items (.md) are read as they are. Every other item, plain text and text
data such as JSON or CSV included, needs a markdown version (.md) under --docs,
which holds a copy of the material converted in place, each item keeping its
path. A markdown version belongs to an item when all three hold:

- it sits in the item's folder under --docs, or in a folder directly inside
  that one which is not itself a folder of the material (a converter's output
  folder);
- its frontmatter has a `source` field equal to the item's file name;
- its body holds text beyond image links and whitespace.

--exclude names a file of glob patterns (one per line, matched against each item's
path; blank lines and lines starting with # are skipped). Items it matches are the
person's exclusions: they need no markdown version and are listed under "excluded".

Writes coverage.json (item id -> the path it is read from, relative to its root)
and prints a summary. Exits 1 and lists every item without a markdown version, so
a draft can't start until the material is covered.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path, PurePosixPath

sys.dont_write_bytecode = True

MARKDOWN = {".md"}
FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
SOURCE = re.compile(r"^source:[ \t]*(.*?)[ \t]*$", re.M)
IMAGE_LINK = re.compile(r"!\[[^\]]*\]\([^)]*\)")


def is_markdown(item: dict) -> bool:
    return item["ext"].lower() in MARKDOWN


def parent(rel: str) -> str:
    p = PurePosixPath(rel).parent.as_posix()
    return "" if p == "." else p


def material_folders(items: list[dict]) -> set[str]:
    """Every folder of the material, as a path relative to its root ("" is the root)."""
    folders = {""}
    for item in items:
        p = PurePosixPath(item["path"]).parent
        while p.as_posix() != ".":
            folders.add(p.as_posix())
            p = p.parent
    return folders


def source_and_body(text: str) -> tuple[str | None, str]:
    m = FRONTMATTER.match(text)
    if not m:
        return None, text
    s = SOURCE.search(m.group(1))
    source = None
    if s:
        source = s.group(1)
        if len(source) >= 2 and source[0] == source[-1] and source[0] in "'\"":
            source = source[1:-1]
    return source or None, text[m.end() :]


def text_versions(docs: Path, folders: set[str]) -> dict[tuple[str, str], list[str]]:
    """Map (item folder, source file name) to the markdown versions that name it."""
    index: dict[tuple[str, str], list[str]] = {}
    for f in sorted(docs.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in MARKDOWN:
            continue
        rel = f.relative_to(docs).as_posix()
        if any(p.startswith(".") for p in PurePosixPath(rel).parts):
            continue
        source, body = source_and_body(f.read_text(encoding="utf-8", errors="replace"))
        if source is None or not IMAGE_LINK.sub("", body).strip():
            continue
        folder = parent(rel)
        if folder not in folders:
            folder = parent(folder)
            if folder not in folders:
                continue
        index.setdefault((folder, source), []).append(rel)
    return index


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("inventory")
    ap.add_argument("--docs", required=True, help="folder holding the markdown versions")
    ap.add_argument("--out", required=True, help="where to write coverage.json")
    ap.add_argument("--exclude", help="file of glob patterns for items the person excluded")
    a = ap.parse_args(argv)
    inv = json.loads(Path(a.inventory).read_text(encoding="utf-8"))
    docs = Path(a.docs).expanduser().resolve()
    if not docs.is_dir():
        print(f"not a folder: {docs}", file=sys.stderr)
        return 2
    patterns: list[str] = []
    if a.exclude:
        ex = Path(a.exclude).expanduser()
        if not ex.is_file():
            print(f"not a file: {ex}", file=sys.stderr)
            return 2
        lines = ex.read_text(encoding="utf-8").splitlines()
        patterns = [ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")]
    index = text_versions(docs, material_folders(inv["items"]))
    excluded: dict[str, dict] = {}
    covered: dict[str, dict] = {}
    missing: list[dict] = []
    for item in inv["items"]:
        if any(fnmatch.fnmatchcase(item["path"], p) for p in patterns):
            excluded[item["id"]] = {"path": item["path"]}
            continue
        if is_markdown(item):
            covered[item["id"]] = {"path": item["path"], "root": "material"}
            continue
        hits = index.get((parent(item["path"]), PurePosixPath(item["path"]).name), [])
        if hits:
            covered[item["id"]] = {"path": hits[0], "root": "docs", "all": hits}
        else:
            missing.append(item)
    unreadable = []
    for u in inv.get("unreadable", []):
        if any(fnmatch.fnmatchcase(u["path"], p) for p in patterns):
            excluded[u["id"]] = {"path": u["path"]}
        else:
            unreadable.append(u)
    out = Path(a.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "material": inv.get("root"),
                "docs": str(docs),
                "items": covered,
                "missing": [m["id"] for m in missing],
                "excluded": excluded,
                "unreadable": [u["id"] for u in unreadable],
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    total = len(inv["items"]) + len(inv.get("unreadable", []))
    print(
        f"{len(covered)} of {total - len(excluded)} items can be read as markdown, {len(excluded)} excluded"
    )
    for m in missing:
        print(f"no markdown version  {m['id']}  {m['path']}")
    for u in unreadable:
        print(f"unreadable           {u['id']}  {u['path']}")
    return 1 if missing or unreadable else 0


if __name__ == "__main__":
    sys.exit(main())
