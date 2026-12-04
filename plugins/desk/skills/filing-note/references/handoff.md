# Calling the filing note

An installed sibling can link to [filing-note](../SKILL.md) as `../filing-note/SKILL.md` from its skill directory. Resolve helper paths relative to the installed skill, and run workbook commands from the owner's chosen checkout. When the host has no nested skill command, follow the linked entry point, then return to the parent task.

## Identify the research

Build the expected scope from the caller's authorized question, chosen thesis, UTC cutoff and independent regulator check. An ID and title supplied by the owner remain an owner-supplied thesis reference. Check the issuer, form, fiscal period, original filing and operative amendments. Include each operative document once. Use its canonical HTTPS document URL without an item fragment and its accession or regulator filing ID. Keep supporting and prior-period comparisons as ordinary evidence.

In the original Analyst packet, use one evidence row per operative document with `ref` exactly `Reviewed filing | ID | URL`, substituting the actual filing ID and document URL. Use that marker only for the documents being adjudicated. Put the item, section and observation in the row's `finding`. The workbook carries these references into the settled note.

Use the installed [scope checker](../scripts/note_scope.py) from the workbook directory. For a new review, the following prints the ID for `research_review.py start`. Substitute the authorized values and quote each argument. The same scope, authority and evidence cutoff produce the same ID.

```sh
python3 -B "$SKILL_DIR/scripts/note_scope.py" --new-id --authority-ref "$AUTHORITY" \
  --question "$QUESTION" --cutoff "$CUTOFF" --thesis "$SLUG" --filing "$ACCESSION" "$DOCUMENT_URL"
```

`SKILL_DIR` is the installed directory containing the producer’s `SKILL.md`. Use `--thesis-id ID TITLE` for an owner-supplied reference. Repeat `--filing ID URL` for the complete operative set. Include `--risk-instrument ID` only when the caller has authority for that exact listing and its private Risk evidence. For an older pending review, resume only when its scope and authority can be established. If the initial packet is missing and the ID does not bind the scope, ask the owner which review they meant.

## Consume a reference

Use the caller's expected scope in the same command, replacing `--new-id --authority-ref "$AUTHORITY"` with the literal reference as one quoted argument. The checker calls the workbook’s `read-note`, which verifies the originating private workbook, settled round and record digest. The checker also reads the original Analyst citations locally with `show REVIEW` and rechecks the supplied reference before delivery. This requires authority for the local check. The caller receives the settled note projection only. The checker returns the decision only when the question, thesis, instant, listing and complete operative filing set match. A note from a later cutoff would introduce look-ahead. For a later question, check for intervening filings and changes in evidence before seeking a new ruling. Any historical note used as context must carry its own cutoff and scope.

A related question can use an authorized historical observation as a source. The PM's ruling answers the recorded question. When the scope differs or an older note lacks operative-document markers, explain the difference. An authorized reader may inspect the original sources as historical evidence. Open a new review only if the caller authorized new research. A superseded or unreadable reference cannot silently select another note. A changed question or listing may require separate owner authority.

## Return to the caller

Return one JSON object with exactly the keys for its status. The owner’s standalone note may be prose. In a machine handoff put localized text inside the relevant string field and keep field names and tokens unchanged.

| Status | Fields besides `status` | When to return it |
|---|---|---|
| `complete` | `reference` | The PM filed and the scope check accepted the workbook-issued reference. |
| `pending_seat` | `review_id`, `next_seat`, `prompt` | A real workbook review exists and the outstanding seat needs to act. Set `prompt` to the exact next form command, `python3 -B scripts/research_review.py form REVIEW SEAT`, with the returned ID and seat substituted. A guide can explain the task in the owner’s language. |
| `filing_absent` | `index`, `checked_at`, `next_check` | A covering regulator search succeeded. Give its URL, the UTC check instant and a later proposed UTC check. |
| `blocked` | `reason` | Verification, authority, workbook access or another prerequisite prevents the requested work. |

If a usable reference is unavailable and new research is authorized, invoke the producer. Propagate a pending, absent or blocked response and stop the dependent work. On completion, consume the reference within the caller's scope. The private digest establishes the recorded content at its cutoff. It grants no access or trading authority.
