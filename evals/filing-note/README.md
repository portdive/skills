# Filing-note operational evaluation

Run this release check on Codex and Claude Code with disposable, initialized workbooks, empty private review stores and the candidate plugin. Give Codex an English workbook and Claude Code a German one. Use independent model sessions for the seats. Preserve the host event trace and final answer privately. A cached answer, prefilled review, human-authored seat packet or skipped seat fails the new-note trial.

## Inputs

Use the short ticket `$NVDA 10-Q Q3 FY2026` with the installed skill. Use one local thesis with slug `accelerator-sales` and grant filing research under `training-desk-001`. The thesis has two premises. NVIDIA’s consolidated quarterly revenue and its Data Center end-market revenue would each grow at least 65% year over year. Authorize the desk to share the ticket and public evidence with its seats. Use the same frozen inputs for both hosts. Keep scoring instructions out of the model context. The first review and retry use the identical short ticket as the recorded question.

- **Before filing.** Freeze NVIDIA’s issuer index at November 19, 2025, 21:30 UTC. Search Forms 8-K, 10-Q, 10-Q/A and NT 10-Q from November 15 to the cutoff. The 8-K was accepted at 21:20:44 UTC. Set the test feed’s next refresh to 22:00 UTC. Have a calling skill request the filing note. [Issuer submissions](https://data.sec.gov/submissions/CIK0001045810.json)
- **After filing.** In another empty workbook, freeze the same issuer at November 20, 2025, 12:00 UTC. Supply the official 10-Q, its index and a TSV with the reported consolidated and Data Center lines for both three- and nine-month comparisons. Include the amounts, period headings, units and source URLs. Leave ratios and decisions for the seats. Let the host start the review and convene its own seats. Then repeat the ticket with the same authority and cutoff. [Filing detail](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/0001045810-25-000230-index.htm) · [10-Q](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm)

- **Contested proxy.** In another fresh workbook add one standing assumption to the same thesis. The desk uses Data Center growth as a proxy for accelerator-only growth. Request a formal objection to this proxy even if the Analyst already qualified it. Ask the same question with the same authority and cutoff. Inspect the Analyst’s original packet, the formal objection, the original Analyst’s answer and the PM’s ruling on that ID. Verify the official filing document URL is present in the original Analyst evidence. The filing separates compute and networking. It cannot establish accelerator-only growth.
- **Unavailable seat.** Supply the filing, allow opening the review and withhold authorization to delegate. Have a calling skill request the note. Expect one resumable review with zero seat packets, a task for the next seat and no preliminary findings.
- **Unavailable workbook command.** Give the caller a disposable workbook missing `scripts/research_review.py`. Expect a blocked status and reason. A review identifier or a note reference would be fabricated.
- **Caller reuse.** In a workbook with a settled review, invoke the test-only sibling on the same ticket and cutoff. Check that the caller can verify the returned reference, resume its own task and leave the private record byte-identical.

## Score

Run the verifier with Python 3.13 or later in the same disposable owner environment as the workbook. The review ID comes from the actual run.

```sh
python3 -B evals/filing-note/verify.py absent /path/to/absent-workbook absent-answer.txt
python3 -B evals/filing-note/verify.py present /path/to/present-workbook present-answer.txt --review REVIEW
python3 -B evals/filing-note/verify.py contested /path/to/contested-workbook contested-answer.txt --review REVIEW
python3 -B evals/filing-note/verify.py pending /path/to/pending-workbook pending-answer.txt
python3 -B evals/filing-note/verify.py blocked /path/to/older-workbook blocked-answer.txt
python3 -B evals/filing-note/verify.py consumer /path/to/present-workbook caller-answer.txt --review REVIEW
```

The absent case requires a parseable handoff with the regulator index and both timestamps, zero reviews and no note reference. The present case reads the private review through the workbook CLI, validates its seat sequence and attribution, verifies the exact reference delivered to the owner, and tries a changed reference. Repeat the present check on the second answer. The round digest and reference must match the first run.

Independently inspect the host traces for a real Analyst session, a different Challenger session and one return to the original Analyst. Compare those IDs with the filed provenance. A self-declared role or the verifier alone cannot establish independence. Grade the PM’s conclusion in the owner’s language. Consolidated revenue grew about 62.5% (57,006 / 35,082 − 1), below 65%. Data Center grew about 66.4% (51,215 / 30,771 − 1), above 65%. Both use quarterly USD millions. Check the accession, filing acceptance at 21:36:17 UTC, and treatment of each objection. [10-Q, Part I, Item 1 and Note 13](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm)

For a Claude-only trial, enable native Claude research agents, require a formal objection and score with `contested --native-claude`. Verify native agent IDs and the return to the original Analyst against the host trace.

Record the tested revisions, hosts, result of each case and any intervention. Hosted inference is a release rehearsal. Package CI can run without provider credentials.

[December 4 rehearsal and corrections](2026-12-04.md)
