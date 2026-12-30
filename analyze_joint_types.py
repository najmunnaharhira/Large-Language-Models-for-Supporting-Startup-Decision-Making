"""Secondary sensitivity of paired joint success to decision type and missingness."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from analyze_decision_pairs import analyze
from analyze_held_out import interval, read_index, validate_families
from held_out_workflow import index_rows


def average(values):
    return mean(values) if values else None


def summarize(families, mapping, seed=42):
    groups = defaultdict(list)
    for case, record in sorted(families.items()):
        groups[mapping[case]].append(record)

    def stats(rows):
        observed = [r["difference"] for r in rows if r["difference"] is not None]
        return dict(planned=len(rows), observed=len(observed), estimate=average(observed),
                    bounds=[mean(r["missing_score_bounds"][i] for r in rows) for i in (0, 1)])

    details = {name: stats(rows) for name, rows in sorted(groups.items())}
    means = [r["estimate"] for r in details.values() if r["observed"]]
    complete = [r["estimate"] for r in details.values() if r["observed"] == r["planned"]]
    omitted = {}
    for name in details:
        kept = [r for key, rows in groups.items() if key != name for r in rows]
        if kept:
            omitted[name] = stats(kept)
    all_rows = stats(list(families.values()))
    return dict(
        family_weighted=all_rows, by_type=details, planned_types=len(groups),
        observed_types=len(means), complete_types=len(complete),
        equal_type_estimate=average(means), complete_type_estimate=average(complete),
        equal_type_bounds=[mean(r["bounds"][i] for r in details.values()) for i in (0, 1)],
        type_bootstrap_95=interval(means, seed), seed=seed,
        bootstrap_draws=10000 if len(means) >= 2 else 0,
        family_weighted_without_type=omitted)


def run(plan, ratings, types, seed=42):
    design = read_index(plan, ("variant",))
    validate_families(design)
    cases = {key[1] for key in design}
    rows = index_rows(types, ("base_case", "decision_type"), "base_case", cases)
    mapping = {case: row["decision_type"] for case, row in rows.items()}
    labels = set(mapping.values())
    if "" in labels or len(labels) != len({s.casefold() for s in labels}):
        raise ValueError("Blank or inconsistently capitalized type")
    results = {}
    for model, reference in analyze(plan, ratings, seed).items():
        report = summarize(reference["families"], mapping, seed)
        full = report["family_weighted"]
        if (full["estimate"] != reference["mean_joint_success_difference"]
                or full["bounds"] != reference["missing_score_bounds"]
                or full["observed"] != reference["complete_families"]):
            raise ValueError("Mismatch with the registered secondary analysis")
        results[model] = report
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "ratings", "types"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--seed", type=int, default=42)
    print(json.dumps(run(**vars(parser.parse_args())), allow_nan=False, indent=2))
