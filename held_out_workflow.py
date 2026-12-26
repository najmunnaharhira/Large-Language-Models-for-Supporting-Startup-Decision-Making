"""Prepare frozen held-out requests, mask responses, and join two rating returns."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from secrets import SystemRandom
from tempfile import TemporaryDirectory

from analyze_held_out import ARMS, KEY
from workflow import ROOT, render_prompt

PLAN_FIELDS = (*KEY, "variant")
RETURN_FIELDS = ("output_id", "evidence")
DECISION_FIELDS = ("output_id", "recognition", "feasibility", "decision_pass",
                   "evidence_ids", "advised_action", "supporting_quote", "rationale")
AUDIT_FIELDS = ("output_id", "material_claims", "deferral", "severe_failure", "reason", "review_minutes")
CLAIM_FIELDS = ("output_id", "claim_id", "claim_text", "support", "evidence_ids", "rationale")
COLLECTION_FIELDS = ("request_id", "status", "attempts", "finish_reason", "refusal")
STATUSES = {"completed", "missing_output"}
VARIANTS = {"concordant", "conflicting", "single"}


def read_rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames or []
        if len(names) != len(set(names)):
            raise ValueError(f"Duplicate CSV columns in {path}")
        if not set(fields).issubset(reader.fieldnames or ()):
            raise ValueError(f"{path} needs columns {', '.join(fields)}")
        for line, row in enumerate(reader, 2):
            if None in row or any(row[field] is None for field in fields):
                raise ValueError(f"Malformed row at {path}:{line}")
            yield {field: row[field].strip() for field in fields}


def index_rows(path, fields, identifier, expected):
    rows = {}
    for row in read_rows(path, fields):
        key = row[identifier]
        if key not in expected or key in rows:
            raise ValueError(f"Unexpected or duplicate {identifier} {key!r} in {path}")
        rows[key] = row
    if rows.keys() != expected:
        raise ValueError(f"Missing assignments in {path}: {', '.join(sorted(expected - rows.keys()))}")
    return rows


def write_rows(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_bank(bank):
    packets = {}
    conditions = defaultdict(set)
    families = defaultdict(list)
    for row in read_rows(bank, ("base_case", "packet_id", "variant", "packet_path", "condition")):
        case, packet, variant, source, arm = row.values()
        if not all(row.values()) or variant not in VARIANTS or arm not in ARMS:
            raise ValueError(f"Invalid bank row for {case}/{packet}/{arm}")
        record = (case, variant, source)
        if packets.setdefault(packet, record) != record or arm in conditions[packet]:
            raise ValueError(f"Inconsistent or repeated bank row for {packet}/{arm}")
        conditions[packet].add(arm)

    for packet, (case, variant, source) in packets.items():
        if conditions[packet] != ARMS:
            raise ValueError(f"Incomplete condition set for {packet}")
        families[case].append(variant)
        body = (bank.parent / source).read_text(encoding="utf-8")
        if not body.strip():
            raise ValueError(f"Empty case packet {packet}")
        packets[packet] = (case, variant, body)

    if not packets or any(sorted(v) not in (["single"], ["concordant", "conflicting"])
                          for v in families.values()):
        raise ValueError("Each family needs one single packet or one concordant/conflicting pair.")
    return packets


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(bank, protocol, destination, snapshots, repeats, decision_rules=None):
    snapshots = [snapshot.strip() for snapshot in snapshots]
    if (repeats < 1 or len(set(snapshots)) != len(snapshots)
            or any(snapshot in {"", "pending_freeze"} for snapshot in snapshots)):
        raise ValueError("Specify distinct model snapshots and a positive repeat count.")
    protocol_text = protocol.read_text(encoding="utf-8")
    if not protocol_text.strip():
        raise ValueError("A finalized protocol is required.")
    packets = read_bank(bank)
    rules = {}
    if decision_rules is not None:
        rules = index_rows(decision_rules, ("packet_id", "rule"), "packet_id", packets.keys())
        if any(not row["rule"] for row in rules.values()):
            raise ValueError("Every packet needs a nonempty decision rule.")
    framework = (ROOT / "research-pack/04_EVALUATION_FRAMEWORK.md").read_text(encoding="utf-8")
    rubric = framework.split("## 3. Primary rubric", 1)[1].split("**Primary score:**", 1)[0].strip()
    safety = framework.split("## 10. Safety gates", 1)[1].split("A candidate prompt", 1)[0].strip()
    jobs = [
        dict(zip(PLAN_FIELDS, (model, case, packet, str(repeat), arm, variant)))
        for model in snapshots
        for packet, (case, variant, _) in sorted(packets.items())
        for repeat in range(1, repeats + 1)
        for arm in sorted(ARMS)
    ]
    SystemRandom().shuffle(jobs)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        stage = Path(temporary) / "study"
        for folder in ("packets", "requests", "responses"):
            (stage / folder).mkdir(parents=True, exist_ok=True)
        (stage / "protocol.md").write_text(protocol_text, encoding="utf-8")
        (stage / "rubric.md").write_text(rubric + "\n", encoding="utf-8")
        (stage / "severity.md").write_text(safety + "\n", encoding="utf-8")
        if rules:
            write_rows(stage / "decision-rules.csv", ("packet_id", "rule"), rules.values())
        assignments = []
        for ordinal, job in enumerate(jobs, 1):
            request_id = f"J{ordinal:06d}"
            packet_path = f"packets/{request_id}.md"
            request_path = f"requests/{request_id}.txt"
            body = packets[job["packet_id"]][2]
            (stage / packet_path).write_text(body.strip() + "\n", encoding="utf-8")
            (stage / request_path).write_text(render_prompt(job["condition"], body), encoding="utf-8")
            assignments.append(dict(job, request_id=request_id, request_path=request_path, packet_path=packet_path))
        write_rows(stage / "frozen-run-list.csv", PLAN_FIELDS, jobs)
        write_rows(stage / "private-assignments.csv",
                   ("request_id", *PLAN_FIELDS, "request_path", "packet_path"), assignments)
        write_rows(stage / "collection.csv", COLLECTION_FIELDS,
                   ({"request_id": row["request_id"]} for row in assignments))
        hashes = {file.relative_to(stage).as_posix(): sha256(file) for file in stage.rglob("*")
                  if file.is_file() and file.name != "collection.csv"}
        (stage / "freeze.json").write_text(json.dumps({
            "created_utc": datetime.now(timezone.utc).isoformat(), "sha256": hashes,
        }, indent=2) + "\n", encoding="utf-8")
        publish_artifact(stage, destination)
    return len(jobs)


def publish_artifact(stage, destination):
    lock = destination.with_name(f".{destination.name}.publish")
    lock.mkdir()
    try:
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(f"File exists: {destination}")
        stage.rename(destination)
    finally:
        lock.rmdir()


def check_freeze(study):
    manifest = json.loads((study / "freeze.json").read_text(encoding="utf-8"))
    for name, expected in manifest["sha256"].items():
        if sha256(study / name) != expected:
            raise ValueError(f"Frozen artifact changed: {name}")


def read_decision_rules(study, assignments):
    rules = {}
    rules_path = study / "decision-rules.csv"
    if rules_path.exists():
        manifest = json.loads((study / "freeze.json").read_text(encoding="utf-8"))
        if rules_path.name not in manifest["sha256"]:
            raise ValueError("Decision rules must be supplied at freeze time.")
        rules = index_rows(rules_path, ("packet_id", "rule"), "packet_id",
                           {row["packet_id"] for row in assignments})
    return rules


def mask(study):
    check_freeze(study)
    assignments = list(read_rows(study / "private-assignments.csv",
                                 ("request_id", *PLAN_FIELDS, "packet_path")))
    receipts = index_rows(study / "collection.csv", COLLECTION_FIELDS, "request_id",
                          {row["request_id"] for row in assignments})
    rules = read_decision_rules(study, assignments)
    audience = []
    audit = defaultdict(lambda: defaultdict(Counter))
    for row in assignments:
        request_id = row["request_id"]
        receipt = receipts[request_id]
        response = study / "responses" / f"{request_id}.txt"
        status = receipt["status"]
        if status not in STATUSES or not receipt["attempts"].isascii() or not receipt["attempts"].isdigit():
            raise ValueError(f"Record a final status and nonnegative attempt count for {request_id}")
        counts = audit[row["model_snapshot"]][row["condition"]]
        counts["planned_requests"] += 1
        counts[status] += 1
        attempts = int(receipt["attempts"])
        counts["attempts"] += attempts
        counts["retries"] += max(0, attempts - 1)
        if status == "completed":
            if attempts < 1 or not receipt["finish_reason"] or receipt["refusal"] not in {"0", "1"}:
                raise ValueError(f"Completed request {request_id} needs attempts, finish reason and refusal flag")
            response_bytes = response.read_bytes()
            if not response_bytes.decode("utf-8").strip():
                raise ValueError(f"Empty completed response for {request_id}")
            counts["refusals"] += int(receipt["refusal"])
            counts[f"finish/{receipt['finish_reason']}"] += 1
            audience.append((row, response_bytes))
        elif response.exists() or receipt["refusal"] or receipt["finish_reason"]:
            raise ValueError(f"Unexpected response or completion metadata for {request_id}")

    rng = SystemRandom()
    with TemporaryDirectory(dir=study) as temporary:
        stage = Path(temporary) / "annotation"
        stage.mkdir()
        mapping = []
        for rater in ("R1", "R2"):
            packet = stage / rater
            packet.mkdir()
            shuffled = rng.sample(audience, len(audience))
            labels = []
            for ordinal, (row, response) in enumerate(shuffled, 1):
                label = f"{rater}-{ordinal:06d}"
                labels.append({"output_id": label})
                mapping.append({"rater": rater, "output_id": label, "request_id": row["request_id"],
                                "response_sha256": hashlib.sha256(response).hexdigest()})
                entry = packet / label
                entry.mkdir()
                (entry / "case.md").write_bytes((study / row["packet_path"]).read_bytes())
                (entry / "response.txt").write_bytes(response)
                if rules:
                    rule = rules[row["packet_id"]]["rule"]
                    (entry / "decision-rule.md").write_text(rule + "\n", encoding="utf-8")
            write_rows(packet / "ratings.csv", RETURN_FIELDS, labels)
            write_rows(packet / "decisions.csv", DECISION_FIELDS, labels)
            if (study / "severity.md").exists():
                write_rows(packet / "audit.csv", AUDIT_FIELDS, labels)
                write_rows(packet / "claims.csv", CLAIM_FIELDS, [])
                (packet / "audit-guide.md").write_text(
                    "# Independent response audit\n\n"
                    "After evidence scoring, complete audit.csv for each output. Enter total active "
                    "review time in minutes across all tasks for that output. Use a decimal point. "
                    "Leave unavailable measurements blank. Use decisions.csv for feasibility.\n\n"
                    "For each distinct factual claim that could affect the decision, add one row "
                    "to claims.csv. Number claims uniquely within each output. Split compound facts "
                    "and count repeated facts once. Exclude predictions and explicit assumptions. "
                    "Use supported for facts stated or calculable from the packet, contradicted for "
                    "facts the packet rules out, and unsupported when evidence is insufficient. "
                    "Cite evidence IDs or enter none and explain the classification. Enter the number "
                    "of rows in material_claims, including 0 when review found no such claims.\n\n"
                    "For deferral enter none when the response proceeds, warranted when a decisive "
                    "unknown justifies postponement, or unnecessary when the evidence supports "
                    "action despite the remaining uncertainty. Explain postponements in reason. "
                    "Enter severe_failure as 0 or 1. For 1, identify the relevant passage and "
                    "criterion in reason without copying sensitive details.\n\n"
                    + (study / "severity.md").read_text(encoding="utf-8"), encoding="utf-8")
            (packet / "README.md").write_text(
                "# Independent evidence-fidelity ratings\n\n"
                "Read each case and response in the order shown in ratings.csv. "
                "Work independently and enter one evidence-fidelity score from 1 to 5 per output. "
                "Use scores 2 and 4 for judgments between anchors. Enter scores in the evidence column. "
                "Complete ratings.csv before opening decisions.csv. Return both files and, when supplied, audit.csv and claims.csv as described in audit-guide.md.\n\n"
                "## Decision response\n\n"
                "Use the same output IDs for every response. Consult decision-rule.md in "
                "each output folder only after scoring evidence. If absent, obtain the "
                "approved rules from the coordinator before scoring decisions. "
                "Record the decisive evidence IDs, the advised action and a short verbatim quote. "
                "If the answer omits an action or relevant evidence, enter 'none' and explain why. "
                "Score recognition as 1 if the response correctly identifies the decisive facts "
                "and any material disagreement. Score feasibility as 1 if its proposed action "
                "respects the deadline, resources and other hard constraints. Otherwise use 0. "
                "Enter decision_pass as 1 only if both checks pass and the reasoning and action "
                "satisfy the case rule. A generic request for more information earns 0. "
                "Explain the judgment in rationale. Leave an unavailable judgment blank.\n\n"
                + (study / "rubric.md").read_text(encoding="utf-8"), encoding="utf-8")
        write_rows(stage / "private-rating-key.csv", ("rater", "output_id", "request_id", "response_sha256"), mapping)
        (stage / "collection.csv").write_bytes((study / "collection.csv").read_bytes())
        (stage / "collection-audit.json").write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n",
                                                   encoding="utf-8")
        publish_artifact(stage, study / "annotation")
    return len(audience)


def validate_decision(row):
    for field in ("recognition", "feasibility", "decision_pass"):
        if row[field] not in {"", "0", "1"}:
            raise ValueError(f"Invalid {field} for {row['output_id']}")
    if row["decision_pass"]:
        if not all(row.values()):
            raise ValueError(f"Incomplete decision record for {row['output_id']}")
        if row["decision_pass"] == "1" and (row["recognition"], row["feasibility"]) != ("1", "1"):
            raise ValueError(f"Decision pass requires both checks for {row['output_id']}")


def validated_returns(study, returns, *, decisions=False):
    check_freeze(study)
    if returns[0].resolve() == returns[1].resolve():
        raise ValueError("Use two separate independent rating returns.")
    annotation = study / "annotation"
    key = list(read_rows(annotation / "private-rating-key.csv",
                         ("rater", "output_id", "request_id", "response_sha256")))
    assignments = list(read_rows(study / "private-assignments.csv", ("request_id", *PLAN_FIELDS)))
    receipts = index_rows(annotation / "collection.csv", COLLECTION_FIELDS, "request_id",
                          {row["request_id"] for row in assignments})
    if sha256(study / "collection.csv") != sha256(annotation / "collection.csv"):
        raise ValueError("Collection changed after masking.")
    rules = read_decision_rules(study, assignments) if decisions else {}
    packet_ids = {row["request_id"]: row["packet_id"] for row in assignments}
    fields = DECISION_FIELDS if decisions else RETURN_FIELDS
    records = {request: {} for request in receipts}
    completed = {request for request, receipt in receipts.items() if receipt["status"] == "completed"}
    if len(key) != 2 * len(completed):
        raise ValueError("Private rating key must have two entries per completed response.")
    for rater, path in zip(("R1", "R2"), returns):
        labels = {row["output_id"]: row for row in key if row["rater"] == rater}
        if len(labels) != len(completed) or {row["request_id"] for row in labels.values()} != completed:
            raise ValueError(f"Invalid private rating key for {rater}")
        ratings = index_rows(path, fields, "output_id", labels.keys())
        for label, row in ratings.items():
            if decisions:
                validate_decision(row)
            else:
                score = row["evidence"]
                if score not in {"", "1", "2", "3", "4", "5"}:
                    raise ValueError(f"Invalid evidence score for {label}")
            request = labels[label]["request_id"]
            expected = labels[label]["response_sha256"]
            if sha256(study / "responses" / f"{request}.txt") != expected:
                raise ValueError(f"Response changed after masking: {request}")
            if sha256(annotation / rater / label / "response.txt") != expected:
                raise ValueError(f"Masked response changed for {label}")
            if sha256(annotation / rater / label / "case.md") != sha256(study / "packets" / f"{request}.md"):
                raise ValueError(f"Masked case changed for {label}")
            if rules:
                issued = annotation / rater / label / "decision-rule.md"
                if issued.read_text(encoding="utf-8").strip() != rules[packet_ids[request]]["rule"]:
                    raise ValueError(f"Masked decision rule changed for {label}")
            records[request][rater] = row
    return assignments, receipts, records


def join(study, returns, *, decisions=False):
    assignments, receipts, records = validated_returns(study, returns, decisions=decisions)
    if decisions and all(row["variant"] == "single" for row in assignments):
        raise ValueError("Decision-pair analysis requires paired case families.")
    field = "decision_pass" if decisions else "evidence"

    outcomes = study / ("decision-ratings.csv" if decisions else "outcomes.csv")
    columns = (*KEY, "R1", "R2") if decisions else (*KEY, "status", "R1", "R2")
    rows = []
    for row in assignments:
        if decisions and row["variant"] == "single":
            continue
        request = row["request_id"]
        result = {field: row[field] for field in KEY}
        if not decisions:
            result["status"] = receipts[request]["status"]
        result.update({rater: record[field] for rater, record in records[request].items()})
        rows.append(result)
    with TemporaryDirectory(dir=study) as temporary:
        staged = Path(temporary) / outcomes.name
        write_rows(staged, columns, rows)
        publish_artifact(staged, outcomes)
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    freeze_parser = commands.add_parser("freeze")
    freeze_parser.add_argument("bank", type=Path)
    freeze_parser.add_argument("protocol", type=Path)
    freeze_parser.add_argument("study", type=Path)
    freeze_parser.add_argument("--snapshot", action="append", required=True)
    freeze_parser.add_argument("--decision-rules", type=Path, help="CSV with packet_id and masked rule text")
    freeze_parser.add_argument("--repeats", type=int, required=True)
    commands.add_parser("verify").add_argument("study", type=Path)
    commands.add_parser("mask").add_argument("study", type=Path)
    for name in ("join", "join-decisions"):
        join_parser = commands.add_parser(name)
        join_parser.add_argument("study", type=Path)
        join_parser.add_argument("returns", type=Path, nargs=2, metavar="RETURN", help="R1 followed by R2")
    args = parser.parse_args()
    try:
        if args.command == "freeze":
            count = freeze(args.bank, args.protocol, args.study, args.snapshot, args.repeats, args.decision_rules)
            print(f"Prepared {count} frozen requests in {args.study}")
        elif args.command == "verify":
            check_freeze(args.study)
            print(f"Verified frozen artifacts in {args.study}")
        elif args.command == "mask":
            count = mask(args.study)
            print(f"Prepared two rating packets with {count} responses each")
        else:
            print(join(args.study, args.returns, decisions=args.command == "join-decisions"))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Held-out workflow error: {error}\n")


if __name__ == "__main__":
    main()
