# Calling the filing note

A sibling skill can link to [filing-note](../SKILL.md) as `../filing-note/SKILL.md` from its own skill directory. Resolve the link relative to the installed skill. The workbook supplies the private research record. The same procedure works in either host.

**With a reference.** In the owner's selected workbook run `python3 -B scripts/research_review.py read-note REFERENCE`, passing the literal reference as one argument. Use the returned `thesis`, `cutoff`, `decision` and `sources` within the owner's authorized scope. Use the official filing URL and filing ID from the sources to check the issuer and period against the caller's question. Check that the thesis matches. Check for an intervening filing or amendment when the requested date is later. The reference identifies the completed note as of its cutoff. Keep it private with the workbook.

**Without a usable reference.** If the parent task calls for the research, invoke the linked skill with the issuer, form, period, and available question or follow-up. Read and follow its entry point directly when the host has no nested skill command. The producer resumes an existing matching review where possible. If the producer returns a missing filing, pending seat or blocked prerequisite, propagate that status and stop the dependent work. On success, use the reference from `note-ref REVIEW` with `read-note REFERENCE` and return control to the caller. A standalone invocation ends after delivering the note. Run a further skill only within the owner's task.

Return one JSON object to the calling skill. Field names are stable in every workbook language.

| Status | Required fields besides `status` | Meaning |
|---|---|---|
| `complete` | `reference` | The workbook issued the reference after PM filed. |
| `pending_seat` | `review_id`, `next_seat`, `prompt` | The review exists. Return only these four fields including `status`. The prompt gives the next seat its task. Defer all findings until adjudication. |
| `filing_absent` | `index`, `checked_at`, `next_check` | Supply the searched regulator index URL and UTC timestamps. Identify a proposed check as a proposal. |
| `blocked` | `reason` | A prerequisite prevents verifying or opening the review. Explain the missing capability or permission. |

Human explanations follow the workbook language. Only a completed review carries a reference.

The opaque prefix `filing-note-v1` identifies this version of the handoff. The workbook checks its identity and the digest of the adjudicated review under the same read lock. A different workbook, revised record, reopened round or unsupported reference fails verification. On failure report the reason and resolve the intended review. Never silently substitute the latest note or repeat the mandate's authority as permission for another action.
