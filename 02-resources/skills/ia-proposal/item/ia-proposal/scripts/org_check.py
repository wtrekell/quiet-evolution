#!/usr/bin/env python3
"""Test the material's existing organization against the content groups.

    org_check.py <metadata.tsv> <content-inventory.csv> --out <org-check.tsv>
        [--threshold 0.8] [--min-items 3]

metadata.tsv is the file reading_view.py writes with --meta-out: one row per
part with the item id, its path, the part's path and each classifying field or
section. The sheet holds each item's `content_group`, assigned before the
architect saw that file. Each existing scheme is a field: every metadata column,
plus `folder` (each folder above the item's path) and `name_prefix` (the first
token of the item's file name, split at `-`, `_`, `.` or a space). A cell is read
as a JSON list, as `#tag` tokens, or as a comma-separated list; terms are
lowercased with backslash escapes removed.

For each term on at least --min-items grouped items, against the content group
it overlaps most:

- precision = overlap / items with the term; recall = overlap / items in the group;
- agrees: both at least --threshold;
- splits: precision at least --threshold, recall below it (the term covers part of one group);
- merges: recall at least --threshold, precision below it (the term spans that group and others);
- scattered: both below it.

Writes one row per term to --out, sorted by field and size, and prints the
verdict counts per field and each content group that no term agrees with.
Exits 0 when the report is written, 2 on a usage error.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import PurePosixPath

sys.dont_write_bytecode = True

HASHTAG = re.compile(r"#([^\s#,]+)")
NAME_SPLIT = re.compile(r"[-_. ]")
VERDICTS = ("agrees", "splits", "merges", "scattered")


def terms_of(cell: str) -> set[str]:
    cell = cell.strip()
    if not cell:
        return set()
    values: list[str]
    if cell.startswith("["):
        try:
            loaded = json.loads(cell)
            values = [str(v) for v in loaded] if isinstance(loaded, list) else [cell]
        except json.JSONDecodeError:
            values = cell.strip("[]").split(",")
    elif "#" in cell:
        values = HASHTAG.findall(cell)
    else:
        values = cell.split(",")
    out = {v.replace("\\", "").strip().strip("'\"").strip().lower() for v in values}
    return {v for v in out if v}


def path_terms(path: str) -> dict[str, set[str]]:
    p = PurePosixPath(path)
    folders = {str(parent) for parent in p.parents if str(parent) != "."}
    prefix = NAME_SPLIT.split(p.name, maxsplit=1)[0].lower()
    return {"folder": folders, "name_prefix": {prefix} if prefix else set()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("metadata")
    ap.add_argument("sheet")
    ap.add_argument("--out", required=True)
    ap.add_argument("--threshold", type=float, default=0.8)
    ap.add_argument("--min-items", type=int, default=3)
    a = ap.parse_args(argv)
    if not 0 < a.threshold <= 1 or a.min_items < 1:
        print("--threshold must be in (0, 1] and --min-items positive", file=sys.stderr)
        return 2

    with open(a.sheet, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not {"id", "content_group"} <= set(reader.fieldnames):
            print("the sheet needs the columns id and content_group", file=sys.stderr)
            return 2
        group_of = {
            (r["id"] or "").strip(): (r["content_group"] or "").strip()
            for r in reader
            if (r["content_group"] or "").strip()
        }
    members: dict[str, set[str]] = defaultdict(set)
    for item, group in group_of.items():
        members[group].add(item)

    with open(a.metadata, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if not reader.fieldnames or not {"item", "path"} <= set(reader.fieldnames):
            print("metadata.tsv needs the columns item and path", file=sys.stderr)
            return 2
        fields = [c for c in reader.fieldnames if c not in ("item", "path", "part")]
        holders: dict[tuple[str, str], set[str]] = defaultdict(set)
        for row in reader:
            item = row["item"]
            if item not in group_of:
                continue
            found = {k: terms_of(row.get(k) or "") for k in fields}
            found.update(path_terms(row["path"]))
            for field, terms in found.items():
                for term in terms:
                    holders[(field, term)].add(item)

    rows = []
    agreeing: set[str] = set()
    counts: dict[str, Counter] = defaultdict(Counter)
    for (field, term), items in holders.items():
        if len(items) < a.min_items:
            counts[field]["below --min-items"] += 1
            continue
        overlap = Counter(group_of[i] for i in items)
        group, n = min(overlap.items(), key=lambda kv: (-kv[1], kv[0]))
        precision, recall = n / len(items), n / len(members[group])
        if precision >= a.threshold:
            verdict = "agrees" if recall >= a.threshold else "splits"
        else:
            verdict = "merges" if recall >= a.threshold else "scattered"
        if verdict == "agrees":
            agreeing.add(group)
        counts[field][verdict] += 1
        rows.append(
            [field, term, len(items), group, n, f"{precision:.2f}", f"{recall:.2f}", verdict]
        )
    rows.sort(key=lambda r: (r[0], -r[2], r[1]))

    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(
            ["field", "term", "items", "best_group", "overlap", "precision", "recall", "verdict"]
        )
        w.writerows(rows)

    print(f"{len(group_of)} grouped items, {len(members)} content groups, threshold {a.threshold}")
    for field in sorted(counts):
        parts = [
            f"{v} {counts[field][v]}" for v in (*VERDICTS, "below --min-items") if counts[field][v]
        ]
        print(f"{field}: {', '.join(parts)}")
    for group in sorted(set(members) - agreeing):
        print(f"no agreeing term  {group}  ({len(members[group])} items)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
