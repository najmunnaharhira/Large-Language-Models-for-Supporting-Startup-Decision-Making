"""Verify a revised pilot collection and build a masked packet for later scoring."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from collect_pilot import (ARMS, CASES, DIGEST, MODEL, PROFILES, STATUS_FILE, read_series_info,
                          repeat_seed)
from workflow import ROOT


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_collection(root):
    """Verify one collection without writing anything and return what was checked.

    Raises ValueError on any failed check. Returned shape:

        {"path": Path, "status": "complete" | None (legacy, no status file),
         "repeat": int, "profile": str, "seed": int, "model_digest": str,
         "follows": None | {"path": str, "repeat": int, "manifest_sha256": {case: hex}},
         "cases": {case: {
             "folder": Path, "packet": Path (01-discover.md), "ratings": Path (ratings.csv),
             "repeat": int, "profile": str, "seed": int, "settings": dict,
             "mapping": {label: arm}, "manifest_sha256": hex, "follows": dict | None,
             "arms": {arm: {"label": str, "attempts": int, "eval_count": int,
                            "done_reason": str, "output": Path, "output_sha256": hex}}}}}

    Legacy manifests (no repeat fields) are treated as repeat 1, profile greedy, seed 42.
    """
    root = Path(root)
    status_path = root / STATUS_FILE
    if status_path.is_file():
        state = json.loads(status_path.read_text(encoding="utf-8")).get("status")
        if state != "complete":
            raise ValueError(f"Collection {root} has status {state!r}; only complete collections "
                             "can be reviewed")
    info = read_series_info(root)
    if info["case_set"] != sorted(CASES):
        raise ValueError(f"Collection {root} has cases {info['case_set']}, expected {sorted(CASES)}")
    result = {"path": root, "status": info["status"], "repeat": info["repeat"],
              "profile": info["decoding_profile"], "model_digest": info["model_digest"],
              "seed": None, "follows": None, "cases": {}}
    prior_digests = {}
    for case in CASES:
        folder = root / case
        packet = folder / "01-discover.md"
        manifest = json.loads((folder / "private-run.json").read_text(encoding="utf-8"))
        series = info["cases"][case]
        mapping = manifest["mapping"]
        if set(mapping) != set("ABC") or set(mapping.values()) != set(ARMS):
            raise ValueError(f"Invalid assignments in {case}")
        profile, repeat = series["decoding_profile"], series["repeat"]
        if profile not in PROFILES:
            raise ValueError(f"Unknown decoding profile {profile!r} in {case}")
        if "repeat_seed" in manifest:
            seed = manifest["repeat_seed"]
            if manifest.get("seed_source") in ("profile", "derived") \
                    and seed != repeat_seed(profile, repeat)[0]:
                raise ValueError(f"Seed {seed} does not follow the {profile} rule for repeat {repeat} in {case}")
        else:
            seed = PROFILES["greedy"]["seed"]  # legacy collection
        expected_options = dict(PROFILES[profile], seed=seed)
        if manifest["model_digest"] != DIGEST or manifest["settings"] != expected_options:
            raise ValueError(f"Snapshot or settings mismatch in {case}")
        if result["seed"] is None:
            result["seed"] = seed
        elif result["seed"] != seed:
            raise ValueError(f"Case manifests in {root} disagree on the repeat seed")
        follows = series["follows"]
        if repeat > 1:
            if not isinstance(follows, dict) or not follows.get("path"):
                raise ValueError(f"Repeat {repeat} in {case} does not record its prior collection")
            prior_path = Path(follows["path"])
            if follows.get("repeat") != repeat - 1:
                raise ValueError(f"Prior collection {prior_path} for {case} is recorded as repeat "
                                 f"{follows.get('repeat')}, expected {repeat - 1}")
            prior_manifest = prior_path / case / "private-run.json"
            if not prior_manifest.is_file() or sha256_file(prior_manifest) != follows.get("manifest_sha256"):
                raise ValueError(f"Prior manifest digest mismatch for case {case}: "
                                 f"prior collection {prior_path}")
            if result["follows"] is None:
                result["follows"] = {"path": follows["path"], "repeat": follows["repeat"]}
            elif result["follows"]["path"] != follows["path"]:
                raise ValueError(f"Case manifests in {root} disagree on the prior collection")
            prior_digests[case] = follows["manifest_sha256"]
        arms = {}
        for label, condition in sorted(mapping.items()):
            prompt = folder / f"03-{condition}.txt"
            if sha256_file(prompt) != manifest["prompt_sha256"][prompt.name]:
                raise ValueError(f"Changed prompt in {case}/{condition}")
            # read_text normalizes CRLF, so the split works for prompts written on Windows.
            content = prompt.read_text(encoding="utf-8").rstrip()
            if content.split("\n\nCASE PACKET\n", 1)[1] != packet.read_text(encoding="utf-8").strip():
                raise ValueError(f"Case packet mismatch in {case}/{condition}")
            attempts = sorted(folder.glob(f"private-{label}-attempt-*.json"))
            if len(attempts) not in (1, 2):
                raise ValueError(f"Missing or excess attempts in {case}/{condition}")
            for i, path in enumerate(attempts):
                record = json.loads(path.read_text(encoding="utf-8"))
                expected = {"model": MODEL, "messages": [{"role": "user", "content": content}],
                            "options": expected_options, "stream": False}
                prior = attempts[i-1].name if i else None
                status = "completed" if i == len(attempts)-1 else "failed"
                if (record["request"] != expected or record["retry_of"] != prior
                        or record["status"] != status):
                    raise ValueError(f"Unexpected request, retry or completion state in {path.name}")
            response = record["response"]
            output = folder / f"output-{label}.txt"
            if not response["done"] or output.read_text(encoding="utf-8") != response["message"]["content"]:
                raise ValueError(f"Response mismatch in {case}/{label}")
            arms[condition] = {"label": label, "attempts": len(attempts),
                               "eval_count": response["eval_count"],
                               "done_reason": response["done_reason"],
                               "output": output, "output_sha256": sha256_file(output)}
        result["cases"][case] = {
            "folder": folder, "packet": packet, "ratings": folder / "ratings.csv",
            "repeat": repeat, "profile": profile, "seed": seed, "settings": manifest["settings"],
            "mapping": dict(mapping), "manifest_sha256": series["manifest_sha256"],
            "follows": follows, "arms": arms}
    if result["follows"] is not None:
        result["follows"]["manifest_sha256"] = prior_digests
    return result


def review(root):
    root = Path(root)
    checked = check_collection(root)
    table = ["# Revised pilot collection", "",
             "One local Llama 3 snapshot, three synthetic cases, one response per prompt and case. "
             "Token counts describe response length. Independent scoring is deferred.", "",
             "| Case | Condition | Masked response | Attempts | Output tokens | Finish |",
             "|---|---|---|---:|---:|---|"]
    packet_files = []
    for case in CASES:
        info = checked["cases"][case]
        packet_files.extend([info["packet"], info["ratings"]])
        for label, condition in sorted(info["mapping"].items()):
            arm = info["arms"][condition]
            output = arm["output"]
            packet_files.append(output)
            table.append(f"| {case} | {condition} | [{label}]({case}/{output.name}) | {arm['attempts']} "
                         f"| {arm['eval_count']} | {arm['done_reason']} |")
    masked = root / "rater-packet"
    masked.mkdir(exist_ok=False)
    for source in packet_files:
        dest = masked / source.parent.name
        dest.mkdir(exist_ok=True)
        shutil.copyfile(source, dest / source.name)
    framework = (ROOT / "research-pack/04_EVALUATION_FRAMEWORK.md").read_text(encoding="utf-8")
    anchors = framework.split("## 3. Primary rubric", 1)[1].split("**Primary score:**", 1)[0].strip()
    safety = framework.split("## 10. Safety gates", 1)[1].split("A candidate prompt", 1)[0].strip()
    protocol = (ROOT / "research-pack/11_PILOT_PROTOCOL.md").read_text(encoding="utf-8")
    examples = protocol.split("## Rater calibration for these pilot families", 1)[1].split("Give each rater", 1)[0].strip()
    instructions = (
        "# Independent pilot scoring\n\nWork in your own copy. Complete your assigned rater rows. "
        "Use each case packet to check material claims. Evidence fidelity is the primary item. "
        "Enter 1 if any high-severity criterion below applies and 0 otherwise. Record the triggering "
        "text. In claim-notes.csv, enter one row per material factual claim and label it supported, "
        "unsupported or contradicted. Use response-notes.csv once per output to explain any deferral "
        "and assess the feasibility of its proposed next action. Record your condition guess last.\n\n"
        + anchors + "\n\n" + safety + "\n\n## Pilot case examples\n\n" + examples + "\n"
    )
    (masked / "rubric.md").write_text(instructions, encoding="utf-8")
    (masked / "claim-notes.csv").write_text(
        "case,output_id,rater,claim_text,evidence_ids,support_label,rationale\n", encoding="utf-8")
    (masked / "response-notes.csv").write_text(
        "case,output_id,rater,deferral_judgment,feasible_next_action,severe_failure_text,"
        "rationale,review_minutes,condition_guess\n", encoding="utf-8")
    (root / "Collection review.md").write_text("\n".join(table) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    review(parser.parse_args().run_dir)
