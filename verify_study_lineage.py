"""Read-only reconciliation for the one-retry local collector and masked returns."""
import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from analyze_held_out import read_index, validate_families
import held_out_workflow as w
from workflow import render_prompt


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load_json(path):
    def unique(items):
        result = dict(items)
        require(len(items) == len(result), "Duplicate JSON field")
        return result
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def check_plan(study, expected_hash):
    freeze = study/"freeze.json"
    require(w.sha256(freeze) == expected_hash.lower(), "Unexpected freeze digest")
    plan = read_index(study/"frozen-run-list.csv", ("variant",))
    validate_families(plan)
    jobs = list(w.read_rows(study/"private-assignments.csv",
                            ("request_id", *w.PLAN_FIELDS, "packet_path", "request_path")))
    require(len(plan) == len(jobs), "Plan and assignment counts differ")
    required = {"private-assignments.csv", "frozen-run-list.csv", "severity.md", "rubric.md", "protocol.md"}
    if (study/"decision-rules.csv").exists():
        required.add("decision-rules.csv")
    for i in range(1, len(jobs)+1):
        required.update((f"packets/J{i:06d}.md", f"requests/J{i:06d}.txt"))
    require(set(load_json(freeze)["sha256"]) == required, "Unexpected frozen file inventory")
    w.check_freeze(study)
    packets = {}
    repeats = defaultdict(set)
    for i, (job, key) in enumerate(zip(jobs, plan, strict=True), 1):
        ident = f"J{i:06d}"
        require(job["request_id"] == ident and job["packet_path"] == f"packets/{ident}.md"
                and job["request_path"] == f"requests/{ident}.txt", "Unexpected request paths or order")
        require(key == tuple(job[k] for k in w.KEY) and plan[key]["variant"] == job["variant"],
                "Assignment differs from the planned row")
        model, family, packet, repeat, arm = key
        require(model != "pending_freeze" and repeat.isascii() and repeat.isdigit(),
                "Unresolved model or repeat")
        repeats[model, family, packet, arm].add(repeat)
        body = (study/job["packet_path"]).read_text(encoding="utf8")
        require(packets.setdefault(packet, (family, job["variant"], body)) == (family, job["variant"], body),
                "Packet changed between conditions")
        text = (study/job["request_path"]).read_text(encoding="utf8")
        require(text == render_prompt(arm, body), "Prompt differs from the registered template")
    models = {key[0] for key in plan}
    repeat_ids = {key[3] for key in plan}
    require(repeat_ids == {str(i+1) for i in range(len(repeat_ids))}, "Repeat numbering gap")
    require(len(repeats) == len(models)*len(packets)*len(w.ARMS)
            and all(v == repeat_ids for v in repeats.values()), "Unbalanced registered grid")
    return jobs


def check_collection(study, jobs):
    ids = {job["request_id"] for job in jobs}
    receipts = w.index_rows(study/"collection.csv", w.COLLECTION_FIELDS, "request_id", ids)
    expected_logs, expected_text = set(), set()
    totals = defaultdict(lambda: defaultdict(Counter))
    for job in jobs:
        ident = job["request_id"]
        receipt = receipts[ident]
        counts = totals[job["model_snapshot"]][job["condition"]]
        require(receipt["attempts"] in {"1", "2"}, "Outside the one-retry policy")
        attempts = int(receipt["attempts"])
        prompt = (study/job["request_path"]).read_text(encoding="utf8")
        digest = hashlib.sha256(prompt.encode("utf8")).hexdigest()
        counts["planned"] += 1
        counts["retries"] += attempts - 1
        for number in range(1, attempts+1):
            filename = f"{ident}-{number}.json"
            expected_logs.add(filename)
            log = load_json(study/"attempts"/filename)
            require(log["id"] == ident and type(log["attempt"]) is int and log["attempt"] == number
                    and log["prompt_sha256"] == digest, "Attempt identity or prompt mismatch")
            duration = log["duration_ms"]
            require(type(duration) in (int,float) and math.isfinite(duration) and duration >= 0,
                    "Invalid attempt duration")
            require(datetime.fromisoformat(log["started"]).tzinfo is not None, "Timestamp missing timezone")
            counts["duration_ms_all_attempts"] += duration
            text = log.get("text", "")
            require(isinstance(text, str), "Invalid response text")
            success = bool(text.strip()) and not log.get("error")
            require(not (success and number < attempts), "A completed output was retried")
        if success:
            require(receipt["status"] == "completed" and receipt["refusal"] in {"0", "1"}
                    and receipt["finish_reason"] == log["finish"]
                    and log["finish"] in {"eogToken", "stopGenerationTrigger", "maxTokens"},
                    "Completion metadata mismatch")
            expected_text.add(ident + ".txt")
            require((study/"responses"/(ident+".txt")).read_bytes() == text.encode("utf8"),
                    "Saved response differs from final attempt")
            for field in ("usedInputTokens","usedOutputTokens"):
                value = log["tokens"][field]
                require(type(value) is int and value > 0, "Invalid completion token count")
                counts[field] += value
            counts["completed"] += 1
            counts["refusals"] += int(receipt["refusal"])
            counts["at_limit"] += log["finish"] == "maxTokens"
        else:
            require(attempts == 2 and receipt["status"] == "missing_output"
                    and not receipt["refusal"] and not receipt["finish_reason"],
                    "Unresolved or incorrectly recorded technical failure")
            counts["missing"] += 1
    for directory, expected in (("attempts", expected_logs), ("responses", expected_text)):
        require({p.name for p in (study/directory).iterdir()} == expected,
                f"Missing, pending or extra files in {directory}")
    return {model: dict(arms) for model, arms in totals.items()}


def check_join(study, returns, decisions=False):
    jobs, receipts, records = w.validated_returns(study, returns, decisions=decisions)
    fields = ("R1", "R2") if decisions else ("status","R1","R2")
    rows = read_index(study/("decision-ratings.csv" if decisions else "outcomes.csv"), fields)
    field = "decision_pass" if decisions else "evidence"
    for job in jobs:
        if decisions and job["variant"] == "single":
            continue
        ident = job["request_id"]
        key = tuple(job[k] for k in w.KEY)
        require(key in rows, "Missing joined row")
        row = rows.pop(key)
        if not decisions:
            require(row["status"] == receipts[ident]["status"], "Changed joined status")
        for rater in ("R1","R2"):
            source = records[ident].get(rater, {}).get(field, "")
            require(row[rater].strip() == source, "Joined score differs from original return")
    require(not rows, "Unregistered joined rows")


def verify(study, freeze_hash, ratings=None, decisions=None):
    jobs = check_plan(study, freeze_hash)
    totals = check_collection(study, jobs)
    if decisions and not ratings:
        raise ValueError("Initial returns required for decision checks")
    if ratings:
        check_join(study, ratings)
        if (study/"decision-ratings.csv").exists() and not decisions:
            raise ValueError("Include both decision returns for the existing decision table")
    if decisions:
        check_join(study, decisions, decisions=True)
    return dict(collection=totals, initial_join_checked=bool(ratings),
                decision_join_checked=bool(decisions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--ratings", nargs=2, type=Path)
    parser.add_argument("--decisions", nargs=2, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.study, args.freeze_sha256, args.ratings, args.decisions),
                         indent=2, allow_nan=False))
    except (ValueError, KeyError, OSError, TypeError) as error:
        parser.exit(1, f"Study verification failed: {error}\n")
