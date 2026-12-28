"""Check independent review and subsequent paired evidence records privately."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from domain_review import ITEM, check, inspect_bank
from held_out_workflow import index_rows

SOURCE = ("base_case", "concordant", "conflicting", "E2", "E3_agree", "E3_disagree")
CHECKS = ("same_observation", "constraints_fixed", "action_changes")
FIELDS = SOURCE + CHECKS + ("rationale", "disposition", "confirmation_ref")


def sources(bank, issued):
    packets = inspect_bank(bank)
    key = index_rows(issued / "private-map.csv", ("packet_id", "review_id"),
                     "packet_id", packets.keys())
    groups = defaultdict(dict)
    for packet, (family, variant, text) in packets.items():
        if variant != "single":
            groups[family][variant] = (key[packet]["review_id"], dict(ITEM.findall(text)))
    result = {}
    for family, variants in groups.items():
        left, a = variants["concordant"]
        right, b = variants["conflicting"]
        if " ".join(a["E3"].split()).casefold() == " ".join(b["E3"].split()).casefold():
            raise ValueError("Pair has no distinct E3 evidence")
        result[family] = dict(zip(SOURCE, (family, left, right, a["E2"], a["E3"], b["E3"])))
    return result


def audit(bank, issued, returned, pairs, *, design=(117, 39)):
    review = check(bank, issued, returned)
    original = sources(bank, issued)
    n = sum(review["form_counts"].values())
    if (n, len(original)) != design:
        raise ValueError("Unexpected packet or pair count")
    rows = index_rows(pairs, FIELDS, "base_case", original.keys())
    unresolved = 0
    for family, row in rows.items():
        if any(row[k] != v for k, v in original[family].items()):
            raise ValueError("Pair mapping or evidence differs from the reviewed bank")
        confirmed = all(row[k].casefold() == "yes" for k in CHECKS)
        documented = all(row[k].casefold() not in {"", "pending", "draft", "tbd", "n/a", "none", "-"}
                         for k in ("rationale", "confirmation_ref"))
        if not (confirmed and documented and row["disposition"].casefold() == "accept"):
            unresolved += 1
    return dict(packets=n, pairs=len(rows), dispositions=review["form_counts"],
                unresolved_pairs=unresolved,
                scope="File consistency only. Confirm timing, content and authority independently.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bank", "issued", "returned", "pairs"):
        parser.add_argument(name, type=Path)
    result = audit(**vars(parser.parse_args()))
    print(json.dumps(result, indent=2))
    if result["unresolved_pairs"] or result["dispositions"] != {"accept": result["packets"]}:
        raise SystemExit(1)
