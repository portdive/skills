# Calling the filing note

A sibling skill can link to [filing-note](../SKILL.md) as `../filing-note/SKILL.md` from its own skill directory. Resolve the link relative to the installed skill. The workbook supplies the private research record. The same procedure works in either host.

**With a reference.** In the owner's selected workbook run `python3 -B scripts/research_review.py read-note REFERENCE`, passing the literal reference as one argument. Use the returned `thesis`, `cutoff`, `decision` and `sources` within the owner's authorized scope. Check the issuer, period, thesis and sources against the caller's question. Check for an intervening filing or amendment when the requested date is later. The reference identifies the completed note as of its cutoff. Keep it private with the workbook.

**Without a usable reference.** If the parent task calls for the research, invoke the linked skill with the issuer, form, period, and available question or follow-up. Read and follow its entry point directly when the host has no nested skill command. The producer resumes an existing matching review where possible. If it returns a pending seat or missing filing, propagate that status and stop the dependent work. On success, use the reference from `note-ref REVIEW` with `read-note REFERENCE` and return control to the caller. A standalone invocation ends after delivering the note. Run a further skill only within the owner's task.

Use stable status keys when returning to an agent. Return `complete` with `reference`, `pending_seat` with `review_id` and `next_seat`, or `filing_absent` with the searched index, `checked_at` and `next_check`. A proposed next check is identified as a proposal. Human explanations follow the workbook language.

The opaque prefix `filing-note-v1` identifies this version of the handoff. The workbook checks its identity and the digest of the adjudicated review under the same read lock. A different workbook, revised record, reopened round or unsupported reference fails verification. On failure report the reason and resolve the intended review. Never silently substitute the latest note or repeat the mandate's authority as permission for another action.
