"""Offline stress test of all missing-mark patterns on the completed formative pilot."""
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

from audit_staged_pilot import STAGED, audit
from analyze_pilot_agreement import load


def stress(folder):
    scores = {rater: load(folder, rater) for rater in ("R1", "R2")}
    marks = []
    for case, staged in STAGED.items():
        for rater in scores:
            for label in ("A", "B"):
                x = int(scores[rater][case, label]["evidence_fidelity_1_to_5"])
                if x not in range(1, 6):
                    raise ValueError("Invalid evidence score")
                marks.append((case, 1 if label == staged else -1, x))
    denominator = len(marks) // 2
    full = sum(sign * x for _, sign, x in marks)
    if full/denominator != audit(folder)["mean_difference"]:
        raise ValueError("Pilot contrast mismatch")
    results = []
    for count in range(len(marks)+1):
        tally = Counter()
        minimum = full
        maximum = full
        for subset in combinations(range(len(marks)), count):
            tally["patterns"] += 1
            missing_cases = {marks[i][0] for i in subset}
            complete = sum(s*x for case, s, x in marks if case not in missing_cases)
            lower = upper = full
            for i in subset:
                _, sign, score = marks[i]
                lower += sign * ((1 if sign == 1 else 5) - score)
                upper += sign * ((5 if sign == 1 else 1) - score)
            if not lower <= full <= upper or upper-lower != 4*count:
                raise ValueError("Broken completion interval")
            minimum = min(minimum, lower)
            maximum = max(maximum, upper)
            tally["strictly_positive_lower"] += lower > 0
            tally["allows_zero_or_below"] += lower <= 0
            tally["no_complete_case"] += len(missing_cases) == len(STAGED)
            tally["positive_complete_case_but_not_guaranteed"] += complete > 0 and lower <= 0
        results.append(dict(hidden_marks=count, **tally, minimum_lower=minimum/denominator,
                            maximum_upper=maximum/denominator))
    return dict(scope="Artificial masking only. No pilot ratings were missing.",
                observed_difference=full/denominator, by_hidden_count=results)


if __name__ == "__main__":
    print(json.dumps(stress(Path(__file__).parent/"research-pack/results"), indent=2))
