#!/usr/bin/env python3
"""Check that an architect recorded reading and grouping every item.

    read_check.py <coverage.json> <content-inventory.csv>
        [--groups <content-groups.md>] [--save-lock <lock.json> | --lock <lock.json>]

The content inventory sheet has one row per item, with at least the columns
`id`, `holds` (what the item contains, from reading it) and `content_group`
(the group its content puts it in). Every item in coverage.json needs a row
with a non-empty `holds` and `content_group`. Prints a summary, lists every
item with no row, an empty `holds` or an empty `content_group`, and every row
whose id isn't in coverage.json, and exits 1 if there are any. It names items
by id only, so its output can go back to an architect who hasn't seen paths.

The lock fixes the content groups before the architect sees the existing
organization. --save-lock, once the check passes, records each item's
`content_group` and, with --groups, the SHA-256 of content-groups.md. --lock
compares the sheet (and --groups) with a saved lock, lists every item whose
group changed, and exits 1 if anything did.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("coverage")
    ap.add_argument("sheet")
    ap.add_argument("--groups", help="the architect's content-groups.md, to lock with the sheet")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--save-lock", help="write the lock once the check passes")
    mode.add_argument("--lock", help="compare the sheet with a saved lock")
    a = ap.parse_args(argv)
    groups_md = Path(a.groups) if a.groups else None
    if groups_md and not groups_md.is_file():
        print(f"not a file: {groups_md}", file=sys.stderr)
        return 2
    cov = json.loads(Path(a.coverage).read_text(encoding="utf-8"))
    sheet = Path(a.sheet)
    if not sheet.is_file():
        print(f"not a file: {sheet}", file=sys.stderr)
        return 2
    with sheet.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not {"id", "holds", "content_group"} <= set(reader.fieldnames):
            print("the sheet needs the columns id, holds and content_group", file=sys.stderr)
            return 2
        holds: dict[str, str] = {}
        groups: dict[str, str] = {}
        for row in reader:
            rid = (row["id"] or "").strip()
            holds[rid] = holds.get(rid, "") or (row["holds"] or "").strip()
            groups[rid] = groups.get(rid, "") or (row["content_group"] or "").strip()
    items = cov["items"]
    unread = [i for i in items if not holds.get(i)]
    ungrouped = [i for i in items if holds.get(i) and not groups.get(i)]
    excluded = cov.get("excluded", {})
    unknown = sorted(i for i in holds if i not in items and i not in excluded)
    print(f"{len(items) - len(unread)} of {len(items)} items recorded as read")
    print(
        f"{len(items) - len(unread) - len(ungrouped)} of {len(items)} items given a content group"
    )
    for i in unread:
        print(f"not read  {i}")
    for i in ungrouped:
        print(f"no group  {i}")
    for i in unknown:
        print(f"unknown   {i}")
    failed = bool(unread or ungrouped or unknown)
    current = {i: groups[i] for i in items if groups.get(i)}
    digest = hashlib.sha256(groups_md.read_bytes()).hexdigest() if groups_md else None
    if a.save_lock:
        if failed:
            print("lock not saved: the check failed", file=sys.stderr)
            return 1
        lock = Path(a.save_lock)
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text(
            json.dumps({"groups_md_sha256": digest, "groups": current}, indent=1) + "\n",
            encoding="utf-8",
        )
        print(f"lock saved: {lock}")
    elif a.lock:
        saved = json.loads(Path(a.lock).read_text(encoding="utf-8"))
        changed = sorted(
            i
            for i in saved["groups"].keys() | current.keys()
            if saved["groups"].get(i) != current.get(i)
        )
        for i in changed:
            print(f"changed   {i}  {saved['groups'].get(i, '')!r} -> {current.get(i, '')!r}")
        md_changed = bool(
            groups_md and saved.get("groups_md_sha256") and saved["groups_md_sha256"] != digest
        )
        if md_changed:
            print(f"changed   {groups_md.name} since the lock")
        print(f"{len(changed)} content groups changed since the lock")
        failed = failed or bool(changed) or md_changed
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
