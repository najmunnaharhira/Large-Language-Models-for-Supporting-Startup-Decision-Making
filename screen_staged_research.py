"""Screen staged Git blobs for private study artifacts without printing their contents."""
import csv
import io
import json
import re
import subprocess
from collections import Counter
from pathlib import PurePosixPath


def git(*args):
    return subprocess.check_output(["git", *args])


def classify(name, data):
    path = PurePosixPath(name.casefold())
    if any(part.startswith(("ethics-private", "private-", "revision-v3-", "reviewer-returns"))
           for part in path.parts):
        return "restricted location"
    if (path.name in {"approval.json", "review.csv", "pair-review.csv", "domain-return.csv",
                      "decision-rules.csv", "chronology.csv", "prompt-preview.json",
                      "reviewer-information.md", "routing-enquiries.md", "application-brief.md",
                      "data-management.md", "decision-log.md", "coordinator-only.md"}
            or re.fullmatch(r"(v|k)\d{4}\.md|j\d{6}\.(md|txt)|staged-evidence-r[12]-scores\.csv",
                            path.name)
            or re.search(r"(signed|consent|identity.key|withdrawal|contact.list)", path.name)):
        return "restricted name"
    if path.suffix in {".zip", ".docx", ".xlsx", ".pdf", ".gguf", ".eml", ".msg", ".7z"}:
        return "manual file review"
    if b"\0" in data:
        return "manual file review"
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return "manual file review"
    # Inspect the first record even if a CSV was renamed.
    for delimiter in (",", "\t", ";"):
        try:
            fields = next(csv.reader(io.StringIO(text.lstrip()), delimiter=delimiter), [])
        except csv.Error:
            return "manual file review"
        columns = {s.strip().casefold() for s in fields}
        if any(set(group) <= columns for group in (
                ("rater_id", "response_id"), ("review_id", "packet_sha256"),
                ("request_id", "packet_id"), ("r1", "r2", "condition"),
                ("base_case", "confirmation_ref"), ("reviewer_id", "email"),
                ("packet_id", "rule"), ("response_id", "evidence_fidelity_1_to_5"))):
            return "review table"
    if text.lstrip().startswith(("{", "[")):
        try:
            obj = json.loads(text)
        except (ValueError, RecursionError):
            return "manual file review"
        pending = [obj]
        while pending:
            item = pending.pop()
            if isinstance(item, dict):
                if {"freeze_sha256", "domain_sha256", "reviewer_capacity", "consent_ref",
                    "packet_sha256", "prompt_sha256", "identity_key"} & item.keys():
                    return "restricted record"
                if {"text", "sha256"} <= item.keys():
                    return "possible prompt"
                pending.extend(item.values())
            elif isinstance(item, list):
                pending.extend(item)
    return None


def screen():
    raw = git("diff", "--cached", "--raw", "--no-abbrev", "--no-renames",
              "--no-ext-diff", "--diff-filter=ACMRTUXB", "-z", "--")
    records = raw.split(b"\0")[:-1]
    counts = Counter()
    for header, name in zip(records[::2], records[1::2], strict=True):
        _, mode, _, oid, _ = header.split()
        if mode not in (b"100644", b"100755"):
            counts["manual file review"] += 1
            continue
        blob = oid.decode("ascii")
        if int(git("cat-file", "-s", blob)) > 2_000_000:
            counts["manual file review"] += 1
            continue
        reason = classify(name.decode("utf-8", "replace"), git("cat-file", "blob", blob))
        if reason:
            counts[reason] += 1
    return {"staged_files_checked": len(records)//2, "review_required": dict(counts)}


if __name__ == "__main__":
    report = screen()
    print(json.dumps(report))
    raise SystemExit(bool(report["review_required"]))
