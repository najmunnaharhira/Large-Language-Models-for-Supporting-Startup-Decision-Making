"""Audit paired decisions when only the applicable policy changes."""
import argparse
import json
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path

from audit_control_order import public_example
from crossed_controls import verify

STRATA = ("same_actions", "opposite_actions", "different_crossing")


def pairs(rows):
    """Reconstruct the independent threshold panel in matched order, without labels."""
    verify(rows)
    for row in rows:
        if not row["crossing"]:
            continue
        a, b = sorted(Fraction(row[k]) for k in ("first", "second"))
        d = min(a, b-a)/4
        for lower, upper, reverse, swap, op in product(
                (a-d, a+d), (b-d, b+d), range(2), range(2), ("<", ">")):
            records = (b, a) if reverse else (a, b)
            limits = (upper, lower) if swap else (lower, upper)
            yield records, limits, op


def targets(pair):
    records, limits, op = pair
    # No equality. Count how many ordered decisions change between policies.
    return tuple(tuple(int(x > t) if op == ">" else int(x < t)
                       for x in records) for t in limits)


def score(rows, responses):
    """Each pair takes two ordered binary vectors, each optionally missing."""
    counts = {name: Counter(pairs=0, missing=0, exact=0, both_exact=0,
                            crossing=0, both_crossings=0) for name in STRATA}
    for pair, answers in zip(pairs(rows), responses, strict=True):
        if not isinstance(answers, (tuple, list)) or len(answers) != 2:
            raise ValueError("Need both policy slots, including missing ones")
        left, right = targets(pair)
        changed = sum(x != y for x, y in zip(left, right))
        c = counts[("same_actions", "different_crossing", "opposite_actions")[changed]]
        c["pairs"] += 1
        hits = crossings = 0
        for answer, expected in zip(answers, (left, right)):
            if answer is None:
                c["missing"] += 1
                continue
            if (not isinstance(answer, (tuple, list)) or len(answer) != 2
                    or any(type(x) is not int or x not in (0, 1) for x in answer)):
                raise ValueError("Use two binary integers or None")
            hits += tuple(answer) == expected
            crossings += (answer[0] != answer[1]) == (expected[0] != expected[1])
        c["exact"] += hits
        c["both_exact"] += hits == 2
        c["crossing"] += crossings
        c["both_crossings"] += crossings == 2
    n = sum(c["pairs"] for c in counts.values())
    same, opposite, different = (counts[k]["pairs"] for k in STRATA)
    if not n or same != opposite or different != 2*same:
        raise ValueError("Unexpected policy overlap")
    return dict(strata=counts, presentations=2*n, informative_pairs=n-same,
                informative_both_exact=sum(counts[k]["both_exact"] for k in STRATA[1:]),
                blind_exact_bound=n+same, blind_crossing_bound=2*n-different)


def evaluate(rows):
    def answers(mode):
        for pair in pairs(rows):
            a, b = targets(pair)
            if mode == "first":
                yield a, a
            elif mode == "wrong":
                yield b, a
            else:
                yield a, b
    return {m: score(rows, answers(m)) for m in ("first", "wrong", "specified")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-key", type=Path)
    args = parser.parse_args()
    data = json.loads(args.private_key.read_bytes()) if args.private_key else public_example()
    print(json.dumps(evaluate(data), indent=2))
