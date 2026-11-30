"""Verify a revised pilot collection and build a masked packet for later scoring."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from collect_pilot import DIGEST, MODEL, OPTIONS
from workflow import ROOT


def review(root):
    table = ["# Revised pilot collection", "",
             "One local Llama 3 snapshot, three synthetic cases, one response per prompt and case. "
             "Token counts describe response length. Independent scoring is deferred.", "",
             "| Case | Condition | Masked response | Attempts | Output tokens | Finish |",
             "|---|---|---|---:|---:|---|"]
    packet_files = []
    for case in ("feature", "pricing", "segmentation"):
        folder = root / case
        packet = folder / "01-discover.md"
        manifest = json.loads((folder / "private-run.json").read_text(encoding="utf-8"))
        mapping = manifest["mapping"]
        if set(mapping) != set("ABC") or set(mapping.values()) != {"baseline", "evidence-only", "structured"}:
            raise ValueError(f"Invalid assignments in {case}")
        if manifest["model_digest"] != DIGEST or manifest["settings"] != OPTIONS:
            raise ValueError(f"Snapshot or settings mismatch in {case}")
        packet_files.extend([packet, folder / "ratings.csv"])
        for label, condition in sorted(mapping.items()):
            prompt = folder / f"03-{condition}.txt"
            if hashlib.sha256(prompt.read_bytes()).hexdigest() != manifest["prompt_sha256"][prompt.name]:
                raise ValueError(f"Changed prompt in {case}/{condition}")
            content = prompt.read_text(encoding="utf-8").rstrip()
            if content.split("\n\nCASE PACKET\n", 1)[1] != packet.read_text(encoding="utf-8").strip():
                raise ValueError(f"Case packet mismatch in {case}/{condition}")
            attempts = sorted(folder.glob(f"private-{label}-attempt-*.json"))
            if len(attempts) not in (1, 2):
                raise ValueError(f"Missing or excess attempts in {case}/{condition}")
            for i, path in enumerate(attempts):
                record = json.loads(path.read_text(encoding="utf-8"))
                expected = {"model": MODEL, "messages": [{"role": "user", "content": content}],
                            "options": OPTIONS, "stream": False}
                prior = attempts[i-1].name if i else None
                status = "completed" if i == len(attempts)-1 else "failed"
                if (record["request"] != expected or record["retry_of"] != prior
                        or record["status"] != status):
                    raise ValueError(f"Unexpected request, retry or completion state in {path.name}")
            result = record["response"]
            output = folder / f"output-{label}.txt"
            if not result["done"] or output.read_text(encoding="utf-8") != result["message"]["content"]:
                raise ValueError(f"Response mismatch in {case}/{label}")
            packet_files.append(output)
            table.append(f"| {case} | {condition} | [{label}]({case}/{output.name}) | {len(attempts)} "
                         f"| {result['eval_count']} | {result['done_reason']} |")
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
