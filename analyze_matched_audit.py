"""Exploratory matched comparisons. No changes to the registered primary outcome."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import analyze_held_out as primary
from analyze_response_audit import read_audit
from check_review_returns import check_headers
import held_out_workflow as w

ARMS = ("evidence-only", "structured")
BINARY = ("decision_pass", "feasibility", "recognition", "severe_failure",
          "unnecessary_deferral", "zero_claims", "any_claim_error")
METRICS = (*BINARY, "minutes", "unsupported_fraction", "contradicted_fraction")


def values(audit, decision):
    """Zero material claims give an undefined per-claim rate."""
    result = {k: int(decision[k]) if decision[k] else None for k in BINARY[:3]}
    result["severe_failure"] = int(audit["severe_failure"]) if audit["severe_failure"] else None
    result["unnecessary_deferral"] = (int(audit["deferral"] == "unnecessary")
                                      if audit["deferral"] else None)
    result["minutes"] = float(audit["review_minutes"]) if audit["review_minutes"] else None
    n = int(audit["material_claims"]) if audit["material_claims"] else None
    result["zero_claims"] = int(n == 0) if n is not None else None
    counts = audit["claims"]
    result["any_claim_error"] = int(counts["unsupported"] + counts["contradicted"] > 0) if n else None
    for label in ("unsupported", "contradicted"):
        result[label + "_fraction"] = counts[label] / n if n else None
    return result


def contrast(rows, binary=False):
    """Rows contain family, packet, repeat and a value per arm. Keep planned rows."""
    families = defaultdict(lambda: defaultdict(dict))
    for family, packet, repeat, before, after in rows:
        repeats = families[family][packet]
        if repeat in repeats:
            raise ValueError("Duplicate comparison")
        if binary and any(x not in (None, 0, 1) for x in (before, after)):
            raise ValueError("Expected binary scores")
        repeats[repeat] = (before, after)

    matched = used = 0
    means = []
    for packets in families.values():
        included = [[v for v in repeats.values() if None not in v] for repeats in packets.values()]
        matched += sum(map(len, included))
        if not all(included):
            continue
        used += sum(map(len, included))
        def weighted(fn):
            return mean(mean(fn(a, b) for a, b in group) for group in included)
        metrics = [weighted(lambda a, b: a), weighted(lambda a, b: b)]
        if binary:
            metrics.extend(weighted(lambda a, b: int((a, b) == cell))
                           for cell in ((0, 0), (0, 1), (1, 0), (1, 1)))
        means.append(metrics)
    summary = dict(planned_pairs=len(rows), matched_pairs=matched, used_pairs=used,
                   planned_families=len(families), included_families=len(means),
                   reference=None, comparison=None, difference=None)
    if binary:
        summary["transition_fractions"] = None
    if means:
        a, b, *cells = map(mean, zip(*means))
        summary.update(reference=a, comparison=b, difference=b-a)
        if binary:
            summary["transition_fractions"] = dict(zip(("0_to_0","0_to_1","1_to_0","1_to_1"), cells))
    return summary


def joint_transitions(jobs, records):
    """State index = 2 * concordant pass + conflicting pass for one reviewer."""
    groups = defaultdict(dict)
    for job in jobs:
        if job["variant"] == "single" or job["condition"] not in ARMS:
            continue
        group = groups[job["model_snapshot"], job["base_case"], job["repeat"]]
        key = (job["condition"], job["variant"])
        if key in group:
            raise ValueError("Repeated paired condition")
        group[key] = records[job["request_id"]]
    families = defaultdict(lambda: defaultdict(list))
    planned = Counter()
    variants = ("concordant", "conflicting")
    for (model, family, _), responses in groups.items():
        if set(responses) != {(arm, v) for arm in ARMS for v in variants}:
            raise ValueError("Incomplete registered variant pair")
        planned[model] += 1
        repeats = families[model][family]
        matrix = [0.0] * 16
        for rater in ("R1", "R2"):
            marks = [responses[arm, v].get(rater, {}).get("decision_pass", "")
                     for arm in ARMS for v in variants]
            if "" in marks:
                break
            a, b, c, d = map(int, marks)
            matrix[(2*a+b)*4 + 2*c+d] += .5
        else:
            repeats.append(matrix)
    reports = {}
    for model, cases in families.items():
        complete = [list(map(mean, zip(*rows))) for rows in cases.values() if rows]
        report = dict(states=["neither", "conflicting_only", "concordant_only", "both"],
                      planned_families=len(cases), included_families=len(complete),
                      planned_repeats=planned[model], included_repeats=sum(map(len, cases.values())),
                      fractions=None, gain=None, loss=None, net=None)
        if complete:
            cells = list(map(mean, zip(*complete)))
            gain = sum(cells[3:12:4])
            loss = sum(cells[12:15])
            report.update(fractions=[cells[i:i+4] for i in range(0,16,4)],
                          gain=gain, loss=loss, net=gain-loss)
        reports[model] = report
    return reports


def analyze(study, folders):
    if len(folders) != 2:
        raise ValueError("R1 and R2 directories required")
    for folder in folders:
        for filename, fields in (("audit.csv", w.AUDIT_FIELDS), ("claims.csv", w.CLAIM_FIELDS),
                                 ("decisions.csv", w.DECISION_FIELDS)):
            check_headers(folder/filename, fields)
    jobs, _, records = w.validated_returns(study, [p/"decisions.csv" for p in folders], decisions=True)
    plan = primary.read_index(study/"frozen-run-list.csv", ("variant",))
    primary.validate_families(plan)
    groups = defaultdict(dict)
    for row in jobs:
        key = tuple(row[k] for k in primary.KEY)
        if key not in plan or plan[key]["variant"] != row["variant"] or key[-1] in groups[key[:-1]]:
            raise ValueError("Assignment does not match frozen plan")
        groups[key[:-1]][key[-1]] = row["request_id"]
    if len(jobs) != len(plan) or any(set(arms) != primary.ARMS for arms in groups.values()):
        raise ValueError("Missing comparison")
    reports = defaultdict(dict)
    for rater, folder in zip(("R1", "R2"), folders):
        expected = {r[rater]["output_id"] for r in records.values() if rater in r}
        audits = read_audit(folder, expected)
        data = defaultdict(lambda: defaultdict(list))
        for (model, family, packet, repeat), arms in sorted(groups.items()):
            observations = []
            for arm in ARMS:
                decision = records[arms[arm]].get(rater)
                observations.append(values(audits[decision["output_id"]], decision) if decision else {})
            for field in METRICS:
                data[model][field].append((family, packet, repeat, *(r.get(field) for r in observations)))
        for model, metrics in data.items():
            reports[model][rater] = {k: contrast(v, k in BINARY) for k,v in metrics.items()}
    return dict(reference=ARMS[0], comparison=ARMS[1], models=dict(reports),
                joint=joint_transitions(jobs, records))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("folders", nargs=2, type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.study, args.folders), indent=2, allow_nan=False))
