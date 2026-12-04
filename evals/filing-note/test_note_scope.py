"""Exercise the installed scope check with an offline workbook command fixture."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCOPE_CHECK = (Path(__file__).resolve().parents[2] / "plugins/desk/skills/filing-note/scripts/note_scope.py")
REFERENCE = "filing-note-v1:fixture:" + "a" * 64
QUESTION = "Belegt der Bericht ein eigenständiges Wachstum bei Beschleunigern?"
CUTOFF = "2025-11-20T12:00:00Z"
FILING = ("test-100", "https://regulator.example/filings/10-q.html")
AMENDMENT = ("test-101", "https://regulator.example/filings/document?id=101")
PRIVATE_DECISION = "Private German decision fixture"
PRIVATE_MARK = "Private exact mark fixture"


def reviewed(filing):
    filing_id, url = filing
    return f"Reviewed filing | {filing_id} | {url}"


class NoteScopeTests(unittest.TestCase):
    def setUp(self):
        self.book = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.workbook_cli = self.book / "scripts/research_review.py"
        self.workbook_cli.parent.mkdir()
        self.workbook_cli.write_text(
            "from pathlib import Path\n"
            "import sys\n"
            f"assert sys.argv[1:] == ['read-note', {REFERENCE!r}]\n"
            "assert sys.stdin.read() == ''\n"
            "print(Path('note.json').read_text(encoding='utf-8'))\n",
            encoding="utf-8",
        )
        self.note = {"reference": REFERENCE, "question": QUESTION, "cutoff": CUTOFF,
                     "thesis": {"kind": "local", "slug": "accelerator-sales"}, "risk_instrument": None, "risk": None,
                     "decision": {"outcome": "revise", "reasoning": PRIVATE_DECISION},
                     "sources": [reviewed(FILING), "Note 13, Data Center end-market revenue"]}

    def cli(self, *mode, question=QUESTION, cutoff=CUTOFF, thesis=("--thesis", "accelerator-sales"),
            filings=(FILING,), risk=None):
        (self.book / "note.json").write_text(json.dumps(self.note, ensure_ascii=False), encoding="utf-8")
        if not mode:
            mode = (REFERENCE,)
        argv = [sys.executable, "-B", str(SCOPE_CHECK), *mode, "--question", question, "--cutoff", cutoff, *thesis]
        for filing in filings:
            argv.extend(("--filing", *filing))
        if risk is not None:
            argv.extend(("--risk-instrument", risk))
        return subprocess.run(argv, cwd=self.book, capture_output=True, encoding="utf-8", timeout=10)

    def assert_rejected(self, result, reason):
        self.assertEqual(result.returncode, 2, result)
        self.assertEqual(result.stdout, "")
        self.assertIn(reason, json.loads(result.stderr)["reason"])
        for content in (PRIVATE_DECISION, PRIVATE_MARK, FILING[1], AMENDMENT[1]):
            self.assertNotIn(content, result.stderr)

    def test_exact_scope_preserves_the_note_and_accepts_equivalent_utc_spellings(self):
        self.note["sources"].extend([reviewed(AMENDMENT), "Secondary evidence | https://issuer.example/supplement"])
        original = self.book / "note.json"
        result = self.cli(cutoff="2025-11-20T12:00:00.000000+00:00", filings=(AMENDMENT, FILING))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(json.loads(result.stdout), self.note)
        self.assertEqual(json.loads(original.read_text(encoding="utf-8")), self.note)

    def test_earlier_and_later_cutoffs_leave_the_decision_private(self):
        for cutoff in ("2025-11-19T22:00:00Z", "2025-11-20T13:00:00Z"):
            with self.subTest(cutoff=cutoff):
                self.assert_rejected(self.cli(cutoff=cutoff), "cutoff does not match")

    def test_exact_question_thesis_and_returned_reference_must_match(self):
        self.assert_rejected(self.cli(question=QUESTION + " "), "question does not match")
        self.assert_rejected(self.cli(thesis=("--thesis", "network-sales")), "thesis does not match")
        self.note["thesis"] = {"kind": "portdive", "id": "42", "title": "Beschleuniger"}
        self.assert_rejected(self.cli(thesis=("--thesis-id", "43", "Beschleuniger")), "thesis does not match")
        self.assert_rejected(self.cli(thesis=("--thesis-id", "42", "Netzwerktechnik")), "thesis does not match")
        matched = self.cli(thesis=("--thesis-id", "42", "Beschleuniger"))
        self.assertEqual(matched.returncode, 0, matched.stderr)
        self.note["reference"] = REFERENCE[:-1] + "b"
        self.assert_rejected(self.cli(thesis=("--thesis-id", "42", "Beschleuniger")), "requested verified note")

    def test_requires_the_full_set_of_matching_id_and_url_pairs(self):
        self.note["sources"].append(reviewed(AMENDMENT))
        self.assert_rejected(self.cli(), "filing set does not match")
        self.assert_rejected(self.cli(filings=(FILING, AMENDMENT, ("test-102", AMENDMENT[1]))), "filing set does not match")
        swapped = ((FILING[0], AMENDMENT[1]), (AMENDMENT[0], FILING[1]))
        self.assert_rejected(self.cli(filings=swapped), "filing set does not match")

    def test_legacy_prose_and_malformed_source_markers_do_not_prove_scope(self):
        self.note["sources"] = [f"{FILING[1]} accession {FILING[0]}, Note 13"]
        self.assert_rejected(self.cli(), "no explicit reviewed filing")
        self.note["sources"] = [reviewed(FILING), f"Reviewed filing|{AMENDMENT[0]}|{AMENDMENT[1]}"]
        self.assert_rejected(self.cli(), "malformed reviewed filing")

    def test_risk_listing_must_match_even_when_the_caller_omits_it(self):
        self.assert_rejected(self.cli(risk="iid:42"), "Risk listing does not match")
        self.note["risk_instrument"] = "iid:42"
        self.note["risk"] = {"mark": PRIVATE_MARK}
        self.assert_rejected(self.cli(), "Risk listing does not match")
        self.assert_rejected(self.cli(risk="iid:41"), "Risk listing does not match")
        matched = self.cli(risk="iid:42")
        self.assertEqual(matched.returncode, 0, matched.stderr)
        self.assertEqual(json.loads(matched.stdout)["risk"], self.note["risk"])

    def test_rejects_malformed_input_and_keeps_workbook_errors_private(self):
        self.assert_rejected(self.cli(cutoff="2025-11-20T13:00:00+01:00"), "UTC cutoff")
        self.assert_rejected(self.cli(cutoff="2025-11-20T12:00:00.0000001Z"), "UTC cutoff")
        self.assert_rejected(self.cli(filings=((FILING[0], FILING[1] + "#note13"),)), "HTTPS document URL")
        self.assert_rejected(self.cli(risk="isin:XX123"), "exact listing")
        self.assert_rejected(self.cli("--new-id", "--authority-ref", " "), "exact authority")
        self.workbook_cli.write_text(f"raise SystemExit({PRIVATE_DECISION!r})", encoding="utf-8")
        self.assert_rejected(self.cli(), "workbook could not verify")

    def test_review_id_ignores_filing_order_and_utc_spelling_but_binds_authority_and_scope(self):
        self.workbook_cli.unlink()

        def new_id(authority="synthetic-owner-instruction", filings=(FILING, AMENDMENT), **kwargs):
            result = self.cli("--new-id", "--authority-ref", authority, filings=filings, **kwargs)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            review_id = result.stdout.strip()
            self.assertRegex(review_id, r"^filing-[a-f0-9]{40}$")
            return review_id

        baseline = new_id()
        self.assertEqual(new_id(filings=(AMENDMENT, FILING, FILING), cutoff="2025-11-20T12:00:00+00:00"), baseline)
        for change in ({"authority": "different-owner-instruction"}, {"question": QUESTION + " "},
                       {"cutoff": "2025-11-20T12:00:01Z"}, {"filings": (FILING,)}, {"risk": "iid:42"},
                       {"filings": ((FILING[0], AMENDMENT[1]), AMENDMENT)},
                       {"thesis": ("--thesis-id", "42", "Beschleuniger")}):
            with self.subTest(change=change):
                self.assertNotEqual(new_id(**change), baseline)
