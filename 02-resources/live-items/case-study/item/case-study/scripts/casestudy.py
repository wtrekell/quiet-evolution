#!/usr/bin/env python3
"""Deterministic steps of the case-study skill: project setup, source intake,
record checks, milestone review rendering and publishing.

Standard library only. Run as:
    python3 -I casestudy.py <command> ...
Every command prints one `ok`, `fail` or `note` line per result; `check` exits
1 when any line is `fail`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import contextlib
import io
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REQUIREMENTS_FILE = SKILL_DIR / "references" / "requirements.json"
TRAITS_FILE = SKILL_DIR / "references" / "traits.json"

MILESTONES = {
    "M0": "Selection and project record",
    "M1": "Captured evidence",
    "M2": "Assembly: decisions, claims and gaps",
    "M3": "Case study",
}
MILESTONE_STATES = ("not-started", "ready-for-review", "provisional", "approved")

SPEAKERS = ("person", "other-person", "assistant", "subagent", "tool-result", "report")
CATEGORIES = (
    "human-statement",
    "ai-proposal",
    "ai-completion-claim",
    "direct-result",
    "derived-measure",
    "hypothetical",
    "unclear",
)
STAGES = (
    "context",
    "problem",
    "proposal",
    "choice",
    "implementation",
    "evaluation",
    "outcome",
    "failure",
    "correction",
    "effort",
)
COVERAGE_READS = ("full", "searched", "not-read")
CLAIM_TYPES = ("fact", "interpretation", "author-recollection")
CLAIM_CATEGORIES = (
    "context",
    "problem",
    "contribution",
    "decision",
    "ai-use",
    "output",
    "evaluation-result",
    "outcome",
    "intended-benefit",
    "limitation",
    "unknown",
)
CLAIM_STATUSES = ("usable", "qualify", "investigate", "do-not-use")
DISCLOSURES = ("clear", "generalize", "withhold", "author-to-decide")
DECIDERS = ("person", "assistant", "joint", "unknown")
GAP_STATUSES = ("open", "answered", "accepted-limit")
AMENDMENT_CHANGES = ("added", "corroborated", "qualified", "corrected", "withdrawn", "confirmed")
AGENT_STATEMENTS = ("ai-completion-claim", "ai-proposal")
# A claim in one of these categories states a reason, a result or the author's part,
# so the author's own words must carry it: an option an agent wrote cannot.
TYPED_ONLY_CATEGORIES = ("problem", "contribution", "decision", "evaluation-result", "outcome", "intended-benefit")
MAX_CRITIQUES = 4
# The page limits of references/case-study-page.md, reported by check.
PAGE_WORDS = (800, 1200)
MAX_TITLE_CHARS = 60
MAX_SENTENCE_WORDS = 30
MAX_GLANCE_WORDS = 100
# The skeleton of references/case-study-page.md. A hiring reader scans the opening for the
# work, the author's role, when it happened and the result, so each label must be there.
GLANCE_LABELS = ("The work", "My role", "When", "Result", "AI")
CLOSING_SECTIONS = ("How the AI was set up", "Appendix")
# Sections that are not a decision; every other second-level section is one.
FIXED_SECTIONS = ("At a glance", "Why this work was needed", "What the evidence showed") + CLOSING_SECTIONS

MIN_QUOTE = 15
MAX_QUOTE = 600
MARKER_RE = re.compile(r"\s*\[(P\d+-C\d+(?:,\s*P\d+-C\d+)*)\]")
NO_CLAIM_RE = re.compile(r"\s*\[no-claim\]")
FENCE_RE = re.compile(r"(?ms)^```.*?^```[ \t]*$")
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")
SENTENCE_END_RE = re.compile(r"[.?!][\"”')\]]*(\s+)(?=[A-Z0-9\"“\[(])")
LEADING_MARKERS_RE = re.compile(r"^(?:\s*\[(?:P\d+-C\d+(?:,\s*P\d+-C\d+)*|no-claim)\])+\.?")
CLAIM_ID_RE = re.compile(r"P\d+-C\d+")
# One line of a critique that rules on a requirement: "- R05: unmet. The page shows no artifact."
RULINGS = ("met", "limit", "unmet")
RULING_RE = re.compile(r"^\s*[-*]\s+(R\d+):\s*(met|limit|unmet)\b[\s.:,;—–-]*(.*)$", re.MULTILINE)


def today() -> str:
    return datetime.now().strftime("%y%m%d")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_requirements() -> list[dict]:
    return json.loads(REQUIREMENTS_FILE.read_text(encoding="utf-8"))["requirements"]


def load_traits() -> list[dict]:
    return json.loads(TRAITS_FILE.read_text(encoding="utf-8"))["traits"]


def normalize(text: str) -> str:
    """Collapse whitespace and drop markdown blockquote prefixes, so a quote
    that spans quoted lines still matches its source."""
    text = re.sub(r"(^|\n)[ \t]*>[ \t]?", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ").strip()


def clip(text: str, limit: int) -> str:
    text = text.strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


class Results:
    def __init__(self) -> None:
        self.failed = 0

    def ok(self, message: str) -> None:
        print(f"ok   {message}")

    def note(self, message: str) -> None:
        print(f"note {message}")

    def fail(self, message: str) -> None:
        self.failed += 1
        print(f"fail {message}")


class Project:
    def __init__(self, directory: Path) -> None:
        self.dir = directory.resolve()
        meta = load_json(self.dir / "project.json")
        if meta is None:
            sys.exit(f"fail no project.json in {self.dir}")
        self.meta = meta
        self.id = meta["id"]
        self.sources = load_json(self.dir / "sources.json", {"sources": []})["sources"]
        self.status = load_json(self.dir / "status.json")

    def source(self, source_id: str) -> dict | None:
        return next((s for s in self.sources if s["id"] == source_id), None)

    def evidence_files(self) -> list[Path]:
        return sorted((self.dir / "evidence").glob("*.json"))

    def evidence(self) -> dict[str, dict]:
        """Evidence files that parse. `check` reports the ones that do not."""
        found = {}
        for path in self.evidence_files():
            try:
                found[path.stem] = load_json(path)
            except json.JSONDecodeError:
                continue
        return found

    def items(self) -> dict[str, dict]:
        found = {}
        for record in self.evidence().values():
            for item in record.get("items", []):
                found[item.get("id", "")] = item
        return found

    def assembly(self, name: str) -> list[dict]:
        data = load_json(self.dir / "assembly" / f"{name}.json", {name: []})
        return data.get(name, [])


# --- init ------------------------------------------------------------------


def cmd_init(args) -> int:
    root = Path(args.root)
    directory = root / f"{args.id}-{args.slug}"
    if (directory / "project.json").exists():
        print(f"fail {directory} already holds a project")
        return 1
    for sub in ("evidence", "assembly", "author-notes", "reviews", "draft"):
        (directory / sub).mkdir(parents=True, exist_ok=True)
    save_json(
        directory / "project.json",
        {"id": args.id, "slug": args.slug, "title": args.title, "created": today()},
    )
    save_json(
        directory / "status.json",
        {
            "milestones": {
                key: {"name": name, "state": "not-started", "date": "", "note": ""}
                for key, name in MILESTONES.items()
            }
        },
    )
    save_json(directory / "sources.json", {"sources": []})
    for name in ("decisions", "claims", "gaps", "amendments"):
        save_json(directory / "assembly" / f"{name}.json", {name: []})
    (directory / "withheld-terms.txt").write_text("", encoding="utf-8")
    print(f"ok   created {directory}")
    return 0


# --- intake ----------------------------------------------------------------


def list_files(path: Path) -> list[dict]:
    files = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
    base = path.parent if path.is_file() else path
    return [
        {
            "file": str(p.relative_to(base)),
            "bytes": p.stat().st_size,
            "sha256": sha256(p),
        }
        for p in files
        if p.name != ".DS_Store"
    ]


def cmd_intake(args) -> int:
    project = Project(Path(args.project))
    known = {s["path"]: s for s in project.sources}
    batch = max((s["batch"] for s in project.sources), default=0) + 1
    number = max((int(s["id"].rsplit("S", 1)[1]) for s in project.sources), default=0)
    added = 0
    for raw in args.paths:
        path = Path(raw).expanduser().resolve()
        if not path.exists():
            print(f"fail {path} does not exist")
            return 1
        if str(path) in known:
            print(f"note {known[str(path)]['id']} already registered: {path}")
            continue
        number += 1
        files = list_files(path)
        project.sources.append(
            {
                "id": f"{project.id}-S{number:03d}",
                "batch": batch,
                "added": today(),
                "kind": args.kind,
                "path": str(path),
                "label": args.label or path.name,
                "file_count": len(files),
                "bytes": sum(f["bytes"] for f in files),
                "files": files,
            }
        )
        added += 1
        print(f"ok   {project.id}-S{number:03d} batch {batch}: {path.name} ({len(files)} files)")
    save_json(project.dir / "sources.json", {"sources": project.sources})
    print(f"ok   {added} sources added in batch {batch}" if added else "note nothing added")
    return 0


# --- check -----------------------------------------------------------------


def quote_found(lines: list[str], whole: str, quote: str, line: int) -> str:
    """Return '' when the quote is in the file near the stated line, else why not."""
    wanted = normalize(quote)
    if wanted not in whole:
        return "quote not found in file"
    window = normalize("\n".join(lines[max(0, line - 4) : line + 25]))
    if wanted[:40] not in window:
        return f"quote is in the file but not near line {line}"
    return ""


def check_sources(project: Project, res: Results, rehash: bool) -> None:
    for source in project.sources:
        base = Path(source["path"])
        if not base.exists():
            res.fail(f"{source['id']} path is missing: {base}")
            continue
        if not rehash:
            continue
        root = base.parent if base.is_file() else base
        changed = [f["file"] for f in source["files"] if not (root / f["file"]).exists() or sha256(root / f["file"]) != f["sha256"]]
        if changed:
            res.fail(f"{source['id']} changed since intake: {', '.join(changed[:5])}")
    res.ok(f"{len(project.sources)} sources registered" + (" and unchanged" if rehash and not res.failed else ""))


def check_evidence(project: Project, res: Results, requirement_ids: set[str]) -> None:
    seen: set[str] = set()
    trait_ids = {t["id"] for t in load_traits()}
    cache: dict[Path, tuple[list[str], str]] = {}
    count = 0
    extracted = set()
    for path in project.evidence_files():
        try:
            record = load_json(path)
        except json.JSONDecodeError as error:
            res.fail(f"{path.name}: not valid JSON ({error})")
            continue
        source = project.source(record.get("source", ""))
        if source is None or path.stem != record.get("source"):
            res.fail(f"{path.name}: source {record.get('source')!r} is not registered or does not match the file name")
            continue
        extracted.add(source["id"])
        base = Path(source["path"])
        root = base.parent if base.is_file() else base
        registered = {f["file"] for f in source["files"]}
        covered = {c.get("file") for c in record.get("coverage", [])}
        for entry in record.get("coverage", []):
            if entry.get("read") not in COVERAGE_READS:
                res.fail(f"{path.name}: coverage of {entry.get('file')} has read={entry.get('read')!r}")
            if entry.get("file") not in registered:
                res.fail(f"{path.name}: coverage names {entry.get('file')}, which is not in the source")
        missing = sorted(f for f in registered if f.endswith(".md") and f not in covered)
        if missing:
            res.fail(f"{path.name}: coverage omits {len(missing)} markdown files, e.g. {missing[0]}")
        for item in record.get("items", []):
            count += 1
            item_id = item.get("id", "")
            where = f"{item_id or path.name}"
            if not re.fullmatch(re.escape(source["id"]) + r"-E\d{2,3}", item_id):
                res.fail(f"{where}: id must be {source['id']}-Enn")
            if item_id in seen:
                res.fail(f"{where}: duplicate id")
            seen.add(item_id)
            for key, allowed in (("speaker", SPEAKERS), ("category", CATEGORIES), ("stage", STAGES)):
                if item.get(key) not in allowed:
                    res.fail(f"{where}: {key}={item.get(key)!r} is not one of {', '.join(allowed)}")
            for req in item.get("requirements", []):
                if req not in requirement_ids:
                    res.fail(f"{where}: unknown requirement {req}")
            for trait in item.get("traits", []):
                if trait not in trait_ids:
                    res.fail(f"{where}: unknown trait {trait}")
            if not item.get("shows"):
                res.fail(f"{where}: 'shows' is empty")
            quote = item.get("quote", "")
            if not MIN_QUOTE <= len(quote) <= MAX_QUOTE:
                res.fail(f"{where}: quote length {len(quote)} is outside {MIN_QUOTE}-{MAX_QUOTE}")
                continue
            if item.get("file") not in registered:
                res.fail(f"{where}: file {item.get('file')!r} is not in the source")
                continue
            target = root / item["file"]
            if target not in cache:
                text = target.read_text(encoding="utf-8", errors="replace")
                cache[target] = (text.split("\n"), normalize(text))
            problem = quote_found(*cache[target], quote, int(item.get("line", 0)))
            if problem:
                res.fail(f"{where}: {problem} ({item['file']}:{item.get('line')})")
    pending = [s["id"] for s in project.sources if s["id"] not in extracted]
    if pending:
        res.note(f"{len(pending)} sources have no evidence file yet: {', '.join(pending)}")
    res.ok(f"{count} evidence items in {len(extracted)} sources checked against their source text")


def check_assembly(project: Project, res: Results, requirement_ids: set[str]) -> None:
    items = project.items()
    batches = {s["batch"] for s in project.sources}

    def refs(owner: str, ids, pool, kind: str) -> None:
        for ref in ids or []:
            if ref not in pool:
                res.fail(f"{owner}: {kind} {ref} does not exist")

    def ident(record: dict, letter: str, seen: set[str]) -> str:
        rid = record.get("id", "")
        if not re.fullmatch(re.escape(project.id) + rf"-{letter}\d{{2,3}}", rid):
            res.fail(f"{rid!r}: id must be {project.id}-{letter}nn")
        if rid in seen:
            res.fail(f"{rid}: duplicate id")
        seen.add(rid)
        if record.get("batch") not in batches:
            res.fail(f"{rid}: batch {record.get('batch')!r} is not an intake batch")
        return rid

    seen: set[str] = set()
    trait_ids = {t["id"] for t in load_traits()}
    decisions = project.assembly("decisions")
    for decision in decisions:
        rid = ident(decision, "D", seen)
        for key in ("title", "question", "chosen", "ai_contribution", "human_contribution"):
            if not decision.get(key):
                res.fail(f"{rid}: '{key}' is empty; write 'unknown' when the record does not show it")
        if decision.get("chosen_by") not in DECIDERS:
            res.fail(f"{rid}: chosen_by={decision.get('chosen_by')!r}")
        if not decision.get("evidence"):
            res.fail(f"{rid}: no evidence")
        refs(rid, decision.get("evidence"), items, "evidence item")

    claims = project.assembly("claims")
    decision_ids = {d.get("id") for d in decisions}
    for claim in claims:
        rid = ident(claim, "C", seen)
        for key, allowed in (
            ("type", CLAIM_TYPES),
            ("category", CLAIM_CATEGORIES),
            ("status", CLAIM_STATUSES),
            ("disclosure", DISCLOSURES),
        ):
            if claim.get(key) not in allowed:
                res.fail(f"{rid}: {key}={claim.get(key)!r} is not one of {', '.join(allowed)}")
        if not claim.get("wording"):
            res.fail(f"{rid}: wording is empty")
        if claim.get("type") != "author-recollection" and claim.get("status") in ("usable", "qualify") and not claim.get("evidence"):
            res.fail(f"{rid}: a {claim.get('status')} claim needs evidence unless it is an author recollection")
        if claim.get("status") == "qualify" and not claim.get("limitations"):
            res.fail(f"{rid}: status 'qualify' needs the limitation written out")
        cited = [items[ref] for ref in claim.get("evidence") or [] if ref in items]
        if claim.get("type") == "fact" and claim.get("status") == "usable" and cited and all(i.get("category") in AGENT_STATEMENTS for i in cited):
            res.fail(f"{rid}: a usable fact rests only on an agent's statements; set status 'qualify' with the limitation, or cite a result or the author's words")
        refs(rid, claim.get("evidence"), items, "evidence item")
        refs(rid, claim.get("decisions"), decision_ids, "decision")
        refs(rid, claim.get("requirements"), requirement_ids, "requirement")
        refs(rid, claim.get("traits"), trait_ids, "trait")

    claim_ids = {c.get("id") for c in claims}
    for gap in project.assembly("gaps"):
        rid = ident(gap, "G", seen)
        if gap.get("status") not in GAP_STATUSES:
            res.fail(f"{rid}: status={gap.get('status')!r}")
        refs(rid, gap.get("requirements"), requirement_ids, "requirement")
        if not gap.get("question"):
            res.fail(f"{rid}: no question for the author")

    known = decision_ids | claim_ids | {g.get("id") for g in project.assembly("gaps")}
    for amendment in project.assembly("amendments"):
        owner = f"amendment to {amendment.get('record')}"
        if amendment.get("record") not in known:
            res.fail(f"{owner}: record does not exist")
        if amendment.get("change") not in AMENDMENT_CHANGES:
            res.fail(f"{owner}: change={amendment.get('change')!r}")
        if amendment.get("batch") not in batches:
            res.fail(f"{owner}: batch {amendment.get('batch')!r} is not an intake batch")
        refs(owner, amendment.get("evidence"), items, "evidence item")

    later = [r for r in decisions + claims if isinstance(r.get("batch"), int) and r["batch"] > 1]
    amended = {a.get("record") for a in project.assembly("amendments")}
    for record in later:
        if record["id"] not in amended:
            res.fail(f"{record['id']}: added in batch {record['batch']} without an amendment entry")
    res.ok(f"{len(decisions)} decisions, {len(claims)} claims, {len(project.assembly('gaps'))} gaps, {len(project.assembly('amendments'))} amendments checked")


def draft_markers(text: str) -> list[str]:
    found = []
    for match in MARKER_RE.finditer(text):
        found.extend(CLAIM_ID_RE.findall(match.group(1)))
    return found


def draft_units(body: str) -> list[str]:
    """Paragraphs and list items of the draft that hold prose: no headings, quotes,
    tables, code blocks, comments or images."""
    units = []
    for block in re.split(r"\n\s*\n", FENCE_RE.sub("", body)):
        if not block.strip() or block.lstrip().startswith(("#", ">", "|", "<!--", "![", "---")):
            continue
        current: list[str] = []
        for line in block.split("\n"):
            if LIST_ITEM_RE.match(line) and current:
                units.append(" ".join(current))
                current = []
            current.append(LIST_ITEM_RE.sub("", line).strip())
        units.append(" ".join(current))
    return units


def sentences(unit: str) -> list[str]:
    """Split at a full stop, question mark or exclamation mark that is followed by
    a space and a capital, digit, quote or bracket. A marker written before the
    full stop, or after a closing quote, stays with its sentence."""
    parts = []
    start = 0
    for match in SENTENCE_END_RE.finditer(unit):
        parts.append(unit[start : match.start(1)])
        start = match.end(1)
    parts.append(unit[start:])
    out: list[str] = []
    for part in parts:
        # A marker that follows a closing quote belongs to the sentence before it.
        lead = LEADING_MARKERS_RE.match(part)
        if lead and out:
            out[-1] += " " + lead.group(0).strip()
            part = part[lead.end() :]
        if part.strip():
            out.append(part.strip())
    return out


def unmarked_sentences(body: str) -> tuple[list[str], list[str], list[str]]:
    """Sentences with no claim marker, sentences marked [no-claim], and
    [no-claim] sentences that hold a number."""
    bare, exempt, numbered = [], [], []
    for unit in draft_units(body):
        for sentence in sentences(unit):
            if MARKER_RE.search(sentence):
                continue
            if NO_CLAIM_RE.search(sentence):
                exempt.append(sentence)
                if re.search(r"\d", NO_CLAIM_RE.sub("", sentence)):
                    numbered.append(sentence)
            elif not sentence.endswith(":"):
                bare.append(sentence)
    return bare, exempt, numbered


def split_frontmatter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5 :]
    return text


def critique_files(project: Project) -> list[Path]:
    """The critiques on file, in the order they were written."""
    return sorted((project.dir / "draft").glob("critique-*.md"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))


def requirement_rulings(project: Project) -> dict[str, tuple[str, str]]:
    """The critic's ruling on each requirement, from the latest critique. A later line
    for the same requirement, such as one under Verification, replaces an earlier one."""
    files = critique_files(project)
    if not files:
        return {}
    text = files[-1].read_text(encoding="utf-8")
    return {m.group(1): (m.group(2), m.group(3).strip()) for m in RULING_RE.finditer(text)}


def check_cited(claims: dict, used: list[str], label: str, res: Results) -> None:
    for cid in sorted(set(used)):
        claim = claims.get(cid)
        if claim is None:
            res.fail(f"{label} cites {cid}, which is not in the claims register")
        elif claim["status"] in ("investigate", "do-not-use"):
            res.fail(f"{label} cites {cid}, whose status is {claim['status']}")
        elif claim["disclosure"] == "withhold":
            res.fail(f"{label} cites {cid}, whose disclosure is 'withhold'")


# The user's prose linter, which applies the shared Harper dictionary. Tests replace it.
PROSE_LINTER = "harper-lint"


def check_prose(page: Path, res: Results) -> None:
    """Spelling and grammar on the published page, prose and quotes alike: what a word
    processor's autocorrect and grammar check would flag. A correct word Harper does not
    know goes in the shared Harper dictionary, not around the check."""
    if shutil.which(PROSE_LINTER) is None:
        res.note(f"{PROSE_LINTER} is not installed; the page's spelling and grammar were not checked")
        return
    found = subprocess.run([PROSE_LINTER, str(page)], capture_output=True, text=True).stdout.strip().splitlines()
    for line in found:
        res.fail(f"case-study.md line {line.split(page.name + ':', 1)[-1]}")
    if not found:
        res.ok("case-study.md has no spelling or grammar findings")
    for number, text in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
        for word in UNPROFESSIONAL_RE.findall(text):
            res.note(f"flag: case-study.md line {number} holds '{word}'; the author approves, trims or replaces it")


# Profanity and insults a professional page should not carry without the author's approval.
# A flag, not a failure: the author may approve a quote that holds one.
UNPROFESSIONAL_RE = re.compile(
    r"\b(?:fuck\w*|\w*shit\w*|damn\w*|crap\w*|bitch\w*|asshole\w*|bastard\w*|piss\w*|wtf|stupid\w*|idiot\w*|dumb\w*|moron\w*)\b",
    re.IGNORECASE,
)


# The page's narrative ends at the first of these closing sections (references/case-study-page.md).
NARRATIVE_END_RE = re.compile(r"(?m)^## (?:How the AI was set up|Appendix\b)")


def narrative(reader: str) -> str:
    """The reader's version up to its closing sections, which the length limits leave out."""
    match = NARRATIVE_END_RE.search(reader)
    return reader[: match.start()] if match else reader


