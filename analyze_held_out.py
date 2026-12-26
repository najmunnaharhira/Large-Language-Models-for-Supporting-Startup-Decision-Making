"""Estimate the registered held-out evidence-fidelity contrast by model snapshot."""

import argparse
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ARMS = {"baseline", "structured", "evidence-only"}
KEY = ("model_snapshot", "base_case", "packet_id", "repeat", "condition")


def read_index(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames or []
        if len(names) != len(set(names)):
            raise ValueError(f"Duplicate CSV columns in {path}")
        if set(KEY + fields) - set(reader.fieldnames or ()):
            raise ValueError(f"Missing required columns in {path}")
        index = {}
        for line, row in enumerate(reader, 2):
            if None in row or any(row[field] is None for field in KEY + fields):
                raise ValueError(f"Malformed row at {path}:{line}")
            key = tuple(row[k].strip() for k in KEY)
            if not all(key) or key in index or key[-1] not in ARMS:
                raise ValueError(f"Invalid or duplicated key {key} in {path}")
            index[key] = row
        if not index:
            raise ValueError(f"Empty table in {path}")
        return index


def interval(values, seed):
    if len(values) < 2:
        return None
    rng = random.Random(seed)
    draws = sorted(mean(rng.choices(values, k=len(values))) for _ in range(10000))
    def percentile(p):
        position = p * (len(draws) - 1)
        left = int(position)
        return draws[left] + (position - left) * (draws[math.ceil(position)] - draws[left])
    return [percentile(.025), percentile(.975)]


def paired_difference(left, right):
    return left - right if left is not None and right is not None else None


def descriptive_summary(packets, contrasts):
    # Each packet contributes its mean repeat difference to its base case.
    families = defaultdict(list)
    by_family_and_variant = defaultdict(list)
    for (case, variant, _), values in packets.items():
        for contrast in contrasts:
            complete = [row[contrast] for row in values if row[contrast] is not None]
            packet_mean = mean(complete) if complete else None
            families[contrast, case].append(packet_mean)
            by_family_and_variant[contrast, case, variant].append(packet_mean)

    variants = defaultdict(list)
    for (contrast, _, variant), values in by_family_and_variant.items():
        if all(value is not None for value in values):
            variants[contrast, variant].append(mean(values))
    result = {}
    for contrast in contrasts:
        estimates = {case: mean(values) for (arm, case), values in families.items()
                     if arm == contrast and all(value is not None for value in values)}
        result[contrast] = {
            "complete_families": len(estimates),
            "mean_difference": mean(estimates.values()) if estimates else None,
            "by_variant": {
                variant: {"complete_families": len(values), "mean_difference": mean(values)}
                for (arm, variant), values in sorted(variants.items()) if arm == contrast
            },
        }
    return result


def agreement_table(table):
    """Rows are R1 evidence scores 1-5 and columns are R2 scores 1-5."""
    n = sum(map(sum, table))
    row_totals = list(map(sum, table))
    column_totals = list(map(sum, zip(*table)))
    observed = sum(abs(i-j) * table[i][j] for i in range(5) for j in range(5))
    expected = sum(abs(i-j) * row_totals[i] * column_totals[j]
                   for i in range(5) for j in range(5))
    return dict(r1_by_r2=table, rated_pairs=n,
                exact_agreement=sum(table[i][i] for i in range(5)) / n if n else None,
                linear_weighted_kappa=1 - n * observed / expected if expected else None)


def validate_families(planned):
    """Require one single packet or two distinct paired packets within each family."""
    labels = {}
    families = defaultdict(dict)
    for (model, family, packet, _, _), row in planned.items():
        variant = row["variant"].strip()
        if variant not in {"concordant", "conflicting", "single"}:
            raise ValueError(f"Unexpected variant for {model}/{family}/{packet}")
        if labels.setdefault((model, packet), (family, variant)) != (family, variant):
            raise ValueError(f"Inconsistent packet assignment for {model}/{packet}")
        if families[model, family].setdefault(variant, packet) != packet:
            raise ValueError(f"Multiple packets for {model}/{family}/{variant}")
    for (model, family), variants in families.items():
        if set(variants) not in ({"single"}, {"concordant", "conflicting"}):
            raise ValueError(f"Invalid or incomplete packet family {model}/{family}")


def analyze(plan, outcomes, seed):
    planned = read_index(plan, ("variant",))
    validate_families(planned)
    observed = read_index(outcomes, ("status", "R1", "R2"))
    if planned.keys() != observed.keys():
        raise ValueError("Supply one outcome row for every planned arm, including missing outputs.")
    tables = defaultdict(lambda: [[0] * 5 for _ in range(5)])
    groups = defaultdict(dict)
    packet_variants = {}
    counts = defaultdict(Counter)
    for key, row in observed.items():
        model, case, packet, repeat, arm = key
        if "pending_freeze" in (model, repeat):
            raise ValueError("Specify the frozen model snapshot and repeat.")
        variant = planned[key]["variant"].strip()
        packet_variants[model, case, packet] = variant
        status = row["status"].strip()
        if status not in {"completed", "missing_output"}:
            raise ValueError(f"Unknown outcome status for {key}")
        scores = [row[r].strip() for r in ("R1", "R2")]
        if any(s not in {"", "1", "2", "3", "4", "5"} for s in scores):
            raise ValueError(f"Invalid rating for {key}")
        if status == "missing_output" and any(scores):
            raise ValueError(f"Missing output has ratings for {key}")
        known = [int(s) for s in scores if s]
        if len(known) == 2:
            tables[model][known[0] - 1][known[1] - 1] += 1
        missing = 2 - len(known)
        counts[model][f"{arm}/{status}"] += 1
        if status == "completed":
            counts[model][f"{arm}/missing_ratings"] += missing
        groups[key[:-1]][arm] = (mean(known) if not missing else None,
                                  (sum(known) + missing) / 2,
                                  (sum(known) + 5 * missing) / 2)

    packets = defaultdict(list)
    descriptive = defaultdict(lambda: defaultdict(list))
    contrasts = ("structured_minus_evidence_only", "structured_minus_baseline", "evidence_only_minus_baseline")
    for (model, case, packet, repeat), arms in sorted(groups.items()):
        if set(arms) != ARMS:
            raise ValueError(f"Incomplete registered arm set for {model}/{case}/{packet}/{repeat}")
        s, e = arms["structured"], arms["evidence-only"]
        baseline = arms["baseline"][0]
        diff = paired_difference(s[0], e[0])
        packets[model, case, packet].append((diff, s[1] - e[2], s[2] - e[1]))
        variant = packet_variants[model, case, packet]
        descriptive[model][case, variant, packet].append(dict(zip(contrasts, (
            diff, paired_difference(s[0], baseline), paired_difference(e[0], baseline),
        ))))

    families = defaultdict(list)
    for (model, case, packet), rows in packets.items():
        complete = [r[0] for r in rows if r[0] is not None]
        families[model, case].append((mean(complete) if complete else None,
                                      mean(r[1] for r in rows), mean(r[2] for r in rows)))
        counts[model]["planned_repeat_pairs"] += len(rows)
        counts[model]["complete_repeat_pairs"] += len(complete)
        counts[model]["planned_packets"] += 1
        counts[model]["packets_with_pairs"] += bool(complete)

    results = {}
    for model in sorted(counts):
        estimates, lower, upper = {}, [], []
        for (snapshot, case), rows in families.items():
            if snapshot != model:
                continue
            if all(r[0] is not None for r in rows):
                estimates[case] = mean(r[0] for r in rows)
            lower.append(mean(r[1] for r in rows))
            upper.append(mean(r[2] for r in rows))
        values = list(estimates.values())
        results[model] = dict(rater_agreement=agreement_table(tables[model]),
                              descriptive_contrasts=descriptive_summary(descriptive[model], contrasts),
                              counts=dict(counts[model]), planned_families=len(lower),
                              family_differences=estimates, mean_difference=mean(values) if values else None,
                              bootstrap_95=interval(values, seed), seed=seed, bootstrap_draws=10000,
                              missing_score_bounds=[mean(lower), mean(upper)])
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("outcomes", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        print(json.dumps(analyze(args.plan, args.outcomes, args.seed), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
