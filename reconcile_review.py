"""Reconcile the private V3 review archive with the exact study sent for sign-off."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import held_out_workflow as w
from check_pair_review import audit
from compare_qwen_probes import verify as check_probes
from domain_review import FIELDS
from derive_qwen_control import CANDIDATE
from verify_study_lineage import check_plan, load_json, require


def fingerprint(files):
    # Logical names keep the record portable across private archive locations.
    hashes = {name: w.sha256(path) for name, path in files.items()}
    data = json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def review_inputs(root, design=(117, 39)):
    bank, issued = root/"run-list.csv", root/"issued"
    packets = w.read_bank(bank)
    families = {case for case, _, _ in packets.values()}
    types = root/"decision-types.csv"
    mapping = w.index_rows(types, ("base_case", "decision_type"), "base_case", families)
    labels = Counter(row["decision_type"].casefold() for row in mapping.values())
    require("" not in labels and set(labels.values()) == {3}
            and len(families) == design[0] - design[1], "Unexpected decision type allocation")
    files = {"bank": bank, "map": issued/"private-map.csv", "types": types,
             "instructions": issued/"reviewer/START.md", "blank": issued/"reviewer/review.csv"}
    review = audit(bank, issued, files["blank"], root/"coordinator-pair-check.csv", design=design)
    require(review["dispositions"] == {"incomplete": design[0]}, "Expected blank issued form")
    with files["blank"].open(encoding="utf-8-sig", newline="") as stream:
        require(next(csv.reader(stream), []) == list(FIELDS), "Unexpected issued form columns")
    for row in w.read_rows(files["blank"], FIELDS):
        require(not any(row[k] for k in FIELDS[2:]), "Issued form contains proposed answers")
        label = row["review_id"]
        files[label] = issued/"reviewer"/(label + ".md")
    expected = {path.name for path in files.values() if path.parent == issued/"reviewer"}
    require({p.name for p in (issued/"reviewer").iterdir()} == expected,
            "Unexpected files in reviewer directory")
    return packets, files


def check_prompts(paths, before, after):
    texts = [path.read_text(encoding="utf8") for path in paths]
    hashes = sorted(hashlib.sha256(t.encode()).hexdigest() for t in texts)
    require(len(set(hashes)) == len(paths), "Repeated prompts")
    actual = hashlib.sha256("\n".join(hashes).encode()).hexdigest()
    require(before["promptSet"] == after["promptSet"] == actual,
            "Tokenizer preview differs from frozen requests")


def reconcile(root, study, archive, design=(117, 39)):
    packets, files = review_inputs(root, design)
    files.update({name: archive/name for name in (
        "domain-return.csv", "pair-review.csv", "decision-rules.csv", "protocol.md",
        "rubric.md", "severity.md", "original.bound.probe.json", "corrected.bound.probe.json")})
    report = audit(root/"run-list.csv", root/"issued", files["domain-return.csv"],
                   files["pair-review.csv"], design=design)
    require(report["dispositions"] == {"accept": design[0]} and not report["unresolved_pairs"],
            "Outstanding individual or paired review")
    for row in w.read_rows(files["domain-return.csv"], FIELDS):
        require(all(row[k].casefold() not in {"pending", "tbd", "draft", "-", "n/a"}
                    for k in FIELDS[2:]), "Review contains unresolved placeholders")
    files["freeze"] = study/"freeze.json"
    jobs = check_plan(study, w.sha256(files["freeze"]))
    require({job["packet_id"] for job in jobs} == packets.keys(), "Different packet inventory")
    for job in jobs:
        family, variant, text = packets[job["packet_id"]]
        require((family, variant) == (job["base_case"], job["variant"]),
                "Reviewed family or variant changed")
        require(job["repeat"] == "1" and job["model_snapshot"] == CANDIDATE,
                "Unexpected repeat or snapshot")
        actual = (study/job["packet_path"]).read_text(encoding="utf-8")
        require(actual == text.strip() + "\n", "Reviewed packet differs from frozen input")
    for name in ("protocol.md", "severity.md", "rubric.md", "decision-rules.csv"):
        require(files[name].read_bytes() == (study/name).read_bytes(),
                "Scoring or protocol archive differs from freeze")
    rules = w.read_decision_rules(study, jobs)
    require(rules.keys() == packets.keys(), "Incomplete scoring keys")
    ids = set(packets) | {case for case, _, _ in packets.values()}
    ids.update(f"V{i:04d}" for i in range(1, len(packets)+1))
    leak = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(ids))) + r")(?!\w)", re.I)
    for row in rules.values():
        rule = row["rule"]
        require(rule.casefold() not in {"", "draft", "tbd", "pending", "n/a", "none", "-"}
                and not leak.search(rule), "Unresolved or identifying scoring key")
    before = load_json(files["original.bound.probe.json"])
    after = load_json(files["corrected.bound.probe.json"])
    check_probes(before, after)
    check_prompts([study/job["request_path"] for job in jobs], before, after)
    return fingerprint(files)


def verify(root, study, archive, reference, design=(117, 39)):
    require(re.fullmatch("[0-9a-f]{64}", reference), "Expected archived SHA-256")
    require(reconcile(root, study, archive, design) == reference, "Review version changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--study", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--reference")
    args = parser.parse_args()
    if args.study is None and args.archive is None and args.reference is None:
        _, files = review_inputs(args.root)
        print("Draft review inventory only", fingerprint(files))
    elif args.study is None or args.archive is None:
        parser.error("Both --study and --archive are required")
    elif args.reference is None:
        print("Candidate for human review only", reconcile(args.root, args.study, args.archive))
    else:
        verify(args.root, args.study, args.archive, args.reference)
        print("Version matches. Confirm actual approvals and reviewer provenance separately.")
