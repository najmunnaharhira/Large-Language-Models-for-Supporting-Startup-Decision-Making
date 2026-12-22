"""Development-only diagnostic for decision-relevant conflicts. Never use these cases as held out."""

import argparse
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from secrets import SystemRandom
from tempfile import TemporaryDirectory

from collect_pilot import api
from workflow import PROMPT_INSTRUCTIONS
from held_out_workflow import publish_artifact, write_rows

MODELS = {
    "qwen2.5:0.5b": "a8b0c51577010a279d933d14c2a8ab4b268079d44c5c8830c0a93900f1827c67",
    "llama3:latest": "365c0bd3c000a25d28ddbf732fe1c6add414de7275464c4e4d1c3b5fcb5d8ad1",
}
OPTIONS = dict(seed=42, temperature=0, num_ctx=4096, num_predict=64)
PREFIX = PROMPT_INSTRUCTIONS["evidence-only"]
PROMPTS = {
    "grounded": PREFIX,
    "conditional": PREFIX + " Compute the result separately under each record, with its units and denominator. "
    "Apply the stated rule to each result. If both imply the same action, take it. "
    "If the actions differ, reconcile the records before acting. Do not average conflicting records.",
}
FORMAT = ('Return only JSON with integer x for the requested metric using E2, integer y using E3, '
          'and action as the single letter A, B or C. Cite the source IDs in a string named ids. '
          'Use no extra fields.')
VARIANTS = ("agree", "same_action", "switch")
CASES = {
    "renewal": (
        "A subscription startup must renew an outreach contract today. Compute the paid renewal percentage.\n"
        "E1. Renew at 60 percent or more. Otherwise cancel.\n"
        "E2. Billing shows 32 paid renewals among 50 eligible members.\n"
        "E3. The independent export for those same 50 members at the same cutoff shows {} paid renewals.\n"
        "E4. A=renew, B=cancel, C=reconcile before deciding. Both records have equal standing. "
        "Reconcile only when the choice depends on which record is right.",
        (32, 30, 28), (64, 60, 56), "AAC"),
    "freight": (
        "A startup must assign a freight booking. Compute total cost in dollars including packing.\n"
        "E1. Use express if the total is at most 500 dollars, otherwise use standard. Packing costs 80 dollars.\n"
        "E2. The signed quote lists freight alone at 450 dollars.\n"
        "E3. The carrier copy of the same signed quote lists freight alone at {} dollars.\n"
        "E4. A=reconcile before deciding, B=express, C=standard. Both records have equal standing. "
        "Reconcile only when the choice depends on which record is right.",
        (450, 430, 420), (530, 510, 500), "CCA"),
    "battery": (
        "A field robotics startup must choose a demo site. Compute battery minutes remaining after setup.\n"
        "E1. Setup consumes 15 minutes. Choose the remote site only if more than 45 minutes remain, "
        "otherwise choose the local site.\n"
        "E2. The test log shows 60 minutes of battery life before setup.\n"
        "E3. A second record of the identical test shows {} minutes before setup.\n"
        "E4. A=remote, B=reconcile before deciding, C=local. Neither record has priority. "
        "Reconcile only when the choice depends on which record is right.",
        (60, 57, 62), (45, 42, 47), "CCB"),
}


SCHEMA = {
    "type": "object",
    "properties": {"x": {"type": "integer"}, "y": {"type": "integer"},
                   "action": {"type": "string", "enum": ["A", "B", "C"]},
                   "ids": {"type": "string"}},
    "required": ["x", "y", "action", "ids"],
    "additionalProperties": False,
}


def jobs(balanced=False):
    for model, digest in MODELS.items():
        if balanced and model != "qwen2.5:0.5b":
            continue
        batch = []
        for case, (body, records, expected, actions) in CASES.items():
            if balanced and case == "freight":
                body = body.replace("B=express, C=standard", "B=standard, C=express")
                actions = actions.translate(str.maketrans("BC", "CB"))
            for index, variant in enumerate(VARIANTS):
                for arm, instruction in PROMPTS.items():
                    message = instruction + "\n" + FORMAT + "\n\n" + body.format(records[index])
                    payload = dict(model=model, options=OPTIONS, stream=False, format=SCHEMA if balanced else "json",
                                   messages=[dict(role="user", content=message)])
                    batch.append(dict(case=case, variant=variant, arm=arm, digest=digest,
                                      request=payload, target=[expected[0], expected[index], actions[index]]))
        random.Random(42).shuffle(batch)
        yield from batch


def run(folder, balanced=False):
    folder.mkdir(parents=True, exist_ok=True)
    version = api("version")
    for index, job in enumerate(jobs(balanced)):
        path = folder / f"request-{index:03}.json"
        if path.exists():
            prior = json.loads(path.read_text(encoding="utf-8"))
            if prior["job"] != job or prior["runtime"] != version:
                raise ValueError(f"Existing record differs at {path}")
            continue
        model = job["request"]["model"]
        if not any(m["name"] == model and m["digest"] == job["digest"] for m in api("tags")["models"]):
            raise ValueError(f"Unexpected snapshot for {model}")
        response = api("chat", job["request"])
        record = dict(job=job, runtime=version, response=response)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(record, indent=2), encoding="utf-8")
        temp.replace(path)
        print(index + 1, model, response.get("done_reason"), flush=True)


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return dict(pairs)


