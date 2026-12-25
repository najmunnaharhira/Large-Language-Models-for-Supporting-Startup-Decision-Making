"""Verify the public Stage 1 domain packet ZIP and optionally check a private return."""
import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from domain_review import inspect_bank
from held_out_workflow import index_rows

PACK = Path(__file__).parent / "research-pack"
FIELDS = ("packet", "reviewer_role", "date", "advised_action", "acceptable_alternatives",
          "decisive_evidence_and_calculation", "constraints", "unresolved_facts",
          "practical_objections", "accept_revise_retire", "reason")


def audit(returned=None, pack=PACK):
    packets = inspect_bank(pack / "held-out-draft/run-list.csv")
    with ZipFile(pack / "held-out-domain-review.zip") as archive:
        expected = {"START.md", "independent-solutions.csv"} | {f"packets/{p}.md" for p in packets}
        if Counter(archive.namelist()) != Counter(expected):
            raise ValueError("Unexpected ZIP contents")
        for name, (_, _, body) in packets.items():
            text = archive.read(f"packets/{name}.md").decode("utf-8-sig")
            if text.splitlines() != body.splitlines():
                raise ValueError(f"Packet changed for {name}")
        issued = csv.DictReader(io.StringIO(archive.read("independent-solutions.csv").decode("utf-8-sig")))
        if issued.fieldnames != list(FIELDS):
            raise ValueError("Unexpected form header")
        rows = list(issued)
        if (Counter(row["packet"] for row in rows) != Counter(packets.keys())
                or any(None in row or any(row[k] != "" for k in FIELDS[1:]) for row in rows)):
            raise ValueError("Form must contain one blank assignment per packet")
    result = dict(stage="public feasibility only", packets=len(packets), return_checked=False)
    if returned is not None:
        with returned.open(encoding="utf-8-sig", newline="") as stream:
            if Counter(next(csv.reader(stream), [])) != Counter(FIELDS):
                raise ValueError("Unexpected return header")
        reviews = index_rows(returned, FIELDS, "packet", packets.keys())
        counts = Counter()
        for packet, review in reviews.items():
            status = review["accept_revise_retire"].lower()
            if not all(review.values()) or status not in {"accept", "revise", "retire"}:
                raise ValueError(f"Incomplete or invalid solution for {packet}")
            counts[status] += 1
        result.update(return_checked=True, dispositions=dict(counts),
                      follow_up="Verify authorship, reviewed version, dates and pair reasoning independently.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("returned", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(audit(args.returned), indent=2))
