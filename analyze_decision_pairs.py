"""Score the prespecified joint decision-response outcome on paired held-out packets.

Run python analyze_decision_pairs.py frozen-run-list.csv decision-ratings.csv.
The coordinator joins the two independent returns after scoring. Include each
registered paired output once, with the same five identifiers as the plan and
two additional columns R1 and R2. Each contains the initial composite pass (1),
fail (0), or a blank when unavailable. Keep evidence and feasibility notes in
the original returns. Omit all single-packet cases from the ratings input.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from analyze_held_out import ARMS, interval, read_index


def analyze(plan_path, ratings_path, seed=42):
    plan = read_index(plan_path, ("variant",))
    ratings = read_index(ratings_path, ("R1", "R2"))
    variants = defaultdict(dict)
    packet_types = defaultdict(set)
    expected = set()
    for key, row in plan.items():
        model, case, packet, repeat, arm = key
        variant = row["variant"].strip()
        if "pending_freeze" in (model, repeat) or variant not in {"single", "concordant", "conflicting"}:
            raise ValueError(f"Unexpected model, repeat or variant at {key}")
        packet_types[model, case, packet].add(variant)
        if variant != "single":
            group = variants[model, case, repeat, arm]
            if variant in group:
                raise ValueError(f"Duplicate {variant} packet at {key}")
            group[variant] = key
            expected.add(key)
    if any(len(labels) != 1 for labels in packet_types.values()):
        raise ValueError("Inconsistent variant labels across registered rows")
    if ratings.keys() != expected:
        raise ValueError("Include exactly one rating row for every paired output")
    case_design = defaultdict(dict)
    for model, case, packet in packet_types:
        variant, = packet_types[model, case, packet]
        if variant in case_design[model, case]:
            raise ValueError(f"Multiple packets for {model}/{case}/{variant}")
        case_design[model, case][variant] = packet
    if any(set(parts) not in ({"single"}, {"concordant", "conflicting"}) for parts in case_design.values()):
        raise ValueError("Each family must be single or have both registered variants")

    repeats = defaultdict(dict)
    by_model = {}
    for (model, case, repeat, arm), pair in sorted(variants.items()):
        if set(pair) != {"concordant", "conflicting"}:
            raise ValueError(f"Incomplete variant pair at {model}/{case}/{repeat}/{arm}")
        report = by_model.setdefault(model, {"variant_rater_counts": {}, "families": {}})
        both, lower, upper = [], [], []
        for rater in ("R1", "R2"):
            individual = []
            for variant, key in pair.items():
                value = ratings[key][rater]
                if value not in ("", "0", "1"):
                    raise ValueError(f"Invalid {rater} decision rating at {key}")
                counts = report["variant_rater_counts"].setdefault(arm, {}).setdefault(
                    variant, {"pass": 0, "rated": 0, "planned": 0})
                counts["planned"] += 1
                if value:
                    counts["rated"] += 1
                    counts["pass"] += int(value)
                    individual.append(int(value))
            # A single failure fixes the joint outcome even with the other variant missing.
            lower.append(int(individual == [1, 1]))
            upper.append(int(0 not in individual))
            if len(individual) == 2:
                both.append(min(individual))
        repeats[model, case, repeat][arm] = (
            mean(both) if len(both) == 2 else None, mean(lower), mean(upper))

    for (model, case, repeat), arms in repeats.items():
        if arms.keys() != ARMS:
            raise ValueError(f"Missing registered condition at {model}/{case}/{repeat}")
        family = by_model[model]["families"].setdefault(case, {"planned_repeats": 0, "differences": []})
        family["planned_repeats"] += 1
        structured, evidence = arms["structured"], arms["evidence-only"]
        family.setdefault("bounds", []).append((structured[1] - evidence[2], structured[2] - evidence[1]))
        if structured[0] is not None and evidence[0] is not None:
            family["differences"].append(structured[0] - evidence[0])
    for report in by_model.values():
        estimates = []
        for family in report["families"].values():
            family["missing_score_bounds"] = [mean(col) for col in zip(*family.pop("bounds"))]
            diffs = family.pop("differences")
            family["complete_repeats"] = len(diffs)
            family["difference"] = mean(diffs) if diffs else None
            if diffs:
                estimates.append(family["difference"])
        families = list(report["families"].values())
        report["planned_families"] = len(families)
        report["missing_score_bounds"] = [
            mean(f["missing_score_bounds"][i] for f in families) for i in (0, 1)]
        report["bootstrap_95"] = interval(estimates, seed)
        report["seed"] = seed
        report["bootstrap_draws"] = 10000 if len(estimates) >= 2 else 0
        report["complete_families"] = len(estimates)
        report["mean_joint_success_difference"] = mean(estimates) if estimates else None
    return by_model


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("ratings", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        print(json.dumps(analyze(args.plan, args.ratings, args.seed), indent=2))
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
