"""Development-only crossed letter and position diagnostic on public conflict cases."""
import argparse
import hashlib
import json
import random
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from conflict_probe import CASES, VARIANTS

LETTERS = "ABC"
MODEL_SHA256 = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"


def jobs():
    batch = []
    for case, (template, records, _, answers) in CASES.items():
        for variant, record, answer in zip(VARIANTS, records, answers, strict=True):
            prefix, suffix = template.format(record).split("E4. ")
            choices, rule = suffix.split(". ", 1)
            actions = dict(option.split("=") for option in choices.split(", "))
            assert "".join(actions) == LETTERS
            for position in range(3):
                order = LETTERS[position:] + LETTERS[:position]
                for label in range(3):
                    codes = LETTERS[label:] + LETTERS[:label]
                    mapping = {codes[i]: actions[key] for i, key in enumerate(order)}
                    options = ", ".join(k + "=" + v for k, v in mapping.items())
                    text = (prefix + "E4. " + options + ". " + rule +
                            "\nChoose the action. Reply with its letter only (A, B or C).")
                    batch.append(dict(case=case, variant=variant, order=position, labels=label,
                                      mapping=mapping, target=actions[answer], text=text))
    random.Random(913).shuffle(batch)
    return batch


def fingerprint(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()


def collect(folder, worker, plan=None):
    if plan is None:
        plan = jobs()
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / "plan.json"
    settings = dict(jobs=plan, worker_sha256=hashlib.sha256(worker.read_bytes()).hexdigest(),
                    model_sha256=MODEL_SHA256)
    if manifest.exists():
        if json.loads(manifest.read_bytes()) != settings:
            raise ValueError("Changed plan or worker")
    else:
        manifest.write_text(json.dumps(settings, indent=2), encoding="utf8")
    process = subprocess.Popen(["node", str(worker.resolve())], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, text=True, encoding="utf8")
    try:
        for i, job in enumerate(plan):
            path = folder / f"trial-{i:03d}.json"
            if path.exists():
                continue
            process.stdin.write(json.dumps(dict(id=i, text=job["text"])) + "\n")
            process.stdin.flush()
            record = json.loads(process.stdout.readline())
            if record["id"] != i or "error" in record:
                raise ValueError(record)
            record["job_hash"] = fingerprint(job)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(record, indent=2), encoding="utf8")
            tmp.replace(path)
            print(i + 1, record["finish"], flush=True)
    finally:
        process.stdin.close()
        process.wait()


def score(records):
    plan = jobs()
    if len(records) != len(plan):
        raise ValueError("Expected every planned trial")
    counts = Counter()
    by_group = defaultdict(Counter)
    rotations = defaultdict(list)
    by_packet = defaultdict(list)
    by_layout = defaultdict(list)
    for job, record in zip(plan, records, strict=True):
        output = record["text"].strip()
        end = record["finish"]
        if end not in ("eogToken", "stopGenerationTrigger", "maxTokens"):
            raise ValueError("Unexpected finish reason")
        letter = output if re.fullmatch("[ABC]", output) else None
        chosen = job["mapping"].get(letter)
        target = job["target"]
        correct = chosen == target
        codes = list(job["mapping"])
        target_letter = next(k for k, v in job["mapping"].items() if v == target)
        target_position = codes.index(target_letter) + 1
        counts["total"] += 1
        counts["valid"] += letter is not None
        counts["correct"] += correct
        counts["length_limit"] += end == "maxTokens"
        counts["chose_reconcile"] += chosen == "reconcile before deciding"
        if letter:
            counts["selected_" + letter] += 1
            counts["selected_position_" + str(codes.index(letter)+1)] += 1
        for key in ("case/" + job["case"], "variant/" + job["variant"],
                    "target_letter/" + target_letter, f"target_position/{target_position}"):
            by_group[key]["total"] += 1
            by_group[key]["correct"] += correct
            by_group[key]["reconcile"] += chosen == "reconcile before deciding"
        packet = job["case"], job["variant"]
        rotations["relabeled", packet, job["order"]].append(chosen)
        rotations["fixed_letter_order", packet, job["labels"]].append(chosen)
        # Rotating the actions and letters together preserves every action-letter mapping.
        mapping_key = tuple(sorted(job["mapping"].items()))
        rotations["moved_intact", packet, mapping_key].append(chosen)
        rotations["evidence_change", job["case"], (job["order"], job["labels"])].append(chosen)
        by_packet[packet].append(correct)
        by_layout[job["case"], job["order"], job["labels"]].append(correct)
    stability = {}
    for kind in ("relabeled", "moved_intact", "fixed_letter_order", "evidence_change"):
        groups = [vals for (name, _, _), vals in rotations.items() if name == kind]
        complete = [vals for vals in groups if None not in vals]
        stability[kind] = dict(triples=len(groups), valid_triples=len(complete),
                               same_action=sum(len(set(v)) == 1 for v in complete),
                               changed_action=sum(len(set(v)) > 1 for v in complete))
    return dict(counts=dict(counts), breakdown=dict(sorted(by_group.items())), stability=stability,
                all_nine_layouts_correct=sum(all(row) for row in by_packet.values()),
                all_three_variants_correct=sum(all(row) for row in by_layout.values()))


def summarize(folder, worker, plan=None, scorer=score):
    manifest = json.loads((folder/"plan.json").read_bytes())
    if plan is None:
        plan = jobs()
    if (manifest["jobs"] != plan or manifest["model_sha256"] != MODEL_SHA256 or
            manifest["worker_sha256"] != hashlib.sha256(worker.read_bytes()).hexdigest()):
        raise ValueError("Plan, model or worker changed")
    if len(list(folder.glob("trial-*.json"))) != len(plan):
        raise ValueError("Incomplete or unexpected batch")
    records = []
    for i, job in enumerate(plan):
        response = json.loads((folder/f"trial-{i:03d}.json").read_bytes())
        if response["id"] != i or response["job_hash"] != fingerprint(job) or "error" in response:
            raise ValueError(f"Unexpected record at {i}")
        records.append({k:response[k] for k in ("text", "finish")})
    return dict(model_sha256=MODEL_SHA256, plan_sha256=fingerprint(plan),
                results=scorer(records), responses_in_job_order=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("worker", type=Path)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    if args.summary:
        print(json.dumps(summarize(args.folder, args.worker), indent=2))
    else:
        collect(args.folder, args.worker)
