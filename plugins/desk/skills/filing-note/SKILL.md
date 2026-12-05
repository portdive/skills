---
name: filing-note
description: Determine what an issuer filing changes in an existing investment thesis. Convene an independent challenge, one original-Analyst reply and a PM ruling, or report a verified outstanding filing.
---

Accept a ticket such as `$NVDA 10-Q Q3 FY2027` or `NVDA 10-Q Q3 FY2027`. Keep the owner's exact wording in the workbook. Use the bare ticker for issuer lookup. The default question is what this filing changes in the selected thesis. A workbook follow-up can supply the research scope. Confirm the thesis or question if the choice would change the note.

When another skill is calling, your entire final response is the single JSON object in the [handoff contract](references/handoff.md). Put any explanation in its designated field. A preamble, code fence or follow-up paragraph breaks the caller’s parser.

1. **Establish the workspace and language.** Work in the owner's selected, initialized workbook. Read its seat and authority rules and `scripts/research_team/REVIEW.md`. Workbook 0.4.0 introduced `--guided language`, `start --filing-review`, `note-ref` and `read-note`. Check capabilities before opening a review. Run `python3 -B scripts/workbook_setup.py --guided language`. Present questions, results and proposed deadlines in the selected language. For `de`, explain unfamiliar terms in German. Keep original quotes alongside labeled translations. Preserve the exact question, issuer, IDs, periods, units, dates and command tokens. If the setting is unreadable, ask the owner. If a grouped command is denied, try the allowed read separately. Describe an unverified prerequisite as unverified.
2. **Verify the filing as of the cutoff.** Resolve the legal issuer, fiscal period, form and research cutoff. Use the regulator's index, including older index pages needed for the period. Compare acceptance times against the UTC cutoff. Identify the original filing, applicable amendments, their scope and any late notice. An earnings release or late notice alone cannot establish what the requested filing says. Cite the authoritative document URL, filing ID, acceptance time and evidence cutoff. An inaccessible or incomplete index, an ambiguous issuer, or an indexed filing with an unreadable document leaves the research blocked. Report `filing_absent` only after a successful index check covering the requested period. Give the check time and a later proposed check. Stop before opening a review.
3. **Open or resume the authorized review.** Confirm authority to share the question and necessary evidence with the participating seats. The owner retains all trading and allocation decisions. Run `python3 -B scripts/research_review.py brief --json` then `show REVIEW` for relevant filing reviews. Match the exact question, thesis, authority, cutoff, listing and operative filing set. An ordinary thesis review cannot stand in. For an identical retry retain the agreed cutoff. Follow the [handoff contract](references/handoff.md) to identify a new review or verify a settled match. Two concurrent starts for the same scope should use the same ID. Start with `research_review.py start REVIEW --filing-review` and the workbook's required arguments. On a conflict, inspect the existing record. A changed question or authority requires a new review. A later amendment can reopen a completed review under the workbook's reopening rules.
4. **Convene the seats.** Use genuinely separate Analyst, Challenger and PM sessions, and a separate Risk session for an authorized listing when required. For CLI delegation, capture each session ID and close unused stdin. Give each seat only its authorized evidence. Each Analyst finding states the claim, comparable periods, units, calculation, falsifier and strongest contrary evidence. In the **original Analyst packet**, cite each operative document in an evidence row with the exact `ref` format in the handoff contract. Put the item or note in `finding`. The Challenger checks the primary evidence independently and files identified objections or sourced independent tests. Resume the *same* Analyst session once. Answer every objection by ID with defend, revise or withdraw, reasons and evidence. Zero objections still requires that reply. Use the workbook's outstanding seat after any interruption. If a required seat is unavailable, give the next task and withhold preliminary findings.
5. **Adjudicate and deliver.** The PM rules on each objection, weighs the original findings, tests and reply, and records the affected theses, uncertainty, next evidence and reopening condition. Preserve `defer` and `escalate` as decisions in their own right. An exact-price decision needs the workbook's admissible Risk mark for that listing, cutoff and quote basis. Report the reason for an uncomputed mark. Render the decision in the owner's language with primary-source links. Once the PM files, obtain the private reference with `python3 -B scripts/research_review.py note-ref REVIEW` and verify its scope before passing it on. For a calling skill use the machine response in the handoff contract. A standalone invocation ends with the owner’s note.

## Optional Board reader

The skill and machine handoff work on the workbook 0.4.0 baseline. Offer the
[optional Filing Note Board extension](../../extensions/filing-note/README.md)
when the owner asks for it. Locate its package relative to this installed skill
or use the reviewed Skills repository, ref and ID `filing-note`. Before offering installation or update, check the candidate’s
`engines.workbook` floor (currently 0.5.1) against `workbook-release.toml`.
A workbook that imports the runtime separately may instead provide a verified
publisher tag and commit for its installed runtime. Check that the selected
workbook has `scripts/board_extensions.py` and accepts Board API 1’s
`filing-reviews` slot and `filing-review-records` capability. The owner
inspects the candidate’s version, requirements and digest. Use
the same source, ref and ID the owner reviewed. Only the owner confirms the
digest and executes Board installation, enablement or updates.

Continue the base skill if the extension is absent, unavailable, disabled,
unsupported, its minimum cannot be verified, or the owner declines. Use the workbook’s native filing view or
the verified note. The Board companion presents existing records and cannot
change the review, authority, seat independence, machine status or reference.
For a calling skill, keep the exact [handoff contract](references/handoff.md)
and omit extension instructions from the machine response.
