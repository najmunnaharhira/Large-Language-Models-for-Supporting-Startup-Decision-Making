"""Sensitivity of the primary contrast to missing marks and influential families."""
import argparse
import json
import math
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from statistics import mean

import analyze_held_out as primary

SIGNS = {"structured": 1, "evidence-only": -1}


def deletion(values):
    """Recompute the mean after each possible whole-family omission."""
    if len(values) < 2:
        return None
    total = sum(values.values())
    return {key: (total - value) / (len(values) - 1) for key, value in sorted(values.items())}


def min_changes(start, capacities, threshold):
    """Fewest maximal adverse changes to reach or fall below the threshold."""
    if start <= threshold:
        return 0
    for count, delta in enumerate(sorted(capacities, reverse=True), 1):
        start -= delta
        if start <= threshold:
            return count
    return None


def bounds_for_model(rows, target):
    # Keep all original weights, including those of families with no observed marks.
    packets = defaultdict(set)
    repetitions = defaultdict(set)
    for family, packet, repeat, arm in rows:
        packets[family].add(packet)
        repetitions[family, packet].add(repeat)
    center = Fraction()
    capacities = defaultdict(list)
    missing = Counter()
    for (family, packet, repeat, arm), row in rows.items():
        sign = SIGNS[arm]
        weight = Fraction(1, 2 * len(packets) * len(packets[family]) * len(repetitions[family, packet]))
        absent = row["status"].strip() == "missing_output"
        if absent:
            missing[arm + "/outputs"] += 1
        for reviewer in ("R1", "R2"):
            score = row[reviewer].strip()
            center += sign * weight * (int(score) if score else 3)
            if not score:
                source = "output" if absent else "rating"
                capacities[source].append(2 * weight)
                if not absent:
                    missing[arm + "/" + reviewer] += 1
    all_caps = capacities["output"] + capacities["rating"]
    radius = sum(all_caps, Fraction())
    lower, upper = center-radius, center+radius
    width = {source: float(2 * sum(group)) for source, group in capacities.items()}
    return dict(
        midpoint_scenario=float(center), bounds=[float(lower), float(upper)],
        width_by_source=width, missing=dict(missing), unknown_marks=len(all_caps),
        above_zero_for_all_completions=lower > 0,
        at_least_target_for_all_completions=lower >= target,
        minimum_extreme_marks_from_midpoint_to_nonpositive=min_changes(center, all_caps, 0),
        minimum_extreme_marks_from_midpoint_to_target_or_lower=min_changes(center, all_caps, target))


def analyze(plan, outcomes, target="0.5", seed=42):
    target = Fraction(str(target))
    if not 0 < target <= 4:
        raise ValueError("Target must be in (0, 4]")
    summaries = primary.analyze(plan, outcomes, seed)
    observed = primary.read_index(outcomes, ("status", "R1", "R2"))
    rows = defaultdict(dict)
    for (model, case, packet, repeat, arm), row in observed.items():
        if arm in SIGNS:
            rows[model][case, packet, repeat, arm] = row
    reports = {}
    for model, result in summaries.items():
        sensitivities = bounds_for_model(rows[model], target)
        if not all(math.isclose(x, y, abs_tol=1e-12) for x, y in
                   zip(result["missing_score_bounds"], sensitivities["bounds"], strict=True)):
            raise ValueError("Independent missing-score bounds disagree with primary analysis")
        means = result["family_differences"]
        omitted = deletion(means)
        reports[model] = dict(target=float(target), planned_families=result["planned_families"],
                              observed_families=len(means), complete_case_mean=result["mean_difference"],
                              leave_one_family_out=omitted, all_planned=sensitivities)
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("outcomes", type=Path)
    parser.add_argument("--target", default="0.5")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(json.dumps(analyze(args.plan, args.outcomes, args.target, args.seed), indent=2))
