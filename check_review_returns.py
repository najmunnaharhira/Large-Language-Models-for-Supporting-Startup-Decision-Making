"""Check traceability and agreement without printing reviewer text or changing marks."""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import held_out_workflow as w
from analyze_response_audit import read_audit

DOMAINS = {
    "recognition": ("0", "1"), "feasibility": ("0", "1"),
    "decision_pass": ("0", "1"), "severe_failure": ("0", "1"),
    "deferral": ("none", "warranted", "unnecessary"),
}


def agreement(pairs, levels):
    """Unweighted kappa on matched, nonmissing ratings. Never align individual claims."""
    table = [[0 for _ in levels] for _ in levels]
    missing = Counter()
    for a, b in pairs:
        if a and b:
            table[levels.index(a)][levels.index(b)] += 1
        else:
            missing["both" if not a and not b else "R2" if a else "R1"] += 1
    n = sum(map(sum, table))
    matches = sum(row[i] for i, row in enumerate(table))
    expected = sum(sum(row) * sum(col) for row, col in zip(table, zip(*table)))
    denom = n*n - expected
    return dict(levels=levels, r1_by_r2=table, matched=n, disagreement=n-matches,
                missing_both=missing["both"], missing_only_R1=missing["R1"],
                missing_only_R2=missing["R2"], exact=matches/n if n else None,
                kappa=(n*matches-expected)/denom if denom else None)


def normalize(s):
    return " ".join(s.split())


def evidence_issue(text, ids, needs_source):
    if not text or text.lower() == "none":
        return "missing_evidence" if needs_source else None
    cited = set(re.findall(r"\bE\d+\b", text.upper()))
    if not cited:
        return "unparsed_evidence"
    if cited - ids:
        return "unknown_evidence"
    return None


def inspect_output(case, response, decision, claims):
    ids = set(re.findall(r"(?m)^\s*(?:[-*]\s*)?(E\d+)[.:)]", case))
    quote = normalize(decision["supporting_quote"])
    issues = set()
    passed = decision["decision_pass"] == "1"
    if quote and quote.lower() != "none":
        if quote not in normalize(response):
            issues.add("quote_not_found")
    elif passed:
        issues.add("pass_without_quote")
    if passed and decision["advised_action"].lower() in ("none", ""):
        issues.add("pass_without_action")
    issue = evidence_issue(decision["evidence_ids"], ids, passed)
    if issue:
        issues.add("decision_" + issue)
    seen = set()
    for row in claims:
        issue = evidence_issue(row["evidence_ids"], ids, row["support"] != "unsupported")
        if issue:
            issues.add("claim_" + issue)
        text = normalize(row["claim_text"]).casefold()
        if text in seen:
            issues.add("repeated_claim_text")
        seen.add(text)
    return sorted(issues)


def check_headers(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader(f), [])
    if len(set(header)) != len(header) or not set(fields).issubset(header):
        raise ValueError("Duplicate or missing headers in " + path.name)


def audit(study, folders):
    if len(folders) != 2:
        raise ValueError("Supply R1 and R2 return directories")
    for folder in folders:
        for filename, fields in (("decisions.csv", w.DECISION_FIELDS),
                                 ("audit.csv", w.AUDIT_FIELDS), ("claims.csv", w.CLAIM_FIELDS)):
            check_headers(folder/filename, fields)
    jobs, receipts, records = w.validated_returns(
        study, [folder/"decisions.csv" for folder in folders], decisions=True)
    flags = []
    paired = defaultdict(dict)
    for rater, folder in zip(("R1", "R2"), folders):
        expected = {r[rater]["output_id"] for r in records.values() if rater in r}
        audits = read_audit(folder, expected)
        claims = defaultdict(list)
        for row in w.read_rows(folder/"claims.csv", w.CLAIM_FIELDS):
            claims[row["output_id"]].append(row)
        for request, item in records.items():
            if rater not in item:
                continue
            decision = item[rater]
            label = decision["output_id"]
            entry = study/"annotation"/rater/label
            issues = inspect_output((entry/"case.md").read_text(encoding="utf8"),
                                    (entry/"response.txt").read_text(encoding="utf8"),
                                    decision, claims[label])
            if issues:
                flags.append(dict(output_id=label, checks=issues))
            paired[request][rater] = {**decision, **audits[label]}

    groups = defaultdict(list)
    for job in jobs:
        groups[job["model_snapshot"], job["condition"]].append(job["request_id"])
    report = {}
    for (model, arm), requests in sorted(groups.items()):
        completed = [k for k in requests if receipts[k]["status"] == "completed"]
        results = {}
        for field, levels in DOMAINS.items():
            values = [(paired[k]["R1"][field], paired[k]["R2"][field]) for k in completed]
            results[field] = agreement(values, levels)
        report.setdefault(model, {})[arm] = dict(
            planned=len(requests), completed=len(completed),
            missing_outputs=len(requests)-len(completed), measures=results)
    return dict(agreement=report, flagged_reviews=len(flags),
                checks=dict(Counter(x for row in flags for x in row["checks"]))), flags


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("folders", nargs=2, type=Path)
    parser.add_argument("--private-flags", type=Path)
    args = parser.parse_args()
    summary, flags = audit(args.study, args.folders)
    if args.private_flags:
        with args.private_flags.open("x", encoding="utf8") as f:
            json.dump(flags, f, indent=2)
    print(json.dumps(summary, indent=2, allow_nan=False))
