"""Development-only diagnostic using public cases and supplied intermediate results."""
import argparse
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import choice_rotation as runner
import choice_words

UNITS = {"renewal": "percent", "freight": "dollars", "battery": "minutes"}


def calculate(case, value):
    if case == "renewal":
        return value * 100 // 50
    if case == "freight":
        return value + 80
    if case == "battery":
        return value - 15
    raise ValueError(case)


def decide(case, metric):
    if case == "renewal":
        return "renew" if metric >= 60 else "cancel"
    if case == "freight":
        return "express" if metric <= 500 else "standard"
    if case == "battery":
        return "remote" if metric > 45 else "local"
    raise ValueError(case)


def resolve(left, right):
    return left if left == right else "reconcile"


def jobs():
    batch = []
    for original in choice_words.jobs():
        case = original["case"]
        variant = original["variant"]
        index = runner.VARIANTS.index(variant)
        _, raw, expected, _ = runner.CASES[case]
        x, y = (calculate(case, raw[i]) for i in (0, index))
        left, right = decide(case, x), decide(case, y)
        if [x, y] != [expected[0], expected[index]] or resolve(left, right) != original["target"]:
            raise ValueError("Reference mismatch")
        packet, question = original["text"].rsplit("\n", 1)
        if original["order"] == 0:
            text = packet.split("E4. ")[0] + (
                "Compute the requested metric separately under E2 and E3. "
                "Return only two integers in that order, separated by a comma. Omit units.")
            batch.append(dict(case=case, variant=variant, stage="calculation",
                              text=text, target=[x, y]))
        hint = f"\nVerified metrics in {UNITS[case]}: E2 = {x}, E3 = {y}."
        decisions = f"\nApplying E1 separately gives E2 = {left}, E3 = {right}."
        for stage, extra in (("metrics", hint), ("decisions", hint + decisions)):
            batch.append(dict(original, stage=stage, text=packet + extra + "\n" + question))
    random.Random(416).shuffle(batch)
    return batch


def parse_pair(text):
    match = re.fullmatch(r"([0-9]+)\s*,\s*([0-9]+)", text.strip())
    return [int(value) for value in match.groups()] if match else None


def score(records, reference):
    base_jobs = choice_words.jobs()
    if (reference["model_sha256"] != runner.MODEL_SHA256 or
            reference["plan_sha256"] != runner.fingerprint(base_jobs)):
        raise ValueError("Incompatible prior word run")
    prior = reference["responses_in_job_order"]
    if choice_words.score(prior) != reference["results"]:
        raise ValueError("Prior summary does not match responses")
    calculations = Counter()
    by_case = defaultdict(Counter)
    arms = defaultdict(Counter)
    paired = defaultdict(dict)
    groups = defaultdict(list)
    for job, record in zip(jobs() + [dict(j, stage="unassisted") for j in base_jobs],
                           list(records) + prior, strict=True):
        case, variant, stage = job["case"], job["variant"], job["stage"]
        if record["finish"] not in {"eogToken", "stopGenerationTrigger", "maxTokens"}:
            raise ValueError("Invalid stop reason")
        limited = record["finish"] == "maxTokens"
        if stage == "calculation":
            values = parse_pair(record["text"])
            exact = values == job["target"]
            chosen = resolve(*(decide(case, x) for x in values)) if values else None
            target = resolve(*(decide(case, x) for x in job["target"]))
            for stats in (calculations, by_case[case]):
                stats["planned"] += 1
                stats["valid"] += values is not None
                stats["exact_pair"] += exact
                stats["rule_correct"] += chosen == target
                stats["correct_action_wrong_numbers"] += chosen == target and not exact
                stats["length_limit"] += limited
                stats["exact_with_natural_stop"] += exact and not limited
                stats["valid_wrong_pair"] += values is not None and not exact
                stats["wrong_action_from_valid_pair"] += values is not None and chosen != target
            continue
        word = record["text"].strip().lower()
        valid = word in job["choices"]
        correct = word == job["target"]
        total = arms[stage]
        total["planned"] += 1
        total["valid"] += valid
        total["correct"] += correct
        total["length_limit"] += limited
        total[variant + "_correct"] += correct
        total["unnecessary_reconcile"] += word == "reconcile" and variant != "switch"
        total["missed_switch"] += word != "reconcile" and variant == "switch"
        paired[case, variant, job["order"]][stage] = correct
        groups[stage, case, job["order"]].append(correct)
    for (stage, _, _), rows in groups.items():
        if len(rows) != 3:
            raise ValueError("Incomplete variant triple")
        arms[stage]["triples_correct"] += all(rows)
    transitions = {}
    for before, after in (("unassisted", "metrics"), ("metrics", "decisions"),
                          ("unassisted", "decisions")):
        matrix = [[0, 0], [0, 0]]
        for values in paired.values():
            matrix[int(values[before])][int(values[after])] += 1
        transitions[before + "_to_" + after] = matrix
    return dict(calculation=calculations, calculation_by_case=dict(by_case),
                arms=dict(arms), transitions=transitions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("worker", type=Path)
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--reference", type=Path,
                        default=Path(__file__).parent / "research-pack/results/choice-words.json")
    args = parser.parse_args()
    if args.summary:
        reference = json.loads(args.reference.read_bytes())
        report = runner.summarize(args.folder, args.worker, jobs(), lambda x: score(x, reference))
        report["reference_sha256"] = runner.fingerprint(reference)
        print(json.dumps(report, indent=2))
    else:
        runner.collect(args.folder, args.worker, jobs())
