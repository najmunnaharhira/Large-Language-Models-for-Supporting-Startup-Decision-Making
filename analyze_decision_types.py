"""Sensitivity analysis for families nested within decision types, per snapshot."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from analyze_held_out import analyze, interval, read_index
from held_out_workflow import index_rows


def clustered(plan, outcomes, types, seed):
    planned = read_index(plan, ("variant",))
    families = {key[1] for key in planned}
    mapping = index_rows(types, ("base_case", "decision_type"), "base_case", families)
    if any(not row["decision_type"] for row in mapping.values()):
        raise ValueError("Every planned family needs an assigned decision type.")
    groups = defaultdict(lambda: defaultdict(set))
    for model, family, *_ in planned:
        groups[model][mapping[family]["decision_type"]].add(family)
    reports = {}
    for model, summary in analyze(plan, outcomes, seed).items():
        diffs = summary["family_differences"]
        means = {}
        coverage = {}
        complete = []
        for name, cases in sorted(groups[model].items()):
            values = [diffs[case] for case in sorted(cases) if case in diffs]
            coverage[name] = {"planned": len(cases), "observed": len(values)}
            if values:
                means[name] = mean(values)
                if len(values) == len(cases):
                    complete.append(means[name])
        estimates = list(means.values())
        leave_one_out = {}
        if len(means) > 1:
            for omitted in means:
                leave_one_out[omitted] = mean(v for k, v in means.items() if k != omitted)
        reports[model] = {
            "family_weighted_difference": summary["mean_difference"],
            "equal_type_difference": mean(estimates) if estimates else None,
            "complete_types_difference": mean(complete) if complete else None,
            "planned_types": len(coverage), "observed_types": len(estimates),
            "complete_types": len(complete), "coverage": coverage,
            "type_differences": means, "leave_one_type_out": leave_one_out,
            "type_bootstrap_95": interval(estimates, seed), "seed": seed,
            "draws": 10000 if len(estimates) > 1 else 0,
        }
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("outcomes", type=Path)
    parser.add_argument("types", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        print(json.dumps(clustered(args.plan, args.outcomes, args.types, args.seed), indent=2))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Type sensitivity error: {error}\n")