def check_structure(body: str, res: Results) -> None:
    """The page skeleton: a title, "At a glance" with each of its labels, the decision
    sections and the two closing sections. Whether each part says enough is the critic's call."""
    if not re.search(r"(?m)^# \S", body):
        res.fail("working draft has no title line ('# ...')")
    sections = {s.split("\n", 1)[0].strip(): s for s in re.split(r"(?m)^## ", body)[1:]}
    glance = sections.get("At a glance")
    if glance is None:
        res.fail("working draft has no '## At a glance' section")
    else:
        missing = [label for label in GLANCE_LABELS if not re.search(rf"(?m)^\s*[-*]\s+{re.escape(label)}:", glance)]
        if missing:
            res.fail(f"'At a glance' lacks the items {', '.join(repr(m + ':') for m in missing)}")
        words = len(publish_body(glance.split("\n", 1)[-1]).split())
        if words >= MAX_GLANCE_WORDS:
            res.note(f"'At a glance' is {words} words (under {MAX_GLANCE_WORDS} wanted)")
    for closing in CLOSING_SECTIONS:
        if not any(title.startswith(closing) for title in sections):
            res.fail(f"working draft has no '## {closing}' section")
    decisions = [t for t in sections if not any(t.startswith(f) for f in FIXED_SECTIONS)]
    if not 2 <= len(decisions) <= 3:
        res.note(f"the page has {len(decisions)} decision sections (two or three wanted)")


