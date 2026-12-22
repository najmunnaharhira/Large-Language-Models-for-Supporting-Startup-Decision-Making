"""Render manuscript tables from verified, joined held-out ratings."""

import argparse
from pathlib import Path

from analyze_decision_pairs import analyze as analyze_decisions
from analyze_held_out import analyze as analyze_fidelity
from held_out_workflow import check_freeze

ARMS = ("baseline", "evidence-only", "structured")
SECONDARY = (
    ("Structured versus plain baseline", "structured_minus_baseline"),
    ("Evidence-only versus plain baseline", "evidence_only_minus_baseline"),
)


def signed(value):
    return f"{value:+.2f}" if value is not None else "Unavailable"


def bounds(values):
    return f"[{signed(values[0])}, {signed(values[1])}]" if values is not None else "Unavailable"


def rate(value):
    return f"{value:.1%}" if value is not None else "Unavailable"


def render(study, seed, include_decisions=False):
    check_freeze(study)
    plan = study / "frozen-run-list.csv"
    primary = analyze_fidelity(plan, study / "outcomes.csv", seed)
    if not any(result["family_differences"] for result in primary.values()):
        raise ValueError("No complete primary case family has both initial ratings for both arms.")
    decisions = analyze_decisions(plan, study / "decision-ratings.csv") if include_decisions else {}
    lines = ["# Held-out results", "",
             f"Evidence fidelity used a 1–5 scale. The family bootstrap used seed {seed} and 10,000 draws."]
    for model, result in primary.items():
        counts = result["counts"]
        complete = len(result["family_differences"])
        lines.extend([
            "", f"## {model}", "", "### Evidence fidelity", "",
            "| Planned families | Complete families | Complete repeat pairs | Structured minus evidence-only | "
            "95% bootstrap interval | Missing-score bounds |",
            "|---:|---:|---:|---:|---:|---:|",
            f"| {result['planned_families']} | {complete} | "
            f"{counts['complete_repeat_pairs']}/{counts['planned_repeat_pairs']} | "
            f"{signed(result['mean_difference'])} | {bounds(result['bootstrap_95'])} | "
            f"{bounds(result['missing_score_bounds'])} |",
            "",
            f"At least one matched repeat was available for {counts['packets_with_pairs']} of "
            f"{counts['planned_packets']} packets.",
            "",
            "| Descriptive contrast | Complete families | Mean difference |",
            "|---|---:|---:|",
        ])
        for label, key in SECONDARY:
            comparison = result["descriptive_contrasts"][key]
            lines.append(f"| {label} | {comparison['complete_families']} | "
                         f"{signed(comparison['mean_difference'])} |")

        lines.extend(["", "### Collection and initial agreement", "",
                      "| Prompt | Completed outputs | Missing outputs | Missing ratings on completed outputs |",
                      "|---|---:|---:|---:|"])
        for arm in ARMS:
            lines.append(f"| {arm} | {counts.get(f'{arm}/completed', 0)} | "
                         f"{counts.get(f'{arm}/missing_output', 0)} | "
                         f"{counts.get(f'{arm}/missing_ratings', 0)} |")
        agreement = result["rater_agreement"]
        kappa = agreement["linear_weighted_kappa"]
        kappa_text = f"{kappa:.3f}" if kappa is not None else "undefined"
        lines.extend(["", f"Exact agreement was {rate(agreement['exact_agreement'])} across "
                      f"{agreement['rated_pairs']} double-rated outputs. "
                      f"Linear-weighted Cohen's kappa was {kappa_text}.",
                      "", "| R1 score | R2: 1 | R2: 2 | R2: 3 | R2: 4 | R2: 5 |",
                      "|---:|---:|---:|---:|---:|---:|"])
        for score, row in enumerate(agreement["r1_by_r2"], 1):
            lines.append("| " + " | ".join(map(str, (score, *row))) + " |")

        if model in decisions:
            secondary = decisions[model]
            difference = secondary["mean_joint_success_difference"]
            contrast = f"{100 * difference:+.1f} percentage points" if difference is not None else "unavailable"
            lines.extend([
                "", "### Decision response", "",
                f"The structured minus evidence-only joint-success difference was {contrast} across "
                f"{secondary['complete_families']} complete paired families.",
                "", "| Prompt | Agreeing packets (pass/rated/planned) | Conflicting packets (pass/rated/planned) |",
                "|---|---:|---:|",
            ])
            for arm in ARMS:
                variants = secondary["variant_rater_counts"][arm]
                rows = [variants[name] for name in ("concordant", "conflicting")]
                cells = [f"{row['pass']}/{row['rated']}/{row['planned']}" for row in rows]
                lines.append(f"| {arm} | {' | '.join(cells)} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--seed", required=True, type=int, help="Analysis seed recorded in the protocol")
    parser.add_argument("--decisions", action="store_true", help="Include joined decision ratings")
    args = parser.parse_args()
    try:
        print(render(args.study, args.seed, args.decisions), end="")
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"Held-out report error: {error}\n")
