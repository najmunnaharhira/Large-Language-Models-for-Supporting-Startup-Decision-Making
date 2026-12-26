"""Replay public development answers and identify changes in error type."""
import json
from collections import Counter, defaultdict
from pathlib import Path

import choice_rotation as runner
import choice_words
import decision_stages as stages
from analyze_matched_audit import contrast

LABELS = ("correct", "unnecessary_reconciliation", "missed_reconciliation",
          "wrong_direct_action", "invalid")


def classify(job, record):
    choice = record["text"].strip().lower()
    if choice not in job["choices"]:
        return "invalid"
    if choice == job["target"]:
        return "correct"
    if choice == "reconcile":
        return "unnecessary_reconciliation"
    if job["target"] == "reconcile":
        return "missed_reconciliation"
    return "wrong_direct_action"


def replay(folder):
    base = json.loads((folder/"choice-words.json").read_bytes())
    study = json.loads((folder/"decision-stages.json").read_bytes())
    if (runner.fingerprint(base) != study["reference_sha256"] or
            runner.fingerprint(stages.jobs()) != study["plan_sha256"] or
            study["model_sha256"] != runner.MODEL_SHA256 or
            stages.score(study["responses_in_job_order"], base) != study["results"]):
        raise ValueError("Check source data and prior plan")
    matched = defaultdict(dict)
    for jobs, data in ((choice_words.jobs(), base), (stages.jobs(), study)):
        for job, record in zip(jobs, data["responses_in_job_order"], strict=True):
            stage = job.get("stage", "unassisted")
            if stage == "calculation":
                continue
            key = (job["case"], job["variant"], job["order"])
            if stage in matched[key]:
                raise ValueError("Duplicate condition")
            matched[key][stage] = classify(job, record)
    result = {}
    for a,b in (("unassisted","metrics"), ("metrics","decisions"), ("unassisted","decisions")):
        table = Counter((v[a], v[b]) for v in matched.values())
        rows = [(*k, int(v[a]=="correct"), int(v[b]=="correct")) for k,v in matched.items()]
        omit = {case: contrast([r for r in rows if r[0] != case])["difference"]
                for case in runner.CASES}
        result[a+"_to_"+b] = dict(
            transitions=[[table[x,y] for y in LABELS] for x in LABELS],
            matched_correctness=contrast(rows, True), leave_one_family_out=omit)
    return dict(scope="Post-hoc public development diagnostics only", row_and_column_labels=list(LABELS),
                contrasts=result)


if __name__ == "__main__":
    print(json.dumps(replay(Path(__file__).parent/"research-pack/results"), indent=2))
