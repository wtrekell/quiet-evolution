#!/usr/bin/env python3
"""Inventory a body of material for an IA proposal.

    inventory.py <folder> --out <inventory.json> [--blind-out <inventory-blind.json>]

Writes one record per file to the JSON file and prints a summary to stdout.
--blind-out also writes a copy with no paths, no root and no per-folder counts,
for architects who must group the content before they see its folders.
Each record has a stable ID (from the file's path relative to the folder, so it
survives reruns and additions), the path, a kind, the extension, the size, the
modification date and a SHA-256 content hash. Hidden files and folders are
skipped and counted; symbolic links are not followed; files that can't be read
are listed. The folder itself is never written to.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

KINDS = {
    "markdown": {".md", ".markdown", ".mdx"},
    "text": {".txt", ".rst", ".org", ".adoc", ".tex"},
    "document": {
        ".pdf",
        ".docx",
        ".doc",
        ".odt",
        ".rtf",
        ".pages",
        ".epub",
        ".html",
        ".htm",
        ".shtml",
    },
    "data": {
        ".csv",
        ".tsv",
        ".xlsx",
        ".xls",
        ".ods",
        ".numbers",
        ".json",
        ".jsonl",
        ".yaml",
        ".yml",
        ".xml",
        ".db",
        ".sqlite",
    },
    "presentation": {".pptx", ".ppt", ".key", ".odp"},
    "image": {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".heic", ".tif", ".tiff", ".bmp"},
    "audio": {".mp3", ".m4a", ".wav", ".aac", ".flac", ".ogg"},
    "video": {".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv"},
    "code": {
        ".py",
        ".js",
        ".ts",
        ".tsx",
        ".jsx",
        ".sh",
        ".rb",
        ".go",
        ".rs",
        ".java",
        ".c",
        ".h",
        ".cpp",
        ".swift",
        ".sql",
        ".css",
        ".asp",
        ".php",
        ".inc",
    },
    "design": {".psd", ".psb", ".ai", ".sketch", ".fig", ".xd", ".rp", ".eps", ".indd"},
    "font": {".ttf", ".otf", ".woff", ".woff2", ".eot"},
    "archive": {".zip", ".tar", ".gz", ".tgz", ".7z", ".rar"},
}
KIND_OF = {ext: kind for kind, exts in KINDS.items() for ext in exts}


def item_id(rel: str) -> str:
    return "i-" + hashlib.sha1(rel.encode("utf-8")).hexdigest()[:10]  # noqa: S324 id, not security


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def walk(root: Path) -> tuple[list[dict], list[dict], dict[str, int]]:
    items, unreadable = [], []
    skipped = {"hidden": 0, "symlinks": 0}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        kept = []
        for d in sorted(dirnames):
            if d.startswith("."):
                skipped["hidden"] += 1
            elif os.path.islink(os.path.join(dirpath, d)):
                skipped["symlinks"] += 1
            else:
                kept.append(d)
        dirnames[:] = kept
        for name in sorted(filenames):
            full = Path(dirpath) / name
            rel = full.relative_to(root).as_posix()
            if name.startswith("."):
                skipped["hidden"] += 1
                continue
            if full.is_symlink():
                skipped["symlinks"] += 1
                continue
            ext = full.suffix.lower()
            try:
                st = full.stat()
                digest = sha256(full)
            except OSError as e:
                unreadable.append({"id": item_id(rel), "path": rel, "error": e.strerror or str(e)})
                continue
            items.append(
                {
                    "id": item_id(rel),
                    "path": rel,
                    "kind": KIND_OF.get(ext, "other"),
                    "ext": ext,
                    "bytes": st.st_size,
                    "modified": datetime.fromtimestamp(st.st_mtime, timezone.utc)
                    .date()
                    .isoformat(),
                    "sha256": digest,
                }
            )
    items.sort(key=lambda r: r["path"])
    return items, unreadable, skipped


def summarize(items: list[dict], unreadable: list[dict], skipped: dict[str, int]) -> dict:
    by_hash = defaultdict(list)
    for r in items:
        by_hash[r["sha256"]].append(r["id"])
    dupes = [ids for ids in by_hash.values() if len(ids) > 1]
    top = Counter(r["path"].split("/", 1)[0] if "/" in r["path"] else "." for r in items)
    years = Counter(r["modified"][:4] for r in items)
    return {
        "items": len(items),
        "bytes": sum(r["bytes"] for r in items),
        "by_kind": dict(sorted(Counter(r["kind"] for r in items).items())),
        "by_top_folder": dict(sorted(top.items())),
        "by_modified_year": dict(sorted(years.items())),
        "duplicate_groups": len(dupes),
        "duplicate_items": sum(len(g) for g in dupes),
        "unreadable": len(unreadable),
        "skipped": skipped,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folder")
    ap.add_argument(
        "--out", required=True, help="where to write the full inventory (outside the folder)"
    )
    ap.add_argument(
        "--blind-out", help="where to write the inventory without paths (outside the folder)"
    )
    a = ap.parse_args(argv)
    root = Path(a.folder).expanduser().resolve()
    out = Path(a.out).expanduser().resolve()
    blind = Path(a.blind_out).expanduser().resolve() if a.blind_out else None
    if not root.is_dir():
        print(f"not a folder: {root}", file=sys.stderr)
        return 2
    for target in (out, blind):
        if target and (target == root or root in target.parents):
            print(
                "--out and --blind-out must be outside the folder being inventoried",
                file=sys.stderr,
            )
            return 2
    items, unreadable, skipped = walk(root)
    ids = [r["id"] for r in items + unreadable]
    if len(ids) != len(set(ids)):
        print("item ID collision; report this as a bug", file=sys.stderr)
        return 1
    summary = summarize(items, unreadable, skipped)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {"root": str(root), "summary": summary, "items": items, "unreadable": unreadable},
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    if blind:
        blind_summary = {k: v for k, v in summary.items() if k != "by_top_folder"}
        blind_items = [{k: v for k, v in r.items() if k != "path"} for r in items]
        blind_unreadable = [{k: v for k, v in r.items() if k != "path"} for r in unreadable]
        blind.parent.mkdir(parents=True, exist_ok=True)
        blind.write_text(
            json.dumps(
                {"summary": blind_summary, "items": blind_items, "unreadable": blind_unreadable},
                indent=1,
            )
            + "\n",
            encoding="utf-8",
        )
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
