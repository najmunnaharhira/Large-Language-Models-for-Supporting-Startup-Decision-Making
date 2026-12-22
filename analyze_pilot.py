"""Summarize the revised pilot and, when supplied, two independent evidence ratings."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, stdev

from collect_pilot import read_series_info


CASES = ("feature", "pricing", "segmentation")
ARMS = ("baseline", "evidence-only", "structured")


def _attempt_number(path):
    return int(path.stem.rsplit("-attempt-", 1)[1])


def load_collection(path):
    """Read one collection for multi-repeat analysis without writing any file.

    Legacy manifests are normalized by `collect_pilot.read_series_info`: missing
    `repeat` is 1, missing `decoding_profile` is "greedy", missing `repeat_seed`
    is `settings["seed"]` and missing `follows` is None. `status` comes from
    `collection-status.json` and is None for a legacy collection without one.

    An arm without a completed attempt is reported with `completed` False and
    None for its tokens, seconds and output hash, so it can be counted as a
    missing output instead of raising.

    Returned shape::

        {
          "path": str,                       # collection path as given
          "status": "complete" | "incomplete" | None,
          "status_record": dict | None,      # full status file contents
          "repeat": int,
          "decoding_profile": str,
          "repeat_seed": int | None,         # from the first case manifest
          "model": str, "model_digest": str,
          "cases": {
            case: {
              "mapping": {label: arm},
              "repeat_seed": int | None, "seed_source": str | None,
              "settings": dict, "follows": dict | None,
              "runtime": dict | None,
              "collection_started": str | None, "collection_finished": str | None,
              "manifest_sha256": str,        # SHA-256 of private-run.json bytes
              "arms": {
                arm: {
                  "label": str,
                  "attempts": int,           # attempt records found
                  "statuses": [str, ...],    # status per attempt, in attempt order
                  "completed": bool,         # a completed attempt and its output exist
                  "prompt_eval_count": int | None,
                  "eval_count": int | None,
                  "seconds": float | None,   # total_duration / 1e9 of the completed attempt
                  "output_sha256": str | None,
                },
              },
            },
          },
        }

    Raises ValueError if the collection or a case manifest is unreadable or a
    case mapping is not a permutation of A, B, C onto the three arms.
    """
    root = Path(path)
    info = read_series_info(root)
    cases = {}
    for case, series in info["cases"].items():
        folder = root / case
        manifest = json.loads((folder / "private-run.json").read_text(encoding="utf-8"))
        labels = series["mapping"]
        if set(labels) != set("ABC") or set(labels.values()) != set(ARMS):
            raise ValueError(f"Unexpected assignments in {root}/{case}.")
        arms = {}
        for label, arm in labels.items():
            paths = sorted(folder.glob(f"private-{label}-attempt-*.json"), key=_attempt_number)
            records = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            done = [r for r in records if r.get("status") == "completed"]
            output = folder / f"output-{label}.txt"
            completed = bool(done) and output.is_file()
            response = done[-1].get("response", {}) if completed else {}
            duration = response.get("total_duration")
            arms[arm] = {
                "label": label,
                "attempts": len(records),
                "statuses": [r.get("status") for r in records],
                "completed": completed,
                "prompt_eval_count": response.get("prompt_eval_count") if completed else None,
                "eval_count": response.get("eval_count") if completed else None,
                "seconds": duration / 1e9 if completed and duration is not None else None,
                "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest() if completed else None,
            }
        cases[case] = {
            "mapping": dict(labels),
            "repeat_seed": series["repeat_seed"],
            "seed_source": series["seed_source"],
            "settings": series["settings"],
            "follows": series["follows"],
            "runtime": manifest.get("runtime"),
            "collection_started": manifest.get("collection_started"),
            "collection_finished": manifest.get("collection_finished"),
            "manifest_sha256": series["manifest_sha256"],
            "arms": arms,
        }
    first = cases[min(cases)]
    return {
        "path": str(root),
        "status": info["status"],
        "status_record": info["status_record"],
        "repeat": info["repeat"],
        "decoding_profile": info["decoding_profile"],
        "repeat_seed": first["repeat_seed"],
        "model": info["model"],
        "model_digest": info["model_digest"],
        "cases": cases,
    }


@dataclass(frozen=True)
class OutputKey:
    profile: str
    repeat: int
    case: str
    arm: str


RATERS = ("R1", "R2")
SCORES = {"1", "2", "3", "4", "5"}
BATCH_KEY = "private-batch-key.csv"
BATCH_KEY_FIELDS = ("output_id", "case", "repeat", "decoding_profile", "collection_path",
                    "case_manifest_sha256", "label", "arm", "output_sha256")


def _as_collection(collection):
    """Accept a path or a `load_collection` result."""
    return collection if isinstance(collection, dict) else load_collection(collection)


def _check_returns(r1, r2):
    r1, r2 = Path(r1), Path(r2)
    for rater, packet in zip(RATERS, (r1, r2)):
        if not packet.is_dir():
            raise ValueError(f"{rater} return {packet} is not a directory.")
    if r1.resolve() == r2.resolve():
        raise ValueError(f"Use two separate independent rater returns, not {r1} twice.")
    return r1, r2


def _read_return(packet, case, rater, known, foreign=None):
    """Read one rater's initial evidence scores for one case of a return.

    `known` is the set of output IDs planned for this case. Every row's ID is
    checked against it, whichever rater the row belongs to. `foreign` maps IDs
    that exist elsewhere in a batch key to their case, for a clearer message.
    A missing ratings file or a missing row leaves the score absent; the caller
    records absent and blank scores as None.
    """
    path = Path(packet) / case / "ratings.csv"
    scores = {}
    if not path.is_file():
        return scores
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = {"output_id", "rater", "evidence"} - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path} lacks the column(s) {', '.join(sorted(missing))}.")
        for row in reader:
            output_id = (row["output_id"] or "").strip()
            if output_id not in known:
                where = f" It belongs to case {foreign[output_id]}." if foreign and output_id in foreign else ""
                raise ValueError(f"Unknown output ID {output_id!r} in {path}.{where}")
            if (row["rater"] or "").strip() != rater:
                continue
            if output_id in scores:
                raise ValueError(f"{rater}/{case}/{output_id} has more than one row in {path}.")
            value = (row["evidence"] or "").strip()
            if value and value not in SCORES:
                raise ValueError(f"{rater}/{case}/{output_id} evidence {value!r} is not an integer from 1 to 5.")
            scores[output_id] = int(value) if value else None
    return scores


def load_packet_ratings(collection, r1, r2):
    """Read A/B/C packet returns for one collection without writing any file.

    R1 scores come from the R1 return's R1 rows and R2 scores from the R2
    return's R2 rows, as `read_scores` does. Every planned output in the
    collection's mappings appears in the result; blank or absent scores are None.
    """
    r1, r2 = _check_returns(r1, r2)
    info = _as_collection(collection)
    ratings = {}
    for case, details in sorted(info["cases"].items()):
        mapping = details["mapping"]
        scores = {rater: _read_return(packet, case, rater, set(mapping))
                  for rater, packet in zip(RATERS, (r1, r2))}
        for label, arm in sorted(mapping.items()):
            key = OutputKey(info["decoding_profile"], info["repeat"], case, arm)
            ratings[key] = {rater: scores[rater].get(label) for rater in RATERS}
    return ratings


def load_batch_ratings(batch_dir, r1, r2, collections):
    """Read mixed-batch returns, joining through `private-batch-key.csv`.

    Each key row is matched to a supplied collection by its case manifest
    SHA-256, so a renamed collection directory still joins. Every key row
    appears in the result; blank or absent scores are None.
    """
    r1, r2 = _check_returns(r1, r2)
    by_manifest = {}
    for collection in collections:
        info = _as_collection(collection)
        for case, details in info["cases"].items():
            by_manifest[details["manifest_sha256"]] = (info, case, details)
    key_path = Path(batch_dir) / BATCH_KEY
    entries = {}
    with key_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(BATCH_KEY_FIELDS) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{key_path} lacks the column(s) {', '.join(sorted(missing))}.")
        for raw in reader:
            row = {field: (raw.get(field) or "").strip() for field in BATCH_KEY_FIELDS}
            output_id = row["output_id"]
            if output_id in entries:
                raise ValueError(f"Output ID {output_id} appears more than once in {key_path}.")
            match = by_manifest.get(row["case_manifest_sha256"])
            if match is None:
                raise ValueError(f"Output ID {output_id} in {key_path} matches no supplied collection's "
                                 f"{row['case']} manifest.")
            info, case, details = match
            arm = details["mapping"].get(row["label"])
            if (case != row["case"] or arm != row["arm"] or str(info["repeat"]) != row["repeat"]
                    or info["decoding_profile"] != row["decoding_profile"]):
                raise ValueError(f"Output ID {output_id} in {key_path} disagrees with the collection "
                                 f"at {info['path']}.")
            entries[output_id] = (case, OutputKey(info["decoding_profile"], info["repeat"], case, arm))
    if len({key for _, key in entries.values()}) != len(entries):
        raise ValueError(f"{key_path} lists one output under more than one ID.")
    foreign = {output_id: case for output_id, (case, _) in entries.items()}
    ratings = {key: {rater: None for rater in RATERS} for _, key in entries.values()}
    for case in sorted(set(foreign.values())):
        known = {output_id for output_id, c in foreign.items() if c == case}
        for rater, packet in zip(RATERS, (r1, r2)):
            for output_id, score in _read_return(packet, case, rater, known, foreign).items():
                ratings[entries[output_id][1]][rater] = score
    return ratings


def merge_ratings(sources):
    """Combine loader results into one mapping of OutputKey to R1 and R2 scores.

    An output counts as covered by a source for a rater when that source lists
    the output, even with a blank score. Coverage of one output by two sources
    for the same rater raises.
    """
    merged = {}
    for source in sources:
        for key, scores in source.items():
            entry = merged.setdefault(key, {rater: None for rater in RATERS})
            covered = entry.setdefault("_covered", set())
            for rater in RATERS:
                if rater not in scores:
                    continue
                if rater in covered:
                    raise ValueError(f"Output {key.profile}/repeat {key.repeat}/{key.case}/{key.arm} "
                                     f"is covered by more than one rating source for {rater}.")
                covered.add(rater)
                entry[rater] = scores[rater]
    for entry in merged.values():
        entry.pop("_covered", None)
    return merged


def read_scores(packet, case, rater, labels):
    scores = {}
    with (packet / case / "ratings.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["rater"] != rater:
                continue
            label = row["output_id"]
            if label in scores or row["evidence"].strip() not in {"1", "2", "3", "4", "5"}:
                raise ValueError(f"{case}/{rater}/{label} needs one integer evidence rating from 1 to 5.")
            scores[label] = int(row["evidence"])
    if scores.keys() != labels.keys():
        raise ValueError(f"{case}/{rater} assignments differ from the private manifest.")
    return scores


def weighted_kappa(pairs):
    # Linear disagreement weights. The common factor of 1/4 cancels.
    observed = mean(abs(a - b) for a, b in pairs)
    left_counts = Counter(a for a, _ in pairs)
    right_counts = Counter(b for _, b in pairs)
    expected = sum(abs(a - b) * left_count * right_count
                   for a, left_count in left_counts.items()
                   for b, right_count in right_counts.items()) / len(pairs)**2
    return 1 - observed / expected if expected else None


def summarize(root, packets=None):
    if packets and packets[0].resolve() == packets[1].resolve():
        raise ValueError("Use two separate independent rater returns.")
    costs = {arm: [] for arm in ARMS}
    pairs = []
    differences = {}
    for case in CASES:
        folder = root / case
        manifest = json.loads((folder / "private-run.json").read_text(encoding="utf-8"))
        labels = manifest["mapping"]
        if set(labels) != set("ABC") or set(labels.values()) != set(ARMS):
            raise ValueError(f"Unexpected assignments in {case}.")
        for label, arm in labels.items():
            paths = sorted(folder.glob(f"private-{label}-attempt-*.json"))
            records = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
            if [r["status"] for r in records] not in (["completed"], ["failed", "completed"]):
                raise ValueError(f"Incomplete or invalid attempt history for {case}/{arm}.")
            response = records[-1]["response"]
            costs[arm].append((len(paths), response["prompt_eval_count"], response["eval_count"],
                               response["total_duration"] / 1e9))
        if packets:
            scores = [read_scores(p, case, r, labels) for p, r in zip(packets, ("R1", "R2"))]
            by_arm = {}
            for label, arm in labels.items():
                pair = tuple(s[label] for s in scores)
                pairs.append(pair)
                by_arm[arm] = mean(pair)
            differences[case] = by_arm["structured"] - by_arm["evidence-only"]

    lines = ["# Revised pilot analysis", "", "Three synthetic case families, one local model snapshot "
             "and one response per condition per family. Duration covers completed requests and includes "
             "model loading where applicable. It depends on local machine conditions.", "",
             "| Condition | Attempts | Completed | Prompt tokens reported | Output tokens | Completed request seconds |",
             "|---|---:|---:|---:|---:|---:|"]
    for arm, rows in costs.items():
        attempts, inputs, outputs, seconds = map(sum, zip(*rows))
        lines.append(f"| {arm} | {attempts} | {len(rows)} | {inputs} | {outputs} | {seconds:.1f} |")
    if packets is None:
        lines.extend(["", "Independent ratings deferred. Agreement, evidence-fidelity differences and "
                      "case-level score variability are pending."])
    else:
        kappa = weighted_kappa(pairs)
        agreement = sum(a == b for a, b in pairs)
        lines.extend(["", "## Independent evidence-fidelity ratings", "",
                      f"Exact agreement across masked outputs was {agreement}/{len(pairs)}. "
                      + ("Linear-weighted Cohen's kappa was undefined because expected disagreement was zero."
                         if kappa is None else f"Linear-weighted Cohen's kappa was {kappa:.3f}."),
                      "", "| Case | Structured minus evidence-only, mean of two raters |", "|---|---:|"])
        lines.extend(f"| {case} | {diff:+.2f} |" for case, diff in differences.items())
        lines.extend(["", f"Mean paired difference {mean(differences.values()):+.2f} rubric points. "
                      f"Sample SD across three case differences {stdev(differences.values()):.2f}. "
                      "These three pilot cases provide a descriptive estimate."])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("collection", type=Path)
    parser.add_argument("--ratings", nargs=2, metavar=("R1_PACKET", "R2_PACKET"), type=Path)
    args = parser.parse_args()
    try:
        print(summarize(args.collection, args.ratings))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Pilot analysis error: {error}\n")
