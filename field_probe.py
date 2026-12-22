"""Development diagnostic for selecting the right number from competing fields."""

import argparse
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from conflict_probe import MODELS, OPTIONS, api, unique_fields
from extraction_probe import MODEL, SCHEMA, traceable

# The same two quantities appear under both word orders. Only the target in E3 varies.
# case, policy text, target field, distractor field, unit, E2, E3 variants, distractors
CASES = (
    ("returns", "Open an investigation when damaged returns exceed 8.",
     "damaged returns", "late returns", "items", 9, (9, 12, 8), (6, 13)),
    ("storage", "Buy more storage if free capacity is below 25 GB.",
     "free capacity", "occupied capacity", "GB", 30, (30, 25, 24), (20, 39)),
    ("payout", "Release the campaign if cleared funds are at least 400 dollars.",
     "cleared funds", "pending funds", "dollars", 390, (390, 370, 400), (450, 375)),
    ("dispatch", "Offer delivery if transit time is at most 4 days.",
     "transit time", "assembly time", "days", 4, (4, 2, 5), (7, 3)),
)
VARIANTS = ("agree", "same_action", "switch")
INSTRUCTIONS = {
    "direct": "Copy the two values for {field}. Use first for E2 and second for E3.",
    "named": "Find the exact label '{field}' separately in E2 and E3. Copy the integer immediately "
             "after that label's equals sign. Ignore the other field even if its units match. "
             "Use first for E2 and second for E3.",
}


def action(case, values):
    checks = {"returns": lambda x: x > 8, "storage": lambda x: x < 25,
              "payout": lambda x: x >= 400, "dispatch": lambda x: x <= 4}
    left, right = map(checks[case], values)
    if left != right:
        return "reconcile"
    return "act" if left else "hold"


def jobs():
    batch = []
    for case, rule, field, other, unit, first, variants, distractors in CASES:
        for variant, second in zip(VARIANTS, variants):
            for order in ("target_first", "target_last"):
                lines = [f"E1. {rule}"]
                for number, value, distractor in zip((2, 3), (first, second), distractors):
                    fields = [f"{field} = {value} {unit}", f"{other} = {distractor} {unit}"]
                    if order == "target_last":
                        fields.reverse()
                    lines.append(f"E{number}. " + ", ".join(fields) + ".")
                lines.append("E4. Both records cover the same period and have equal authority. "
                             "Reconcile only if the records imply different actions.")
                packet = "\n".join(lines)
                for arm, prompt in INSTRUCTIONS.items():
                    text = prompt.format(field=field) + " Return JSON only. Do no arithmetic.\n\n" + packet
                    request = dict(model=MODEL, options=OPTIONS, stream=False, format=SCHEMA,
                                   messages=[dict(role="user", content=text)])
                    batch.append(dict(case=case, variant=variant, order=order, arm=arm, field=field,
                                      expected=[first, second], packet=packet, request=request))
    random.Random(514).shuffle(batch)
    return batch


def field_match(packet, field, values):
    # Restricted to the diagnostic's explicit integer key-value syntax.
    units = {case[2]: case[4] for case in CASES}
    if field not in units or len(values) != 2 or any(type(v) is not int for v in values):
        return False
    for source, value in zip(("E2", "E3"), values):
        lines = [line[4:] for line in packet.splitlines() if line.startswith(source + ". ")]
        if len(lines) != 1:
            return False
        matches = [part.strip() for part in lines[0].split(",")
                   if part.strip().partition("=")[0].strip() == field]
        if len(matches) != 1:
            return False
        match = re.fullmatch(re.escape(field) + r"\s*=\s*(\d+)\s+" + re.escape(units[field]) + r"\.?", matches[0])
        if not match or int(match[1]) != value:
            return False
    return True


def read_values(content):
    try:
        result = json.loads(content, object_pairs_hook=unique_fields)
    except ValueError:
        return None
    if not isinstance(result, dict) or set(result) != {"first", "second"}:
        return None
    values = [result["first"], result["second"]]
    return values if all(type(v) is int for v in values) else None


