"""Screen private candidate packets for overlap with known development and public cases."""

import argparse
import json
import re
import unicodedata
from itertools import combinations
from pathlib import Path

from conflict_probe import CASES
from field_probe import jobs as field_jobs
from domain_review import inspect_bank
from held_out_workflow import read_bank
from workflow import DEMO, ROOT


def tokens(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = re.sub(r"\be\d+\b", " ", normalized)
    normalized = re.sub(r"\d+(?:[.,]\d+)*", " NUMBER ", normalized)
    return re.findall(r"\w+", normalized)


def shingles(text):
    words = tokens(text)
    width = min(len(words), 4)
    if not width:
        raise ValueError("Case lacks searchable text")
    return {tuple(words[i:i + width]) for i in range(len(words) - width + 1)}


def known_cases(extra):
    pack = ROOT / "research-pack"
    yield "demo", DEMO
    for source in sorted(pack.glob("pilot-*.md")):
        yield source.name, source.read_text(encoding="utf-8")
    public = read_bank(pack / "held-out-draft/run-list.csv")
    for packet, (_, _, body) in public.items():
        yield f"public/{packet}", body
    for name, (template, records, _, _) in CASES.items():
        yield f"diagnostic/{name}", template.format(records[0])
    # Numeric variants collapse to the same shingles. Keep both field orders.
    for job in field_jobs():
        if job["arm"] == "direct" and job["variant"] == "agree":
            yield f"field/{job['case']}/{job['order']}", job["packet"]
    for source in extra:
        yield str(source), source.read_text(encoding="utf-8-sig")


def screen(bank, extra=(), threshold=0.5):
    if not 0 < threshold <= 1:
        raise ValueError("Specify a threshold in (0, 1].")
    packets = inspect_bank(bank)
    prior = [(name, shingles(body)) for name, body in known_cases(extra)]
    candidates = {key: shingles(value[2]) for key, value in packets.items()}
    flags = []
    comparisons = 0

    def compare(packet, other, ref, kind):
        nonlocal comparisons
        comparisons += 1
        current = candidates[packet]
        overlap = len(current & ref) / min(len(current), len(ref))
        if overlap >= threshold:
            flags.append(dict(packet=packet, reference=other, scope=kind, overlap=round(overlap, 4)))

    for packet in candidates:
        for other, ref in prior:
            compare(packet, other, ref, "previous")
    for packet, other in combinations(candidates, 2):
        if packets[packet][0] != packets[other][0]:
            compare(packet, other, candidates[other], "cross_family")
    return dict(packet_count=len(packets), reference_count=len(prior), comparisons=comparisons,
                threshold=threshold, flags=flags)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank", type=Path)
    parser.add_argument("--reference", type=Path, action="append", default=[])
    parser.add_argument("--threshold", type=float, default=0.5)
    args = parser.parse_args()
    try:
        report = screen(args.bank, args.reference, args.threshold)
        print(json.dumps(report, indent=2))
        if report["flags"]:
            parser.exit(2)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Overlap check failed: {error}\n")