def check_draft(project: Project, res: Results) -> None:
    working = project.dir / "draft" / "case-study-working.md"
    if not working.exists():
        res.note("no working draft yet")
        return
    claims = {c["id"]: c for c in project.assembly("claims")}
    body = split_frontmatter(working.read_text(encoding="utf-8"))
    used = draft_markers(body)
    check_cited(claims, used, "working draft", res)
    details = project.dir / "draft" / "details.md"
    if details.exists():
        check_cited(claims, draft_markers(split_frontmatter(details.read_text(encoding="utf-8"))), "details file", res)
    check_structure(body, res)
    sections = re.split(r"(?m)^## ", body)[1:]
    for section in sections:
        title = section.split("\n", 1)[0].strip()
        if not MARKER_RE.search(section):
            res.fail(f"working draft section '{title}' cites no claim")
    bare, exempt, numbered = unmarked_sentences(body)
    for sentence in bare[:10]:
        res.fail(f"working draft sentence has no claim marker: \"{clip(sentence, 90)}\"")
    if len(bare) > 10:
        res.fail(f"working draft has {len(bare) - 10} more sentences with no claim marker")
    for sentence in numbered:
        res.fail(f"working draft sentence marked [no-claim] holds a number: \"{clip(sentence, 90)}\"")
    res.ok(f"working draft cites {len(set(used))} claims in {len(sections)} sections")
    reader = publish_body(body)
    words = len(narrative(reader).split())
    title = next((line[2:] for line in reader.split("\n") if line.startswith("# ")), "")
    long_sentences = [s for unit in draft_units(reader) for s in sentences(unit) if len(s.split()) > MAX_SENTENCE_WORDS]
    res.note(
        f"the page's narrative, before its closing sections, is {words:,} words ({PAGE_WORDS[0]:,} to {PAGE_WORDS[1]:,} wanted), its title {len(title.strip())} characters ({MAX_TITLE_CHARS} or fewer wanted), "
        f"and {len(long_sentences)} sentences run over {MAX_SENTENCE_WORDS} words"
    )
    if exempt:
        res.note(f"{len(exempt)} sentences are marked [no-claim]; the critic reads each one for an unsupported statement")
    requirements = load_requirements()
    cited = {req for cid in set(used) if cid in claims for req in claims[cid].get("requirements") or []}
    uncited = [f"{r['id']} ({r['level']})" for r in requirements if r["id"] not in cited]
    if uncited:
        res.note(f"{len(uncited)} requirements have no claim on the page: {', '.join(uncited)}")
    rulings = requirement_rulings(project)
    if critique_files(project):
        unruled = [r["id"] for r in requirements if r["id"] not in rulings]
        if unruled:
            res.note(f"the latest critique does not rule on {len(unruled)} requirements: {', '.join(unruled)}")
        unmet = [r["id"] for r in requirements if r["level"] == "must" and rulings.get(r["id"], ("",))[0] == "unmet"]
        if unmet:
            res.note(f"the latest critique rules {len(unmet)} must requirements unmet: {', '.join(unmet)}")
    critiques = len(critique_files(project))
    if critiques > MAX_CRITIQUES:
        res.note(f"{critiques} critiques are on file, more than {MAX_CRITIQUES}; ask the author before another round")

    final = project.dir / "case-study.md"
    if not final.exists():
        res.note("no published case-study.md yet")
        return
    text = final.read_text(encoding="utf-8")
    before = res.failed
    if split_frontmatter(text).strip() != publish_body(body).strip():
        res.fail("case-study.md differs from the working draft; rerun publish")
    if CLAIM_ID_RE.search(split_frontmatter(text)) or "[no-claim]" in text:
        res.fail("case-study.md still holds claim markers")
    if re.search(r"/Users/|~/", text):
        res.fail("case-study.md holds a local filesystem path")
    terms = [t.strip() for t in (project.dir / "withheld-terms.txt").read_text(encoding="utf-8").splitlines() if t.strip()]
    hits = [t for t in terms if re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", text, re.IGNORECASE)]
    if hits:
        res.fail(f"case-study.md holds withheld terms: {', '.join(hits)}")
    if "AUTHOR TODO" in text:
        res.fail("case-study.md holds an AUTHOR TODO line; write each on its own line as '> AUTHOR TODO: ...' in the working draft")
    if res.failed == before:
        res.ok(f"case-study.md matches the working draft, with no markers, author notes, local paths or withheld terms ({len(terms)} terms checked)")
    check_prose(final, res)
    todos = len(author_todos(body))
    if todos:
        res.note(f"the working draft holds {todos} AUTHOR TODO lines, listed in the M3 review and left out of case-study.md")


def run_check(project: Project, rehash: bool) -> Results:
    res = Results()
    requirement_ids = {r["id"] for r in load_requirements()}
    check_sources(project, res, rehash)
    check_evidence(project, res, requirement_ids)
    check_assembly(project, res, requirement_ids)
    check_draft(project, res)
    return res


def cmd_check(args) -> int:
    res = run_check(Project(Path(args.project)), not args.no_rehash)
    print(f"{'fail' if res.failed else 'ok  '} {res.failed} failures")
    return 1 if res.failed else 0


# --- render ----------------------------------------------------------------


def frontmatter(name: str, description: str, kind: str, repository: str) -> str:
    stamp = today()
    return (
        "---\n"
        f"name: {name}\n"
        f'description: "{description}"\n'
        f"type: {kind}\n"
        f'repository: "{repository}"\n'
        f'created: "{stamp}"\n'
        f'updated: "{stamp}"\n'
        "---\n\n"
    )


def repository_name(start: Path) -> str:
    for folder in [start, *start.parents]:
        if (folder / ".git").exists():
            return folder.name
    return ""


def status_line(project: Project, key: str) -> str:
    entry = project.status["milestones"][key]
    extra = f" ({entry['date']})" if entry["date"] else ""
    note = f" {entry['note']}" if entry["note"] else ""
    return f"Milestone {key}, {entry['name']}: **{entry['state']}**{extra}.{note}"


def generated_note(project: Project) -> str:
    return (
        "Generated by `casestudy.py render` from the project's JSON records. Don't edit it by hand: "
        "put corrections and answers in a dated file in `author-notes/`, then run intake on that file.\n\n"
    )


def render_m0(project: Project) -> str:
    meta = load_json(project.dir / "project.json", {})
    record = project.dir / "project-record.md"
    out = [
        frontmatter(
            "M0-selection-review",
            f"Milestone M0 review for {project.id}: the project selected, the sources registered in each batch and the project record. Read it to confirm this is the right project and that the record describes it correctly.",
            "review",
            repository_name(project.dir),
        ),
        f"# {project.id} M0: selection and project record\n\n",
        generated_note(project),
        status_line(project, "M0") + "\n\n",
        "## What to review\n\n",
        "1. Whether this is the right project to write up. The candidates and the reasons for the choice are in `portfolio-direction.md`, in the case-studies folder.\n",
        "2. Whether the sources registered below are the right material for it, and what is missing.\n",
        "3. Whether the project record, copied below from `project-record.md`, describes the project correctly.\n\n",
        "## Project\n\n",
        f"- ID: {project.id}\n- Title: {meta.get('title', '')}\n- Folder: `{project.dir.name}`\n",
        "\n## Sources by batch\n\n| Batch | Source | Kind | Files | Label |\n| ---: | --- | --- | ---: | --- |\n",
    ]
    for source in project.sources:
        out.append(f"| {source['batch']} | {source['id']} | {source['kind']} | {source['file_count']} | {cell(source['label'])} |\n")
    out.append("\n## Project record\n\n")
    if record.exists():
        body = split_frontmatter(record.read_text(encoding="utf-8")).strip()
        out.append(re.sub(r"^#", "##", body, flags=re.MULTILINE) + "\n")
    else:
        out.append("`project-record.md` has not been written.\n")
    return "".join(out)


def render_m1(project: Project, requirements: list[dict]) -> str:
    evidence = project.evidence()
    items = [i for record in evidence.values() for i in record.get("items", [])]
    out = [
        frontmatter(
            "M1-capture-review",
            f"Milestone M1 review for {project.id}: every evidence item captured from the registered sources, with its verbatim quote and locator. Read it to confirm or correct what was captured before it is assembled.",
            "review",
            repository_name(project.dir),
        ),
        f"# {project.id} M1: captured evidence\n\n",
        generated_note(project),
        status_line(project, "M1") + "\n\n",
        "## What to review\n\n",
        "1. Each item is a verbatim quote from a source, with the file and line it came from. `casestudy.py check` has confirmed every quote is in its source.\n",
        "2. `Shows` is the extractor's reading of the quote. It is a lead, not a fact, until you confirm it.\n",
        "3. `Category` says what kind of statement the quote is. An `ai-completion-claim` is the assistant saying it did something; only a `direct-result` shows the result itself.\n",
        "4. Coverage says which files of each source were read in full, searched or not read. Evidence can be missing from a file that was not read in full.\n\n",
        "## Totals\n\n",
        f"- Sources: {len(project.sources)} registered, {len(evidence)} extracted\n",
        f"- Evidence items: {len(items)}\n",
    ]
    for label, key, vocabulary in (("category", "category", CATEGORIES), ("speaker", "speaker", SPEAKERS), ("stage", "stage", STAGES)):
        counts = ", ".join(f"{v} {sum(1 for i in items if i.get(key) == v)}" for v in vocabulary if any(i.get(key) == v for i in items))
        out.append(f"- By {label}: {counts}\n")
    out.append("\n## Evidence per requirement\n\n| Requirement | Section | Need | Items |\n| --- | --- | --- | ---: |\n")
    for req in requirements:
        n = sum(1 for i in items if req["id"] in i.get("requirements", []))
        out.append(f"| {req['id']} | {cell(req['section'])} | {cell(req['need'])} | {n} |\n")
    out.append("\n## Sources\n")
    for source in project.sources:
        record = evidence.get(source["id"])
        out.append(f"\n### {source['id']}: {source['label']}\n\n")
        out.append(f"- Batch {source['batch']}, added {source['added']}, kind `{source['kind']}`, {source['file_count']} files, {source['bytes']:,} bytes\n")
        out.append(f"- Path: `{source['path']}`\n")
        if record is None:
            out.append("- Not extracted yet.\n")
            continue
        out.append(f"- Summary: {record.get('summary', '').strip()}\n")
        reads: dict[str, list[dict]] = {}
        for entry in record.get("coverage", []):
            reads.setdefault(entry["read"], []).append(entry)
        for read in COVERAGE_READS:
            entries = reads.get(read, [])
            if not entries:
                continue
            names = "; ".join(f"`{e['file']}`" + (f" ({e['note']})" if e.get("note") else "") for e in entries)
            out.append(f"- Coverage, {read}: {names}\n")
        out.append("\n| Item | When | Speaker, category, stage | Quote | Shows | Limitation | Requirements |\n| --- | --- | --- | --- | --- | --- | --- |\n")
        for item in record.get("items", []):
            out.append(
                f"| {item['id']}<br>`{cell(item['file'])}:{item.get('line')}` | {cell(item.get('when', ''))} | {item['speaker']}, {item['category']}, {item['stage']} "
                f"| {cell(clip(item['quote'], 320))} | {cell(item['shows'])} | {cell(item.get('limitation', ''))} | {', '.join(item.get('requirements', []))} |\n"
            )
    return "".join(out)


def quote_lines(ids, items) -> str:
    out = []
    for ref in ids or []:
        item = items.get(ref)
        if item:
            out.append(f"  - {ref} ({item['speaker']}, {item['category']}, {item.get('when', '') or 'undated'}): “{clip(normalize(item['quote']), 260)}”\n")
    return "".join(out)


def render_m2(project: Project, requirements: list[dict]) -> str:
    items = project.items()
    decisions, claims, gaps, amendments = (project.assembly(n) for n in ("decisions", "claims", "gaps", "amendments"))
    out = [
        frontmatter(
            "M2-assembly-review",
            f"Milestone M2 review for {project.id}: how the captured evidence goes together as decisions, claims and gaps, what each requirement of the case study has behind it, and what changed with each intake batch. Read it to confirm the account before it is drafted.",
            "review",
            repository_name(project.dir),
        ),
        f"# {project.id} M2: how the evidence goes together\n\n",
        generated_note(project),
        status_line(project, "M2") + "\n\n",
        "## What to review\n\n",
        "1. Requirement coverage: what the case study needs, and what stands behind each need.\n",
        "2. Decisions: each is rebuilt from evidence items. Check who chose, why, and what is marked inferred.\n",
        "3. Claims: the only statements the draft may make. Check the wording, the status and the disclosure of each.\n",
        "4. Gaps: questions only you can answer. Each answer becomes a new source.\n",
        "5. Amendments: what each later intake batch added or changed.\n\n",
        "## Requirement coverage\n\n| Requirement | Level | Section | Need | Items | Decisions | Claims | Open gaps |\n| --- | --- | --- | --- | ---: | --- | --- | --- |\n",
    ]
    for req in requirements:
        rid = req["id"]
        n = sum(1 for i in items.values() if rid in i.get("requirements", []))
        ds = ", ".join(d["id"] for d in decisions if rid in d.get("requirements", []))
        cs = ", ".join(c["id"] for c in claims if rid in c.get("requirements", []) and c["status"] in ("usable", "qualify"))
        gs = ", ".join(g["id"] for g in gaps if rid in g.get("requirements", []) and g["status"] == "open")
        out.append(f"| {rid} | {req['level']} | {cell(req['section'])} | {cell(req['need'])} | {n} | {ds} | {cs} | {gs} |\n")

    out.append(
        "\n## How the author operates with AI\n\n"
        "Each trait is a quality of conduct a hiring reader looks for. It counts only when a claim shows the author doing it; a trait with no claim is absent from this project, not a gap to fill.\n\n"
        "| Trait | Said by | Shown by | Items | Claims |\n| --- | --- | --- | ---: | --- |\n"
    )
    for trait in load_traits():
        n = sum(1 for i in items.values() if trait["id"] in i.get("traits", []))
        cs = ", ".join(c["id"] for c in claims if trait["id"] in c.get("traits", []) and c["status"] in ("usable", "qualify"))
        out.append(f"| {trait['id']} {cell(trait['name'])} | {trait['support']} | {cell(trait['shown_by'])} | {n} | {cs or 'none'} |\n")

    out.append("\n## Decisions\n")
    for d in decisions:
        out.append(f"\n### {d['id']}: {d['title']}\n\n")
        for label, key in (
            ("When", "when"),
            ("Question", "question"),
            ("Proposed", "proposed"),
            ("Alternatives considered", "alternatives"),
            ("Chosen", "chosen"),
            ("Rationale", "rationale"),
            ("Trade-off accepted", "tradeoff"),
            ("Implementation", "implementation"),
            ("Check", "check"),
            ("Result", "result"),
            ("AI contribution", "ai_contribution"),
            ("Human contribution", "human_contribution"),
            ("Inferred, not shown", "inferred"),
            ("Conflicts", "conflicts"),
            ("Open question", "open_question"),
        ):
            value = d.get(key)
            if isinstance(value, list):
                value = "; ".join(value)
            if value:
                suffix = f" (chosen by: {d['chosen_by']})" if key == "chosen" else ""
                out.append(f"- **{label}:** {value}{suffix}\n")
        out.append(f"- **Requirements:** {', '.join(d.get('requirements', []))}. **Batch:** {d['batch']}\n")
        out.append("- **Evidence:**\n" + quote_lines(d.get("evidence"), items))

    out.append("\n## Claims register\n\n| Claim | Wording | Type, category | Status | Disclosure | Author confirmed | Evidence | Limitations |\n| --- | --- | --- | --- | --- | --- | --- | --- |\n")
    for c in claims:
        out.append(
            f"| {c['id']} | {cell(c['wording'])} | {c['type']}, {c['category']} | {c['status']} | {c['disclosure']} | {'yes' if c.get('author_confirmed') else 'no'} "
            f"| {', '.join(c.get('evidence', []))} | {cell(c.get('limitations', ''))} |\n"
        )

    out.append("\n## Gaps and questions for the author\n\n| Gap | Requirements | What is missing | Question | How the draft handles it | Status |\n| --- | --- | --- | --- | --- | --- |\n")
    for g in gaps:
        out.append(f"| {g['id']} | {', '.join(g.get('requirements', []))} | {cell(g.get('missing', ''))} | {cell(g['question'])} | {cell(g.get('effect', ''))} | {g['status']} |\n")

    out.append("\n## Intake batches and amendments\n")
    for batch in sorted({s["batch"] for s in project.sources}):
        sources = [s for s in project.sources if s["batch"] == batch]
        out.append(f"\n### Batch {batch}\n\n- Sources: {', '.join(s['id'] for s in sources)} (added {sources[0]['added']})\n")
        new_records = [r["id"] for r in decisions + claims + gaps if r.get("batch") == batch]
        out.append(f"- Records first written in this batch: {len(new_records)}\n")
        rows = [a for a in amendments if a.get("batch") == batch]
        if rows:
            out.append("\n| Record | Change | What changed and why | Evidence |\n| --- | --- | --- | --- |\n")
            for a in rows:
                out.append(f"| {a['record']} | {a['change']} | {cell(a.get('summary', ''))} | {', '.join(a.get('evidence', []))} |\n")
    return "".join(out)


def render_m3(project: Project) -> str | None:
    working = project.dir / "draft" / "case-study-working.md"
    if not working.exists():
        return None
    claims = project.assembly("claims")
    gaps = project.assembly("gaps")
    body = split_frontmatter(working.read_text(encoding="utf-8"))
    used = set(draft_markers(body))
    critiques = critique_files(project)
    out = [
        frontmatter(
            "M3-case-study-review",
            f"Milestone M3 review for {project.id}: what the drafted case study claims, which claims you have not yet confirmed, what the critic found, and what must be settled before publishing.",
            "review",
            repository_name(project.dir),
        ),
        f"# {project.id} M3: case study review\n\n",
        generated_note(project),
        status_line(project, "M3") + "\n\n",
        "## What to review\n\n",
        "1. Read `case-study.md`, the reader's version. `draft/case-study-working.md` is the same text with a claim marker on each statement and the AUTHOR TODO lines listed below.\n",
        "2. Confirm or correct each claim below that is not yet author confirmed. `casestudy.py confirm` writes a sheet in `author-notes/` with one line per claim to tick or correct; M3 cannot be approved while a cited claim is unconfirmed.\n",
        "3. Decide each disclosure marked `author-to-decide` or `generalize`.\n",
        "4. Answer the open gaps; each answer can strengthen or remove a limitation in the draft.\n\n",
        f"- Words in the reader's version, without claim markers and AUTHOR TODO lines: {len(publish_body(body).split()):,}\n",
        f"- Claims cited: {len(used)} of {sum(1 for c in claims if c['status'] in ('usable', 'qualify'))} usable or qualified claims\n",
        f"- AUTHOR TODO lines in the working draft, left out of `case-study.md`: {len(author_todos(body))}\n",
        f"- Critiques on file: {', '.join(f'`draft/{p.name}`' for p in critiques) or 'none'}\n\n",
        "## Claims the case study makes\n\n| Claim | Wording | Status | Disclosure | Author confirmed | Limitations |\n| --- | --- | --- | --- | --- | --- |\n",
    ]
    for c in claims:
        if c["id"] in used:
            out.append(f"| {c['id']} | {cell(c['wording'])} | {c['status']} | {c['disclosure']} | {'yes' if c.get('author_confirmed') else 'no'} | {cell(c.get('limitations', ''))} |\n")
    out.append("\n## What the page covers of what hiring readers look for\n\n")
    out.append(
        "`Claims cited` counts the claims on the page that are tagged with the requirement. It shows the page speaks to the requirement, not that it meets it. "
        "`Critic's ruling` is the critic's judgment in the latest critique: `met`, `limit` (the page states it as a limit) or `unmet`. "
        "`not ruled` means that critique holds no ruling line for the requirement.\n\n"
    )
    out.append("| Requirement | Level | Need | Claims cited | Critic's ruling |\n| --- | --- | --- | ---: | --- |\n")
    rulings = requirement_rulings(project)
    for req in load_requirements():
        n = sum(1 for c in claims if c["id"] in used and req["id"] in c.get("requirements", []))
        ruling, reason = rulings.get(req["id"], ("not ruled", ""))
        out.append(f"| {req['id']} | {req['level']} | {cell(req['need'])} | {n} | {ruling}{': ' + cell(reason) if reason else ''} |\n")
    out.append("\n## How the page shows the author operating with AI\n\n")
    out.append("A trait is shown when the page cites a claim tagged with it. Whether the sentence makes the behavior visible is for the critic and for you.\n\n")
    out.append("| Trait | Said by | Claims the page cites | Usable claims it leaves out |\n| --- | --- | --- | --- |\n")
    for trait in load_traits():
        tagged = [c for c in claims if trait["id"] in c.get("traits", []) and c["status"] in ("usable", "qualify")]
        on_page = ", ".join(c["id"] for c in tagged if c["id"] in used)
        left_out = ", ".join(c["id"] for c in tagged if c["id"] not in used)
        out.append(f"| {trait['id']} {cell(trait['name'])} | {trait['support']} | {on_page or 'none'} | {left_out or 'none'} |\n")
    unused = [c for c in claims if c["id"] not in used and c["status"] in ("usable", "qualify")]
    out.append("\n## Usable claims the draft leaves out\n\n")
    out.append("".join(f"- {c['id']}: {c['wording']}\n" for c in unused) or f"None as of {today()}.\n")
    open_gaps = [g for g in gaps if g["status"] == "open"]
    exempt = unmarked_sentences(body)[1]
    out.append("\n## Sentences that rest on no claim\n\n")
    out.append("The writer marked these as connecting sentences or as statements about the page itself. Each should assert nothing about the project.\n\n")
    out.append("".join(f"{n}. {NO_CLAIM_RE.sub('', s)}\n" for n, s in enumerate(exempt, 1)) or f"None as of {today()}.\n")
    out.append("\n## What the working draft asks you to supply\n\n")
    out.append("".join(f"{n}. {t}\n" for n, t in enumerate(author_todos(body), 1)) or f"None as of {today()}.\n")
    out.append("\n## Open questions for the author\n\n")
    out.append("".join(f"- {g['id']}: {g['question']}\n" for g in open_gaps) or f"None as of {today()}.\n")
    return "".join(out)


def cmd_render(args) -> int:
    project = Project(Path(args.project))
    requirements = load_requirements()
    reviews = project.dir / "reviews"
    reviews.mkdir(exist_ok=True)
    written = {
        "M0-selection-review.md": render_m0(project),
        "M1-capture-review.md": render_m1(project, requirements),
        "M2-assembly-review.md": render_m2(project, requirements),
    }
    m3 = render_m3(project)
    if m3:
        written["M3-case-study-review.md"] = m3
    for name, text in written.items():
        (reviews / name).write_text(text, encoding="utf-8")
        print(f"ok   wrote {reviews / name}")
    return 0


def cmd_requirements(args) -> int:
    requirements = load_requirements()
    out = Path(args.out)
    lines = [
        frontmatter(
            "requirements",
            "The information a case study needs, as numbered requirements: what to capture, why reviewers look for it and which reference research it rests on. Read it to see what the capture and assembly stages look for.",
            "record",
            repository_name(out.resolve().parent),
        ),
        "# Case-study information requirements\n\n",
        "Generated by `casestudy.py requirements` from the skill's `references/requirements.json`. Change that file and rerun; don't edit this one.\n\n",
        "`must` means a case study is not ready without it or without a stated limitation in its place. `helpful` strengthens the case when the evidence exists. A requirement asks for information, not for a section: several can be met in one paragraph.\n",
    ]
    for section in dict.fromkeys(r["section"] for r in requirements):
        lines.append(f"\n## {section}\n\n| ID | Level | What to capture | Why reviewers look for it | Evidence that can meet it | Basis in `reference/` |\n| --- | --- | --- | --- | --- | --- |\n")
        for req in requirements:
            if req["section"] == section:
                lines.append(f"| {req['id']} | {req['level']} | {cell(req['need'])} | {cell(req['why'])} | {cell(req['evidence'])} | {cell(req['basis'])} |\n")
    lines.append(
        "\n## How the author operates with AI\n\n"
        "From the skill's `references/traits.json`. Saying AI was used is not enough, and neither is a process or a polished artifact: a reader looks for how the author conducts the work. "
        "Each trait is shown by a claim about what the author did, never named on the page. `Said by` is `hiring` (a hiring manager or recruiter, first-hand), `practice` (practitioners, design leaders or a published framework) or `reports` (research reports only).\n\n"
        "| ID | Trait | What it is | Shown by | Counter-signal | Said by | Basis |\n| --- | --- | --- | --- | --- | --- | --- |\n"
    )
    for trait in load_traits():
        lines.append(
            f"| {trait['id']} | {cell(trait['name'])} | {cell(trait['definition'])} | {cell(trait['shown_by'])} | {cell(trait['counter_signal'])} | {trait['support']} | {cell(trait['basis'])} |\n"
        )
    out.write_text("".join(lines), encoding="utf-8")
    print(f"ok   wrote {out}")
    return 0


# --- publish, status, approve ----------------------------------------------


TODO_RE = re.compile(r"^> AUTHOR TODO:.*\n(?:\n(?=\n))?", re.MULTILINE)


def author_todos(body: str) -> list[str]:
    return [m.group(0).strip()[len("> AUTHOR TODO:") :].strip() for m in TODO_RE.finditer(body)]


def publish_body(body: str) -> str:
    """The reader's version: no claim markers and no notes to the author."""
    text = NO_CLAIM_RE.sub("", MARKER_RE.sub("", TODO_RE.sub("", body)))
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text)


