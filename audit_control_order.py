"""Audit direction cues and loss of cells in complete arithmetic control blocks."""
import argparse
import json
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from crossed_controls import OPS, block, verify


def calculations(r, reverse=False):
    a, b, t = (Decimal(r[k]) for k in ("first", "second", "limit"))
    if reverse:
        a, b = b, a
    test = OPS[r["op"]]
    return {"direction": (b-a)*(t-a) > 0,
            "distance": abs(b-a) >= abs(t-a),
            "policy": test(a, t) != test(b, t)}


def audit(rows):
    verify(rows)
    counts = defaultdict(Counter)
    failed = defaultdict(set)
    ties = 0
    for r in rows:
        truth = r["crossing"]
        ties += int(Decimal(r["first"]) == Decimal(r["limit"]))
        a, b = calculations(r), calculations(r, True)
        for name in a:
            c = counts[name]
            c["forward"] += int(a[name] == truth)
            c["reverse"] += int(b[name] == truth)
            c["both_correct"] += int(a[name] == b[name] == truth)
            c["flips"] += int(a[name] != b[name])
            if a[name] != truth or b[name] != truth:
                failed[name].add(r["family"])
    for name, c in counts.items():
        c["perfect_blocks"] = len(rows)//4 - len(failed[name])
    return dict(cells=len(rows), reference_ties=ties, scores=dict(counts))


def loss(n, missing):
    """Envelope for a fixed observation-only rule on arbitrary retained cells."""
    if n <= 0 or n % 4 or not 0 <= missing < n:
        raise ValueError("Expected nonempty four-cell blocks with retained cells")
    kept = n - missing
    half = n//2
    # Uniform deletion without replacement. A block survives iff all four remain.
    intact = Fraction(n//4)
    for i in range(4):
        intact *= Fraction(kept-i, n-i)
    return dict(missing=missing, retained=kept,
                minimum=max(0, half-missing)/kept, maximum=min(half, kept)/kept,
                expected_intact_blocks=float(intact))


def public_example():
    # Invented quantities only. One block for each comparator.
    rows = []
    for i, op in enumerate(("<", "<=", ">", ">=")):
        rows.extend(block(str(i), str(i%2), op+" 100", Decimal(80), Decimal(120), Decimal(60)))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-key", type=Path)
    args = parser.parse_args()
    data = json.loads(args.private_key.read_bytes()) if args.private_key else public_example()
    result = audit(data)
    result["scope"] = "private arithmetic audit" if args.private_key else "synthetic illustration"
    result["loss"] = [loss(len(data), k) for k in (0, 1, len(data)//10, len(data)//4)]
    print(json.dumps(result, indent=2, allow_nan=False))
