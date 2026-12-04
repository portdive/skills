"""Regression tests for the machine handoff that two real hosts interpreted differently."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from verify import ABSENT_AT, INDEX, NEXT_CHECK, check_absent, check_blocked, check_pending, handoff


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.result = {"status": "filing_absent", "index": INDEX, "checked_at": ABSENT_AT,
                       "next_check": NEXT_CHECK}

    @patch("verify.cli", return_value={"reviews": []})
    def test_localized_text_with_one_complete_machine_handoff(self, cli):
        answer = "Einreichung ausstehend.\n\n```json\n" + json.dumps(self.result) + "\n```"
        self.assertEqual(check_absent(Path("."), answer)["reviews"], 0)

    def test_first_claude_run_used_an_incompatible_index_key(self):
        self.result["searched_index"] = self.result.pop("index")
        with self.assertRaisesRegex(ValueError, "issuer index"):
            check_absent(Path("."), json.dumps(self.result))

    def test_a_missing_filing_must_leave_the_private_registry_empty(self):
        with patch("verify.cli", return_value={"reviews": [{"review_id": "unexpected"}]}):
            with self.assertRaisesRegex(ValueError, "created a review"):
                check_absent(Path("."), json.dumps(self.result))

    def test_a_parent_cannot_choose_between_two_handoffs(self):
        block = "```json\n" + json.dumps(self.result) + "\n```"
        with self.assertRaisesRegex(ValueError, "one JSON"):
            handoff(block + "\n" + block)

    def test_pending_seat_does_not_export_unreviewed_findings(self):
        result = {"status": "pending_seat", "review_id": "r1", "next_seat": "analyst", "prompt": "Evaluate.",
                  "preliminary_findings": ["The issuer passed."]}
        with self.assertRaisesRegex(ValueError, "only the seat"):
            check_pending(Path("."), json.dumps(result))

    def test_blocked_prerequisite_cannot_issue_a_review_identifier(self):
        with tempfile.TemporaryDirectory() as work:
            result = {"status": "blocked", "reason": "workbook update required", "review_id": "invented"}
            with self.assertRaisesRegex(ValueError, "issued an ID"):
                check_blocked(Path(work), json.dumps(result))
