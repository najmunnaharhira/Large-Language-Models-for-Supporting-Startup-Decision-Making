"""Unissued policy selection diagnostic. Only aggregate counts leave the process."""
import argparse
import json
from collections import defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path

from audit_control_order import public_example
from crossed_controls import OPS, verify


def generate(rows):
    verify(rows)
    for row in rows:
        # One source per observation pair. The original limits are not used.
        if not row["crossing"]:
            continue
        a, b = map(Fraction, (row["first"], row["second"]))
        lo, hi = sorted((a, b))
        step = min(lo, hi - lo) / 4
        for reverse, upper, op in product((False, True), (False, True), ("<", ">")):
            x, y = (b, a) if reverse else (a, b)
            inside, outside = (hi-step, hi+step) if upper else (lo+step, lo-step)
            for swap, active in product(range(2), repeat=2):
                limits = (outside, inside) if swap else (inside, outside)
                yield dict(family=row["family"], x=x, y=y, op=op, limits=limits, active=active)


def decisions(cell, index):
    compare = OPS[cell["op"]]
    return tuple(int(compare(cell[k], cell["limits"][index])) for k in ("x", "y"))


def score(rows, answers):
    """Regenerate the full plan. Each answer is (selected slot, first, second) or None."""
    groups = defaultdict(dict)
    n = chosen = vectors = correct = joint = missing = 0
    for c, answer in zip(generate(rows), answers, strict=True):
        x, y = c["x"], c["y"]
        limits, active = c["limits"], c["active"]
        inside = [min(x, y) < t < max(x, y) for t in limits]
        if sum(inside) != 1 or min(limits) <= 0 or set(limits) & {x, y}:
            raise ValueError("Invalid threshold placement")
        expected = decisions(c, active)
        if (expected[0] ^ expected[1]) != inside[active]:
            raise ValueError("Inconsistent crossing key")
        n += 1
        hit = full = False
        if answer is None:
            missing += 1
        else:
            if (not isinstance(answer, (list, tuple)) or len(answer) != 3
                    or any(type(z) is not int or z not in (0, 1) for z in answer)):
                raise ValueError("Expected three binary integers or None")
            slot, first, second = answer
            chosen += slot == active
            exact = (first, second) == expected
            vectors += exact
            hit = (first ^ second) == inside[active]
            correct += hit
            full = exact and slot == active
            joint += full
        block = groups[c["family"], x, y, c["op"], tuple(sorted(limits))]
        key = (limits, active)
        if key in block:
            raise ValueError("Repeated cell")
        block[key] = hit, full
    if not groups or any(len(g) != 4 for g in groups.values()):
        raise ValueError("Expected complete four-cell blocks")
    pairs = sum(all(g[limits, i][0] for i in range(2))
                for g in groups.values() for limits, active in g if active == 0)
    matched = {(f, x, y, limits) for f, x, y, op, limits in groups}
    both_ops = sum(all(v[1] for op in ("<", ">")
                       for v in groups[f, x, y, op, limits].values())
                   for f, x, y, limits in matched)
    if len(matched)*2 != len(groups):
        raise ValueError("Unmatched comparator")
    return dict(operator_pairs=len(matched), both_blocks=both_ops, planned=n, missing=missing, selected=chosen, exact_vectors=vectors,
                crossing=correct, joint=joint, pairs=2*len(groups), both_crossings=pairs,
                blocks=len(groups), full_blocks=sum(all(v[1] for v in g.values())
                                                    for g in groups.values()))


def evaluate(rows):
    def predict(method):
        for c in generate(rows):
            active = c["active"]
            if method == "first_policy":
                yield (0, *decisions(c, 0))
            elif method == "slot_as_crossing":
                yield (active, 0, active)
            elif method == "always_greater":
                yield (active, *decisions(dict(c, op=">"), active))
            else:
                yield (active, *decisions(c, active))
    return {name: score(rows, predict(name)) for name in
            ("first_policy", "slot_as_crossing", "always_greater", "policy")}


def independent(rows):
    """Move each threshold separately. Hold the other policy and both records fixed."""
    verify(rows)
    total = inverted_hits = relevant_pairs = irrelevant_pairs = fixed_hits = 0
    for row in rows:
        if not row["crossing"]:
            continue
        a, b = map(Fraction, (row["first"], row["second"]))
        lo, hi = sorted((a, b))
        d = min(lo, hi-lo)/4
        for rev, swap, active, op in product(range(2), range(2), range(2), ("<", ">")):
            x, y = (b, a) if rev else (a, b)
            table = {}
            for lower, upper in product(range(2), repeat=2):
                limits = (lo+d if lower else lo-d, hi-d if upper else hi+d)
                if swap:
                    limits = limits[::-1]
                c = dict(x=x, y=y, limits=limits, op=op)
                chosen, other = decisions(c, active), decisions(c, 1-active)
                truth = chosen[0] ^ chosen[1]
                inverted = 1 - (other[0] ^ other[1])
                table[truth, other[0] ^ other[1]] = (chosen, limits)
                inverted_hits += inverted == truth
                fixed_hits += decisions(c, 0) == chosen
                total += 1
            if len(table) != 4:
                raise ValueError("Missing policy combination")
            for i in range(2):
                u, v = table[0, i], table[1, i]
                if u[1][1-active] != v[1][1-active] or sum(a != b for a, b in zip(u[0], v[0])) != 1:
                    raise ValueError("Relevant change must flip one action")
                relevant_pairs += 1
                u, v = table[i, 0], table[i, 1]
                if u[1][active] != v[1][active] or u[0] != v[0]:
                    raise ValueError("Irrelevant change must preserve both actions")
                irrelevant_pairs += 1
    return dict(planned=total, negate_other=inverted_hits, first_policy_vectors=fixed_hits,
                relevant_pairs=relevant_pairs, irrelevant_pairs=irrelevant_pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-key", type=Path)
    args = parser.parse_args()
    data = json.loads(args.private_key.read_bytes()) if args.private_key else public_example()
    print(json.dumps(dict(evaluate(data), independent=independent(data)), indent=2))
