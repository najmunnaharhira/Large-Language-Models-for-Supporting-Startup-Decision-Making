"""Coordinator-only numeric cue diagnostic. Never modifies the study bank."""
import argparse
import json
import operator
import re
from fractions import Fraction
from decimal import Decimal
from pathlib import Path

from check_pair_review import sources
from held_out_workflow import index_rows, read_rows

OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
TOKEN = re.compile(r"\b\d{1,2}:\d{2}\b|(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\b(?:"
                   + "|".join(WORDS) + r")\b", re.I)


def value(token):
    token = token.lower()
    if ":" in token:
        return None
    if token in WORDS:
        return Decimal(WORDS.index(token))
    return Decimal(token.replace(",", ""))


def numbers(text):
    return [(m, value(m[0])) for m in TOKEN.finditer(text) if ":" not in m[0]]


def change(a, b):
    left, right = numbers(a), numbers(b)
    edits = [(x, y) for x, y in zip(left, right, strict=True) if x[1] != y[1]]
    if len(edits) != 1:
        raise ValueError("Expected one changed quantity")
    (m, x), (n, y) = edits[0]
    if a[:m.start()] != b[:n.start()] or a[m.end():] != b[n.end():]:
        raise ValueError("Other text differs")
    return x, y


def diagnose(row, policy, control):
    a, b = row["E3_agree"], row["E3_disagree"]
    x, y = change(a, b)
    base, c = change(a, control["proposed_E3"])
    if (base, x, y, c) != tuple(map(Decimal, (control["source_value"], policy["reference"],
                                             policy["changed"], control["alternative"]))):
        raise ValueError("Numeric records disagree")
    if sum(v == x for _, v in numbers(row["E2"])) != 1:
        raise ValueError("Reference is absent or ambiguous")
    op, limit = policy["rule"].split()
    test = OPS[op]
    keep = lambda n: test(n, Decimal(limit)) == test(x, Decimal(limit))
    if keep(y) or not keep(c):
        raise ValueError("Unexpected threshold classification")
    gap = y - x
    reflected = x - gap
    if not keep(reflected):
        raise ValueError("Unexpected reflected side")
    # Arithmetic proposals only. No text substitutions, eligibility or human decisions.
    return dict(family=row["base_case"], reference=str(x), crossing=str(y), control=str(c),
                larger_gap=abs(gap) > abs(c-x), equal_gap=abs(gap) == abs(c-x),
                same_direction=(gap > 0) == (c > x),
                candidate_E2=str(reflected), candidate_E3=str(x),
                negative=reflected < 0, zero=reflected == 0,
                equality_at_limit=x == Decimal(limit), independent_review="pending")


def fit_cutoff(training):
    # Predict a crossing only above the cutoff. Ties favor the smaller cutoff.
    candidates = {Fraction(0)} | {x for pair in training for x in pair}
    def correct(cut):
        return sum(int(positive > cut) + int(negative <= cut) for positive, negative in training)
    return max(sorted(candidates), key=correct)


def transfer(details, mapping):
    groups = {}
    for d in details:
        x = Fraction(d["reference"])
        if x <= 0:
            raise ValueError("Relative gap needs a positive reference")
        pair = tuple(abs(Fraction(d[k])-x)/x for k in ("crossing", "control"))
        label = mapping[d["family"]]["decision_type"]
        if not label:
            raise ValueError("Missing decision type")
        groups.setdefault(label, []).append(pair)
    if len(groups) < 2:
        raise ValueError("Need multiple decision types")
    hits = false_alarms = 0
    for held, test in groups.items():
        train = [pair for label, pairs in groups.items() if label != held for pair in pairs]
        cut = fit_cutoff(train)
        hits += sum(pos > cut for pos, _ in test)
        false_alarms += sum(neg > cut for _, neg in test)
    n = len(details)
    return dict(types=len(groups), crossing_hits=hits, control_false_alarms=false_alarms,
                correct=hits+n-false_alarms, total=2*n)


def audit(root, policies, controls):
    rows = sources(root/"run-list.csv", root/"issued")
    if len(rows) != 39:
        raise ValueError("Expected 39 pairs")
    rules = index_rows(policies, ("family", "reference", "changed", "rule"), "family", rows.keys())
    drafts = index_rows(controls, ("family", "source_value", "alternative", "proposed_E3"),
                        "family", rows.keys())
    details = [diagnose(row, rules[k], drafts[k]) for k, row in sorted(rows.items())]
    flags = ("larger_gap", "equal_gap", "same_direction", "negative", "zero", "equality_at_limit")
    counts = {field: sum(d[field] for d in details) for field in flags}
    families = {r["base_case"] for r in read_rows(root/"run-list.csv", ("base_case",))}
    mapping = index_rows(root/"decision-types.csv", ("base_case", "decision_type"),
                         "base_case", families)
    return dict(pairs=len(details), **counts, relative_gap=transfer(details, mapping)), details


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "policies", "controls"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--private-details", type=Path)
    args = parser.parse_args()
    summary, records = audit(args.root, args.policies, args.controls)
    if args.private_details:
        with args.private_details.open("x", encoding="utf8") as stream:
            json.dump(records, stream, indent=2)
    print(json.dumps(summary, indent=2))
