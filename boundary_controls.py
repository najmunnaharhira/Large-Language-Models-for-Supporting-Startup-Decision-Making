"""Unissued arithmetic stress test for rules that ignore threshold inclusion."""
import argparse
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from audit_control_order import calculations, public_example
from crossed_controls import OPS, verify

OPERATORS = ("<", "<=", ">", ">=")


def generate(rows):
    verify(rows)
    records = {}
    for row in rows:
        key = row["family"], row["second"]
        records[key] = (row["first"], row["second"])
    cells = []
    for (family, _), (a, b) in sorted(records.items()):
        for x, y in ((a, b), (b, a)):
            for limit in (a, b):
                for op in OPERATORS:
                    cells.append(dict(family=family, first=x, second=y, limit=limit, op=op))
    return cells


def target(cell):
    # Independent key: at the lower endpoint > and <= separate the values.
    x, y, t = (Decimal(cell[k]) for k in ("first", "second", "limit"))
    if (not all(v.is_finite() and v > 0 for v in (x, y, t))
            or x == y or t not in (x, y) or cell["op"] not in OPERATORS):
        raise ValueError("Expected a nondegenerate endpoint comparison")
    return int((t == min(x, y)) == (cell["op"] in (">", "<=")))


def score(cells, predictions):
    """None means unavailable. Keep it in all planned denominators."""
    if not cells or len(predictions) != len(cells):
        raise ValueError("Need one entry per planned presentation")
    pairs = defaultdict(dict)
    blocks = defaultdict(set)
    families = defaultdict(list)
    hits = missing = 0
    for cell, prediction in zip(cells, predictions, strict=True):
        label = target(cell)
        if prediction is not None and (type(prediction) is not int or prediction not in (0, 1)):
            raise ValueError("Use integer 0, 1 or None")
        family, x, y, t, op = (cell[k] for k in ("family", "first", "second", "limit", "op"))
        pair = pairs[family, x, y, t, op[0]]
        if op in pair:
            raise ValueError("Duplicate presentation")
        pair[op] = (label, prediction)
        blocks[family, tuple(sorted((x, y)))].add((x, y, t, op))
        hits += int(prediction == label)
        missing += int(prediction is None)
        families[family].append(prediction == label)
    if (any(len(keys) != 16 for keys in blocks.values())
            or any(len(flags) != 32 for flags in families.values())):
        raise ValueError("Incomplete family or observation block")
    complete = correct = flips = 0
    for pair in pairs.values():
        if len(pair) != 2 or {v[0] for v in pair.values()} != {0, 1}:
            raise ValueError("Unbalanced strict and inclusive pair")
        if all(p is not None for _, p in pair.values()):
            complete += 1
            correct += int(all(t == p for t, p in pair.values()))
            flips += int(len({p for _, p in pair.values()}) == 2)
    return dict(presentations=len(cells), correct=hits, unavailable=missing,
                pairs=len(pairs), answered_pairs=complete, prediction_changes=flips,
                both_correct=correct, families=len(families),
                perfect_families=sum(all(flags) for flags in families.values()))


def score_actions(cells, actions):
    """Require both ordered record judgments, deriving the crossing from their XOR."""
    if len(actions) != len(cells):
        raise ValueError("Expected one action vector per presentation")
    correct = []
    crossing = []
    for cell, pair in zip(cells, actions, strict=True):
        if pair is None:
            correct.append(False)
            crossing.append(None)
            continue
        if (not isinstance(pair, (list, tuple)) or len(pair) != 2
                or any(type(v) is not int or v not in (0, 1) for v in pair)):
            raise ValueError("Expected two binary eligibility judgments or None")
        test = OPS[cell["op"]]
        expected = [int(test(Decimal(cell[k]), Decimal(cell["limit"]))) for k in ("first", "second")]
        correct.append(list(pair) == expected)
        crossing.append(pair[0] ^ pair[1])
    result = score(cells, crossing)
    failures = {r["family"] for r, ok in zip(cells, correct) if not ok}
    result.update(exact_vectors=sum(correct), perfect_action_families=result["families"]-len(failures))
    return result


def evaluate(rows):
    cells = generate(rows)
    methods = defaultdict(list)
    for cell in cells:
        for name, value in calculations(cell).items():
            methods[name].append(int(value))
    methods["inclusive_symbol"] = [int("=" in c["op"]) for c in cells]
    result = {k: score(cells, values) for k, values in methods.items()}
    result["always_ineligible"] = score_actions(cells, [(0, 0)] * len(cells))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-key", type=Path)
    args = parser.parse_args()
    rows = json.loads(args.private_key.read_bytes()) if args.private_key else public_example()
    print(json.dumps(evaluate(rows), indent=2))
