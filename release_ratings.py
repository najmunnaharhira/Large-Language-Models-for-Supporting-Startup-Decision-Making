"""Export separate evidence and decision packets without exposing the private key."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import held_out_workflow as w
from rating_batches import masked_order

RATERS = ("R1", "R2")


def blank(fields, labels):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fields)
    writer.writeheader()
    writer.writerows({"output_id": label} for label in labels)
    return stream.getvalue().encode("utf-8-sig")


def release(study, destination, *, practice=False, returns=None, balanced=False):
    """Use a fresh private destination per release. Never publish the parent folder."""
    stage = "followup" if returns is not None else "evidence"
    prefix = "PRACTICE" if practice else "STUDY"
    frozen = study / "protocol.md"
    if frozen.read_text(encoding="utf8").startswith("PRACTICE ONLY") != practice:
        raise ValueError("Practice and study modes must stay separate")
    annotation = study / "annotation"
    if returns is None:
        sources = [annotation / r / "ratings.csv" for r in RATERS]
    else:
        if len(returns) != 2:
            raise ValueError("Provide both archived initial returns")
        sources = list(returns)
    snapshot = [p.read_bytes() for p in sources]
    for data in snapshot:
        header = next(csv.reader(io.StringIO(data.decode("utf-8-sig"))), [])
        if sorted(header) != sorted(w.RETURN_FIELDS):
            raise ValueError("Unexpected or duplicate ratings columns")
    assignments, receipts, records = w.validated_returns(study, sources)
    if not any(records.values()):
        raise ValueError("No completed outputs")
    if stage == "followup":
        rules = w.read_decision_rules(study, assignments)
        if not rules:
            raise ValueError("Supply versioned rules at freeze time")
        for job in assignments:
            for rater, row in records[job["request_id"]].items():
                label = row["output_id"]
                if not label.startswith(rater + "-") or not label[3:].isdigit():
                    raise ValueError("Invalid reviewer label")
                path = annotation / rater / label / "decision-rule.md"
                if path.read_text(encoding="utf8").strip() != rules[job["packet_id"]]["rule"]:
                    raise ValueError("Masked rule differs from frozen rule")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        folder = Path(tmp) / "release"
        folder.mkdir()
        for rater, data in zip(RATERS, snapshot):
            scores = {item[rater]["output_id"]: item[rater]["evidence"]
                      for item in records.values() if rater in item}
            labels = sorted(scores)
            if labels != [f"{rater}-{i:06d}" for i in range(1, len(labels)+1)]:
                raise ValueError("Unexpected masked labels")
            if stage == "evidence" and any(scores.values()):
                raise ValueError("Original template contains scores")
            if stage == "followup":
                if not any(scores.values()):
                    raise ValueError("Empty initial return")
                (folder / f"{rater}-initial.csv").write_bytes(data)
            source = annotation / rater
            name = f"{prefix}-{rater}-{stage}.zip"
            with ZipFile(folder / name, "x", ZIP_DEFLATED) as archive:
                notice = ("PRACTICE ONLY. Fictional responses. Exclude from research estimates.\n\n"
                          if practice else "Independent study rating. Keep private.\n\n")
                if balanced:
                    order = masked_order(assignments, records, rater)
                    if sorted(label for _, label in order) != labels:
                        raise ValueError("Schedule does not match rating labels")
                    labels = [label for _, label in order]
                    schedule = io.StringIO(newline="")
                    writer = csv.writer(schedule)
                    writer.writerow(("batch", "output_id"))
                    writer.writerows(order)
                    archive.writestr("schedule.csv", schedule.getvalue().encode("utf-8-sig"))
                    notice += ("Use schedule.csv in row order. Do not sort by ID. Take breaks "
                               "within batches as needed. Keep batch boundaries even when some "
                               "items are absent. Report deviations privately.\n\n")
                if stage == "evidence":
                    guide = ("Read each case and response in ratings.csv order. Rate evidence fidelity "
                             "independently before discussing examples. Use 2 and 4 between anchors. "
                             "Do not reward length. Preserve output_id. Return ratings.csv privately "
                             "before receiving the decision rules. Leave unavailable scores blank and "
                             "explain missing entries separately. Track active minutes per ID for the "
                             "later audit. Do not enter personal details.\n\n")
                    lines = (study/"rubric.md").read_text(encoding="utf8").splitlines()
                    anchor, = [line for line in lines if line.startswith("| Evidence fidelity |")]
                    archive.writestr("START.txt", notice + guide + "Score only this dimension.\n"
                                     "Dimension | 1 (poor) | 3 (adequate) | 5 (excellent)\n" + anchor)
                    archive.writestr("ratings.csv", blank(w.RETURN_FIELDS, labels))
                    files = ["case.md", "response.txt"]
                else:
                    guide = (source/"README.md").read_text(encoding="utf8").split("## Decision response", 1)[1]
                    archive.writestr("START.txt", notice + "Keep initial ratings unchanged. Return "
                                     "decisions.csv, audit.csv and claims.csv. Include time spent in "
                                     "both stages. See audit-guide.md.\n" + guide)
                    archive.writestr("decisions.csv", blank(w.DECISION_FIELDS, labels))
                    archive.writestr("audit.csv", blank(w.AUDIT_FIELDS, labels))
                    archive.writestr("claims.csv", blank(w.CLAIM_FIELDS, []))
                    archive.writestr("audit-guide.md", (source/"audit-guide.md").read_bytes())
                    files = ["case.md", "response.txt", "decision-rule.md"]
                for label in labels:
                    for filename in files:
                        archive.writestr(f"{label}/{filename}", (source/label/filename).read_bytes())
        if any(path.read_bytes() != data for path, data in zip(sources, snapshot)):
            raise ValueError("Return changed during export")
        digests = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in sorted(folder.iterdir())]
        (folder/"SHA256SUMS.txt").write_text("\n".join(digests)+"\n", encoding="ascii")
        w.publish_artifact(folder, destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--practice", action="store_true")
    parser.add_argument("--returns", type=Path, nargs=2, metavar=("R1", "R2"))
    parser.add_argument("--balanced-v3", action="store_true",
                        help="Use only with the prospectively approved 351-job schedule")
    args = parser.parse_args()
    release(args.study, args.destination, practice=args.practice, returns=args.returns, balanced=args.balanced_v3)
