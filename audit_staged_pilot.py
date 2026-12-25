"""Reproduce descriptive sensitivity checks from the two archived pilot returns."""
import csv
import json
from pathlib import Path
from statistics import mean

# Assignment reconstructed in the coordinator audit. Never infer it from higher ratings.
STAGED = {"D01": "A", "D02": "A", "D03": "B"}


def audit(folder):
    scores = {}
    for rater in ("R1", "R2"):
        with (folder / f"staged-evidence-{rater}-scores.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                key = rater, row["case_id"], row["response_id"]
                value = int(row["evidence_fidelity_1_to_5"])
                if row["rater_id"] != rater or key in scores or value not in range(1, 6):
                    raise ValueError("Invalid score or duplicated pilot response")
                scores[key] = value
    keys = [(case, label) for case in STAGED for label in ("A", "B")]
    if set(scores) != {(r, *k) for r in ("R1", "R2") for k in keys}:
        raise ValueError("Incomplete or unexpected pilot return")

    def contrast(get):
        return {c: get(c, label) - get(c, "B" if label == "A" else "A") for c, label in STAGED.items()}

    def pooled(c, label):
        return mean(scores[r, c, label] for r in ("R1", "R2"))

    differences = contrast(pooled)
    return dict(
        scope="Formative DD-PE-003 only. Hypothetical resolutions do not change initial ratings.",
        exact_agreements=sum(scores[("R1", *k)] == scores[("R2", *k)] for k in keys),
        responses=len(keys), case_differences=differences, mean_difference=mean(differences.values()),
        by_reviewer={r: mean(contrast(lambda c, a: scores[r, c, a]).values()) for r in ("R1", "R2")},
        leave_one_case_out={k: mean(v for c, v in differences.items() if c != k) for k in STAGED},
        hypothetical_D02_A={str(n): mean(contrast(
            lambda c, a: n if (c, a) == ("D02", "A") else pooled(c, a)).values()) for n in (3, 4)})


if __name__ == "__main__":
    print(json.dumps(audit(Path(__file__).parent / "research-pack/results"), indent=2))
