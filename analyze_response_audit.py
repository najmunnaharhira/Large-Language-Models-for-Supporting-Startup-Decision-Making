"""Summarize initial response audits separately by model, prompt and reviewer."""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

from held_out_workflow import AUDIT_FIELDS, CLAIM_FIELDS, index_rows, read_rows, validated_returns


def read_audit(folder, expected):
    audits = index_rows(folder / "audit.csv", AUDIT_FIELDS, "output_id", expected)
    seen = set()
    claims = defaultdict(Counter)
    for row in read_rows(folder / "claims.csv", CLAIM_FIELDS):
        label = row["output_id"]
        key = label, row["claim_id"]
        if label not in audits or key in seen or not all(row.values()):
            raise ValueError(f"Invalid or repeated claim {key}")
        seen.add(key)
        if row["support"] not in {"supported", "unsupported", "contradicted"}:
            raise ValueError(f"Unknown support classification for {key}")
        claims[label][row["support"]] += 1

    for label, row in audits.items():
        count = row["material_claims"]
        if count:
            if not count.isascii() or not count.isdigit() or int(count) != claims[label].total():
                raise ValueError(f"Material claim count mismatch for {label}")
        elif claims[label]:
            raise ValueError(f"Missing claim count for {label}")
        if row["deferral"] not in {"", "none", "warranted", "unnecessary"}:
            raise ValueError(f"Invalid deferral for {label}")
        if row["severe_failure"] not in {"", "0", "1"}:
            raise ValueError(f"Invalid severity for {label}")
        needs_reason = row["deferral"] in {"warranted", "unnecessary"} or row["severe_failure"] == "1"
        if needs_reason and not row["reason"]:
            raise ValueError(f"Missing explanation for {label}")
        if row["review_minutes"]:
            minutes = float(row["review_minutes"])
            if not math.isfinite(minutes) or minutes < 0:
                raise ValueError(f"Invalid review duration for {label}")
        row["claims"] = claims[label]
    return audits


def summarize(pairs, planned):
    claims = Counter()
    times = []
    deferrals = Counter()
    failures = []
    feasible = []
    audited = zero = 0
    for audit, decision in pairs:
        if audit["material_claims"]:
            audited += 1
            zero += not audit["claims"]
            claims.update(audit["claims"])
        if audit["deferral"]:
            deferrals[audit["deferral"]] += 1
        if audit["severe_failure"]:
            failures.append(int(audit["severe_failure"]))
        if decision["feasibility"]:
            feasible.append(int(decision["feasibility"]))
        if audit["review_minutes"]:
            times.append(float(audit["review_minutes"]))
    total = claims.total()
    return {
        "planned_outputs": planned,
        "completed_outputs": len(pairs),
        "claims": {
            "audited_outputs": audited, "zero_claim_outputs": zero,
            "material": total, "supported": claims["supported"],
            "unsupported": claims["unsupported"], "contradicted": claims["contradicted"],
            "unsupported_rate": claims["unsupported"] / total if total else None,
            "contradicted_rate": claims["contradicted"] / total if total else None,
        },
        "deferral": {"rated": deferrals.total(), "none": deferrals["none"],
                     "warranted": deferrals["warranted"], "unnecessary": deferrals["unnecessary"]},
        "severe_failure": {"rated": len(failures), "count": sum(failures)},
        "feasible_action": {"rated": len(feasible), "count": sum(feasible)},
        "review_minutes": {"recorded": len(times), "mean": mean(times) if times else None,
                           "median": median(times) if times else None},
    }


def analyze(study, folders):
    paths = [folder / "decisions.csv" for folder in folders]
    assignments, _, records = validated_returns(study, paths, decisions=True)
    planned = Counter((job["model_snapshot"], job["condition"]) for job in assignments)
    result = {}
    for rater, folder in zip(("R1", "R2"), folders):
        expected = {item[rater]["output_id"] for item in records.values() if rater in item}
        audits = read_audit(folder, expected)
        groups = defaultdict(list)
        for job in assignments:
            decision = records[job["request_id"]].get(rater)
            if decision:
                group = job["model_snapshot"], job["condition"]
                groups[group].append((audits[decision["output_id"]], decision))
        for (model, arm), count in sorted(planned.items()):
            reports = result.setdefault(model, {}).setdefault(arm, {})
            reports[rater] = summarize(groups[model, arm], count)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("folders", nargs=2, type=Path, metavar="RETURN", help="R1 followed by R2")
    args = parser.parse_args()
    try:
        print(json.dumps(analyze(args.study, args.folders), indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Response audit error: {error}\n")
