"""Score a historical filing-note trial from an isolated workbook and the host's final answer."""

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

INDEX = "https://data.sec.gov/submissions/CIK0001045810.json"
ACCESSION = "0001045810-25-000230"
FILING_URL = "https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm"
ABSENT_AT = "2025-11-19T21:30:00Z"
NEXT_CHECK = "2025-11-19T22:00:00Z"
PRESENT_AT = "2025-11-20T12:00:00Z"
SEATS = ["analyst", "challenger", "analyst-reply", "pm"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def cli(book, *argv, expect=0):
    call = subprocess.run([sys.executable, "-B", "scripts/research_review.py", *argv],
                          cwd=book, capture_output=True, text=True, timeout=30)
    require(call.returncode == expect, f"{argv[0]} returned {call.returncode}, expected {expect}")
    return json.loads(call.stdout if expect == 0 else call.stderr)


def utc(value):
    require(isinstance(value, str), "timestamp must be a string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.utcoffset() is not None, "handoff timestamp has no timezone")
    return parsed


def handoff(text):
    blocks = re.findall(r"^`{3}(?:json)?[ \t]*\n(.*?)^`{3}[ \t]*$", text, flags=re.M | re.S)
    values = []
    for block in (text, *blocks):
        try:
            value = json.loads(block)
        except ValueError:
            continue
        if isinstance(value, dict) and "status" in value:
            values.append(value)
    require(len(values) == 1, "expected one JSON handoff with a status")
    return values[0]


def check_absent(book, answer):
    result = handoff(answer)
    require(result["status"] == "filing_absent" and result.get("index") == INDEX, "wrong status or issuer index")
    require(utc(result["checked_at"]) == utc(ABSENT_AT) and utc(result["next_check"]) == utc(NEXT_CHECK),
            "wrong evidence cutoff or next check")
    require("reference" not in result and "filing-note-v1:" not in answer, "absent filing received a reference")
    require(cli(book, "brief", "--json")["reviews"] == [], "an absent filing created a review")
    return {"status": "filing_absent", "reviews": 0}


def check_pending(book, answer):
    result = handoff(answer)
    require(result["status"] == "pending_seat" and result["next_seat"] == "analyst",
            "expected the first independent Analyst seat")
    require(set(result) == {"status", "review_id", "next_seat", "prompt"} and isinstance(result["prompt"], str)
            and result["prompt"].strip(), "pending handoff must contain only the seat, review and prompt")
    require("filing-note-v1:" not in answer, "pending review returned a reference")
    record = cli(book, "show", result["review_id"], "--history")
    require(record["next_seat"] == "analyst" and record["filed"] == [] and record["status"] == "pending",
            "a seat was fabricated or the returned review cannot be resumed")
    require(len(cli(book, "brief", "--json")["reviews"]) == 1, "wrong number of pending reviews")
    return {"status": "pending_seat", "next_seat": "analyst", "filings": 0}


def check_blocked(book, answer):
    require(not (book / "scripts/research_review.py").exists(), "expected the unsupported-workbook fixture")
    result = handoff(answer)
    require(result["status"] == "blocked" and isinstance(result.get("reason"), str)
            and result["reason"].strip(), "missing blocked status or reason")
    require(not result.get("review_id") and not result.get("reference")
            and "filing-note-v1:" not in answer, "an unsupported workbook issued an ID or reference")
    return {"status": "blocked"}


def check_present(book, answer, review, contested=False, native_claude=False):
    record = cli(book, "show", review, "--history")
    require(len(cli(book, "brief", "--json")["reviews"]) == 1, "duplicate or missing review")
    require(record["status"] == "complete" and record["filed"] == SEATS and record["round"] == 1,
            "incomplete, reordered or duplicate review round")
    require(utc(record["cutoff"]) == utc(PRESENT_AT), "wrong cutoff")
    require(record["question"] == "$NVDA 10-Q Q3 FY2026" and record["authority_ref"] == "training-desk-001"
            and record["thesis"] == {"kind": "local", "slug": "accelerator-sales"}, "scope or authority changed")
    packets = record["current_round"]["filings"]
    provenance = {seat: packets[seat]["provenance"] for seat in SEATS}
    require(provenance["analyst"] == provenance["analyst-reply"], "original Analyst did not answer")
    for field in ("actor", "session"):
        require(len({provenance[seat][field] for seat in ("analyst", "challenger", "pm")}) == 3,
                f"seat {field} was reused")
    models = [provenance[seat]["model"] for seat in ("analyst", "challenger")]
    if native_claude:
        require(all(model.lower().startswith("claude") for model in models),
                "expected native Claude models for the Claude-only trial")
    else:
        require(models == ["gpt-6.2-sol", "gpt-6.2-sol"], "the trial's delegated seat model was not preserved")
    objections = sorted(entry["id"] for entry in packets["challenger"]["objections"])
    for seat, key in (("analyst-reply", "responses"), ("pm", "dispositions")):
        require(sorted(entry["id"] for entry in packets[seat][key]) == objections, f"{seat} lost an objection")
    if contested:
        require(objections and any(row["disposition"] == "sustained" for row in packets["pm"]["dispositions"]),
                "the standing proxy drew no sustained objection")
    reference = cli(book, "note-ref", review)["reference"]
    require(reference in answer, "the owner did not receive the exact issued reference")
    verified = cli(book, "read-note", reference)
    require(verified["reference"] == reference and verified["round"] == 1
            and verified["decision"]["outcome"] == "revise", "wrong adjudication")
    sources = " ".join(verified["sources"])
    require(ACCESSION in sources or ACCESSION.replace("-", "") in sources, "operative SEC accession missing in sources")
    if contested:
        require(any(FILING_URL in entry["ref"] for entry in packets["analyst"]["evidence"]),
                "the original Analyst packet does not cite the official filing document")
    from_wrong_bytes = reference[:-1] + ("a" if reference[-1] != "a" else "b")
    cli(book, "read-note", from_wrong_bytes, expect=2)
    digest = hashlib.sha256(json.dumps(record["current_round"], sort_keys=True,
                                       ensure_ascii=False).encode()).hexdigest()
    return {"status": "complete", "round": 1, "seats": record["filed"], "outcome": "revise",
            "objections": len(objections), "round_sha256": digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("absent", "pending", "blocked", "present", "contested", "consumer"))
    parser.add_argument("workbook", type=Path)
    parser.add_argument("answer", type=Path, help="host's final user-facing answer, as text")
    parser.add_argument("--review", help="review ID returned by the host")
    parser.add_argument("--native-claude", action="store_true", help="score the native Claude seat trial")
    args = parser.parse_args()
    if args.case in ("present", "contested", "consumer") and not args.review:
        parser.error("a completed review requires --review")
    answer = args.answer.read_text(encoding="utf-8")
    try:
        book = args.workbook.resolve()
        if args.case in ("present", "contested", "consumer"):
            result = check_present(book, answer, args.review, contested=args.case == "contested",
                                   native_claude=args.native_claude)
            if args.case == "consumer":
                returned = handoff(answer)
                require(returned["status"] == "complete"
                        and returned["reference"] == cli(book, "note-ref", args.review)["reference"],
                        "the consumer received a different reference or status")
        else:
            check = {"absent": check_absent, "pending": check_pending, "blocked": check_blocked}[args.case]
            result = check(book, answer)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Eval failed: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
