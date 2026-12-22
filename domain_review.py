"""Prepare a blinded domain review and check returned forms against the issued cases."""

import argparse
import json
import re
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from secrets import SystemRandom
from tempfile import TemporaryDirectory

from held_out_workflow import index_rows, publish_artifact, read_bank, write_rows

ID_FIELDS = ("review_id", "packet_sha256")
FIELDS = (*ID_FIELDS, "decisive_evidence", "calculation", "constraints", "unknowns",
          "acceptable_actions", "unacceptable_claims", "success_rule", "disposition", "reason")
ITEM = re.compile(r"(?m)^\s*(?:[-*] )?(E[1-4])[.:)]\s*([^\n]+)$")


def inspect_bank(bank):
    packets = read_bank(bank)
    pairs = defaultdict(dict)
    fingerprints = set()
    for packet, (family, variant, body) in packets.items():
        items = ITEM.findall(body)
        if [key for key, _ in items] != ["E1", "E2", "E3", "E4"]:
            raise ValueError(f"Expected four ordered evidence items in {packet}")
        normalized = " ".join(body.split())
        if normalized in fingerprints:
            raise ValueError(f"Repeated packet text in {packet}")
        fingerprints.add(normalized)
        if variant != "single":
            pairs[family][variant] = ITEM.sub(
                lambda m: "E3" if m[1] == "E3" else m[0], body
            ).strip()
    for family, variants in pairs.items():
        if variants["concordant"] != variants["conflicting"]:
            raise ValueError(f"Changes outside E3 in {family}")
    return packets


def prepare(bank, destination):
    packets = inspect_bank(bank)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "review"
        reviewer = stage / "reviewer"
        reviewer.mkdir(parents=True)
        mapping = []
        order = SystemRandom().sample(list(packets), len(packets))
        for index, packet in enumerate(order, 1):
            family, variant, body = packets[packet]
            review_id = f"V{index:04d}"
            data = (body.strip() + "\n").encode("utf-8")
            (reviewer / f"{review_id}.md").write_bytes(data)
            mapping.append(dict(review_id=review_id, packet_sha256=sha256(data).hexdigest(),
                                packet_id=packet, base_case=family, variant=variant))
        write_rows(stage / "private-map.csv", (*ID_FIELDS, "packet_id", "base_case", "variant"), mapping)
        write_rows(reviewer / "review.csv", FIELDS, ({k: row[k] for k in ID_FIELDS} for row in mapping))
        (reviewer / "START.md").write_text(
            "# Independent case review\n\nSolve each case before discussing it with anyone. "
            "Keep the first two columns intact. Identify decisive evidence IDs and show calculations, "
            "constraints, uncertainties, reasonable alternatives, unsupported conclusions and a "
            "case-specific success rule. Enter N/A with an explanation for inapplicable items. "
            "Choose accept, revise or retire and explain the disposition. "
            "Return review.csv privately. Record your role, date and confirmation separately.\n",
            encoding="utf-8")
        publish_artifact(stage, destination)
    return {"issued_packets": len(packets), "families": len({v[0] for v in packets.values()})}


def check(bank, directory, returned):
    packets = inspect_bank(bank)
    key = index_rows(directory / "private-map.csv", (*ID_FIELDS, "packet_id", "base_case", "variant"),
                     "packet_id", packets.keys())
    expected = {f"V{i:04d}" for i in range(1, len(packets) + 1)}
    if {row["review_id"] for row in key.values()} != expected:
        raise ValueError("Review assignments are incomplete or duplicated")
    reviews = index_rows(returned, FIELDS, "review_id", expected)
    counts = Counter()
    pending = []
    for packet, (family, variant, body) in packets.items():
        issued = key[packet]
        label = issued["review_id"]
        row = reviews[label]
        data = (body.strip() + "\n").encode("utf-8")
        digest = sha256(data).hexdigest()
        if (issued["base_case"] != family or issued["variant"] != variant
                or digest != issued["packet_sha256"] or digest != row["packet_sha256"]
                or (directory / "reviewer" / f"{label}.md").read_bytes() != data):
            raise ValueError(f"Case version or mapping changed for {label}")
        status = row["disposition"].lower()
        if status not in {"", "accept", "revise", "retire"}:
            raise ValueError(f"Invalid disposition for {label}")
        if not all(row.values()):
            status = "incomplete"
        counts[status] += 1
        if status != "accept":
            pending.append(label)
    return {"form_counts": dict(counts), "needs_attention": sorted(pending),
            "scope": "File consistency only. Confirm reviewer provenance and paired-case reasoning separately."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "check"):
        command = commands.add_parser(name)
        command.add_argument("bank", type=Path)
        command.add_argument("directory", type=Path)
        if name == "check":
            command.add_argument("returned", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            result = prepare(args.bank, args.directory)
        else:
            result = check(args.bank, args.directory, args.returned)
        print(json.dumps(result, indent=2))
        if result.get("needs_attention"):
            parser.exit(2)
    except (ValueError, OSError) as error:
        parser.exit(1, f"Domain review error: {error}\n")
