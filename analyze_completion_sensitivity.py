"""Descriptive sensitivity to refusal, length limits and repeat selection."""
import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import analyze_held_out as primary
import held_out_workflow as w
from verify_study_lineage import verify

ARMS = ("evidence-only", "structured")
SCENARIOS = ("all_completed", "neither_at_limit", "neither_refused", "neither_flagged")


def summarize(rows):
    groups = defaultdict(lambda: defaultdict(dict))
    strata = Counter()
    for case, packet, repeat, marks, limit, refusal in rows:
        repeats = groups[case][packet]
        if repeat in repeats:
            raise ValueError("Duplicate repeat")
        repeats[repeat] = (marks,limit,refusal)
        if marks is not None:
            strata["both_flags" if limit and refusal else "limit_only" if limit else
                   "refusal_only" if refusal else "neither"] += 1

    def aggregate(scenario):
        estimates = {}
        matched = used = 0
        for family, packets in groups.items():
            values = []
            for repeats in packets.values():
                diffs = []
                for scores, limit, refusal in repeats.values():
                    if scores is None:
                        continue
                    if limit and scenario in ("neither_at_limit","neither_flagged"):
                        continue
                    if refusal and scenario in ("neither_refused","neither_flagged"):
                        continue
                    diffs.append(scores[1]-scores[0])
                matched += len(diffs)
                values.append(diffs)
            if all(values):
                estimates[family] = mean(mean(v) for v in values)
                used += sum(map(len, values))
        return estimates, dict(eligible_families=len(estimates), matched_repeats=matched, used_repeats=used,
                               mean_difference=mean(estimates.values()) if estimates else None)

    full, original = aggregate("all_completed")
    result = {"all_completed": original}
    for scenario in SCENARIOS[1:]:
        retained, summary = aggregate(scenario)
        common = [full[k] for k in retained]
        summary["original_mean_on_retained_families"] = mean(common) if common else None
        summary["lost_families"] = len(full)-len(retained)
        result[scenario] = summary
    return dict(planned_families=len(groups), planned_repeats=len(rows),
                matched_before_family_filter=dict(strata), scenarios=result)


def analyze(study, freeze_hash, ratings, decisions=None):
    verified = verify(study, freeze_hash, ratings, decisions)
    plan = study/"frozen-run-list.csv"
    outcomes = study/"outcomes.csv"
    reference = primary.analyze(plan, outcomes, 42)
    data = primary.read_index(outcomes, ("status","R1","R2"))
    jobs = list(w.read_rows(study/"private-assignments.csv", ("request_id", *w.KEY)))
    receipts = w.index_rows(study/"collection.csv", w.COLLECTION_FIELDS, "request_id",
                            {job["request_id"] for job in jobs})
    by_key = defaultdict(dict)
    for job in jobs:
        key = tuple(job[k] for k in w.KEY)
        if key[-1] in ARMS:
            by_key[key[:-1]][key[-1]] = data[key], receipts[job["request_id"]]
    rows = defaultdict(list)
    for (model, family, packet, repeat), arms in sorted(by_key.items()):
        scores, limit, refusal = [], False, False
        for arm in ARMS:
            row, receipt = arms[arm]
            marks = [row[r].strip() for r in ("R1","R2")]
            if all(marks):
                scores.append(mean(map(int,marks)))
            limit |= receipt["finish_reason"] == "maxTokens"
            refusal |= receipt["refusal"] == "1"
        rows[model].append((family,packet,repeat,scores if len(scores)==2 else None,limit,refusal))
    result = {}
    for model, items in rows.items():
        report = summarize(items)
        full = report["scenarios"]["all_completed"]
        expected = reference[model]["mean_difference"]
        observed = full["mean_difference"]
        if (full["eligible_families"] != len(reference[model]["family_differences"]) or
                (expected != observed and (expected is None or observed is None or
                                          not math.isclose(expected, observed, abs_tol=1e-12)))):
            raise ValueError("Independent reconstruction of the primary contrast failed")
        result[model] = report
    return dict(collection=verified["collection"], sensitivity=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--ratings", nargs=2, type=Path, required=True)
    parser.add_argument("--decisions", nargs=2, type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.study, args.freeze_sha256, args.ratings, args.decisions),
                     indent=2, allow_nan=False))