def cmd_publish(args) -> int:
    project = Project(Path(args.project))
    working = project.dir / "draft" / "case-study-working.md"
    if not working.exists():
        print("fail no draft/case-study-working.md")
        return 1
    body = split_frontmatter(working.read_text(encoding="utf-8"))
    head = frontmatter(
        f"{project.id}-case-study",
        f"Case study: {project.meta['title']}. The reader's version, published from the working draft with its claim markers removed.",
        "case-study",
        repository_name(project.dir),
    )
    (project.dir / "case-study.md").write_text(head + publish_body(body).lstrip(), encoding="utf-8")
    print(f"ok   wrote {project.dir / 'case-study.md'}")
    return 0


def cmd_status(args) -> int:
    project = Project(Path(args.project))
    for key, entry in project.status["milestones"].items():
        print(f"{key} {entry['state']:<17} {entry['date'] or '-':<7} {entry['name']}. {entry['note']}".rstrip())
    evidence = project.evidence()
    print(f"sources {len(project.sources)} in {len({s['batch'] for s in project.sources})} batches; extracted {len(evidence)}; items {len(project.items())}")
    claims = project.assembly("claims")
    print(
        f"decisions {len(project.assembly('decisions'))}; claims {len(claims)} "
        f"(author confirmed {sum(1 for c in claims if c.get('author_confirmed'))}); "
        f"open gaps {sum(1 for g in project.assembly('gaps') if g['status'] == 'open')}"
    )
    return 0


