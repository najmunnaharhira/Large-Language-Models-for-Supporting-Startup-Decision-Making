"""Exploratory extraction with explicit case-specific arithmetic and decision rules."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from conflict_probe import CASES, MODELS, OPTIONS, VARIANTS, api, jobs, unique_fields

MODEL = "qwen2.5:0.5b"
FIELDS = {
    "renewal": "paid renewal counts before conversion to percentages",
    "freight": "freight dollars before packing",
    "battery": "battery minutes before setup",
}
SCHEMA = {"type": "object", "properties": {"first": {"type": "integer"}, "second": {"type": "integer"}},
          "required": ["first", "second"], "additionalProperties": False}


def decide(case, a, b):
    if case == "renewal":
        x, y = a * 2, b * 2
        return [x, y, "C" if (x >= 60) != (y >= 60) else ("A" if x >= 60 else "B")]
    if case == "freight":
        x, y = a + 80, b + 80
        return [x, y, "A" if (x <= 500) != (y <= 500) else ("C" if x <= 500 else "B")]
    if case == "battery":
        x, y = a - 15, b - 15
        return [x, y, "B" if (x > 45) != (y > 45) else ("A" if x > 45 else "C")]
    raise ValueError(case)


def traceable(packet, first, second):
    """Check literal integer provenance before applying the programmed decision."""
    for source, value in (("E2", first), ("E3", second)):
        lines = [line for line in packet.splitlines() if line.startswith(source + ". ")]
        if len(lines) != 1:
            return False
        tokens = re.findall(r"(?<![\w.])-?[0-9]+(?!\w|\.\d)", lines[0][4:])
        if str(value) not in tokens:
            return False
    return True


def run(folder, offline):
    folder.mkdir(parents=True, exist_ok=True)
    counts = Counter(requests=0, valid=0, exact_extraction=0, action_ok=0, joint_ok=0,
                     traceable=0, traceable_joint_ok=0)
    runtime = None
    for job in jobs(balanced=True):
        if job["arm"] != "grounded":
            continue
        case, variant = job["case"], job["variant"]
        packet = job["request"]["messages"][0]["content"].split("\n\n")[1]
        message = (f"Copy the two {FIELDS[case]}. Use first for E2 and second for E3. "
                   "Return only the two raw integer values as JSON. Do no arithmetic.\n\n" + packet)
        request = dict(model=MODEL, options=OPTIONS, stream=False, format=SCHEMA,
                       messages=[dict(role="user", content=message)])
        path = folder / f"{case}-{variant}.json"
        if not path.exists() and not offline:
            versions = {m["name"]: m["digest"] for m in api("tags")["models"]}
            if versions.get(MODEL) != MODELS[MODEL]:
                raise ValueError("Snapshot mismatch")
            record = dict(request=request, digest=versions[MODEL], runtime=api("version"), response=api("chat", request))
            temp = path.with_suffix(".tmp")
            temp.write_text(json.dumps(record, indent=2), encoding="utf-8")
            temp.replace(path)
        record = json.loads(path.read_bytes())
        response = record["response"]
        if (record["request"] != request or record["digest"] != MODELS[MODEL]
                or response["model"] != MODEL or not response["done"]):
            raise ValueError(f"Record mismatch at {path}")
        if runtime is not None and record["runtime"] != runtime:
            raise ValueError("Mixed runtime versions")
        runtime = record["runtime"]
        counts["requests"] += 1
        try:
            values = json.loads(response["message"]["content"], object_pairs_hook=unique_fields)
        except ValueError:
            continue
        if not isinstance(values, dict) or set(values) != {"first", "second"}:
            continue
        if any(type(value) is not int for value in values.values()):
            continue
        counts["valid"] += 1
        a, b = values["first"], values["second"]
        prediction = decide(case, a, b)
        records = CASES[case][1]
        counts["exact_extraction"] += (a, b) == (records[0], records[VARIANTS.index(variant)])
        counts["action_ok"] += prediction[2] == job["target"][2]
        counts["joint_ok"] += prediction == job["target"]
        if traceable(packet, a, b):
            counts["traceable"] += 1
            counts["traceable_joint_ok"] += prediction == job["target"]
    return dict(model=MODEL, digest=MODELS[MODEL], runtime=runtime, counts=dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.folder, args.offline), indent=2))
