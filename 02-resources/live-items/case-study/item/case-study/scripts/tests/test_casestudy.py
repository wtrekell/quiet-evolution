"""Tests for casestudy.py. Run from the skill folder:
python3 -m unittest discover -s scripts/tests
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import casestudy  # noqa: E402


def run(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = casestudy.main(list(argv))
    return code, out.getvalue()


SESSION = """# Session

### P1 — 2026-11-09 17:02 PST

> Reviewing the schema file these are the things that stand out:
> 1. The console work should be treated as individual projects

**Tool result:**

checks passed: 24 of 24
"""


class CaseStudyTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "session-a"
        self.source.mkdir()
        (self.source / "a-prompts.md").write_text(SESSION, encoding="utf-8")
        code, _ = run("init", str(self.root / "cs"), "P01", "demo", "--title", "Demo")
        self.assertEqual(code, 0)
        self.dir = self.root / "cs" / "P01-demo"
        run("intake", str(self.dir), str(self.source))
        linter =self.root / "fake-linter"
        linter.write_text(f'#!/bin/sh\ncat "{self.root}/linter-output" 2>/dev/null\n', encoding="utf-8")
        linter.chmod(0o755)
        self.addCleanup(setattr, casestudy, "PROSE_LINTER", casestudy.PROSE_LINTER)
        casestudy.PROSE_LINTER = str(linter)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def item(self, **over) -> dict:
        base = {
            "id": "P01-S001-E01",
            "file": "a-prompts.md",
            "line": 5,
            "when": "2026-11-09 17:02 PST",
            "speaker": "person",
            "category": "human-statement",
            "stage": "correction",
            "quote": "these are the things that stand out: 1. The console work should be treated as individual projects",
            "shows": "The author asked for the console work to be split.",
            "limitation": "",
            "requirements": ["R11"],
        }
        base.update(over)
        return base

    def write_evidence(self, *items: dict) -> None:
        record = {
            "source": "P01-S001",
            "extracted": "261201",
            "summary": "One session.",
            "coverage": [{"file": "a-prompts.md", "read": "full", "note": ""}],
            "items": list(items),
        }
        (self.dir / "evidence" / "P01-S001.json").write_text(json.dumps(record), encoding="utf-8")

    def write_assembly(self, name: str, records: list[dict]) -> None:
        (self.dir / "assembly" / f"{name}.json").write_text(json.dumps({name: records}), encoding="utf-8")

    def claim(self, **over) -> dict:
        base = {
            "id": "P01-C01",
            "batch": 1,
            "wording": "I split the console work into separate projects.",
            "type": "fact",
            "category": "decision",
            "evidence": ["P01-S001-E01"],
            "limitations": "",
            "disclosure": "clear",
            "status": "usable",
            "author_confirmed": False,
            "requirements": ["R10"],
        }
        base.update(over)
        return base

    def test_intake_registers_files_with_hashes_and_skips_known_paths(self) -> None:
        sources = json.loads((self.dir / "sources.json").read_text())["sources"]
        self.assertEqual(sources[0]["id"], "P01-S001")
        self.assertEqual(sources[0]["batch"], 1)
        self.assertEqual(len(sources[0]["files"][0]["sha256"]), 64)
        _, out = run("intake", str(self.dir), str(self.source))
        self.assertIn("already registered", out)

    def test_second_intake_is_a_new_batch(self) -> None:
        note = self.root / "note.md"
        note.write_text("The console work was six projects.\n", encoding="utf-8")
        run("intake", str(self.dir), str(note), "--kind", "author-note")
        sources = json.loads((self.dir / "sources.json").read_text())["sources"]
        self.assertEqual((sources[1]["id"], sources[1]["batch"], sources[1]["kind"]), ("P01-S002", 2, "author-note"))

    def test_quote_across_blockquote_lines_passes(self) -> None:
        self.write_evidence(self.item())
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 0, out)

    def test_altered_quote_fails(self) -> None:
        self.write_evidence(self.item(quote="The console work must be treated as individual projects"))
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("quote not found in file", out)

    def test_quote_far_from_stated_line_fails(self) -> None:
        (self.source / "a-prompts.md").write_text(SESSION + "\n" * 60 + "a late line of text here\n", encoding="utf-8")
        self.write_evidence(self.item(quote="a late line of text here", line=2))
        code, out = run("check", str(self.dir), "--no-rehash")
        self.assertEqual(code, 1)
        self.assertIn("not near line 2", out)

    def test_invalid_evidence_json_fails_without_stopping_the_check(self) -> None:
        (self.dir / "evidence" / "P01-S001.json").write_text('{"source": ', encoding="utf-8")
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("P01-S001.json: not valid JSON", out)
        self.assertIn("1 failures", out)

    def test_changed_source_fails_rehash(self) -> None:
        (self.source / "a-prompts.md").write_text(SESSION + "edited\n", encoding="utf-8")
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("changed since intake", out)

    def test_unknown_vocabulary_and_missing_coverage_fail(self) -> None:
        (self.source / "extra.md").write_text("x\n", encoding="utf-8")
        run("intake", str(self.dir), str(self.root / "cs"))  # unrelated second source keeps ids moving
        sources = json.loads((self.dir / "sources.json").read_text())
        sources["sources"][0]["files"].append({"file": "extra.md", "bytes": 2, "sha256": casestudy.sha256(self.source / "extra.md")})
        (self.dir / "sources.json").write_text(json.dumps(sources), encoding="utf-8")
        self.write_evidence(self.item(category="fact"))
        code, out = run("check", str(self.dir), "--no-rehash")
        self.assertEqual(code, 1)
        self.assertIn("category='fact'", out)
        self.assertIn("coverage omits 1 markdown files", out)

    def test_claim_must_reference_existing_evidence(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim(evidence=["P01-S001-E09"])])
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("evidence item P01-S001-E09 does not exist", out)

    def test_qualify_claim_needs_limitation(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim(status="qualify")])
        code, out = run("check", str(self.dir))
        self.assertIn("needs the limitation", out)
        self.assertEqual(code, 1)

    def test_later_batch_record_needs_amendment(self) -> None:
        note = self.root / "note.md"
        note.write_text("The console work was six projects.\n", encoding="utf-8")
        run("intake", str(self.dir), str(note), "--kind", "author-note")
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim(batch=2)])
        code, out = run("check", str(self.dir))
        self.assertIn("without an amendment entry", out)
        self.write_assembly("amendments", [{"batch": 2, "date": "261201", "record": "P01-C01", "change": "added", "summary": "New.", "evidence": []}])
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 0, out)

    GLANCE = "## At a glance\n\n- The work: x [P01-C01].\n- My role: x [P01-C01].\n- When: x [P01-C01].\n- Result: x [P01-C01].\n- AI: x [P01-C01].\n"

    def draft(self, body: str, skeleton: bool = True) -> None:
        """Write a working draft. Tests about other rules get each skeleton section the
        body lacks appended, so only the rule under test can fail."""
        if skeleton:
            for heading, text in (
                ("## At a glance", self.GLANCE),
                ("## How the AI was set up", "## How the AI was set up\n\nOne agent wrote it [P01-C01].\n"),
                ("## Appendix", "## Appendix: what remains\n\nThe next check is a rerun [P01-C01].\n"),
            ):
                if heading not in body:
                    body += "\n" + text
        (self.dir / "draft" / "case-study-working.md").write_text(body, encoding="utf-8")

    def test_page_skeleton(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        self.draft("A subtitle [P01-C01].\n\n## At a glance\n\n- The work: x [P01-C01].\n- Result: x [P01-C01].\n\n## One\n\nI split it [P01-C01].\n", skeleton=False)
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("no title line", out)
        self.assertIn("'At a glance' lacks the items 'My role:', 'When:', 'AI:'", out)
        self.assertIn("no '## How the AI was set up' section", out)
        self.assertIn("no '## Appendix' section", out)
        self.assertIn("the page has 1 decision sections", out)
        self.draft("# T\n\n" + self.GLANCE + "\n## Split one project into six\n\nI split it [P01-C01].\n\n## Kept the review with me\n\nI kept it [P01-C01].\n")
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 0, out)
        self.assertNotIn("decision sections", out)
        self.assertNotIn("At a glance", out)

    def test_other_person_is_a_speaker(self) -> None:
        self.write_evidence(self.item(speaker="other-person"))
        self.write_assembly("claims", [self.claim()])
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 0, out)

    def test_draft_rules(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim(), self.claim(id="P01-C02", status="do-not-use")])
        self.draft("# T\n\n## One\n\nI split it [P01-C01].\n\n## Two\n\nNo marker here.\n\n## Three\n\nBad [P01-C02, P01-C09].\n")
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("section 'Two' cites no claim", out)
        self.assertIn("P01-C02, whose status is do-not-use", out)
        self.assertIn("P01-C09, which is not in the claims register", out)

    def test_details_file_and_narrative_length(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim(), self.claim(id="P01-C02", status="do-not-use")])
        self.draft(
            "# T\n\n## One\n\nI split it [P01-C01].\n\n## How the AI was set up\n\n"
            "One agent read every file and wrote the structure it found [P01-C01].\n\n"
            "## Appendix: what remains\n\nThe next check is a rerun [P01-C01].\n"
        )
        (self.dir / "draft" / "details.md").write_text("- 25 Nov: I moved the folder [P01-C02].\n", encoding="utf-8")
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("details file cites P01-C02, whose status is do-not-use", out)
        self.assertIn("the page's narrative, before its closing sections, is 7 words", out)

    def test_published_page_prose_is_linted(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        self.draft("# T\n\n## One\n\nI split it [P01-C01].\n")
        run("publish", str(self.dir))
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 0, out)
        self.assertIn("case-study.md has no spelling or grammar findings", out)
        final = self.dir / "case-study.md"
        (self.root / "linter-output").write_text(f"{final}:12:4: Spelling::SpellCheck: Did you mean `documented`?\n", encoding="utf-8")
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("fail case-study.md line 12:4: Spelling::SpellCheck: Did you mean `documented`?", out)

    def test_unprofessional_words_are_flagged_for_the_author(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        self.draft('# T\n\n## One\n\nI wrote: "That\'s a stupid rule" [P01-C01]. I scrapped it [P01-C01].\n')
        run("publish", str(self.dir))
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"note flag: case-study\.md line \d+ holds 'stupid'")
        self.assertNotIn("'scrapped'", out)

    def test_every_sentence_needs_a_marker(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        self.draft(
            "# T\n\nA subtitle [P01-C01].\n\n```mermaid\nflowchart TD\n  A --> B\n```\n\n## One\n\n"
            'I asked: "Is it split?" [P01-C01] It cut my time by 60 percent. I split it [P01-C01].\n\n'
            "What I did:\n\n- Role: I led it [P01-C01].\n- State: shipped.\n\n"
            "This page was assembled with AI assistance [no-claim]. It took 3 days [no-claim].\n"
        )
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn('no claim marker: "It cut my time by 60 percent."', out)
        self.assertIn('no claim marker: "State: shipped."', out)
        self.assertIn('marked [no-claim] holds a number: "It took 3 days [no-claim]."', out)
        self.assertNotIn("Is it split", out)
        self.assertNotIn("What I did", out)
        self.assertIn("2 sentences are marked [no-claim]", out)
        run("publish", str(self.dir))
        self.assertIn("This page was assembled with AI assistance. It took 3 days.", (self.dir / "case-study.md").read_text())

    def test_usable_fact_needs_more_than_an_agent_statement(self) -> None:
        self.write_evidence(self.item(speaker="assistant", category="ai-completion-claim"))
        self.write_assembly("claims", [self.claim()])
        self.assertIn("rests only on an agent's statements", run("check", str(self.dir))[1])
        self.write_assembly("claims", [self.claim(status="qualify", limitations="The agent's own account.")])
        self.assertEqual(run("check", str(self.dir))[0], 0)

    def test_publish_strips_markers_and_check_guards_the_final(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        self.draft("# T\n\n> AUTHOR TODO: Name the artifact.\n\n## One\n\nI split the Atlantis work [P01-C01]. Then more [P01-C01, P01-C01].\n")
        run("publish", str(self.dir))
        final = (self.dir / "case-study.md").read_text()
        self.assertIn("I split the Atlantis work. Then more.", final)
        self.assertNotIn("AUTHOR TODO", final)
        self.assertIn("# T\n\n## One", final)
        run("render", str(self.dir))
        self.assertIn("1. Name the artifact.", (self.dir / "reviews" / "M3-case-study-review.md").read_text())
        self.assertNotIn("P01-C01", final.split("---\n", 2)[2])
        self.assertEqual(run("check", str(self.dir))[0], 0)
        (self.dir / "withheld-terms.txt").write_text("Atlantis\n", encoding="utf-8")
        code, out = run("check", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("withheld terms: Atlantis", out)
        self.assertNotIn("ok   case-study.md matches", out)
        (self.dir / "withheld-terms.txt").write_text("", encoding="utf-8")
        with (self.dir / "case-study.md").open("a") as handle:
            handle.write("hand edit\n")
        self.assertIn("differs from the working draft", run("check", str(self.dir))[1])

    def test_render_and_milestone(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        self.draft("# T\n\n## One\n\nI split it [P01-C01].\n")
        code, out = run("milestone", str(self.dir), "M1", "provisional")
        self.assertEqual(code, 1)
        self.assertIn("M1 cannot be provisional while M0 is not approved or provisional", out)
        run("milestone", str(self.dir), "M0", "approved")
        run("milestone", str(self.dir), "M1", "provisional", "--note", "Run through.")
        code, _ = run("render", str(self.dir))
        self.assertEqual(code, 0)
        m0 = (self.dir / "reviews" / "M0-selection-review.md").read_text()
        self.assertIn("| 1 | P01-S001 | session-log | 1 | session-a |", m0)
        m1 = (self.dir / "reviews" / "M1-capture-review.md").read_text()
        self.assertIn("**provisional**", m1)
        self.assertIn("P01-S001-E01", m1)
        self.assertIn("P01-C01", (self.dir / "reviews" / "M2-assembly-review.md").read_text())
        m3 = (self.dir / "reviews" / "M3-case-study-review.md").read_text()
        self.assertRegex(m3, r"\| R10 \| must \| [^|]+ \| 1 \|")
        self.assertEqual(run("milestone", str(self.dir), "M9", "approved")[0], 1)

    def answers(self, **over) -> Path:
        answer = {
            "heading": "who else used it",
            "question": "Has anyone else used the structure?",
            "answer": "No one yet",
            "option": "Nobody but me has used it.",
            "stage": "evaluation",
            "shows": "No one else has used the structure.",
            "requirements": ["R19"],
            "claim": {"wording": "No one else has used the structure.", "category": "limitation"},
            "disclosure": {"P01-C01": "generalize"},
            "gaps": {"P01-G01": {"status": "answered"}},
        }
        answer.update(over)
        path = self.root / "answers.json"
        path.write_text(json.dumps({"topic": "author-answers", "description": "One answer.", "answers": [answer]}), encoding="utf-8")
        return path

    def note_setup(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        self.write_assembly("gaps", [{"id": "P01-G01", "batch": 1, "requirement": "R19", "missing": "Use by others.", "question": "Has anyone used it?", "effect": "Unstated.", "status": "open"}])

    def test_note_records_answers_and_passes_check(self) -> None:
        self.note_setup()
        code, out = run("note", str(self.dir), str(self.answers()))
        self.assertEqual(code, 0, out)
        sources = json.loads((self.dir / "sources.json").read_text())["sources"]
        self.assertEqual((sources[1]["id"], sources[1]["batch"], sources[1]["kind"]), ("P01-S002", 2, "author-note"))
        note = Path(sources[1]["path"]).read_text()
        self.assertIn('Answer chosen by the author, on who else used it: "No one yet"', note)
        claims = json.loads((self.dir / "assembly" / "claims.json").read_text())["claims"]
        self.assertFalse(claims[0]["author_confirmed"])
        self.assertEqual(claims[0]["disclosure"], "generalize")
        self.assertEqual((claims[1]["id"], claims[1]["batch"], claims[1]["type"]), ("P01-C02", 2, "author-recollection"))
        self.assertEqual(claims[1]["evidence"], ["P01-S002-E01"])
        changes = [(a["record"], a["change"]) for a in json.loads((self.dir / "assembly" / "amendments.json").read_text())["amendments"]]
        self.assertEqual(changes, [("P01-C02", "added"), ("P01-C01", "qualified")])
        self.assertEqual(json.loads((self.dir / "assembly" / "gaps.json").read_text())["gaps"][0]["status"], "answered")
        self.assertEqual(run("check", str(self.dir))[0], 0)

    def test_note_with_unknown_key_or_record_writes_nothing(self) -> None:
        self.note_setup()
        code, out = run("note", str(self.dir), str(self.answers(disclosure={"P01-C09": "clear"}, ruling="x")))
        self.assertEqual(code, 1)
        self.assertIn("unknown key 'ruling'", out)
        self.assertIn("disclosure names unknown claim P01-C09", out)
        self.assertIn("nothing was written", out)
        self.assertEqual(len(json.loads((self.dir / "sources.json").read_text())["sources"]), 1)
        self.assertEqual(list((self.dir / "author-notes").iterdir()), [])

    def test_note_claim_about_a_reason_needs_typed_words(self) -> None:
        self.note_setup()
        claim = {"wording": "I used two architects to catch errors.", "category": "decision"}
        code, out = run("note", str(self.dir), str(self.answers(claim=claim)))
        self.assertEqual(code, 1)
        self.assertIn("a 'decision' claim needs the author's typed words", out)
        code, out = run("note", str(self.dir), str(self.answers(claim=claim, typed=True, option=None)))
        self.assertEqual(code, 0, out)

    def test_confirm_sheet_sets_each_ticked_claim_and_gates_m3(self) -> None:
        self.write_evidence(self.item())
        second = self.claim(id="P01-C02", wording="I named the six projects.")
        self.write_assembly("claims", [self.claim(), second])
        self.draft("# T\n\n## One\n\nI split it [P01-C01]. I named them [P01-C02].\n")
        for key in ("M0", "M1", "M2"):
            run("milestone", str(self.dir), key, "approved")
        code, out = run("milestone", str(self.dir), "M3", "approved")
        self.assertEqual(code, 1)
        self.assertIn("has not confirmed 2 cited claims", out)
        code, out = run("confirm", str(self.dir))
        self.assertEqual(code, 0, out)
        sheet = next((self.dir / "author-notes").glob("*-claim-confirmation.md"))
        text = sheet.read_text()
        self.assertIn("- [ ] P01-C02: I named the six projects.", text)
        marked = text.replace("- [ ] P01-C01", "- [x] P01-C01").replace(
            "I named the six projects.\n  Correction:", "I named the six projects.\n  Correction: I named five projects, not six."
        )
        sheet.write_text(marked.replace("I split the console work", "I merged the console work"))
        code, out = run("confirm", str(self.dir), "--apply", str(sheet))
        self.assertEqual(code, 1)
        self.assertIn("the wording of P01-C01 has changed", out)
        self.assertEqual(len(json.loads((self.dir / "sources.json").read_text())["sources"]), 1)
        sheet.write_text(marked)
        code, out = run("confirm", str(self.dir), "--apply", str(sheet))
        self.assertEqual(code, 1, out)
        self.assertIn("1 claims confirmed, 1 corrections recorded", out)
        self.assertIn("working draft cites P01-C02, whose status is investigate", out)
        claims = json.loads((self.dir / "assembly" / "claims.json").read_text())["claims"]
        self.assertEqual([(c["author_confirmed"], c["status"]) for c in claims], [(True, "usable"), (False, "investigate")])
        changes = [(a["record"], a["change"]) for a in json.loads((self.dir / "assembly" / "amendments.json").read_text())["amendments"]]
        self.assertEqual(changes, [("P01-C01", "confirmed"), ("P01-C02", "qualified")])
        self.assertIn("is already registered", run("confirm", str(self.dir), "--apply", str(sheet))[1])
        self.draft("# T\n\n## One\n\nI split it [P01-C01].\n")
        self.assertEqual(run("milestone", str(self.dir), "M3", "approved")[0], 0)

    def test_traits_are_validated_and_rendered(self) -> None:
        self.write_evidence(self.item(traits=["T01", "T99"]))
        self.write_assembly("claims", [self.claim(traits=["T01", "T98"])])
        out = run("check", str(self.dir))[1]
        self.assertIn("P01-S001-E01: unknown trait T99", out)
        self.assertIn("P01-C01: trait T98 does not exist", out)
        self.write_evidence(self.item(traits=["T01"]))
        self.write_assembly("claims", [self.claim(traits=["T01"])])
        self.draft("# T\n\n## One\n\nI split it [P01-C01].\n")
        self.assertEqual(run("check", str(self.dir))[0], 0)
        run("render", str(self.dir))
        self.assertRegex((self.dir / "reviews" / "M2-assembly-review.md").read_text(), r"\| T01 Judgment on AI output \| hiring \| [^|]+ \| 1 \| P01-C01 \|")
        self.assertIn("| T01 Judgment on AI output | hiring | P01-C01 | none |", (self.dir / "reviews" / "M3-case-study-review.md").read_text())
        ids = [t["id"] for t in casestudy.load_traits()]
        self.assertEqual(ids, [f"T{n:02d}" for n in range(1, len(ids) + 1)])
        for trait in casestudy.load_traits():
            self.assertIn(trait["support"], ("hiring", "practice", "reports"))
            for key in ("name", "definition", "shown_by", "counter_signal", "basis"):
                self.assertTrue(trait[key])

    def test_requirements_file_is_well_formed(self) -> None:
        requirements = casestudy.load_requirements()
        ids = [r["id"] for r in requirements]
        self.assertEqual(ids, [f"R{n:02d}" for n in range(1, len(ids) + 1)])
        for req in requirements:
            self.assertIn(req["level"], ("must", "helpful"))
            for key in ("section", "need", "why", "evidence", "basis"):
                self.assertTrue(req[key])
        out = self.root / "requirements.md"
        self.assertEqual(run("requirements", str(out))[0], 0)
        text = out.read_text()
        self.assertIn(f"| {ids[-1]} |", text)
        self.assertIn("| T01 | Judgment on AI output |", text)
        for section in {r["section"] for r in requirements}:
            self.assertEqual(text.count(f"\n## {section}\n"), 1)
    def test_requirements_without_a_cited_claim_and_critic_rulings(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        self.draft("# T\n\n## One\n\nI split it [P01-C01].\n")
        out = run("check", str(self.dir))[1]
        self.assertRegex(out, r"note \d+ requirements have no claim on the page: R01 \(must\), ")
        self.assertNotIn("R10 (must)", out)
        self.assertNotIn("the latest critique", out)
        draft = self.dir / "draft"
        (draft / "critique-2.md").write_text("## Requirements\n\n- R04: met. An older ruling.\n", encoding="utf-8")
        (draft / "critique-10.md").write_text(
            "## Requirements\n\n- R04: unmet. No artifact from the work.\n- R10: met\n- R12: unmet\n- R19: limit — stated in At a glance.\n\n## Verification\n\n- R10: unmet. The second decision was cut.\n",
            encoding="utf-8",
        )
        out = run("check", str(self.dir))[1]
        self.assertIn("the latest critique rules 2 must requirements unmet: R04, R10", out)
        self.assertRegex(out, r"the latest critique does not rule on \d+ requirements: R01, ")
        run("render", str(self.dir))
        m3 = (self.dir / "reviews" / "M3-case-study-review.md").read_text()
        self.assertRegex(m3, r"\| R04 \| must \| [^|]+ \| 0 \| unmet: No artifact from the work\. \|")
        self.assertRegex(m3, r"\| R10 \| must \| [^|]+ \| 1 \| unmet: The second decision was cut\. \|")
        self.assertRegex(m3, r"\| R19 \| must \| [^|]+ \| 0 \| limit: stated in At a glance\. \|")
        self.assertRegex(m3, r"\| R01 \| must \| [^|]+ \| 0 \| not ruled \|")
        self.assertIn("`draft/critique-2.md`, `draft/critique-10.md`", m3)

    def test_verify_prints_only_failures_and_renders_when_the_check_passes(self) -> None:
        self.write_evidence(self.item())
        self.write_assembly("claims", [self.claim()])
        code, out = run("verify", str(self.dir), "--records-only")
        self.assertEqual(code, 0)
        self.assertEqual(out, "ok   0 of the steps failed (check, render)\n")
        self.assertTrue((self.dir / "reviews" / "M2-assembly-review.md").exists())
        (self.dir / "reviews" / "M2-assembly-review.md").unlink()
        self.write_assembly("claims", [self.claim(evidence=["P01-S001-E09"])])
        code, out = run("verify", str(self.dir), "--records-only")
        self.assertEqual(code, 1)
        self.assertEqual(out, "fail P01-C01: evidence item P01-S001-E09 does not exist\nfail 1 of the steps failed (check)\n")
        self.assertFalse((self.dir / "reviews" / "M2-assembly-review.md").exists())

    def test_note_claim_takes_traits(self) -> None:
        self.note_setup()
        code, out = run("note", str(self.dir), str(self.answers(claim={"wording": "No one else has used it.", "category": "limitation", "traits": ["T99"]})))
        self.assertEqual(code, 1)
        self.assertIn("claim names unknown trait T99", out)
        code, _ = run("note", str(self.dir), str(self.answers(claim={"wording": "No one else has used it.", "category": "limitation", "traits": ["T07"]})))
        self.assertEqual(code, 0)
        claims = json.loads((self.dir / "assembly" / "claims.json").read_text())["claims"]
        self.assertEqual(claims[-1]["traits"], ["T07"])


if __name__ == "__main__":
    unittest.main()
