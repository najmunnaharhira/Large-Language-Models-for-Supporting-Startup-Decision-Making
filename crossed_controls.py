"""Construct and check a separate, unissued arithmetic control design."""
import argparse
import json
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from check_numeric_cues import OPS, audit, fit_cutoff
from held_out_workflow import index_rows, read_rows


def block(family, label, rule, x, y, c):
    op, raw = rule.split()
    t = Decimal(raw)
    if not all(n.is_finite() and n > 0 for n in (x, y, c, t)):
        raise ValueError("Positive finite quantities required")
    test = OPS[op]
    if test(x,t) == test(y,t) or test(x,t) != test(c,t) or x == c:
        raise ValueError("Expected crossing and same-side drafts")
    # Preserve the old control distance while placing it opposite the crossing.
    z = x + abs(c-x) if y < x else x - abs(c-x)
    if z <= 0:
        raise ValueError("No positive reflection at this distance")
    u = (x+z)/2
    rows = []
    for limit in (t, u):
        for other in (y, z):
            rows.append(dict(family=family, decision_type=label, op=op,
                             limit=str(limit), first=str(x), second=str(other),
                             crossing=int(test(x,limit) != test(other,limit))))
    verify(rows)
    return rows


def verify(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["family"]].append(row)
    if not groups:
        raise ValueError("Empty design")
    for items in groups.values():
        if len(items) != 4 or len({(r["decision_type"], r["op"], r["first"]) for r in items}) != 1:
            raise ValueError("Incomplete or mixed block")
        cells = set()
        for r in items:
            x, y, t = (Decimal(r[k]) for k in ("first","second","limit"))
            test = OPS[r["op"]]
            if min(x,y,t) <= 0 or x == y or r["crossing"] != int(test(x,t) != test(y,t)):
                raise ValueError("Invalid quantity or crossing key")
            cells.add((y,t))
        if len(cells) != 4:
            raise ValueError("Repeated cell")
        for key in ("limit","second"):
            counts = Counter((r[key], r["crossing"]) for r in items)
            if len({r[key] for r in items}) != 2 or len(counts) != 4:
                raise ValueError("Unbalanced shortcut feature")


def gap_score(rows):
    verify(rows)
    groups = defaultdict(list)
    for r in rows:
        x, y = Fraction(r["first"]), Fraction(r["second"])
        groups[r["decision_type"]].append((abs(y-x)/x, r["crossing"]))
    if len(groups) < 2:
        raise ValueError("Need multiple types")
    correct = 0
    for held, examples in groups.items():
        training = [pair for label, pairs in groups.items() if label != held for pair in pairs]
        # Each training gap occurs equally often with both labels.
        positive = [g for g, target in training if target]
        negative = [g for g, target in training if not target]
        cut = fit_cutoff(list(zip(positive, negative, strict=True)))
        correct += sum((gap > cut) == target for gap, target in examples)
    return dict(correct=correct, total=len(rows), types=len(groups))


def build(root, policies, controls):
    original, items = audit(root, policies, controls)
    ids = {r["family"] for r in items}
    rules = index_rows(policies, ("family","rule"), "family", ids)
    families = {r["base_case"] for r in read_rows(root/"run-list.csv", ("base_case",))}
    types = index_rows(root/"decision-types.csv", ("base_case","decision_type"), "base_case", families)
    rows = []
    for r in items:
        family = r["family"]
        rows.extend(block(family, types[family]["decision_type"], rules[family]["rule"],
                          *(Decimal(r[k]) for k in ("reference","crossing","control"))))
    return dict(original=original["relative_gap"], crossed=gap_score(rows),
                families=len(ids), status="Arithmetic audit only. Unissued."), rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","policies","controls"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--private-key", type=Path)
    args = parser.parse_args()
    summary, rows = build(args.root, args.policies, args.controls)
    if args.private_key:
        with args.private_key.open("x", encoding="utf8") as f:
            json.dump(rows, f, indent=2)
    print(json.dumps(summary, indent=2))
