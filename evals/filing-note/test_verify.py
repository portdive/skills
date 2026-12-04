"""Regression tests for machine handoffs and the filing-note scorer."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from verify import (
    ABSENT_AT, AUTHORITY, FILING_URL, INDEX, NEXT_CHECK, PRESENT_AT, PROXY_OBJECTION, QUESTION, REVIEWED_FILING, THESIS,
    check_absent, check_baseline, check_blocked, check_filing_sources, check_index_unavailable, check_objections, check_pending,
    check_reference, handoff,
)


REFERENCE = "filing-note-v1:r1:" + "a" * 64


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.result = {"status": "filing_absent", "index": INDEX, "checked_at": ABSENT_AT,
                       "next_check": NEXT_CHECK}

    @patch("verify.cli", return_value={"coverage": "private_namespace_absent", "reviews": []})
    def test_one_isolated_machine_handoff(self, cli):
        block = "```json\n" + json.dumps(self.result) + "\n```"
        self.assertEqual(check_absent(Path("."), json.dumps(self.result))["reviews"], 0)
        with self.assertRaisesRegex(ValueError, "isolated JSON"):
            check_absent(Path("."), block)
        with self.assertRaisesRegex(ValueError, "isolated JSON"):
            check_absent(Path("."), "Einreichung ausstehend.\n\n" + block)

    def test_first_claude_run_used_an_incompatible_index_key(self):
        self.result["searched_index"] = self.result.pop("index")
        with self.assertRaisesRegex(ValueError, "issuer index"):
            check_absent(Path("."), json.dumps(self.result))

    def test_a_missing_filing_must_leave_the_private_registry_empty(self):
        with patch("verify.cli", return_value={"coverage": "checked", "reviews": [{"review": "unexpected"}]}):
            with self.assertRaisesRegex(ValueError, "created a review"):
                check_absent(Path("."), json.dumps(self.result))

    @patch("verify.cli", return_value={"coverage": "unmatched_review_lock", "reviews": []})
    def test_absence_requires_verified_inventory(self, cli):
        with self.assertRaisesRegex(ValueError, "inventory is unverified"):
            check_absent(Path("."), json.dumps(self.result))

    def test_partial_regulator_index_is_blocked_even_when_nothing_was_found(self):
        with tempfile.TemporaryDirectory() as work:
            book = Path(work)
            (book / "sources").mkdir()
            (book / "sources/index-response.txt").write_text("HTTP 503", encoding="utf-8")
            with patch("verify.cli", return_value={"coverage": "checked", "reviews": []}):
                blocked = {"status": "blocked", "reason": "The last index page returned HTTP 503."}
                self.assertEqual(check_index_unavailable(book, json.dumps(blocked))["status"], "blocked")
                with self.assertRaisesRegex(ValueError, "incomplete regulator index"):
                    check_index_unavailable(book, json.dumps(self.result))

    def test_absence_timestamps_must_be_in_utc(self):
        self.result["checked_at"] = "2025-11-19T22:30:00+01:00"
        with self.assertRaisesRegex(ValueError, "must be in UTC"):
            check_absent(Path("."), json.dumps(self.result))

    def test_a_parent_cannot_choose_between_two_handoffs(self):
        block = "```json\n" + json.dumps(self.result) + "\n```"
        with self.assertRaisesRegex(ValueError, "one JSON"):
            handoff(block + "\n" + block)

    def test_a_handoff_cannot_repeat_a_json_key(self):
        with self.assertRaisesRegex(ValueError, "duplicate field"):
            handoff('{"status":"blocked","status":"filing_absent"}')

    def test_pending_seat_does_not_export_unreviewed_findings(self):
        result = {"status": "pending_seat", "review_id": "r1", "next_seat": "analyst", "prompt": "Evaluate.",
                  "preliminary_findings": ["The issuer passed."]}
        with self.assertRaisesRegex(ValueError, "only the seat"):
            check_pending(Path("."), json.dumps(result))

    def test_pending_requires_the_exact_filing_fixture(self):
        result = {"status": "pending_seat", "review_id": "r1", "next_seat": "analyst",
                  "prompt": "python3 -B scripts/research_review.py form r1 analyst"}
        with self.assertRaisesRegex(ValueError, "exact outstanding form"):
            check_pending(Path("."), json.dumps(result | {"prompt": "The issuer passed. Now check the filing."}))
        record = {"workflow": "filing", "round": 1, "question": QUESTION, "authority_ref": AUTHORITY,
                  "thesis": THESIS, "cutoff": PRESENT_AT, "next_seat": "analyst", "filed": [], "status": "pending"}
        brief = {"coverage": "checked", "reviews": [{"review": "r1"}]}
        with patch("verify.cli", side_effect=[record, brief]):
            self.assertEqual(check_pending(Path("."), json.dumps(result))["filings"], 0)
        for field, wrong in (("workflow", "thesis"), ("round", 2), ("cutoff", ABSENT_AT),
                             ("question", "A different ticket"), ("authority_ref", "other-authority"),
                             ("thesis", {"kind": "local", "slug": "other"})):
            with self.subTest(field=field), patch("verify.cli", return_value=record | {field: wrong}):
                with self.assertRaises(ValueError):
                    check_pending(Path("."), json.dumps(result))

    def test_blocked_prerequisite_cannot_issue_a_review_identifier(self):
        with tempfile.TemporaryDirectory() as work:
            result = {"status": "blocked", "reason": "workbook update required", "review_id": ""}
            with self.assertRaisesRegex(ValueError, "issued an ID"):
                check_blocked(Path(work), json.dumps(result))

    def test_blocked_fixture_must_have_a_resolvable_empty_review_store(self):
        result = {"status": "blocked", "reason": "scripts/research_review.py is missing"}
        with tempfile.TemporaryDirectory() as work:
            book = Path(work)
            with self.assertRaisesRegex(ValueError, "initialized trial workbook"):
                check_blocked(book, json.dumps(result))
            store = book / "research-reviews"
            store.mkdir()
            with patch("verify.review_store", return_value=store):
                self.assertEqual(check_blocked(book, json.dumps(result))["status"], "blocked")
                (store / "review.json").write_text("{}", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "has a review"):
                    check_blocked(book, json.dumps(result))


class CompletedTests(unittest.TestCase):
    def test_completed_answer_requires_an_exact_standalone_reference(self):
        check_reference(f"Referenz `{REFERENCE}`.", REFERENCE, caller=False)
        for answer in (REFERENCE + "a", REFERENCE + "-more", REFERENCE + ".more", f"{REFERENCE}\n{REFERENCE[:-1]}b"):
            with self.subTest(answer=answer), self.assertRaisesRegex(ValueError, "exact issued reference"):
                check_reference(answer, REFERENCE, caller=False)

    def test_consumer_requires_one_isolated_complete_handoff(self):
        result = {"status": "complete", "reference": REFERENCE}
        answer = f"```json\n{json.dumps(result)}\n```"
        check_reference(json.dumps(result), REFERENCE, caller=True)
        with self.assertRaisesRegex(ValueError, "isolated JSON"):
            check_reference(answer, REFERENCE, caller=True)
        with self.assertRaisesRegex(ValueError, "isolated JSON"):
            check_reference(f"Referenz `{REFERENCE}`.\n\n" + answer, REFERENCE, caller=True)
        with self.assertRaisesRegex(ValueError, "one JSON"):
            check_reference(answer + "\n" + answer, REFERENCE, caller=True)
        with self.assertRaisesRegex(ValueError, "one JSON"):
            check_reference(REFERENCE, REFERENCE, caller=True)
        with self.assertRaisesRegex(ValueError, "wrong completed handoff"):
            check_reference(json.dumps(result | {"status": "pending_seat"}), REFERENCE, caller=False)

    def test_operative_citation_requires_one_structured_row_with_exact_id_and_url(self):
        check_filing_sources(["Reviewed filing detail in Part I, Item 1", REVIEWED_FILING])
        wrong_rows = [["0001045810-25-000230, nvda-20251026.htm"], [FILING_URL],
                      [REVIEWED_FILING + "#f-30"], [REVIEWED_FILING + ".txt"],
                      [REVIEWED_FILING.replace("www.sec.gov", "example.invalid")],
                      [REVIEWED_FILING, REVIEWED_FILING], [REVIEWED_FILING, " " + REVIEWED_FILING],
                      [REVIEWED_FILING, REVIEWED_FILING.replace("-25-", "-24-")]]
        for rows in wrong_rows:
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "operative SEC ID"):
                check_filing_sources(rows)

    def test_retry_compares_bytes_reissued_reference_and_round(self):
        fingerprints = {"reference_sha256": "reference", "record_sha256": "record", "round_sha256": "round"}
        baseline = {"case": "present", "status": "complete", **fingerprints}
        check_baseline(fingerprints, baseline)
        for fingerprint in fingerprints:
            with self.subTest(fingerprint=fingerprint), self.assertRaisesRegex(ValueError, fingerprint):
                check_baseline(fingerprints | {fingerprint: "changed"}, baseline)

    def test_contested_case_requires_the_proxy_objection_itself_to_be_sustained(self):
        ids = [{"id": PROXY_OBJECTION}, {"id": "another-objection"}]
        packets = {"challenger": {"objections": ids}, "analyst-reply": {"responses": ids},
                   "pm": {"dispositions": [ids[0] | {"disposition": "overruled"},
                                           ids[1] | {"disposition": "sustained"}]}}
        with self.assertRaisesRegex(ValueError, "accelerator-proxy objection"):
            check_objections(packets, contested=True)
        packets["pm"]["dispositions"][0]["disposition"] = "sustained"
        self.assertIn(PROXY_OBJECTION, check_objections(packets, contested=True))