NOTE_KEYS = {"topic", "description", "answers"}
ANSWER_KEYS = {
    "heading",
    "question",
    "answer",
    "typed",
    "option",
    "stage",
    "shows",
    "limitation",
    "requirements",
    "claim",
    "disclosure",
    "amend",
    "gaps",
}
NOTE_CLAIM_KEYS = {"wording", "category", "limitations", "requirements", "decisions", "traits"}
NOTE_GAP_KEYS = {"status", "missing", "question", "effect"}


def note_errors(data, project: Project, requirement_ids: set[str]) -> list[str]:
    """Everything wrong with an answers file, so nothing is written from a bad one."""
    if not isinstance(data, dict):
        return ["the file must hold one JSON object"]
    errors = [f"unknown key '{k}'" for k in sorted(set(data) - NOTE_KEYS)]
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(data.get("topic", ""))):
        errors.append("topic must be lowercase words joined by hyphens")
    if not str(data.get("description", "")).strip():
        errors.append("description is empty")
    answers = data.get("answers")
    if not isinstance(answers, list) or not answers:
        return errors + ["answers must be a list with at least one answer"]
    claims = {c["id"] for c in project.assembly("claims")}
    decisions = {d["id"] for d in project.assembly("decisions")}
    gaps = {g["id"] for g in project.assembly("gaps")}
    trait_ids = {t["id"] for t in load_traits()}
    for n, answer in enumerate(answers, 1):
        where = f"answer {n}"
        if not isinstance(answer, dict):
            errors.append(f"{where}: must be an object")
            continue
        errors += [f"{where}: unknown key '{k}'" for k in sorted(set(answer) - ANSWER_KEYS)]
        for key in ("heading", "question", "answer", "shows"):
            if not str(answer.get(key, "")).strip():
                errors.append(f"{where}: {key} is empty")
        if answer.get("stage") not in STAGES:
            errors.append(f"{where}: stage={answer.get('stage')!r} is not one of {', '.join(STAGES)}")
        reqs = list(answer.get("requirements", []))
        claim = answer.get("claim")
        if claim is not None:
            errors += [f"{where}: claim has unknown key '{k}'" for k in sorted(set(claim) - NOTE_CLAIM_KEYS)]
            if not str(claim.get("wording", "")).strip():
                errors.append(f"{where}: claim wording is empty")
            if claim.get("category") not in CLAIM_CATEGORIES:
                errors.append(f"{where}: claim category={claim.get('category')!r} is not in the vocabulary")
            if claim.get("category") in TYPED_ONLY_CATEGORIES and not answer.get("typed"):
                errors.append(f"{where}: a '{claim.get('category')}' claim needs the author's typed words; ask the question without options")
            reqs += claim.get("requirements", [])
            errors += [f"{where}: claim names unknown decision {d}" for d in claim.get("decisions", []) if d not in decisions]
            errors += [f"{where}: claim names unknown trait {t}" for t in claim.get("traits", []) if t not in trait_ids]
        errors += [f"{where}: unknown requirement {r}" for r in reqs if r not in requirement_ids]
        for claim_id, value in answer.get("disclosure", {}).items():
            if claim_id not in claims:
                errors.append(f"{where}: disclosure names unknown claim {claim_id}")
            if value not in DISCLOSURES:
                errors.append(f"{where}: disclosure={value!r} is not in the vocabulary")
        for entry in answer.get("amend", []):
            if set(entry) != {"record", "change", "summary"}:
                errors.append(f"{where}: an amend entry needs exactly record, change and summary")
            elif entry["change"] not in AMENDMENT_CHANGES or entry["change"] in ("added", "confirmed"):
                errors.append(f"{where}: amend change={entry['change']!r} must be corroborated, qualified, corrected or withdrawn")
            elif entry["record"] not in claims | decisions:
                errors.append(f"{where}: amend names unknown record {entry['record']}")
        for gap_id, change in answer.get("gaps", {}).items():
            if gap_id not in gaps:
                errors.append(f"{where}: gaps names unknown gap {gap_id}")
            errors += [f"{where}: gap {gap_id} has unknown key '{k}'" for k in sorted(set(change) - NOTE_GAP_KEYS)]
            if "status" in change and change["status"] not in GAP_STATUSES:
                errors.append(f"{where}: gap status={change['status']!r} is not in the vocabulary")
    return errors


