"""Summarize the revised pilot and, when supplied, two independent evidence ratings."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean, stdev


CASES = ("feature", "pricing", "segmentation")
ARMS = ("baseline", "evidence-only", "structured")


def read_scores(packet, case, rater, labels):
    scores = {}
    with (packet / case / "ratings.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["rater"] != rater:
                continue
            label = row["output_id"]
            if label in scores or row["evidence"].strip() not in {"1", "2", "3", "4", "5"}:
                raise ValueError(f"{case}/{rater}/{label} needs one integer evidence rating from 1 to 5.")
            scores[label] = int(row["evidence"])
    if scores.keys() != labels.keys():
        raise ValueError(f"{case}/{rater} assignments differ from the private manifest.")
    return scores


def weighted_kappa(pairs):
    # Linear disagreement weights. The common factor of 1/4 cancels.
    observed = mean(abs(a - b) for a, b in pairs)
    left_counts = Counter(a for a, _ in pairs)
    right_counts = Counter(b for _, b in pairs)
    expected = sum(abs(a - b) * left_count * right_count
                   for a, left_count in left_counts.items()
                   for b, right_count in right_counts.items()) / len(pairs)**2
    return 1 - observed / expected if expected else None


def summarize(root, packets=None):
    if packets and packets[0].resolve() == packets[1].resolve():
        raise ValueError("Use two separate independent rater returns.")
    costs = {arm: [] for arm in ARMS}
    pairs = []
    differences = {}
    for case in CASES:
        folder = root / case
        manifest = json.loads((folder / "private-run.json").read_text(encoding="utf-8"))
        labels = manifest["mapping"]
        if set(labels) != set("ABC") or set(labels.values()) != set(ARMS):
            raise ValueError(f"Unexpected assignments in {case}.")
        for label, arm in labels.items():
            paths = sorted(folder.glob(f"private-{label}-attempt-*.json"))
            records = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            if [r["status"] for r in records] not in (["completed"], ["failed", "completed"]):
                raise ValueError(f"Incomplete or invalid attempt history for {case}/{arm}.")
            response = records[-1]["response"]
            costs[arm].append((len(paths), response["prompt_eval_count"], response["eval_count"],
                               response["total_duration"] / 1e9))
        if packets:
            scores = [read_scores(p, case, r, labels) for p, r in zip(packets, ("R1", "R2"))]
            by_arm = {}
            for label, arm in labels.items():
                pair = tuple(s[label] for s in scores)
                pairs.append(pair)
                by_arm[arm] = mean(pair)
            differences[case] = by_arm["structured"] - by_arm["evidence-only"]

    lines = ["# Revised pilot analysis", "", "Three synthetic case families, one local model snapshot "
             "and one response per condition per family. Duration covers completed requests and includes "
             "model loading where applicable. It depends on local machine conditions.", "",
             "| Condition | Attempts | Completed | Prompt tokens reported | Output tokens | Completed request seconds |",
             "|---|---:|---:|---:|---:|---:|"]
    for arm, rows in costs.items():
        attempts, inputs, outputs, seconds = map(sum, zip(*rows))
        lines.append(f"| {arm} | {attempts} | {len(rows)} | {inputs} | {outputs} | {seconds:.1f} |")
    if packets is None:
        lines.extend(["", "Independent ratings deferred. Agreement, evidence-fidelity differences and "
                      "case-level score variability are pending."])
    else:
        kappa = weighted_kappa(pairs)
        agreement = sum(a == b for a, b in pairs)
        lines.extend(["", "## Independent evidence-fidelity ratings", "",
                      f"Exact agreement across masked outputs was {agreement}/{len(pairs)}. "
                      + ("Linear-weighted Cohen's kappa was undefined because expected disagreement was zero."
                         if kappa is None else f"Linear-weighted Cohen's kappa was {kappa:.3f}."),
                      "", "| Case | Structured minus evidence-only, mean of two raters |", "|---|---:|"])
        lines.extend(f"| {case} | {diff:+.2f} |" for case, diff in differences.items())
        lines.extend(["", f"Mean paired difference {mean(differences.values()):+.2f} rubric points. "
                      f"Sample SD across three case differences {stdev(differences.values()):.2f}. "
                      "These three pilot cases provide a descriptive estimate."])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("collection", type=Path)
    parser.add_argument("--ratings", nargs=2, metavar=("R1_PACKET", "R2_PACKET"), type=Path)
    args = parser.parse_args()
    try:
        print(summarize(args.collection, args.ratings))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Pilot analysis error: {error}\n")
