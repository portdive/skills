"""Check a filing note against an authorized caller's exact scope."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit


NAME = r"[a-z0-9][a-z0-9_-]{0,62}"
REFERENCE = re.compile(rf"filing-note-v1:(?P<review>{NAME}):[a-f0-9]{{64}}")
UTC_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt ][0-9]{2}:[0-9]{2}:[0-9]{2}"
                           r"(?:[.,][0-9]{1,6})?(?:Z|\+00:00)")
LISTING = re.compile(r"(?:iid:[1-9][0-9]*|[A-Za-z0-9_]{2,16}:[A-Za-z0-9._/-]{1,63})")
FILING_MARKER = "Reviewed filing"
WORKBOOK_REVIEW = "scripts/research_review.py"


def cutoff_text(value):
    if isinstance(value, str) and UTC_TIMESTAMP.fullmatch(value):
        try:
            instant = datetime.fromisoformat(value).astimezone(timezone.utc)
            return instant.isoformat().replace("+00:00", "Z")
        except ValueError:
            pass
    raise ValueError("a UTC cutoff ending in Z or +00:00 is required")


def owner_text(value, label):
    if not value.strip() or len(value) > 8192 or any(not c.isprintable() and c not in "\r\n\t" for c in value):
        raise ValueError(f"{label} requires nonblank text")
    return value


def filing_pair(filing_id, url):
    if not filing_id or any(not c.isprintable() or c.isspace() or c == "|" for c in filing_id):
        raise ValueError("a nonblank filing ID without spaces or delimiters is required")
    try:
        parsed = urlsplit(url)
        port = parsed.port
        if (url.isascii() and all(33 <= ord(c) <= 126 and c not in "|\\#" for c in url)
                and parsed.scheme == "https" and parsed.hostname and parsed.username is None and port != 0
                and (parsed.path not in ("", "/") or parsed.query)):
            return filing_id, url
    except ValueError:
        pass
    raise ValueError("an absolute HTTPS document URL without credentials or a fragment is required")


def expected_scope(args):
    if args.thesis is not None:
        if not re.fullmatch(NAME, args.thesis):
            raise ValueError("a lowercase workbook thesis slug is required")
        thesis = {"kind": "local", "slug": args.thesis}
    else:
        thesis_id, title = args.thesis_id
        if not re.fullmatch(r"[1-9][0-9]{0,19}", thesis_id):
            raise ValueError("a positive numeric portdive thesis ID is required")
        if not title or len(title) > 512 or title != title.strip() or any(not c.isprintable() and c != "\n" for c in title):
            raise ValueError("a portdive thesis title is required")
        thesis = {"kind": "portdive", "id": thesis_id, "title": title}
    listing = args.risk_instrument
    if listing is not None:
        prefix = listing.partition(":")[0].lower()
        if (len(listing) > 80 or not LISTING.fullmatch(listing) or prefix == "isin"
                or (prefix == "iid" and not re.fullmatch(r"iid:[1-9][0-9]*", listing))):
            raise ValueError("Risk requires an exact listing such as iid:42 or XNAS:EXAMPLE")
    return {"question": owner_text(args.question, "the exact question"), "thesis": thesis,
            "cutoff": cutoff_text(args.cutoff), "filings": sorted({filing_pair(*pair) for pair in args.filing}),
            "risk_instrument": listing}


def new_review_id(scope, authority):
    payload = {"schema": "filing-note-review-id-v1", "authority_ref": owner_text(authority, "the exact authority"),
               **scope}
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "filing-" + hashlib.sha256(canonical).hexdigest()[:40]


def workbook_report(command, value, failure):
    try:
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", WORKBOOK_REVIEW, command, value],
                                stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
                                env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=30, check=True)
        report = json.loads(result.stdout)
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError):
        raise ValueError(failure) from None
    if not isinstance(report, dict):
        raise ValueError(failure)
    return report


def read_note(reference, review_id):
    note = workbook_report("read-note", reference, "the selected workbook could not verify the note reference")
    if (note.get("reference") != reference or note.get("review_id") != review_id
            or type(note.get("round")) is not int or note["round"] < 1 or not isinstance(note.get("decision"), dict)):
        raise ValueError("the workbook did not return the requested verified note")
    return note


def reviewed_filings(sources):
    if not isinstance(sources, list) or not all(isinstance(source, str) for source in sources):
        raise ValueError("the note does not contain a readable source list")
    filings = set()
    for source in sources:
        if re.match(r"^\s*Reviewed filing\s*\|", source):
            parts = source.split(" | ")
            if len(parts) != 3 or parts[0] != FILING_MARKER:
                raise ValueError("the note has a malformed reviewed filing source")
            try:
                filings.add(filing_pair(*parts[1:]))
            except ValueError:
                raise ValueError("the note has a malformed reviewed filing source") from None
    if not filings:
        raise ValueError("the note has no explicit reviewed filing sources")
    return filings


def check_note(note, scope):
    if note.get("question") != scope["question"]:
        raise ValueError("the note's question does not match the requested question")
    if note.get("thesis") != scope["thesis"]:
        raise ValueError("the note's thesis does not match the requested thesis")
    if cutoff_text(note.get("cutoff")) != scope["cutoff"]:
        raise ValueError("the note's cutoff does not match the requested UTC cutoff")
    if ("risk_instrument" not in note or note["risk_instrument"] != scope["risk_instrument"]
            or (scope["risk_instrument"] is None and note.get("risk") is not None)):
        raise ValueError("the note's Risk listing does not match the requested scope")
    if reviewed_filings(note.get("sources")) != set(scope["filings"]):
        raise ValueError("the note's reviewed filing set does not match the requested filings")


def check_original_analyst(note, filings):
    review_id, round_number = note["review_id"], note["round"]
    review = workbook_report("show", review_id, "the selected workbook could not verify the original Analyst sources")
    if (review.get("review_id") != review_id or type(review.get("round")) is not int
            or review["round"] != round_number or review.get("workflow") != "filing"
            or review.get("status") != "complete"):
        raise ValueError("the original Analyst packet is unavailable for the verified filing round")
    try:
        evidence = review["current_round"]["filings"]["analyst"]["evidence"]
        if not isinstance(evidence, list):
            raise TypeError
        original = reviewed_filings([row["ref"] for row in evidence])
    except (KeyError, TypeError, ValueError):
        raise ValueError("the original Analyst packet has no readable reviewed filing sources") from None
    if original != set(filings):
        raise ValueError("the original Analyst packet's reviewed filing set does not match the requested filings")


def verified_note(reference, scope):
    match = REFERENCE.fullmatch(reference)
    if not match:
        raise ValueError("a filing-note-v1 reference is required")
    if not Path(WORKBOOK_REVIEW).is_file():
        raise ValueError("the selected workbook has no research review command")
    review_id = match.group("review")
    note = read_note(reference, review_id)
    check_note(note, scope)
    check_original_analyst(note, scope["filings"])
    # The reference binds the whole record, including the Analyst packet read by show.
    current = read_note(reference, review_id)
    if current != note:
        raise ValueError("the verified filing note changed while checking the original Analyst sources")
    return current


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("reference", nargs="?", help="private verified workbook reference")
    mode.add_argument("--new-id", action="store_true", help="print a deterministic ID for a new filing review")
    parser.add_argument("--authority-ref", help="exact owner research authority, required with --new-id")
    parser.add_argument("--question", required=True, help="exact owner research question")
    parser.add_argument("--cutoff", required=True, help="requested evidence cutoff in UTC")
    thesis = parser.add_mutually_exclusive_group(required=True)
    thesis.add_argument("--thesis", metavar="SLUG")
    thesis.add_argument("--thesis-id", nargs=2, metavar=("ID", "TITLE"))
    parser.add_argument("--filing", required=True, action="append", nargs=2, metavar=("ID", "URL"))
    parser.add_argument("--risk-instrument", metavar="ID")
    args = parser.parse_args(argv)
    if args.new_id != (args.authority_ref is not None):
        parser.error("--authority-ref is required with --new-id and valid only with --new-id")
    try:
        scope = expected_scope(args)
        if args.new_id:
            print(new_review_id(scope, args.authority_ref))
        else:
            print(json.dumps(verified_note(args.reference, scope), indent=2))
    except ValueError as error:
        print(json.dumps({"status": "invalid", "reason": str(error)}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