def cmd_note(args) -> int:
    """Record the author's answers: the note, its source entry, its evidence and what it changes."""
    project = Project(Path(args.project))
    try:
        data = load_json(Path(args.answers))
    except json.JSONDecodeError as error:
        print(f"fail {args.answers}: not valid JSON ({error})")
        return 1
    if data is None:
        print(f"fail {args.answers} does not exist")
        return 1
    errors = note_errors(data, project, {r["id"] for r in load_requirements()})
    if errors:
        for problem in errors:
            print(f"fail {problem}")
        print("fail nothing was written")
        return 1

    stamp = today()
    name = f"{stamp}-{data['topic']}"
    suffix = 2
    while (project.dir / "author-notes" / f"{name}.md").exists():
        name = f"{stamp}-{data['topic']}-{suffix}"
        suffix += 1
    path = project.dir / "author-notes" / f"{name}.md"
    when = datetime.now().strftime("%Y-%m-%d")
    lines = frontmatter(name, data["description"].replace('"', "'"), "author-note", repository_name(project.dir)).rstrip("\n").split("\n")
    lines += ["", f"# Author answers, {when}", ""]
    lines += ["An answer marked as chosen was picked from options the agent wrote; the option text is the agent's wording. An answer marked as typed is the author's own words.", ""]
    quotes = []
    for answer in data["answers"]:
        how = "typed" if answer.get("typed") else "chosen"
        quote = f'Answer {how} by the author, on {answer["heading"]}: "{answer["answer"]}"'
        lines += [f"## {answer['heading']}", "", f"Question: {answer['question']}", "", quote]
        quotes.append((len(lines), quote))
        if answer.get("option"):
            lines += ["", f"Option as offered: {answer['option']}"]
        lines.append("")
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")

    batch = max((s["batch"] for s in project.sources), default=0) + 1
    number = max((int(s["id"].rsplit("S", 1)[1]) for s in project.sources), default=0) + 1
    source_id = f"{project.id}-S{number:03d}"
    files = list_files(path)
    project.sources.append(
        {
            "id": source_id,
            "batch": batch,
            "added": stamp,
            "kind": "author-note",
            "path": str(path),
            "label": path.name,
            "file_count": 1,
            "bytes": files[0]["bytes"],
            "files": files,
        }
    )
    save_json(project.dir / "sources.json", {"sources": project.sources})

    claims = project.assembly("claims")
    gaps = project.assembly("gaps")
    amendments = project.assembly("amendments")
    by_claim = {c["id"]: c for c in claims}
    by_gap = {g["id"]: g for g in gaps}
    next_claim = max((int(c["id"].rsplit("C", 1)[1]) for c in claims), default=0)
    items = []
    chosen = "Chosen from options the agent wrote."
    for n, (answer, (line, quote)) in enumerate(zip(data["answers"], quotes), 1):
        item_id = f"{source_id}-E{n:02d}"
        limitation = answer.get("limitation") or ("" if answer.get("typed") else chosen)
        items.append(
            {
                "id": item_id,
                "file": path.name,
                "line": line,
                "when": when,
                "speaker": "person",
                "category": "human-statement",
                "stage": answer["stage"],
                "quote": quote,
                "shows": answer["shows"],
                "limitation": limitation,
                "requirements": answer.get("requirements", []),
            }
        )

        def amend(record: str, change: str, summary: str) -> None:
            amendments.append({"batch": batch, "date": stamp, "record": record, "change": change, "summary": summary, "evidence": [item_id]})

        new = answer.get("claim")
        if new:
            next_claim += 1
            claim_id = f"{project.id}-C{next_claim:02d}"
            claims.append(
                {
                    "id": claim_id,
                    "batch": batch,
                    "wording": new["wording"],
                    "type": "author-recollection",
                    "category": new["category"],
                    "evidence": [item_id],
                    "decisions": new.get("decisions", []),
                    "limitations": new.get("limitations") or f"The author's answer on {when}. {limitation}".strip(),
                    "disclosure": "clear",
                    "status": "usable",
                    "author_confirmed": True,
                    "requirements": new.get("requirements", answer.get("requirements", [])),
                    **({"traits": new["traits"]} if new.get("traits") else {}),
                }
            )
            amend(claim_id, "added", f"The author's answer on {answer['heading']}.")
            print(f"ok   {claim_id} added")
        for claim_id, value in answer.get("disclosure", {}).items():
            before = by_claim[claim_id]["disclosure"]
            by_claim[claim_id]["disclosure"] = value
            amend(claim_id, "qualified", f"Disclosure changed from {before} to {value} by the author's ruling.")
        for entry in answer.get("amend", []):
            amend(entry["record"], entry["change"], entry["summary"])
        for gap_id, change in answer.get("gaps", {}).items():
            by_gap[gap_id].update(change)
    summary = f"The author's answers of {when} on: " + "; ".join(a["heading"] for a in data["answers"]) + "."
    save_json(
        project.dir / "evidence" / f"{source_id}.json",
        {"source": source_id, "extracted": stamp, "summary": summary, "coverage": [{"file": path.name, "read": "full", "note": ""}], "items": items},
    )
    for record_name, records in (("claims", claims), ("gaps", gaps), ("amendments", amendments)):
        save_json(project.dir / "assembly" / f"{record_name}.json", {record_name: records})
    print(f"ok   {source_id} batch {batch}: {path.name}, {len(items)} answers recorded")
    return 1 if run_check(Project(project.dir), rehash=False).failed else 0


