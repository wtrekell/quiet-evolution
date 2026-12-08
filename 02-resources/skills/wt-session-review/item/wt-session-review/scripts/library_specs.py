#!/usr/bin/env python3
"""Write a capture spec (item.json) for every item in a versioned item library.

The library is a folder that keeps each version of each item as a copy:

- README.md lists each item under a "#### `<category>` / <name>" heading followed by a table
  of its versions, one row per version starting "| v" that names the version's folder in
  backticks, or as one row of a single-version table:
  "| `<category>` | `<name>` | <version> | `<version folder>` |". Items listed after the
  heading that starts "## 4." (the deleted items) are left out.
- A version folder is <category>/<YYMMDD-hhmmss>/<name>_v<version>, holding the captured files.
- manifest.json is a list of {"rel_path": <version folder>, "original_path": <path>}, the path
  each version was copied from.

Each item gets <OUT>/<name>/item.json, a self-contained capture target for capture_item.py
(capture_item.py ROOT <name> --into OUT_DIR). A name shared by items of two types becomes
<name>-<type> for each, with the type in the singular. The type comes from the library
category and the item name:

  skills -> skills          role-prompts -> role-prompts
  hooks  -> hooks, or settings for a name ending in "settings"
  agents -> rules (name has "rule-"), claude-md, agents-md or gemini-md (name ends in
            that file's name), else subagents

The spec's paths are every original path of every version (a file as it is; a folder's
captured file names under it, or the whole folder for a bundle such as a skill), plus the
item's file names wherever they are copied (*/skills/<name>/*, */rules/<file>,
*/agents/<file>, */hooks/<file>). A path under a dotfiles/<tool>/ folder also matches where it
is linked in the home folder: <...>/dotfiles/<tool>/.claude/x is also ~/.claude/x. Its terms
are the item's own name, only when it holds a hyphen, so a one-word name such as "python" never
matches every mention of the word. Instruction files (CLAUDE.md, AGENTS.md, GEMINI.md),
settings and role prompts match by path only. The "library" key keeps the type, category and
version folders; item_history.py dates the versions from their folder names.

Usage:
    library_specs.py LIBRARY_DIR OUT_DIR
"""

import collections
import json
import os
import re
import sys

ROW_RE = re.compile(r"^\| `([^`]+)` \| `([^`]+)` \|.*\| `([^`]+/[^`]+_v[\d.]+)` \|\s*$")
HEADING_RE = re.compile(r"^#### `([^`]+)` / (\S+)")
PATH_RE = re.compile(r"`((?:agents|hooks|skills|role-prompts)/[^`]+_v[\d.]+)`")


def lineages(readme):
    """{(category, name): [version folders]} for every item before the deleted-items section."""
    items, current = collections.defaultdict(list), None
    for line in readme.splitlines():
        if line.startswith("## 4."):
            break
        heading = HEADING_RE.match(line)
        if heading:
            current = (heading.group(1), heading.group(2))
            continue
        row = ROW_RE.match(line)
        if row:
            items[(row.group(1), row.group(2))].append(row.group(3))
            continue
        if current and line.startswith("| v"):
            found = PATH_RE.search(line)
            if found:
                items[current].append(found.group(1))
        elif line.startswith("#"):
            current = None
    return items


def linked(path):
    """The home-folder path a dotfiles path is linked to: <...>/dotfiles/<tool>/<rest> -> ~/<rest>,
    or None for any other path."""
    found = re.search(r"/dotfiles/[^/]+/(\.[^/].*)$", path)
    return os.path.join(os.path.expanduser("~"), found.group(1)) if found else None


def item_type(category, name):
    if category in ("skills", "role-prompts"):
        return category
    if category == "hooks":
        return "settings" if name.endswith("settings") else "hooks"
    if "rule-" in name:
        return "rules"
    for suffix, kind in (
        ("-claude-local-md", "claude-md"),
        ("-claude-md", "claude-md"),
        ("-agents-md", "agents-md"),
        ("-gemini-md", "gemini-md"),
    ):
        if name.endswith(suffix):
            return kind
    return "subagents"


def spec(category, name, versions, manifest, files):
    kind = item_type(category, name)
    paths = set()
    for rel in versions:
        captured = [f for f in files.get(rel, []) if f != "ORIGIN.txt"]
        original = (manifest.get(rel) or {}).get("original_path") or ""
        if original.startswith("/"):
            bundle = kind == "subagents" and not os.path.splitext(original)[1] and len(captured) > 1
            if kind == "skills" or bundle:
                paths |= {original, original.rstrip("/") + "/*"}
            elif os.path.splitext(original)[1]:
                paths.add(original)
            else:
                paths |= {"%s/%s" % (original.rstrip("/"), f) for f in captured}
        for f in captured:
            if kind == "rules":
                paths.add("*/rules/" + f)
            elif kind == "subagents" and f.endswith(".md"):
                paths.add("*/agents/" + f)
            elif kind == "hooks":
                paths.add("*/hooks/" + f)
    base = re.sub(r"^(agy-)?(rule|hook)-", "", name) if kind in ("rules", "hooks") else name
    if kind == "skills":
        paths.add("*/skills/%s/*" % name)
    paths |= {linked(p) for p in paths if linked(p)}
    path_only = kind in ("claude-md", "agents-md", "gemini-md", "settings", "role-prompts")
    terms = [] if path_only or "-" not in base else [base]
    library = {"type": kind, "category": category, "versions": sorted(versions)}
    return kind, {
        "name": name,
        "terms": terms,
        "paths": sorted(paths),
        "exclude": [],
        "library": library,
    }


def merge(items, manifest, files):
    """{folder name: spec}, one per (type, name); a name shared by two types gets its type."""
    merged = {}
    for (category, name), versions in items.items():
        kind, s = spec(category, name, versions, manifest, files)
        if (kind, name) in merged:
            old = merged[(kind, name)]
            old["paths"] = sorted(set(old["paths"]) | set(s["paths"]))
            old["library"]["versions"] = sorted(set(old["library"]["versions"]) | set(versions))
        else:
            merged[(kind, name)] = s
    shared = collections.Counter(name for _, name in merged)
    out = {}
    for (kind, name), s in sorted(merged.items()):
        if shared[name] > 1:
            s["name"] = "%s-%s" % (name, kind.rstrip("s"))
        out[s["name"]] = s
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__.split("Usage:")[1].strip())
    lib, out = (os.path.abspath(os.path.expanduser(a)) for a in sys.argv[1:])
    with open(os.path.join(lib, "README.md"), encoding="utf-8") as f:
        items = lineages(f.read())
    with open(os.path.join(lib, "manifest.json"), encoding="utf-8") as f:
        manifest = {r["rel_path"]: r for r in json.load(f)}
    files = collections.defaultdict(list)
    for rel in manifest:
        folder = os.path.join(lib, rel)
        if os.path.isdir(folder):
            for root, _, names in os.walk(folder):
                files[rel] += [os.path.relpath(os.path.join(root, n), folder) for n in names]
    specs = merge(items, manifest, files)
    for name, s in specs.items():
        path = os.path.join(out, name, "item.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(s, f, indent=2)
            f.write("\n")
    counts = collections.Counter(s["library"]["type"] for s in specs.values())
    print("%d items: %s" % (len(specs), dict(sorted(counts.items()))))


if __name__ == "__main__":
    main()
