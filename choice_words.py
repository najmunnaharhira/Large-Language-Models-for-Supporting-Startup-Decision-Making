"""Post-hoc development control using action words instead of arbitrary letters."""
import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from choice_rotation import CASES, VARIANTS, collect as run_plan


def jobs():
    batch = []
    for case, (template, records, _, answers) in CASES.items():
        for variant, record, answer in zip(VARIANTS, records, answers, strict=True):
            prefix, suffix = template.format(record).split("E4. ")
            choices, rule = suffix.split(". ", 1)
            actions = dict(option.split("=") for option in choices.split(", "))
            words = [v.split()[0] for v in actions.values()]
            for position in range(3):
                order = words[position:] + words[:position]
                text = (prefix + "E4. " + ", ".join(order) + ". " + rule +
                        "\nChoose the action. Reply with its single action word only.")
                batch.append(dict(case=case, variant=variant, order=position, choices=order,
                                  target=actions[answer].split()[0], text=text))
    random.Random(913).shuffle(batch)
    return batch


def score(records):
    total = Counter()
    cases = defaultdict(Counter)
    variants = defaultdict(Counter)
    groups = defaultdict(list)
    for job, result in zip(jobs(), records, strict=True):
        if result["finish"] not in ("eogToken", "stopGenerationTrigger", "maxTokens"):
            raise ValueError("Unexpected finish reason")
        word = result["text"].strip().lower()
        pick = word if word in job["choices"] else None
        for row in (total, cases[job["case"]], variants[job["variant"]]):
            row["total"] += 1
            row["valid"] += pick is not None
            row["correct"] += pick == job["target"]
            row["reconcile"] += pick == "reconcile"
            row["length_limit"] += result["finish"] == "maxTokens"
        groups[job["case"], job["order"]].append(pick)
    valid = [v for v in groups.values() if None not in v]
    return dict(total=total, cases=dict(cases), variants=dict(variants),
                complete_triples=len(valid), invariant_across_evidence=sum(len(set(v))==1 for v in valid))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("worker", type=Path)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    if args.summary:
        from choice_rotation import summarize
        print(json.dumps(summarize(args.folder, args.worker, jobs(), score), indent=2))
    else:
        run_plan(args.folder, args.worker, jobs())
