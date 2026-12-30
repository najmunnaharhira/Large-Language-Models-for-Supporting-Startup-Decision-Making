"""Private chain of custody for the two independent evidence ZIPs."""
import hashlib
import json
from pathlib import Path

import held_out_workflow as w

RECEIPT = "private-evidence-receipt.json"


def state(study):
    annotation = study / "annotation"
    return {p.name: w.sha256(p) for p in (study/"freeze.json", study/"collection.csv",
                                          annotation/"private-rating-key.csv")}


def receipt(folder, prefix, inputs):
    packages = {r: w.sha256(folder / f"{prefix}-{r}-evidence.zip") for r in ("R1", "R2")}
    return json.dumps(dict(version=1, mode=prefix, inputs=inputs, packages=packages),
                      sort_keys=True, indent=2).encode("ascii") + b"\n"


def check(study, folder, expected, prefix):
    # Use an independently retained reference, never the adjacent checksum list.
    data = (folder/RECEIPT).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Unexpected evidence receipt digest")
    w.check_freeze(study)
    if receipt(folder, prefix, state(study)) != data:
        raise ValueError("Evidence archive or study mapping changed")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("expected")
    parser.add_argument("--practice", action="store_true")
    args = parser.parse_args()
    check(args.study, args.folder, args.expected, "PRACTICE" if args.practice else "STUDY")
    print("Evidence archives and mapping match the supplied reference.")