def write_once(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(path)


def collect(folder):
    folder.mkdir(exist_ok=True, parents=True)
    version = api("version")
    plan = dict(runtime=version, model_digest=MODELS[MODEL], jobs=jobs())
    manifest = folder / "plan.json"
    if manifest.exists():
        if json.loads(manifest.read_bytes()) != plan:
            raise ValueError("Runtime or plan changed. Use a new folder.")
    else:
        write_once(manifest, plan)
    for index, job in enumerate(plan["jobs"]):
        path = folder / f"trial-{index:03}.json"
        if path.exists():
            if json.loads(path.read_bytes())["job"] != job:
                raise ValueError(f"Unexpected record at {path}")
            continue
        installed = {m["name"]: m["digest"] for m in api("tags")["models"]}
        if installed.get(MODEL) != MODELS[MODEL] or api("version") != version:
            raise ValueError("Model snapshot or runtime changed")
        response = api("chat", job["request"])
        write_once(path, dict(job=job, response=response))
        print(index + 1, response["done_reason"], flush=True)


def summarize(folder):
    manifest = json.loads((folder / "plan.json").read_bytes())
    if manifest["jobs"] != jobs() or manifest["model_digest"] != MODELS[MODEL]:
        raise ValueError("Plan or snapshot mismatch")
    if set(folder.glob("trial-*.json")) != {folder / f"trial-{i:03}.json" for i in range(len(manifest["jobs"]))}:
        raise ValueError("Missing or unexpected trial")
    totals = defaultdict(Counter)
    matched = defaultdict(dict)
    raw_hashes = {}
    predictions = []
    for index, job in enumerate(manifest["jobs"]):
        path = folder / f"trial-{index:03}.json"
        raw = path.read_bytes()
        record = json.loads(raw)
        response = record["response"]
        if record["job"] != job or response["done"] is not True or response["model"] != MODEL:
            raise ValueError(f"Wrong or incomplete record {path}")
        raw_hashes[path.name] = hashlib.sha256(raw).hexdigest()
        values = read_values(response["message"]["content"])
        predictions.append(values)
        exact = values == job["expected"]
        case, variant, order, arm = (job[k] for k in ("case", "variant", "order", "arm"))
        group = totals[arm]
        group["requests"] += 1
        group["valid"] += values is not None
        group["length_limit"] += response["done_reason"] == "length"
        group["exact"] += exact
        group[order + "_exact"] += exact
        group[variant + "_exact"] += exact
        correct_action = values is not None and action(case, values) == action(case, job["expected"])
        group["correct_action"] += correct_action
        group["correct_action_bad_inputs"] += correct_action and not exact
        matched[case, variant][arm, order] = exact
        for name, accepted in (
            ("literal", values is not None and traceable(job["packet"], *values)),
            ("field", values is not None and field_match(job["packet"], job["field"], values)),
        ):
            group[name + "_accepted"] += accepted
            group[name + "_wrong_accepted"] += accepted and not exact
            group[name + "_correct_rejected"] += not accepted and exact
    changes = Counter()
    for row in matched.values():
        for arm in INSTRUCTIONS:
            left, right = row[arm, "target_first"], row[arm, "target_last"]
            totals[arm]["both_orders_exact"] += left and right
            totals[arm]["one_order_only"] += left != right
        for order in ("target_first", "target_last"):
            direct, named = row["direct", order], row["named", order]
            changes["named_only"] += named and not direct
            changes["direct_only"] += direct and not named
            changes["both"] += direct and named
            changes["neither"] += not direct and not named
    return dict(model=MODEL, runtime=manifest["runtime"], digest=manifest["model_digest"],
                plan_sha256=hashlib.sha256((folder / "plan.json").read_bytes()).hexdigest(),
                by_prompt=dict(totals), paired_exact=changes, predictions_in_job_order=predictions,
                raw_sha256=raw_hashes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    if args.summary:
        print(json.dumps(summarize(args.folder), indent=2))
    else:
        collect(args.folder)