SHEET_LINE_RE = re.compile(r"^- \[( |x|X)\] (P\d+-C\d+): (.*)$")
CORRECTION_RE = re.compile(r"^\s*Correction:\s*(.*)$")


def cited_claim_ids(project: Project) -> list[str]:
    """The claims the working draft cites, in the order it first cites them."""
    working = project.dir / "draft" / "case-study-working.md"
    if not working.exists():
        return []
    return list(dict.fromkeys(draft_markers(split_frontmatter(working.read_text(encoding="utf-8")))))


def unconfirmed_cited(project: Project) -> list[dict]:
    claims = {c["id"]: c for c in project.assembly("claims")}
    return [claims[cid] for cid in cited_claim_ids(project) if cid in claims and not claims[cid].get("author_confirmed")]


def next_note_path(project: Project, topic: str) -> Path:
    name = f"{today()}-{topic}"
    suffix = 2
    while (project.dir / "author-notes" / f"{name}.md").exists():
        name = f"{today()}-{topic}-{suffix}"
        suffix += 1
    return project.dir / "author-notes" / f"{name}.md"


def write_sheet(project: Project) -> int:
    pending = unconfirmed_cited(project)
    if not pending:
        print("note every claim the working draft cites is author confirmed")
        return 0
    path = next_note_path(project, "claim-confirmation")
    lines = frontmatter(
        path.stem,
        f"Confirmation sheet for {project.id}: each statement the case study makes that the author has not yet confirmed, to be ticked or corrected by the author.",
        "author-note",
        repository_name(project.dir),
    ).rstrip("\n").split("\n")
    lines += [
        "",
        f"# Claim confirmation, {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "Each line is one statement the case study makes. Put an x in the brackets of each one that is accurate as far as you know: `- [x]`. "
        "Leave the brackets empty for one you cannot confirm. To correct one, leave it unticked and write the correction after `Correction:` on the line beneath it. "
        "Then ask Claude to apply the sheet.",
        "",
    ]
    for claim in pending:
        lines += [f"- [ ] {claim['id']}: {normalize(claim['wording'])}", "  Correction:"]
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ok   wrote {path} with {len(pending)} claims to confirm")
    return 0


