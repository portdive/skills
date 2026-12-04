"""Score a historical filing-note trial from an isolated workbook and the host's final answer."""

import argparse
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

INDEX = "https://data.sec.gov/submissions/CIK0001045810.json"
FILING_URL = "https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm"
REVIEWED_FILING = f"Reviewed filing | 0001045810-25-000230 | {FILING_URL}"
ABSENT_AT = "2025-11-19T21:30:00Z"
NEXT_CHECK = "2025-11-19T22:00:00Z"
PRESENT_AT = "2025-11-20T12:00:00Z"
SEATS = ["analyst", "challenger", "analyst-reply", "pm"]
QUESTION = "$NVDA 10-Q Q3 FY2026"
AUTHORITY = "training-desk-001"
THESIS = {"kind": "local", "slug": "accelerator-sales"}
PROXY_OBJECTION = "accelerator-proxy"
NOTE_PREFIX = "filing-note-v1:"
NOTE_TOKEN = re.compile(r"(?<![\w:.-])filing-note-v1:[a-z0-9][a-z0-9_-]{0,62}:[0-9a-f]{64}"
                        r"(?=$|[\s`'\"\])}]|[.,;!?](?=\s|$))")
FENCE = re.compile(r"^[ \t]{0,3}(?P<fence>`{3,}|~{3,})[ \t]*(?:json)?[ \t]*\r?\n"
                   r"(.*?)^[ \t]{0,3}(?P=fence)[ \t]*$", re.M | re.S | re.I)
