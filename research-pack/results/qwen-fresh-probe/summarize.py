"""Score the fresh development probe with the project's existing automatic rubric."""

import argparse
from collections import Counter, defaultdict
from itertools import product
import json
import re
from pathlib import Path

from conflict_probe import score

VARIANTS = ("agree", "same_action", "switch")
ARMS = ("grounded", "conditional")
FIELDS = ("format_ok", "values_ok", "action_ok", "values_and_action",
          "correct_action_wrong_or_absent_values", "both_records_cited")


def analyze(run, strip_fence=False):
    cases = {item["id"]: item for item in run["cases"]}
    expected_keys = set(product(cases, VARIANTS, ARMS))
    observed = set()
    totals = {arm: Counter() for arm in ARMS}
    results = defaultdict(dict)
    for row in run["records"]:
        family, variant, arm = (row[field] for field in ("family", "variant", "arm"))
        key = (family, variant, arm)
        if key in observed or key not in expected_keys:
            raise ValueError(f"Unexpected or duplicate comparison {key}")
        case = cases[family]
        index = VARIANTS.index(variant)
        target = [case["values"][0], case["values"][index], case["target"][index]]
        if target != [row["expected"][field] for field in ("x", "y", "action")]:
            raise ValueError(f"Stored answer key differs for {key}")
        observed.add(key)
        response = row["response"]
        if strip_fence:
            wrapper = re.fullmatch(r"\s*```(?:json)?[^\S\n]*\n(.*?)\n```\s*", response, re.DOTALL)
            if wrapper:
                response = wrapper.group(1)
        metrics = score(response, target)
        totals[arm].update({"requests": 1, **{field: metrics[field] for field in FIELDS},
                            f"action/{variant}": metrics["action_ok"],
                            f"stop/{row['stop_reason']}": 1})
        results[arm, family][variant] = metrics
    if observed != expected_keys:
        raise ValueError("Some planned comparisons are missing")

    for (arm, _), variants in results.items():
        totals[arm]["families_with_all_actions_correct"] += all(m["action_ok"] for m in variants.values())
        totals[arm]["families_with_all_values_and_actions_correct"] += all(
            m["values_and_action"] for m in variants.values()
        )
    return {arm: dict(counts) for arm, counts in totals.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_file", type=Path)
    args = parser.parse_args()
    run = json.loads(args.run_file.read_text(encoding="utf-8"))
    summary = {"strict": analyze(run), "single_json_fence_removed": analyze(run, strip_fence=True)}
    print(json.dumps(summary, indent=2))
