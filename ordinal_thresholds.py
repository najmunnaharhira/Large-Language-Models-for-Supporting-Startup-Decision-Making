"""Exact threshold decomposition for paired ordinal evidence ratings."""
import json
import math
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from analyze_pilot_agreement import load
from audit_staged_pilot import STAGED, audit


def threshold_report(pairs, expected):
    """Use common increasing scores across arms, reviewers and cases."""
    packets = defaultdict(list)
    for (family, packet, _), arms in pairs.items():
        if family not in expected or not {"structured", "evidence-only"} <= arms.keys():
            continue
        left, right = arms["structured"], arms["evidence-only"]
        if any(len(side) != 2 or any(type(x) is not int or not 1 <= x <= 5 for x in side)
               for side in (left, right)):
            raise ValueError("Expected two integer scores per arm in 1..5")
        packets[family, packet].append([
            Fraction(sum((s >= k) - (e >= k) for s, e in zip(left, right)), 2)
            for k in range(2, 6)])

    def average(rows):
        return [sum(column) / len(rows) for column in zip(*rows)]

    families = defaultdict(list)
    for (family, _), rows in packets.items():
        families[family].append(average(rows))
    if families.keys() != expected.keys():
        raise ValueError("Ordinal sample mismatch")
    if not families:
        return None
    vectors = []
    for family, rows in families.items():
        vector = average(rows)
        if not math.isclose(float(sum(vector)), expected[family], abs_tol=1e-12):
            raise ValueError("Threshold sum disagrees with family contrast")
        vectors.append(vector)
    gaps = average(vectors)
    low, high = min(gaps), max(gaps)
    direction = ("spacing_dependent" if low < 0 < high else
                 "positive" if high > 0 else "negative" if low < 0 else "zero")
    return dict(families=len(families), matched_repeats=sum(map(len, packets.values())),
                gap_at_or_above={str(k): float(x) for k, x in enumerate(gaps, 2)},
                equal_step_difference=float(sum(gaps)),
                normalized_limits=[float(4 * low), float(4 * high)],
                strictly_increasing_direction=direction)


def pilot(folder):
    reference = audit(folder)
    sources = [load(folder, r) for r in ("R1", "R2")]
    pairs = {}
    for case, staged in STAGED.items():
        comparator = "B" if staged == "A" else "A"
        pairs[case, case, 1] = {
            arm: tuple(int(src[case, label]["evidence_fidelity_1_to_5"]) for src in sources)
            for arm, label in (("structured", staged), ("evidence-only", comparator))}
    return {"scope": "Formative DD-PE-003 only, staged minus comparator",
            "ordinal": threshold_report(pairs, reference["case_differences"])}


if __name__ == "__main__":
    print(json.dumps(pilot(Path(__file__).parent / "research-pack/results"), indent=2))