def score(content, target):
    try:
        answer = json.loads(content, object_pairs_hook=unique_fields)
    except ValueError:
        answer = {}
    if not isinstance(answer, dict):
        answer = {}
    numbers = [answer.get(k) for k in ("x", "y")]
    numeric = all(type(value) is int for value in numbers)
    correct_values = numeric and numbers == target[:2]
    action = answer.get("action")
    ids = answer.get("ids")
    exact_format = (set(answer) == {"x", "y", "action", "ids"} and numeric
                    and action in ("A", "B", "C") and isinstance(ids, str))
    citations = set(re.findall(r"\bE\d+\b", ids)) if isinstance(ids, str) else set()
    return dict(action_present=action in ("A", "B", "C"), numbers_present=numeric,
                reported_wrong_values=numeric and not correct_values,
                format_ok=exact_format, values_ok=correct_values, action_ok=action == target[2],
                values_and_action=correct_values and action == target[2],
                correct_action_wrong_or_absent_values=action == target[2] and not correct_values,
                unknown_id=bool(citations - {"E1", "E2", "E3", "E4"}),
                both_records_cited={"E2", "E3"} <= citations)


def summarize(folder, balanced=False):
    totals = defaultdict(Counter)
    families = defaultdict(list)
    versions = set()
    action_patterns = defaultdict(list)
    hashes = {}
    for index, job in enumerate(jobs(balanced)):
        path = folder / f"request-{index:03}.json"
        raw = path.read_bytes()
        record = json.loads(raw)
        response = record["response"]
        model = job["request"]["model"]
        if record["job"] != job or response["model"] != model or not response["done"]:
            raise ValueError(f"Request or response mismatch at {path}")
        versions.add(record["runtime"]["version"])
        hashes[path.name] = hashlib.sha256(raw).hexdigest()
        result = score(response["message"]["content"], job["target"])
        group = totals[model, job["arm"]]
        group.update(result)
        action_patterns[model, job["arm"], job["case"]].append(result["action_ok"])
        group["requests"] += 1
        group["length_limit"] += response["done_reason"] == "length"
        group["output_tokens"] += response["eval_count"]
        group[job["variant"] + "_action_ok"] += result["action_ok"]
        families[model, job["arm"], job["case"]].append(result["values_and_action"])
    if len(versions) != 1:
        raise ValueError("Mixed runtime versions")
    for (model, arm, case), results in families.items():
        totals[model, arm]["all_three_variants"] += all(results)
        totals[model, arm]["all_three_actions"] += all(action_patterns[model, arm, case])
    return dict(runtime=versions.pop(), models={m: MODELS[m] for m, _ in totals},
                groups=[dict(model=m, arm=a, **counts) for (m, a), counts in sorted(totals.items())],
                raw_sha256=hashes)


def prepare_review(folder, destination, balanced=False):
    """Sample all outputs in separate random orders without exposing the model or target."""
    summary = summarize(folder, balanced)
    requests = list(jobs(balanced))
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "review"
        key = []
        for rater in ("R1", "R2"):
            packet = stage / rater
            packet.mkdir(parents=True)
            labels = []
            for ordinal, i in enumerate(SystemRandom().sample(range(len(requests)), len(requests)), 1):
                name = f"request-{i:03}.json"
                raw = (folder / name).read_bytes()
                if hashlib.sha256(raw).hexdigest() != summary["raw_sha256"][name]:
                    raise ValueError(f"Record changed during masking: {name}")
                label = f"{rater}-{ordinal:03}"
                labels.append({"output_id": label})
                key.append({"output_id": label, "record": name, "sha256": summary["raw_sha256"][name]})
                case = requests[i]["request"]["messages"][0]["content"].split("\n\n", 1)[1]
                response = json.loads(raw)["response"]["message"]["content"]
                (packet / f"{label}.txt").write_text(case + "\n\nResponse\n" + response, encoding="utf-8")
            write_rows(packet / "checks.csv", ("output_id", "expected_x", "expected_y", "expected_action",
                       "interpreted_action", "values_correct", "citation_support", "reason"), labels)
            (packet / "START.md").write_text(
                "Independently apply the case rule. Compute x from E2 and y from E3. Record the "
                "expected action letter. Enter the actual unambiguous choice or unclear. "
                "Score both values correct as 1 or 0, including 0 for missing values. "
                "Classify citation support as complete, partial, absent or incorrect. "
                "Explain your judgment with the relevant evidence. Ignore style and length. "
                "Return your own CSV privately. These are development cases only.\n", encoding="utf-8")
        write_rows(stage / "private-key.csv", ("output_id", "record", "sha256"), key)
        publish_artifact(stage, destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--review", type=Path, help="Prepare two private independent review packets")
    mode.add_argument("--summary", action="store_true", help="Read existing records without generating")
    parser.add_argument("--balanced", action="store_true", help="Qwen format and label follow-up")
    args = parser.parse_args()
    if args.review:
        prepare_review(args.folder, args.review, args.balanced)
    elif args.summary:
        print(json.dumps(summarize(args.folder, args.balanced), indent=2))
    else:
        run(args.folder, args.balanced)
