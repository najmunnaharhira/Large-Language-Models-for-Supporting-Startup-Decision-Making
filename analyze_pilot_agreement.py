"""Describe the original pilot's four binary checks, excluding agreed inapplicability."""
import csv
import json
from pathlib import Path

from check_review_returns import agreement

FIELDS = ("arithmetic_correct_0_1_or_NA", "hard_constraints_respected_0_1",
          "decision_fit_0_1", "usable_action_trigger_0_1")


def load(folder, rater):
    path = folder / f"staged-evidence-{rater}-scores.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if len(set(reader.fieldnames or ())) != len(reader.fieldnames or ()):
            raise ValueError("Duplicate pilot headers")
        rows = list(reader)
    index = {(row["case_id"], row["response_id"]): row for row in rows}
    expected = {(case, label) for case in ("D01","D02","D03") for label in ("A","B")}
    if len(rows) != 6 or index.keys() != expected or any(row["rater_id"] != rater for row in rows):
        raise ValueError("Unexpected pilot identifiers")
    return index


def summarize(folder):
    left, right = load(folder, "R1"), load(folder, "R2")
    report = {}
    for field in FIELDS:
        pairs = []
        excluded = 0
        for key in sorted(left):
            pair = tuple(d[key][field].strip().upper() for d in (left, right))
            na = [x in ("NA", "N/A") for x in pair]
            if any(na):
                if not all(na) or field != FIELDS[0]:
                    raise ValueError(f"Check applicability at {key}, {field}")
                excluded += 1
            elif all(x in ("0","1","") for x in pair):
                pairs.append(pair)
            else:
                raise ValueError(f"Unexpected binary score at {key}, {field}")
        report[field] = dict(agreement(pairs, ("0","1")), inapplicable=excluded)
    return report


if __name__ == "__main__":
    print(json.dumps(summarize(Path(__file__).parent/"research-pack/results"), indent=2))
