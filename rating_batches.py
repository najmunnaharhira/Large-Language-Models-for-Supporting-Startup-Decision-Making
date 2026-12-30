"""Proposed V3 rating order. Never use response content or ratings to set order."""
from collections import defaultdict
from secrets import SystemRandom

ARMS = ("baseline", "evidence-only", "structured")
PAIR = ("concordant", "conflicting")


def schedule(jobs, completed, rng=None):
    rng = rng or SystemRandom()
    if len(jobs) != 351 or len({j["model_snapshot"] for j in jobs}) != 1:
        raise ValueError("Expected one V3 snapshot and 351 jobs")
    available = set(completed)
    ids = {j["request_id"] for j in jobs}
    if len(ids) != 351 or "" in ids or not available <= ids:
        raise ValueError("Invalid request identifiers")
    packets, index = {}, {}
    families = defaultdict(set)
    for job in jobs:
        family, variant, arm = (job[k] for k in ("base_case", "variant", "condition"))
        packet = job["packet_id"]
        if (job["repeat"] != "1" or arm not in ARMS or not family or not packet
                or packets.setdefault(packet, (family, variant)) != (family, variant)
                or (family, variant, arm) in index):
            raise ValueError("Invalid assignment")
        families[family].add(variant)
        index[family, variant, arm] = job["request_id"]
    if len(packets) != 117 or len(families) != 78:
        raise ValueError("Unexpected bank dimensions")

    batches = [defaultdict(list) for _ in range(13)]
    for variants, offsets in ((PAIR, (0, 2, 4, 6, 8, 10)), (("single",), (0, 4, 8))):
        group = sorted(f for f, labels in families.items() if labels == set(variants))
        if len(group) != 39:
            raise ValueError("Expected 39 paired and 39 single families")
        rng.shuffle(group)
        order = rng.sample(list(variants), len(variants))
        for start in range(13):
            triple = group[3*start:3*start+3]
            arms = {v: rng.sample(list(ARMS), 3) for v in variants}
            for slot, offset in enumerate(offsets):
                variant = order[slot % len(order)]
                shift = slot // len(order)
                for i, family in enumerate(triple):
                    arm = arms[variant][(i + shift) % 3]
                    batches[(start+offset) % 13][variant, arm].append(index[family, variant, arm])

    result = []
    for cells in batches:
        for values in cells.values():
            rng.shuffle(values)
        batch = []
        for i in range(3):
            block = [values[i] for values in cells.values()]
            rng.shuffle(block)
            batch.extend(block)
        result.append(batch)
    flat = [x for batch in result for x in batch]
    if len(flat) != len(ids) or set(flat) != ids:
        raise ValueError("Incomplete schedule")
    # Remove missing outputs after scheduling. Never refill or collapse batches.
    return [[x for x in batch if x in available] for batch in result]


def masked_order(jobs, records, rater, rng=None):
    labels = {key: row[rater]["output_id"] for key, row in records.items() if rater in row}
    batches = schedule(jobs, labels, rng)
    return [(i, labels[key]) for i, batch in enumerate(batches, 1) for key in batch]
