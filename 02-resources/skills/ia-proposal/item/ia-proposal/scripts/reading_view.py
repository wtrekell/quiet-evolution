#!/usr/bin/env python3
"""Build the compact reading view architects read instead of the raw markdown versions.

    reading_view.py <inventory.json> <coverage.json> --out <folder> --meta-out <metadata.tsv>
        [--keep-fields title,author,date] [--meta-fields tags,category]
        [--meta-sections "Relevant Tags,Tags"] [--ocr-heading "Text in the image"]
        [--threshold 0.6] [--min-chars 4] [--batch-bytes 60000]

Reads every item coverage.json lists (excluded items are skipped) and writes the
same content with the repetition taken out, in batches small enough to read in
one go:

- Items are shown by id only. Paths, file names and folder names are left out,
  and a multi-file item numbers its parts (`part: 2 of 5`), because they carry
  an existing organization that architects test against the content after
  grouping it, not before.
- Frontmatter keeps only the fields named in --keep-fields; converter metadata
  (byte counts, model, version, run timestamps) is dropped. Fields that classify
  an item (tags, categories, projects) belong in --meta-fields instead.
- Body sections named in --meta-sections (tag lists written into the text) are
  taken out of the view. A section starts at a heading with that name, or at a
  line holding only that name in bold (`**Relevant Tags:**`). A heading section
  ends at the next heading of its level or higher; a bold-label section ends at
  the first blank line after its content, a heading or another bold label.
- With --hashtag-lines, any other line made only of `#tag` tokens is taken out
  of the view too (column `hashtags`).
- Image links keep their alt text as `[image: …]`; the path is dropped. A link to
  another item's markdown becomes `[text → <item id>]`, so items stay connected.
- The OCR section (--ocr-heading) keeps only lines that are mostly new: a line is
  dropped when the share of its character trigrams already found in the rest of
  its file, or in a file that links to it, is at least --threshold, or when it has
  fewer than --min-chars letters and digits. Character trigrams still match text
  that OCR has misspelled. Every dropped line goes to dropped-ocr.tsv with its
  score, so the cut can be checked.
- An item is written right after the first item that links to it, so a note is
  followed by the images it shows.

Writes <folder>/batch-NN.md, <folder>/index.json (batch -> item ids, item id ->
batches) and <folder>/dropped-ocr.tsv (parts by number, not path), and writes
--meta-out, which must be outside <folder>: one row per part with the item id,
its path, the part's path, and each --meta-fields and --meta-sections value.
Then prints a summary. Exits 2 on a usage error or an unreadable markdown
version.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.dont_write_bytecode = True

FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
FIELD = re.compile(r"^([A-Za-z0-9_-]+):[ \t]*(.*?)[ \t]*$")
IMAGE_LINK = re.compile(r"!\[([^\]]*)\]\(([^)]*)\)")
LINK = re.compile(r"(?<!!)\[([^\]]*)\]\(([^)\s]*)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
FENCE = re.compile(r"^[ \t]*(```|~~~)")
BOLD_LABEL = re.compile(r"^[ \t]*\*\*([^*]+)\*\*[ \t]*:?[ \t]*$")
HASHTAG_LINE = re.compile(r"^[ \t]*#[^\s#]+(?:[ \t,]+#[^\s#]+)*[ \t,]*$")
NON_ALNUM = re.compile(r"[^0-9a-z]+")
BLANKS = re.compile(r"\n{3,}")


@dataclass
class Part:
    item: str
    path: Path  # absolute path of the markdown file
    label: str  # path of the markdown file, relative to its root (metadata.tsv only)
    number: int = 1  # position among the item's parts
    fields: dict[str, str] = field(default_factory=dict)
    meta: dict[str, str] = field(default_factory=dict)
    body: str = ""
    ocr: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)  # item ids this part links to


def normalize(text: str) -> str:
    return NON_ALNUM.sub(" ", text.lower()).strip()


def trigrams(text: str) -> set[str]:
    t = normalize(text)
    return {t[i : i + 3] for i in range(len(t) - 2)}


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    m = FRONTMATTER.match(text)
    if not m:
        return {}, text
    fields: dict[str, str] = {}
    items: dict[str, list[str]] = {}
    key = None
    for line in m.group(1).splitlines():
        f = FIELD.match(line)
        if f:
            key = f.group(1)
            fields[key] = f.group(2)
        elif key and line[:1] in (" ", "\t", "-") and line.strip():
            # A block-style value (a "- item" list) continues on the lines below its key.
            items.setdefault(key, []).append(line.strip().removeprefix("- ").strip())
    for key, values in items.items():
        if not fields[key]:
            fields[key] = "[" + ", ".join(values) + "]"
    return fields, text[m.end() :]


def split_section(body: str, heading: str) -> tuple[str, list[str]]:
    """Remove the section titled `heading` and return its lines, without fences."""
    lines = body.splitlines()
    out: list[str] = []
    section: list[str] = []
    level = 0
    in_fence = False
    for line in lines:
        h = None if in_fence else HEADING.match(line)
        if level:
            if h and len(h.group(1)) <= level:
                level = 0
            else:
                if FENCE.match(line):
                    in_fence = not in_fence
                elif line.strip():
                    section.append(line.strip())
                continue
        if h and h.group(2).strip().lower() == heading.lower():
            level = len(h.group(1))
            continue
        if FENCE.match(line):
            in_fence = not in_fence
        out.append(line)
    return "\n".join(out), section


def bold_label(line: str) -> str | None:
    """The label of a line that holds only bold text, such as `**Relevant Tags:**`."""
    m = BOLD_LABEL.match(line)
    return m.group(1).replace("\\", "").strip().rstrip(":").strip().lower() if m else None


def split_labeled(body: str, name: str) -> tuple[str, list[str]]:
    """Remove every section called `name`, by heading or bold label, and return its lines."""
    body, section = split_section(body, name)
    out: list[str] = []
    inside = seen = False
    for line in body.splitlines():
        if inside:
            ends = HEADING.match(line) or bold_label(line) is not None
            if ends or (not line.strip() and seen):
                inside = False
            else:
                if line.strip():
                    section.append(line.strip())
                    seen = True
                continue
        if bold_label(line) == name.lower():
            inside, seen = True, False
            continue
        out.append(line)
    return "\n".join(out), section


def resolve(target: str, base: Path) -> Path | None:
    if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
        return None
    return (base.parent / target.split("#", 1)[0]).resolve()


def rewrite_links(body: str, part: Part, owner: dict[Path, str]) -> str:
    def image(m: re.Match[str]) -> str:
        alt = m.group(1).strip()
        return f"[image: {alt}]" if alt else ""

    def link(m: re.Match[str]) -> str:
        text, target = m.group(1).strip(), m.group(2)
        if re.match(r"^https?://", target, re.I):
            return m.group(0)
        p = resolve(target, part.path)
        if p is not None and p in owner and owner[p] != part.item:
            part.links.append(owner[p])
            return f"[{text} → {owner[p]}]"
        return text

    body = IMAGE_LINK.sub(image, body)
    body = LINK.sub(link, body)
    return BLANKS.sub("\n\n", body).strip()


def load_parts(
    inv: dict,
    cov: dict,
    keep: list[str],
    meta: list[str],
    sections: list[str],
    hashtags: bool,
    ocr_heading: str,
) -> tuple[list[str], dict[str, list[Part]], dict[str, str]]:
    roots = {"material": Path(cov["material"]), "docs": Path(cov["docs"])}
    paths = {i["id"]: i["path"] for i in inv["items"]}
    order = [i["id"] for i in inv["items"] if i["id"] in cov["items"]]
    parts: dict[str, list[Part]] = {}
    owner: dict[Path, str] = {}
    for iid in order:
        entry = cov["items"][iid]
        root = roots[entry["root"]]
        files = entry.get("all") or [entry["path"]]
        parts[iid] = []
        for n, rel in enumerate(sorted(files), 1):
            p = (root / rel).resolve()
            parts[iid].append(Part(iid, p, rel, n))
            owner[p] = iid
    for plist in parts.values():
        for part in plist:
            text = part.path.read_text(encoding="utf-8", errors="replace")
            fields, body = split_frontmatter(text)
            part.fields = {
                k: fields[k] for k in keep if fields.get(k) not in (None, "", "[]", "''", '""')
            }
            part.meta = {k: fields.get(k, "") for k in meta}
            for name in sections:
                body, lines = split_labeled(body, name)
                part.meta[name] = " ".join(lines)
            if hashtags:
                lines = body.splitlines()
                part.meta["hashtags"] = " ".join(x.strip() for x in lines if HASHTAG_LINE.match(x))
                body = "\n".join(x for x in lines if not HASHTAG_LINE.match(x))
            body, part.ocr = split_section(body, ocr_heading)
            part.body = rewrite_links(body, part, owner)
    return order, parts, paths


def filter_ocr(
    parts: dict[str, list[Part]], threshold: float, min_chars: int
) -> tuple[dict[int, list[str]], list[tuple[str, str, str, str]]]:
    """Kept OCR lines per part (by id()), and the dropped lines as (item, part, score, line)."""
    linkers: dict[str, list[Part]] = {}
    for plist in parts.values():
        for part in plist:
            for target in set(part.links):
                linkers.setdefault(target, []).append(part)
    kept: dict[int, list[str]] = {}
    dropped: list[tuple[str, str, str, str]] = []
    for iid, plist in parts.items():
        context: set[str] = set()
        for linker in linkers.get(iid, []):
            context |= trigrams(linker.body)
        for part in plist:
            if not part.ocr:
                continue
            ctx = context | trigrams(part.body)
            keep_lines: list[str] = []
            for line in part.ocr:
                letters = len(normalize(line).replace(" ", ""))
                if letters < min_chars:
                    dropped.append((iid, str(part.number), "short", line))
                    continue
                grams = trigrams(line)
                score = len(grams & ctx) / len(grams) if grams else 1.0
                if score >= threshold:
                    dropped.append((iid, str(part.number), f"{score:.2f}", line))
                else:
                    keep_lines.append(line)
            kept[id(part)] = keep_lines
    return kept, dropped


def render(part: Part, kept: list[str], count: int, ocr_heading: str) -> str:
    out = [f"## {part.item}"]
    if count > 1:
        out.append(f"part: {part.number} of {count}")
    out += [f"{k}: {v}" for k, v in part.fields.items()]
    if part.body:
        out += ["", part.body]
    if kept:
        out += [
            "",
            f"{ocr_heading} (lines not in the description):",
            *[f"> {line}" for line in kept],
        ]
    return "\n".join(out) + "\n"


def sequence(order: list[str], parts: dict[str, list[Part]]) -> list[Part]:
    """Every part once, each linked item placed right after the first part that links to it."""
    linked = {t for plist in parts.values() for part in plist for t in part.links if t in parts}
    done: set[str] = set()
    seq: list[Part] = []
    # Items no other item links to go first, in inventory order, so a linked item
    # waits for its linker; the second pass places items reachable only in a cycle.
    roots = [i for i in order if i not in linked] + [i for i in order if i in linked]
    for root in roots:
        if root in done:
            continue
        done.add(root)
        stack: list[list] = [[root, 0]]  # [item id, index of its next part]
        while stack:
            iid, i = stack[-1]
            if i >= len(parts[iid]):
                stack.pop()
                continue
            stack[-1][1] += 1
            part = parts[iid][i]
            seq.append(part)
            children = [t for t in dict.fromkeys(part.links) if t in parts and t not in done]
            done.update(children)
            stack.extend([t, 0] for t in reversed(children))
    return seq


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("inventory")
    ap.add_argument("coverage")
    ap.add_argument("--out", required=True)
    ap.add_argument(
        "--keep-fields",
        default="title,author,date",
        help="frontmatter fields to keep in the view, comma-separated",
    )
    ap.add_argument("--meta-out", required=True, help="where to write metadata.tsv (outside --out)")
    ap.add_argument(
        "--meta-fields",
        default="",
        help="frontmatter fields that classify items, written to --meta-out only, comma-separated",
    )
    ap.add_argument(
        "--meta-sections",
        default="",
        help="body sections that classify items, moved to --meta-out, comma-separated",
    )
    ap.add_argument(
        "--hashtag-lines", action="store_true", help="move lines made only of #tags to --meta-out"
    )
    ap.add_argument("--ocr-heading", default="Text in the image")
    ap.add_argument("--threshold", type=float, default=0.6)
    ap.add_argument("--min-chars", type=int, default=4)
    ap.add_argument("--batch-bytes", type=int, default=60000)
    a = ap.parse_args(argv)
    if not 0 < a.threshold <= 1 or a.batch_bytes < 1:
        print("--threshold must be in (0, 1] and --batch-bytes positive", file=sys.stderr)
        return 2
    inv = json.loads(Path(a.inventory).read_text(encoding="utf-8"))
    cov = json.loads(Path(a.coverage).read_text(encoding="utf-8"))
    if cov.get("missing"):
        print(
            "coverage.json lists items without a markdown version; run coverage.py until it exits 0",
            file=sys.stderr,
        )
        return 2
    keep = [k.strip() for k in a.keep_fields.split(",") if k.strip()]
    meta = [k.strip() for k in a.meta_fields.split(",") if k.strip()]
    sections = [k.strip() for k in a.meta_sections.split(",") if k.strip()]
    both = sorted(set(keep) & set(meta))
    if both:
        print(f"a field can't be both kept and metadata: {', '.join(both)}", file=sys.stderr)
        return 2
    out = Path(a.out).expanduser().resolve()
    meta_out = Path(a.meta_out).expanduser().resolve()
    if meta_out == out or out in meta_out.parents:
        print(
            "--meta-out must be outside --out, so architects reading the view don't see it",
            file=sys.stderr,
        )
        return 2
    try:
        order, parts, paths = load_parts(
            inv, cov, keep, meta, sections, a.hashtag_lines, a.ocr_heading
        )
    except OSError as e:
        print(f"can't read a markdown version: {e}", file=sys.stderr)
        return 2
    kept, dropped = filter_ocr(parts, a.threshold, a.min_chars)

    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("batch-*.md"):
        old.unlink()
    batches: list[list[str]] = [[]]
    sizes = [0]
    members: list[list[str]] = [[]]
    for part in sequence(order, parts):
        block = render(part, kept.get(id(part), []), len(parts[part.item]), a.ocr_heading)
        n = len(block.encode("utf-8")) + 1
        if sizes[-1] and sizes[-1] + n > a.batch_bytes:
            batches.append([])
            sizes.append(0)
            members.append([])
        batches[-1].append(block)
        sizes[-1] += n
        if part.item not in members[-1]:
            members[-1].append(part.item)
    width = max(2, len(str(len(batches))))
    index: dict = {"batches": [], "items": {}, "excluded": sorted(cov.get("excluded", {}))}
    for n, (blocks, ids) in enumerate(zip(batches, members), 1):
        name = f"batch-{n:0{width}d}.md"
        (out / name).write_text("\n".join(blocks), encoding="utf-8")
        index["batches"].append({"file": name, "items": ids})
        for iid in ids:
            index["items"].setdefault(iid, []).append(name)
    (out / "index.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")
    with (out / "dropped-ocr.tsv").open("w", encoding="utf-8") as f:
        f.write("item\tpart\tscore\tline\n")
        for row in dropped:
            f.write("\t".join(c.replace("\t", " ") for c in row) + "\n")
    meta_out.parent.mkdir(parents=True, exist_ok=True)
    with meta_out.open("w", encoding="utf-8") as f:
        columns = [*meta, *sections, *(["hashtags"] if a.hashtag_lines else [])]
        f.write("\t".join(["item", "path", "part", *columns]) + "\n")
        for iid in order:
            for part in parts[iid]:
                row = [iid, paths[iid], part.label, *(part.meta[k] for k in columns)]
                f.write("\t".join(re.sub(r"\s+", " ", c) for c in row) + "\n")

    in_bytes = sum(p.path.stat().st_size for plist in parts.values() for p in plist)
    out_bytes = sum(sizes)
    ocr_total = sum(len(p.ocr) for plist in parts.values() for p in plist)
    print(
        f"{len(parts)} items, {sum(len(v) for v in parts.values())} files, {len(batches)} batches"
    )
    print(f"{in_bytes} bytes in, {out_bytes} bytes out")
    print(f"OCR lines: {ocr_total - len(dropped)} kept, {len(dropped)} dropped (dropped-ocr.tsv)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