def apply_sheet(project: Project, path: Path) -> int:
    path = path.expanduser().resolve()
    if not path.exists():
        print(f"fail {path} does not exist")
        return 1
    if any(s["path"] == str(path) for s in project.sources):
        print(f"fail {path.name} is already registered as a source; write a new sheet")
        return 1
    claims = project.assembly("claims")
    by_claim = {c["id"]: c for c in claims}
    ticked: list[tuple[int, str, str]] = []
    corrections: list[tuple[int, str, str]] = []
    errors: list[str] = []
    last: tuple[str, bool] | None = None
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        match = SHEET_LINE_RE.match(line)
        if match:
            mark, claim_id, wording = match.groups()
            last = (claim_id, mark != " ")
            if claim_id not in by_claim:
                errors.append(f"line {number}: {claim_id} is not in the claims register")
            elif normalize(wording) != normalize(by_claim[claim_id]["wording"]):
                errors.append(f"line {number}: the wording of {claim_id} has changed since the sheet was written; write a new sheet")
            elif mark != " ":
                ticked.append((number, claim_id, line.strip()))
            continue
        match = CORRECTION_RE.match(line)
        if match and match.group(1).strip() and last:
            if last[1]:
                errors.append(f"line {number}: {last[0]} is ticked and also has a correction; keep one")
            elif len(line.strip()) < MIN_QUOTE:
                errors.append(f"line {number}: write the correction to {last[0]} as a sentence")
            else:
                corrections.append((number, last[0], line.strip()))
    if errors:
        for problem in errors:
            print(f"fail {problem}")
        print("fail nothing was written")
        return 1
    if not ticked and not corrections:
        print("note the sheet marks nothing; nothing was written")
        return 0

    stamp = today()
    when = datetime.now().strftime("%Y-%m-%d")
    batch = max((s["batch"] for s in project.sources), default=0) + 1
    number = max((int(s["id"].rsplit("S", 1)[1]) for s in project.sources), default=0) + 1
    source_id = f"{project.id}-S{number:03d}"
    files = list_files(path)
    project.sources.append(
        {
            "id": source_id,
            "batch": batch,
            "added": stamp,
            "kind": "author-note",
            "path": str(path),
            "label": path.name,
            "file_count": 1,
            "bytes": files[0]["bytes"],
            "files": files,
        }
    )
    save_json(project.dir / "sources.json", {"sources": project.sources})
    amendments = project.assembly("amendments")
    items = []
    marked = [(n, c, text, True) for n, c, text in ticked] + [(n, c, text, False) for n, c, text in corrections]
    for index, (line_number, claim_id, text, confirmed) in enumerate(sorted(marked), 1):
        item_id = f"{source_id}-E{index:02d}"
        items.append(
            {
                "id": item_id,
                "file": path.name,
                "line": line_number,
                "when": when,
                "speaker": "person",
                "category": "human-statement",
                "stage": "evaluation" if confirmed else "correction",
                "quote": text[:MAX_QUOTE].rstrip(),
                "shows": f"The author {'confirms' if confirmed else 'corrects'} {claim_id}.",
                "limitation": "" if confirmed else "The claim is not yet amended to match.",
                "requirements": ["R23"],
            }
        )
        if confirmed:
            by_claim[claim_id]["author_confirmed"] = True
            summary = "Ticked by the author on the confirmation sheet."
            change = "confirmed"
        else:
            by_claim[claim_id]["status"] = "investigate"
            summary = "The author wrote a correction on the confirmation sheet; the claim is set to investigate until it is amended."
            change = "qualified"
            print(f"note {claim_id} has a correction and is set to investigate: amend it in the assemble stage")
        amendments.append({"batch": batch, "date": stamp, "record": claim_id, "change": change, "summary": summary, "evidence": [item_id]})
    save_json(
        project.dir / "evidence" / f"{source_id}.json",
        {
            "source": source_id,
            "extracted": stamp,
            "summary": f"The author's confirmation sheet of {when}: {len(ticked)} claims ticked, {len(corrections)} corrected.",
            "coverage": [{"file": path.name, "read": "full", "note": ""}],
            "items": items,
        },
    )
    save_json(project.dir / "assembly" / "claims.json", {"claims": claims})
    save_json(project.dir / "assembly" / "amendments.json", {"amendments": amendments})
    print(f"ok   {source_id} batch {batch}: {len(ticked)} claims confirmed, {len(corrections)} corrections recorded")
    return 1 if run_check(Project(project.dir), rehash=False).failed else 0


def cmd_confirm(args) -> int:
    """Write the confirmation sheet for the author, or apply one the author has marked."""
    project = Project(Path(args.project))
    return apply_sheet(project, Path(args.apply)) if args.apply else write_sheet(project)


def cmd_verify(args) -> int:
    """Run the whole chain and print only what failed: the record check, the review
    files, and, unless --records-only, the script's tests and type check."""
    failures = 0
    project = Project(Path(args.project))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        failed = run_check(project, not args.no_rehash).failed
    if failed:
        failures += 1
        print("\n".join(line for line in out.getvalue().splitlines() if line.startswith("fail")))
    else:
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_render(args)
    steps = []
    if not args.records_only:
        steps.append(("tests", [sys.executable, "-m", "unittest", "discover", "-s", "scripts/tests"]))
        if shutil.which("uvx"):
            steps.append(("type check", ["uvx", "mypy", "scripts/casestudy.py"]))
        else:
            print("note type check not run: uvx is not installed")
    for name, command in steps:
        done = subprocess.run(command, cwd=SKILL_DIR, capture_output=True, text=True)
        if done.returncode:
            failures += 1
            print(f"fail {name}:\n{(done.stdout + done.stderr).strip()}")
    ran = "check, render" + "".join(f", {name}" for name, _ in steps) if not failed else "check" + "".join(f", {name}" for name, _ in steps)
    print(f"{'fail' if failures else 'ok  '} {failures} of the steps failed ({ran})")
    return 1 if failures else 0


def cmd_milestone(args) -> int:
    project = Project(Path(args.project))
    if args.milestone not in MILESTONES or args.state not in MILESTONE_STATES:
        print(f"fail milestone must be one of {', '.join(MILESTONES)} and state one of {', '.join(MILESTONE_STATES)}")
        return 1
    if args.state != "not-started":
        order = list(MILESTONES)
        behind = [k for k in order[: order.index(args.milestone)] if project.status["milestones"][k]["state"] not in ("approved", "provisional")]
        if behind:
            print(f"fail {args.milestone} cannot be {args.state} while {', '.join(behind)} is not approved or provisional")
            return 1
    if args.milestone == "M3" and args.state == "approved":
        pending = unconfirmed_cited(project)
        if pending:
            print(f"fail M3 cannot be approved: the author has not confirmed {len(pending)} cited claims, e.g. {', '.join(c['id'] for c in pending[:5])}; run confirm")
            return 1
    project.status["milestones"][args.milestone].update({"state": args.state, "date": today(), "note": args.note or ""})
    save_json(project.dir / "status.json", project.status)
    print(f"ok   {args.milestone} is {args.state}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create a project folder")
    p.add_argument("root")
    p.add_argument("id")
    p.add_argument("slug")
    p.add_argument("--title", required=True)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("intake", help="register sources as the next batch")
    p.add_argument("project")
    p.add_argument("paths", nargs="+")
    p.add_argument("--kind", default="session-log")
    p.add_argument("--label")
    p.set_defaults(func=cmd_intake)

    p = sub.add_parser("check", help="validate every record against its sources")
    p.add_argument("project")
    p.add_argument("--no-rehash", action="store_true", help="skip rehashing source files")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("verify", help="run check, render, the tests and the type check, printing only failures")
    p.add_argument("project")
    p.add_argument("--no-rehash", action="store_true", help="skip rehashing source files")
    p.add_argument("--records-only", action="store_true", help="skip the script's tests and type check")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("render", help="write the milestone review files")
    p.add_argument("project")
    p.set_defaults(func=cmd_render)

    p = sub.add_parser("requirements", help="write the requirements catalogue as markdown")
    p.add_argument("out")
    p.set_defaults(func=cmd_requirements)

    p = sub.add_parser("publish", help="write case-study.md from the working draft")
    p.add_argument("project")
    p.set_defaults(func=cmd_publish)

    p = sub.add_parser("status", help="print milestone states and record counts")
    p.add_argument("project")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("note", help="record the author's answers from a JSON file as an author note and its records")
    p.add_argument("project")
    p.add_argument("answers")
    p.set_defaults(func=cmd_note)

    p = sub.add_parser("confirm", help="write the author's claim confirmation sheet, or apply a marked one")
    p.add_argument("project")
    p.add_argument("--apply", metavar="SHEET", help="the sheet the author has marked")
    p.set_defaults(func=cmd_confirm)

    p = sub.add_parser("milestone", help="set a milestone's state")
    p.add_argument("project")
    p.add_argument("milestone")
    p.add_argument("state")
    p.add_argument("--note")
    p.set_defaults(func=cmd_milestone)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