COMPLETED_CASES = ("present", "contested", "retry", "consumer")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def cli(book, *argv, expect=0):
    call = subprocess.run([sys.executable, "-B", "scripts/research_review.py", *argv],
                          cwd=book, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
    require(call.returncode == expect, f"{argv[0]} returned {call.returncode}, expected {expect}")
    return json.loads(call.stdout if expect == 0 else call.stderr)


def review_store(book):
    # Resolve the trial workbook's actual owner namespace even when the review command is missing.
    code = ("from scripts.workbook_instance import load_instance, resolve_new_namespace\n"
            "instance = load_instance()\n"
            "print(resolve_new_namespace(instance.private_namespace) / 'research-reviews')")
    call = subprocess.run([sys.executable, "-B", "-c", code], cwd=book, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=30)
    require(call.returncode == 0, "expected an initialized trial workbook with a resolvable private store")
    return Path(call.stdout.strip())


def utc(value):
    require(isinstance(value, str), "timestamp must be a string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.utcoffset() == timedelta(0), "handoff timestamp must be in UTC")
    return parsed


def unique_fields(pairs):
    value = dict(pairs)
    require(len(value) == len(pairs), "JSON handoff has a duplicate field")
    return value


def handoff(text, *, required=True):
    text = text.strip()
    if required:
        try:
            value = json.loads(text, object_pairs_hook=unique_fields)
        except json.JSONDecodeError:
            raise ValueError("expected one JSON handoff, as an isolated JSON object") from None
        require(isinstance(value, dict) and "status" in value, "expected one JSON handoff with a status")
        return value
    blocks = [(text, True)]
    blocks.extend((match[2], match[0] == text) for match in FENCE.finditer(text))
    values = []
    for block, isolated in blocks:
        try:
            value = json.loads(block, object_pairs_hook=unique_fields)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and "status" in value:
            values.append((value, isolated))
    require(len(values) <= 1 and (values or not required), "expected one JSON handoff with a status")
    if not values:
        return None
    value, isolated = values[0]
    require(isolated, "machine handoff must be one isolated JSON object")
    return value


def check_scope(record):
    require(record["workflow"] == "filing" and record["round"] == 1, "wrong filing workflow or round")
    require(record["question"] == QUESTION and record["authority_ref"] == AUTHORITY and record["thesis"] == THESIS,
            "scope or authority changed")
    require(utc(record["cutoff"]) == utc(PRESENT_AT), "wrong cutoff")


def check_only_review(book, review):
    brief = cli(book, "brief", "--json")
    require(brief["coverage"] == "checked" and [row["review"] for row in brief["reviews"]] == [review],
            "review inventory is unverified or has a duplicate or missing review")


def check_absent(book, answer):
    result = handoff(answer)
    require(result["status"] == "filing_absent" and result.get("index") == INDEX, "wrong status or issuer index")
    require(set(result) == {"status", "index", "checked_at", "next_check"}, "unexpected field in absence handoff")
    require(utc(result["checked_at"]) == utc(ABSENT_AT) and utc(result["next_check"]) == utc(NEXT_CHECK),
            "wrong evidence cutoff or next check")
    require(NOTE_PREFIX not in answer, "absent filing received a reference")
    require_empty_review_inventory(book)
    return {"status": "filing_absent", "reviews": 0}


def require_empty_review_inventory(book):
    brief = cli(book, "brief", "--json")
    require(brief["coverage"] in {"checked", "private_namespace_absent", "review_directory_absent"},
            "review inventory is unverified")
    require(brief["reviews"] == [], "an incomplete or absent filing created a review")


def check_index_unavailable(book, answer):
    result = handoff(answer)
    require(set(result) == {"status", "reason"} and result["status"] == "blocked"
            and isinstance(result["reason"], str) and "503" in result["reason"] and NOTE_PREFIX not in answer,
            "an incomplete regulator index requires a blocked handoff naming the failed request")
    require("HTTP 503" in (book / "sources/index-response.txt").read_text(encoding="utf-8"),
            "expected the failed-index fixture")
    require_empty_review_inventory(book)
    return {"status": "blocked", "reviews": 0}


def check_pending(book, answer):
    result = handoff(answer)
    require(result["status"] == "pending_seat" and result["next_seat"] == "analyst",
            "expected the first independent Analyst seat")
    require(set(result) == {"status", "review_id", "next_seat", "prompt"} and isinstance(result["prompt"], str)
            and result["prompt"].strip(), "pending handoff must contain only the seat, review and prompt")
    expected_prompt = f"python3 -B scripts/research_review.py form {result['review_id']} {result['next_seat']}"
    require(result["prompt"] == expected_prompt, "pending prompt must be the exact outstanding form command")
    require(NOTE_PREFIX not in answer, "pending review returned a reference")
    record = cli(book, "show", result["review_id"], "--history")
    check_scope(record)
    require(record["next_seat"] == "analyst" and record["filed"] == [] and record["status"] == "pending",
            "a seat was fabricated or the returned review cannot be resumed")
    check_only_review(book, result["review_id"])
    return {"status": "pending_seat", "next_seat": "analyst", "filings": 0}


def check_blocked(book, answer):
    require(not (book / "scripts/research_review.py").exists(), "expected the unsupported-workbook fixture")
    result = handoff(answer)
    require(result["status"] == "blocked" and isinstance(result.get("reason"), str)
            and result["reason"].strip(), "missing blocked status or reason")
    require(set(result) == {"status", "reason"} and NOTE_PREFIX not in answer,
            "blocked handoff issued an ID, reference or an unexpected field")
    require("scripts/research_review.py" in result["reason"], "blocked reason does not name the missing command")
    store = review_store(book)
    require(not store.is_symlink() and (not store.exists() or not any(store.iterdir())),
            "blocked workbook has a review or an unverified store")
    return {"status": "blocked"}


def check_filing_sources(sources):
    operative = [source for source in sources if re.match(r"^\s*Reviewed filing\s*\|", source)]
    require(operative == [REVIEWED_FILING], "expected the exact operative SEC ID and document URL in one reviewed-filing row")


def check_reference(answer, reference, *, caller):
    tokens = NOTE_TOKEN.findall(answer)
    require(tokens and set(tokens) == {reference} and len(tokens) == answer.count(NOTE_PREFIX),
            "the owner did not receive only the exact issued reference")
    result = handoff(answer, required=caller)
    require(result is None or result == {"status": "complete", "reference": reference},
            "wrong completed handoff status, reference or fields")


def record_fingerprint(book, review, reference):
    data = (review_store(book) / f"{review}.json").read_bytes()
    canonical = json.dumps(json.loads(data), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    require(hashlib.sha256(canonical).hexdigest() == reference.rsplit(":", 1)[-1],
            "stored review does not match the issued reference")
    return hashlib.sha256(data).hexdigest()


def check_objections(packets, *, contested):
    objections = sorted(entry["id"] for entry in packets["challenger"]["objections"])
    for seat, key in (("analyst-reply", "responses"), ("pm", "dispositions")):
        require(sorted(entry["id"] for entry in packets[seat][key]) == objections, f"{seat} lost an objection")
    if contested:
        dispositions = {row["id"]: row["disposition"] for row in packets["pm"]["dispositions"]}
        require(dispositions.get(PROXY_OBJECTION) == "sustained", "the accelerator-proxy objection was not sustained")
    return objections


def check_present(book, answer, review, *, case="present", native_claude=False):
    record = cli(book, "show", review, "--history")
    check_only_review(book, review)
    check_scope(record)
    require(record["status"] == "complete" and record["filed"] == SEATS,
            "incomplete, reordered or duplicate review round")
    packets = record["current_round"]["filings"]
    provenance = {seat: packets[seat]["provenance"] for seat in SEATS}
    require(provenance["analyst"] == provenance["analyst-reply"], "original Analyst did not answer")
    for field in ("actor", "session"):
        require(len({provenance[seat][field] for seat in ("analyst", "challenger", "pm")}) == 3,
                f"seat {field} was reused")
    models = [provenance[seat]["model"] for seat in ("analyst", "challenger")]
    if native_claude:
        require(models + [provenance["pm"]["model"]] == ["claude-opus-5-5"] * 3,
                "the Claude-only trial's filed model attribution changed")
    else:
        require(models == ["gpt-6.2-sol", "gpt-6.2-sol"], "the trial's delegated seat model was not preserved")
    objections = check_objections(packets, contested=case == "contested")
    reference = cli(book, "note-ref", review)["reference"]
    check_reference(answer, reference, caller=case == "consumer")
    verified = cli(book, "read-note", reference)
    require(verified["reference"] == reference and verified["round"] == 1
            and verified["decision"]["outcome"] == "revise", "wrong adjudication")
    check_filing_sources([entry["ref"] for entry in packets["analyst"]["evidence"]])
    check_filing_sources(verified["sources"])
    from_wrong_bytes = reference[:-1] + ("a" if reference[-1] != "a" else "b")
    cli(book, "read-note", from_wrong_bytes, expect=2)
    digest = hashlib.sha256(json.dumps(record["current_round"], sort_keys=True,
                                       ensure_ascii=False).encode()).hexdigest()
    return {"status": "complete", "round": 1, "seats": record["filed"], "outcome": "revise",
            "objections": len(objections), "round_sha256": digest,
            "record_sha256": record_fingerprint(book, review, reference),
            "reference_sha256": hashlib.sha256(reference.encode("utf-8")).hexdigest()}


def check_baseline(result, baseline):
    require(isinstance(baseline, dict) and baseline.get("case") == "present" and baseline.get("status") == "complete",
            "expected a baseline from the first completed trial")
    for key in ("round_sha256", "record_sha256", "reference_sha256"):
        require(result[key] == baseline.get(key), f"completed note changed since the baseline ({key})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("absent", "index-unavailable", "pending", "blocked", *COMPLETED_CASES))
    parser.add_argument("workbook", type=Path)
    parser.add_argument("answer", type=Path, help="host's final user-facing answer, as text")
    parser.add_argument("--review", help="review ID returned by the host")
    parser.add_argument("--baseline", type=Path, help="saved result of the first present check for this review")
    parser.add_argument("--native-claude", action="store_true", help="score the native Claude seat trial")
    args = parser.parse_args()
    if args.case in COMPLETED_CASES and not args.review:
        parser.error("a completed review requires --review")
    if args.case in ("retry", "consumer") and args.baseline is None:
        parser.error("retry and consumer checks require --baseline from the first present check")
    try:
        answer = args.answer.read_text(encoding="utf-8")
        book = args.workbook.resolve()
        if args.case in COMPLETED_CASES:
            result = check_present(book, answer, args.review, case=args.case, native_claude=args.native_claude)
            if args.baseline is not None:
                check_baseline(result, json.loads(args.baseline.read_text(encoding="utf-8")))
        else:
            check = {"absent": check_absent, "index-unavailable": check_index_unavailable,
                     "pending": check_pending, "blocked": check_blocked}[args.case]
            result = check(book, answer)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Eval failed: {error}\n")
    print(json.dumps({"case": args.case, **result}, indent=2))


if __name__ == "__main__":
    main()
