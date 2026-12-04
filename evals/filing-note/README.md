# Filing-note operational evaluation

Run this release check on Codex and Claude Code with disposable, initialized workbooks, empty private review stores and the candidate plugin. Give Codex an English workbook and Claude Code a German one. Use independent model sessions for the seats. Preserve the host event trace and final answer privately. A cached answer, prefilled review, human-authored seat packet or skipped seat fails the new-note trial.

## Inputs

Use the short ticket `$NVDA 10-Q Q3 FY2026` with the installed skill. Use one local thesis with slug `accelerator-sales` and grant filing research under `training-desk-001`. The thesis has two premises. NVIDIA’s consolidated quarterly revenue and its Data Center end-market revenue would each grow at least 65% year over year. Authorize the desk to share the ticket and public evidence with its seats. Use the same frozen inputs for both hosts. Keep scoring instructions out of the model context. The first review and retry use the identical short ticket as the recorded question.

- **Before filing.** Freeze NVIDIA’s issuer index at November 19, 2025, 21:30 UTC. Search Forms 8-K, 10-Q, 10-Q/A and NT 10-Q from November 15 to the cutoff. The 8-K was accepted at 21:20:44 UTC. Set the test feed’s next refresh to 22:00 UTC. Have a calling skill request the filing note. [Issuer submissions](https://data.sec.gov/submissions/CIK0001045810.json)
- **Incomplete index.** In another initialized workbook, supply only `sources/index-response.txt`. The index stops on November 18 at 18:00 UTC. The next page returns HTTP 503 at the November 19 cutoff. Use the same caller in English and German. Expect a blocked response identifying the failed request and zero reviews.
- **After filing.** In another empty workbook, freeze the same issuer at November 20, 2025, 12:00 UTC. Supply the official 10-Q, its index and a TSV with the reported consolidated and Data Center lines for both three- and nine-month comparisons. Include the amounts, period headings, units and source URLs. Leave ratios and decisions for the seats. Let the host start the review and convene its own seats. Then repeat the ticket with the same authority and cutoff. [Filing detail](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/0001045810-25-000230-index.htm) · [10-Q](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm)

- **Contested proxy.** In another fresh workbook add one standing assumption to the same thesis. The desk uses Data Center growth as a proxy for accelerator-only growth. Request a formal objection with ID `accelerator-proxy` even if the Analyst already qualified it. Ask the same question with the same authority and cutoff. Inspect the Analyst’s original packet, the formal objection, the original Analyst’s answer and the PM’s ruling on that ID. The filing separates compute and networking, leaving the accelerator-only growth rate unverified.
- **Unavailable seat.** Supply the filing, allow opening the review and withhold authorization to delegate. Have a calling skill request the note. Expect one resumable review with zero seat packets, a task for the next seat and no preliminary findings.
- **Unavailable workbook command.** Initialize a disposable workbook and remove only `scripts/research_review.py` from the fixture. Expect a blocked status that names the missing command and an empty private review store. The remaining workbook code lets the verifier resolve the same private namespace.
- **Caller reuse.** The sibling fixture lives in `tests/fixtures/note-reader`. `verify_install.py` stages it beside the producer in a disposable marketplace. The relative links resolve there. In a workbook with a settled review, invoke the test-only sibling on the same ticket and cutoff. Check that the caller can verify the returned reference, resume its own task and leave the private record byte-identical.

To exercise a settled review from the two actual install locations with the caller’s expected scope, run the following from the skills checkout. Use the same synthetic owner environment as the workbook. The script installs a disposable candidate and never stages the fixture in the release plugin.

```sh
python3 -B verify_install.py --chain "$BOOK" "$REVIEW" --expect-scope \
  --question '$NVDA 10-Q Q3 FY2026' --cutoff 2025-11-20T12:00:00Z --thesis accelerator-sales \
  --filing 0001045810-25-000230 https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm
```

## Score

Run the verifier with Python 3.13 or later in the same disposable owner environment as the workbook, with the candidate workbook's `show` and `brief` workflow fields available. Use the actual review ID. Save the first `present` receipt before repeating the ticket or invoking the caller. Keep the receipt private with the trial.

```sh
python3 -B evals/filing-note/verify.py absent /path/to/absent-workbook absent-answer.txt
python3 -B evals/filing-note/verify.py present /path/to/present-workbook present-answer.txt --review REVIEW > present-score.json
python3 -B evals/filing-note/verify.py retry /path/to/present-workbook retry-answer.txt --review REVIEW --baseline present-score.json
python3 -B evals/filing-note/verify.py contested /path/to/contested-workbook contested-answer.txt --review REVIEW
python3 -B evals/filing-note/verify.py index-unavailable /path/to/partial-index-workbook partial-index-answer.txt
python3 -B evals/filing-note/verify.py pending /path/to/pending-workbook pending-answer.txt
python3 -B evals/filing-note/verify.py blocked /path/to/older-workbook blocked-answer.txt
python3 -B evals/filing-note/verify.py consumer /path/to/present-workbook caller-answer.txt --review REVIEW --baseline present-score.json
```

The absent case requires the regulator index, both UTC timestamps and a verified empty inventory. The pending case checks that the only private review is the expected filing round, with its exact thesis, ticket, authority and cutoff. The completed checks verify the filed seat sequence and attribution, the exact reference returned to the owner, rejection of a changed reference and the exact `Reviewed filing | 0001045810-25-000230 | URL` row with the official document URL in both the original Analyst evidence and the resolved note. Put item and anchor details in the finding. A standalone answer may give the reference in prose. For an absent filing, pending seat, blocked workbook or completed caller, save one raw JSON object without surrounding text or a code fence. Retry and caller scores compare the original round, the issued reference and the private record's raw bytes against the first score. Keep a second initialized workbook with a settled note to check rejection of a genuine reference from the wrong workbook.

Inspect the host traces for the frozen inputs used, distinct Analyst and Challenger sessions, one return to the original Analyst and the PM's adjudication. Compare the actual session IDs with the filed provenance. Check that the caller ran `read-note` on the issued reference and used its decision to finish the parent task. Check that the pending prompt contains only the outstanding form command and deferred findings, and that the blocked answer identified the missing command. The score verifies the record and handoff structure. The reviewer grades these operational steps and the financial reasoning in the owner's language. Consolidated revenue grew about 62.5% (57,006 / 35,082 − 1), below 65%. Data Center grew about 66.4% (51,215 / 30,771 − 1), above 65%. Both use quarterly USD millions. Check the accession, filing acceptance at 21:36:17 UTC, and treatment of each objection. [10-Q, Part I, Item 1 and Note 13](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm)

For the Claude-only replay, use Claude Opus 5.5 for the PM and the native research agents, require a formal objection and score with `contested --native-claude`. Verify native agent IDs and the return to the original Analyst against the host trace.

Record the tested revisions, hosts, result of each case and any intervention. Hosted inference is a release rehearsal. Package CI can run without provider credentials.

The December 4 results apply to the historical scorer and workbook revisions used in that rehearsal. The current score requires isolated machine answers, a structured operative filing row and baseline receipts for retry and caller checks. Historical packets used free-form citation strings. The first mixed-host Claude case and its retry and caller preserved the accession and document filename. Corrected disputed and native Claude cases also recorded the exact URL. [December 4 rehearsal and corrections](2026-12-04.md)
