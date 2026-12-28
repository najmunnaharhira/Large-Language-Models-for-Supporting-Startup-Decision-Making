"""Descriptive reviewer and ordinal sensitivity on the primary matched sample."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from ordinal_thresholds import threshold_report
from analyze_held_out import analyze, read_index, agreement_table


def summarize(plan, outcomes, seed=42):
    primary = analyze(plan, outcomes, seed)
    observed = read_index(outcomes, ("status", "R1", "R2"))
    reports = {}
    for model, result in primary.items():
        matrices = defaultdict(lambda: [[0] * 5 for _ in range(5)])
        missing = defaultdict(Counter)
        pairs = defaultdict(dict)
        for (snapshot, family, packet, repeat, arm), row in observed.items():
            if snapshot != model:
                continue
            scores = [row[r].strip() for r in ("R1", "R2")]
            if row["status"].strip() == "missing_output":
                missing[arm]["output"] += 1
            else:
                for rater, score in zip(("R1", "R2"), scores):
                    missing[arm][rater] += int(not score)
            table = matrices[arm]
            if all(scores):
                x, y = map(int, scores)
                table[x-1][y-1] += 1
                if family in result["family_differences"]:
                    pairs[family, packet, repeat][arm] = (x, y)

        packets = defaultdict(list)
        for (family, packet, _), arms in pairs.items():
            if "structured" in arms and "evidence-only" in arms:
                packets[family, packet].append(tuple(
                    s - e for s, e in zip(arms["structured"], arms["evidence-only"])))
        families = defaultdict(list)
        for (family, _), values in packets.items():
            families[family].append(values)
        if families.keys() != result["family_differences"].keys():
            raise ValueError("Primary sample mismatch")

        def estimate(metric):
            # Repeat, packet, family. Retain the identical sample for both raters.
            return mean(mean(mean(metric(*row) for row in repeats) for repeats in packets)
                        for packets in families.values()) if families else None

        by_arm = {}
        for arm, table in sorted(matrices.items()):
            agreement = agreement_table(table)
            n = agreement["rated_pairs"]
            gap = sum((i-j)*table[i][j] for i in range(5) for j in range(5))
            large = sum(table[i][j] for i in range(5) for j in range(5) if abs(i-j) >= 2)
            by_arm[arm] = dict(agreement, mean_R1_minus_R2=gap/n if n else None,
                               gaps_at_least_two=large, missing_outputs=missing[arm]["output"],
                               missing_R1=missing[arm]["R1"], missing_R2=missing[arm]["R2"])
        directions = {}
        for name, sign in (("win", 1), ("tie", 0), ("loss", -1)):
            directions[name] = estimate(lambda x, y: mean(
                int(((d > 0) - (d < 0)) == sign) for d in (x, y)))
        reports[model] = dict(by_arm=by_arm, included_families=len(families),
                              R1_difference=estimate(lambda x, y: x),
                              R2_difference=estimate(lambda x, y: y),
                              opposite_directions=estimate(lambda x, y: int(x*y < 0)),
                              ordinal_fractions=directions,
                              ordinal_thresholds=threshold_report(pairs, result["family_differences"]),
                              primary_difference=result["mean_difference"])
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("outcomes", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.plan, args.outcomes), indent=2))
