"""Summarize the revised pilot and, when supplied, two independent evidence ratings."""

import argparse
import csv
import hashlib
import json
import os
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


MISSING_MEASURES = ("outputs",) + RATERS


def _order(key):
    return (key.profile, key.repeat, key.case, key.arm)


def _describe(key):
    return f"{key.profile}/repeat {key.repeat}/{key.case}/{key.arm}"


def planned_outputs(collections):
    """Map every planned output of the collections to whether it has a completed response.

    Each collection plans one output per case in CASES and arm in ARMS under its
    decoding profile and repeat. An absent case folder leaves its outputs planned
    and not completed, so they count as missing outputs (8.1). Accepts paths or
    `load_collection` results. Raises ValueError when two collections share a
    profile and repeat, or a collection holds a case outside CASES.
    """
    planned, owners = {}, {}
    for collection in collections:
        info = _as_collection(collection)
        series = (info["decoding_profile"], info["repeat"])
        if series in owners:
            raise ValueError(f"Collections {owners[series]} and {info['path']} are both "
                             f"{series[0]} repeat {series[1]}.")
        owners[series] = info["path"]
        extra = sorted(set(info["cases"]) - set(CASES))
        if extra:
            raise ValueError(f"Collection {info['path']} has unexpected case(s) {', '.join(extra)}.")
        for case in CASES:
            arms = info["cases"].get(case, {}).get("arms", {})
            for arm in ARMS:
                planned[OutputKey(*series, case, arm)] = bool(arms.get(arm, {}).get("completed"))
    return {key: planned[key] for key in sorted(planned, key=_order)}


def profile_repeats(planned):
    """Sorted repeat numbers per decoding profile, so each profile is analyzed on its own (7.11)."""
    repeats = {}
    for key in planned:
        repeats.setdefault(key.profile, set()).add(key.repeat)
    return {profile: sorted(values) for profile, values in sorted(repeats.items())}


def output_scores(ratings):
    """Mean of the R1 and R2 evidence scores for every output both raters scored (7.2).

    `ratings` maps OutputKey to {"R1": score or None, "R2": score or None}, as
    `merge_ratings` returns. An output with a blank or absent score has no
    complete output rating and is left out (8.4).
    """
    scores = {}
    for key in sorted(ratings, key=_order):
        values = [ratings[key].get(rater) for rater in RATERS]
        if all(value is not None for value in values):
            scores[key] = sum(values) / len(values)
    return scores


def repeat_differences(scores, profile, repeats):
    """Structured minus evidence-only score for each complete comparison of one profile (7.3).

    `scores` is an `output_scores` result. Only outputs of `profile` in the listed
    repeats are used, so profiles never share a computation (7.11). Returns
    {(case, repeat): difference} with an entry only where both arms have a score.
    """
    wanted = set(repeats)
    cells = {}
    for key, score in scores.items():
        if key.profile == profile and key.repeat in wanted:
            cells.setdefault((key.case, key.repeat), {})[key.arm] = score
    return {cell: arms["structured"] - arms["evidence-only"]
            for cell, arms in sorted(cells.items())
            if "structured" in arms and "evidence-only" in arms}


def case_summary(differences):
    """Mean, count and sample SD of each case's repeat differences (7.4, 7.7, 7.8).

    `differences` is a `repeat_differences` result for one profile. Returns
    {case: {"mean": float, "n": int, "sd": float | None}} for each case with at
    least one complete comparison. "sd" is None, meaning not estimable, when the
    case has fewer than two complete comparisons.
    """
    values = {}
    for (case, _), difference in sorted(differences.items()):
        values.setdefault(case, []).append(difference)
    return {case: {"mean": mean(found), "n": len(found),
                   "sd": stdev(found) if len(found) >= 2 else None}
            for case, found in values.items()}


def overall_estimate(summary):
    """Unweighted mean of the case means, giving each contributing case equal weight (7.5).

    `summary` is a `case_summary` result. A case without a complete comparison,
    absent or with mean None, does not contribute. Returns None when no case does.
    """
    means = [entry["mean"] for entry in summary.values() if entry.get("mean") is not None]
    return mean(means) if means else None


def comparison_counts(differences, repeats, cases=CASES):
    """Planned and complete case-repeat comparisons for one profile (7.6).

    Every repeat plans one structured minus evidence-only comparison per case. A
    comparison is complete when `differences` holds it. Contributing cases have
    at least one complete comparison; they are the cases `overall_estimate` uses.
    Returns::

        {"by_case": {case: {"complete": int, "planned": int}},
         "total": {"complete": int, "planned": int},
         "cases": {"contributing": int, "planned": int}}
    """
    wanted = set(repeats)
    by_case = {case: {"complete": sum(1 for c, r in differences if c == case and r in wanted),
                      "planned": len(wanted)}
               for case in cases}
    return {"by_case": by_case,
            "total": {"complete": sum(entry["complete"] for entry in by_case.values()),
                      "planned": sum(entry["planned"] for entry in by_case.values())},
            "cases": {"contributing": sum(1 for entry in by_case.values() if entry["complete"]),
                      "planned": len(by_case)}}


def _tally(flags):
    """Count {OutputKey: is_missing} flags in total and by arm, case and repeat."""
    def count(group):
        counts = {}
        for key in sorted(flags, key=_order):
            entry = counts.setdefault(group(key), {"missing": 0, "planned": 0})
            entry["missing"] += flags[key]
            entry["planned"] += 1
        return dict(sorted(counts.items()))
    return {"total": {"missing": sum(flags.values()), "planned": len(flags)},
            "by_arm": count(lambda key: key.arm),
            "by_case": count(lambda key: key.case),
            "by_repeat": count(lambda key: key.repeat),
            "missing_keys": [key for key in sorted(flags, key=_order) if flags[key]]}


def missing_counts(planned, ratings):
    """Missing outputs and missing ratings per profile, each with its planned denominator.

    `planned` is a `planned_outputs` result and `ratings` a `merge_ratings` result
    for the same collections. An output is missing when it has no completed
    response (8.1). Each planned output plans one rating per rater. A rating is
    missing when its score is blank or the output has no ratings entry (8.2), so
    every missing output also counts as a missing rating for both raters (8.4).
    Returns {profile: {measure: tally}} for the measures "outputs", "R1" and "R2"::

        {"total": {"missing": int, "planned": int},
         "by_arm": {arm: {"missing": int, "planned": int}},
         "by_case": {case: {...}},
         "by_repeat": {repeat: {...}},
         "missing_keys": [OutputKey, ...]}      # each missing item, sorted

    Raises ValueError when the ratings cover an output that no collection plans,
    or score an output that has no completed response.
    """
    for key in sorted(ratings, key=_order):
        if key not in planned:
            raise ValueError(f"Ratings cover output {_describe(key)}, which no supplied collection plans.")
    by_profile = {}
    for key, completed in planned.items():
        scores = ratings.get(key, {})
        rated = [rater for rater in RATERS if scores.get(rater) is not None]
        if rated and not completed:
            raise ValueError(f"Output {_describe(key)} has no completed response but {rated[0]} scored it.")
        flags = by_profile.setdefault(key.profile, {measure: {} for measure in MISSING_MEASURES})
        flags["outputs"][key] = not completed
        for rater in RATERS:
            flags[rater][key] = rater not in rated
    return {profile: {measure: _tally(measure_flags) for measure, measure_flags in flags.items()}
            for profile, flags in sorted(by_profile.items())}


def agreement(pairs):
    """Exact agreement, pair count and linear-weighted Cohen's kappa for one group (7.9, 7.10).

    `pairs` holds (R1, R2) initial evidence scores, one pair per output that both
    raters scored. Returns (exact, n, kappa): `exact` is the number of pairs with
    equal scores and `n` the number of pairs. `kappa` comes from `weighted_kappa`.
    It is None, meaning undefined, when expected disagreement is zero, which
    happens when one score value is the only value either rater used, and when
    there are no pairs.
    """
    pairs = [tuple(pair) for pair in pairs]
    exact = sum(a == b for a, b in pairs)
    return exact, len(pairs), weighted_kappa(pairs) if pairs else None


def agreement_by_repeat(ratings, profile, repeats):
    """Agreement on paired initial evidence scores per repeat and pooled, for one profile (7.9).

    `ratings` is a `merge_ratings` result. Pairs come only from outputs of
    `profile` in the listed repeats that both raters scored, so profiles never
    share a computation (7.11) and an output without a complete output rating is
    left out (8.4). The pooled group holds every pair of the per-repeat groups, so
    its pair count is the sum of theirs. Returns::

        {"by_repeat": {repeat: (exact, n, kappa)},   # every listed repeat, ascending
         "pooled": (exact, n, kappa)}

    Each value is an `agreement` result. A repeat without rated pairs gives
    (0, 0, None). Report a None kappa as undefined; when n is above 0 it means
    expected disagreement was zero.
    """
    pairs = {repeat: [] for repeat in sorted(set(repeats))}
    for key in sorted(ratings, key=_order):
        if key.profile != profile or key.repeat not in pairs:
            continue
        values = tuple(ratings[key].get(rater) for rater in RATERS)
        if all(value is not None for value in values):
            pairs[key.repeat].append(values)
    return {"by_repeat": {repeat: agreement(found) for repeat, found in pairs.items()},
            "pooled": agreement([pair for found in pairs.values() for pair in found])}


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


COMPARISON_ARMS = ("structured", "evidence-only")
# Report name and load_collection field of each summed cost.
COST_FIELDS = (("prompt_tokens", "prompt_eval_count"), ("output_tokens", "eval_count"),
               ("seconds", "seconds"))


def repeat_costs(collections):
    """Per-condition request costs for each decoding profile and repeat (7.12).

    `collections` holds paths or `load_collection` results with distinct profile
    and repeat pairs, as `planned_outputs` requires. For each profile, repeat and
    arm the values add up over the cases: `attempts` counts attempt records and
    `completed` the outputs with a completed response. Prompt tokens, output
    tokens and seconds add up over completed responses, and `reported` counts the
    completed responses that report each value, so a response without one stays
    visible instead of silently lowering the sum. Returns::

        {profile: {repeat: {arm: {"attempts": int, "completed": int,
                                  "prompt_tokens": int, "output_tokens": int, "seconds": float,
                                  "reported": {"prompt_tokens": int, "output_tokens": int,
                                               "seconds": int}}}}}
    """
    costs = {}
    for collection in collections:
        info = _as_collection(collection)
        by_arm = {arm: {"attempts": 0, "completed": 0, "prompt_tokens": 0, "output_tokens": 0,
                        "seconds": 0.0, "reported": {name: 0 for name, _ in COST_FIELDS}}
                  for arm in ARMS}
        for case in CASES:
            arms = info["cases"].get(case, {}).get("arms", {})
            for arm, entry in by_arm.items():
                found = arms.get(arm)
                if found is None:
                    continue
                entry["attempts"] += found["attempts"]
                if not found["completed"]:
                    continue
                entry["completed"] += 1
                for name, field in COST_FIELDS:
                    if found[field] is not None:
                        entry[name] += found[field]
                        entry["reported"][name] += 1
        costs.setdefault(info["decoding_profile"], {})[info["repeat"]] = by_arm
    return {profile: dict(sorted(repeats.items())) for profile, repeats in sorted(costs.items())}


def identical_outputs(collections):
    """Outputs whose text repeats an earlier supplied repeat of the same profile, case and arm (3.4).

    An output counts as byte-identical when its SHA-256 from `load_collection`
    equals the SHA-256 of the output for the same decoding profile, case and arm
    in an earlier repeat among `collections`. Outputs without a completed
    response are not compared, and repeats that were not supplied are not
    consulted. Returns the later output of every such pair as a sorted list of
    OutputKey values.
    """
    infos = sorted((_as_collection(collection) for collection in collections),
                   key=lambda info: (info["decoding_profile"], info["repeat"]))
    seen, found = {}, []
    for info in infos:
        for case, details in sorted(info["cases"].items()):
            for arm, entry in sorted(details["arms"].items()):
                digest = entry["output_sha256"]
                if digest is None:
                    continue
                earlier = seen.setdefault((info["decoding_profile"], case, arm), set())
                if digest in earlier:
                    found.append(OutputKey(info["decoding_profile"], info["repeat"], case, arm))
                earlier.add(digest)
    return sorted(found, key=_order)


def _collection_key(path):
    """Identify a directory however its path is spelled."""
    return os.path.normcase(str(Path(path).resolve()))


def _collection_row(info):
    """Provenance of one `load_collection` result for the collections table.

    Times come from the status file when there is one. Otherwise they come from
    the case manifests, and a legacy collection has none.
    """
    first = info["cases"][min(info["cases"])]
    record = info["status_record"]
    if record is not None:
        started, finished = record.get("started"), record.get("finished")
    else:
        starts = [case["collection_started"] for case in info["cases"].values()]
        ends = [case["collection_finished"] for case in info["cases"].values()]
        started = min(starts) if None not in starts else None
        finished = max(ends) if None not in ends else None
    runtime = first["runtime"]
    return {"path": info["path"], "decoding_profile": info["decoding_profile"], "repeat": info["repeat"],
            "repeat_seed": info["repeat_seed"], "seed_source": first["seed_source"],
            "model": info["model"], "model_digest": info["model_digest"],
            "runtime_version": runtime.get("version") if isinstance(runtime, dict) else runtime,
            "started": started, "finished": finished, "status": info["status"]}


def analyze_repeats(collections, packet_sources=(), batch_sources=()):
    """Compute the multi-repeat results as data, grouped by decoding profile, without writing any file.

    `collections` holds paths or `load_collection` results, each listed once.
    `packet_sources` holds (collection, R1 return, R2 return) triples for A/B/C
    packets, and each such collection must be one of `collections`.
    `batch_sources` holds (batch directory, R1 return, R2 return) triples for
    mixed batches. One rater return may serve only one source. ValueError is
    raised for these input errors, when one profile's collections use different
    model snapshots, and from the loaders (unknown output ID, invalid score, one
    return given twice, one output covered by two sources).

    Each profile's values come from that profile's outputs and ratings alone,
    so profiles never share a computation (7.11). Returns::

        {"collections": [{"path", "decoding_profile", "repeat", "repeat_seed", "seed_source",
                          "model", "model_digest", "runtime_version", "started", "finished",
                          "status"}, ...],                  # sorted by profile and repeat
         "profiles": {profile: {
             "repeats": [int, ...],                         # ascending
             "outputs": {OutputKey: bool},                  # planned_outputs, this profile
             "ratings": {OutputKey: {"R1": int | None, "R2": int | None}},  # merged, this profile
             "costs": {repeat: {arm: {...}}},               # repeat_costs
             "missing": {measure: tally},                   # missing_counts
             "agreement": {"by_repeat": {...}, "pooled": (exact, n, kappa)},  # agreement_by_repeat
             "differences": {(case, repeat): float},        # repeat_differences
             "cases": {case: {"mean", "n", "sd"}},          # case_summary
             "overall": float | None,                       # overall_estimate
             "counts": {...},                               # comparison_counts
             "identical_outputs": [OutputKey, ...],         # identical_outputs, this profile
             "identical_comparisons": [(case, repeat), ...],  # complete comparisons with one
         }}}
    """
    infos, owners = [], {}
    for collection in collections:
        info = _as_collection(collection)
        key = _collection_key(info["path"])
        if key in owners:
            raise ValueError(f"Collection {info['path']} is listed more than once.")
        owners[key] = info
        infos.append(info)
    if not infos:
        raise ValueError("Give at least one collection to analyze.")
    planned = planned_outputs(infos)
    snapshots = {}
    for info in infos:
        snapshots.setdefault(info["decoding_profile"], {}).setdefault(
            (info["model"], info["model_digest"]), info["path"])
    for profile, found in sorted(snapshots.items()):
        if len(found) > 1:
            raise ValueError(f"Collections of the {profile} profile use more than one model snapshot: "
                             + "; ".join(f"{path} uses {model} {digest}"
                                         for (model, digest), path in found.items()))
    packet_sources, batch_sources = list(packet_sources or ()), list(batch_sources or ())
    used = {}
    for index, (_, r1, r2) in enumerate(packet_sources + batch_sources):
        for packet in (r1, r2):
            if used.setdefault(_collection_key(packet), index) != index:
                raise ValueError(f"Rater return {packet} is supplied for more than one rating source.")
    sources = []
    for collection, r1, r2 in packet_sources:
        path = collection["path"] if isinstance(collection, dict) else collection
        info = owners.get(_collection_key(path))
        if info is None:
            raise ValueError(f"Packet ratings name collection {path}, which is not among the "
                             "collections to analyze.")
        sources.append(load_packet_ratings(info, r1, r2))
    for batch_dir, r1, r2 in batch_sources:
        sources.append(load_batch_ratings(batch_dir, r1, r2, infos))
    ratings = merge_ratings(sources)
    missing = missing_counts(planned, ratings)
    scores = output_scores(ratings)
    costs = repeat_costs(infos)
    identical = identical_outputs(infos)
    profiles = {}
    for profile, repeats in profile_repeats(planned).items():
        own_ratings = {key: value for key, value in ratings.items() if key.profile == profile}
        own_scores = {key: value for key, value in scores.items() if key.profile == profile}
        flagged = [key for key in identical if key.profile == profile]
        flagged_set = set(flagged)
        differences = repeat_differences(own_scores, profile, repeats)
        summary = case_summary(differences)
        profiles[profile] = {
            "repeats": repeats,
            "outputs": {key: done for key, done in planned.items() if key.profile == profile},
            "ratings": own_ratings,
            "costs": costs[profile],
            "missing": missing[profile],
            "agreement": agreement_by_repeat(own_ratings, profile, repeats),
            "differences": differences,
            "cases": summary,
            "overall": overall_estimate(summary),
            "counts": comparison_counts(differences, repeats),
            "identical_outputs": flagged,
            "identical_comparisons": [(case, repeat) for case, repeat in differences
                                      if any(OutputKey(profile, repeat, case, arm) in flagged_set
                                             for arm in COMPARISON_ARMS)],
        }
    rows = sorted((_collection_row(info) for info in infos),
                  key=lambda row: (row["decoding_profile"], row["repeat"]))
    return {"collections": rows, "profiles": profiles}


REPEAT_INTRO = (
    "Three synthetic case families and three prompt conditions, collected in repeats. Each decoding "
    "profile is reported on its own, and repeats are combined only within one profile. An output's "
    "score is the mean of the two raters' initial evidence scores. A case-repeat comparison is complete "
    "when the structured and evidence-only outputs both have two scores, and its difference is "
    "structured minus evidence-only. Each case mean averages that case's complete comparisons, and the "
    "overall estimate is the unweighted mean of the case means, so every contributing case carries "
    "equal weight. Durations cover completed requests, include model loading where applicable and "
    "depend on local machine conditions.")


def _join(items):
    """Join items for prose: "1", "1 and 2", "1, 2 and 3"."""
    items = [str(item) for item in items]
    if len(items) < 2:
        return "".join(items) or "none"
    return f"{', '.join(items[:-1])} and {items[-1]}"


def _ratio(tally):
    return f"{tally['missing']}/{tally['planned']}"


def _reported(entry, name, text):
    """Mark a summed cost when some completed responses did not report it."""
    reported, completed = entry["reported"][name], entry["completed"]
    return text if reported == completed else f"{text} ({reported} of {completed} reported)"


def _kappa_text(n, kappa):
    if not n:
        return "undefined, no rated pairs"
    return "undefined, expected disagreement is zero" if kappa is None else f"{kappa:.3f}"


def _render_profile(profile, result):
    """Report lines for one decoding profile of an `analyze_repeats` result."""
    repeats = result["repeats"]
    lines = ["", f"## Decoding profile: {profile}", "",
             f"{'Repeats' if len(repeats) > 1 else 'Repeat'} {_join(repeats)} of the {profile} profile. "
             "Every result in this section uses only these repeats.",
             "", "### Costs", "",
             "| Repeat | Condition | Attempts | Completed | Prompt tokens reported | Output tokens "
             "| Completed request seconds |",
             "|---:|---|---:|---:|---:|---:|---:|"]
    for repeat, by_arm in result["costs"].items():
        for arm, entry in by_arm.items():
            seconds = format(entry["seconds"], ".1f")
            lines.append(f"| {repeat} | {arm} | {entry['attempts']} | {entry['completed']} "
                         f"| {_reported(entry, 'prompt_tokens', str(entry['prompt_tokens']))} "
                         f"| {_reported(entry, 'output_tokens', str(entry['output_tokens']))} "
                         f"| {_reported(entry, 'seconds', seconds)} |")

    missing = result["missing"]
    lines.extend(["", "### Missing outputs and ratings", "",
                  "Each cell shows missing / planned. An output without a completed response also counts "
                  "as a missing rating for both raters.", "",
                  "| Condition | Outputs | R1 ratings | R2 ratings |", "|---|---:|---:|---:|"])
    for arm in ARMS:
        lines.append(f"| {arm} | "
                     + " | ".join(_ratio(missing[measure]["by_arm"][arm]) for measure in MISSING_MEASURES)
                     + " |")
    lines.append("| Total | " + " | ".join(_ratio(missing[measure]["total"]) for measure in MISSING_MEASURES)
                 + " |")
    notes = []
    for measure in MISSING_MEASURES:
        tally = missing[measure]
        count, planned = tally["total"]["missing"], tally["total"]["planned"]
        label = "outputs" if measure == "outputs" else f"{measure} ratings"
        if not count:
            continue
        if count == planned:
            notes.append("- No planned output has a completed response." if measure == "outputs"
                         else f"- {label} are missing for all {planned} planned outputs.")
        else:
            items = (f"repeat {key.repeat} {key.case}/{key.arm}" for key in tally["missing_keys"])
            notes.append(f"- Missing {label}: " + "; ".join(items) + ".")
    if notes:
        lines.extend([""] + notes)

    agreement_result = result["agreement"]
    lines.extend(["", "### Agreement on initial evidence scores", "",
                  "Rated pairs are outputs that both raters scored. Exact agreement counts pairs with equal "
                  "scores.", "",
                  "| Repeat | Rated pairs | Exact agreement | Linear-weighted Cohen's kappa |",
                  "|---|---:|---:|---:|"])
    groups = [(str(repeat), values) for repeat, values in agreement_result["by_repeat"].items()]
    for name, (exact, n, kappa) in groups + [("Pooled", agreement_result["pooled"])]:
        lines.append(f"| {name} | {n} | {exact} | {_kappa_text(n, kappa)} |")

    differences, summary, counts = result["differences"], result["cases"], result["counts"]
    lines.extend(["", "### Structured minus evidence-only differences", "",
                  "Each repeat cell is the structured output score minus the evidence-only output score, in "
                  "rubric points. A cell is not complete when either output lacks two scores.", "",
                  "| Case | " + " | ".join(f"Repeat {repeat}" for repeat in repeats)
                  + " | Complete / planned | Case mean | Within-case SD |",
                  "|---|" + "---:|" * (len(repeats) + 3)])
    for case in CASES:
        cells = []
        for repeat in repeats:
            value = differences.get((case, repeat))
            cells.append("not complete" if value is None else f"{value:+.2f}")
        entry, count = summary.get(case), counts["by_case"][case]
        cells.append(f"{count['complete']}/{count['planned']}")
        cells.append("not estimable" if entry is None else f"{entry['mean']:+.2f}")
        cells.append("not estimable" if entry is None or entry["sd"] is None else f"{entry['sd']:.2f}")
        lines.append(f"| {case} | " + " | ".join(cells) + " |")
    total, cases = counts["total"], counts["cases"]
    overall = result["overall"]
    if overall is None:
        estimate = (f"The overall estimate is not estimable: {cases['contributing']} of {cases['planned']} "
                    "cases have a complete comparison.")
    else:
        estimate = (f"Overall estimate {overall:+.2f} rubric points, averaging the case means of "
                    f"{cases['contributing']} of {cases['planned']} cases with equal weight.")
    lines.extend(["", f"{total['complete']} of {total['planned']} planned case-repeat comparisons are "
                  f"complete. {estimate}", "",
                  f"{len(result['identical_comparisons'])} of {total['complete']} complete comparisons include "
                  "a byte-identical output, meaning a structured or evidence-only output whose SHA-256 equals "
                  "that of the output for the same case and condition in an earlier repeat of this profile "
                  "among the supplied collections."])
    return lines


def render_repeats(analysis):
    """Render an `analyze_repeats` result as the Markdown multi-repeat report."""
    lines = ["# Pilot repeat analysis", "", REPEAT_INTRO, "", "## Collections", "",
             "| Decoding profile | Repeat | Seed | Model digest | Runtime version | Started | Finished | Status |",
             "|---|---:|---:|---|---|---|---|---|"]
    for row in analysis["collections"]:
        seed = row["repeat_seed"]
        if seed is None:
            seed = "not recorded"
        elif row["seed_source"]:
            seed = f"{seed} ({row['seed_source']})"
        lines.append(f"| {row['decoding_profile']} | {row['repeat']} | {seed} | {row['model_digest']} "
                     f"| {row['runtime_version'] or 'not recorded'} | {row['started'] or 'not recorded'} "
                     f"| {row['finished'] or 'not recorded'} | {row['status'] or 'no status file'} |")
    for profile, result in analysis["profiles"].items():
        lines.extend(_render_profile(profile, result))
    return "\n".join(lines)


def summarize_repeats(collections, packet_sources=(), batch_sources=()):
    """Return the Markdown multi-repeat report for `analyze_repeats` inputs, without writing any file.

    Sections: collections, then for each decoding profile its costs per repeat
    and condition, missing outputs and ratings with planned denominators,
    agreement per repeat and pooled, and the structured minus evidence-only
    differences with counts, case means, within-case SDs, the overall estimate
    and the number of complete comparisons that include a byte-identical output.
    """
    return render_repeats(analyze_repeats(collections, packet_sources, batch_sources))


def main(argv=None):
    """Print the single-collection report, or the multi-repeat report.

    One collection without --packet-ratings or --batch-ratings goes to the
    unchanged `summarize`, with or without --ratings. Several collections or a
    new ratings option go to `summarize_repeats`. Combining --ratings with
    either is a usage error (exit status 2, as for any argparse error). Input
    errors exit with status 1 and a one-line message.
    """
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="One collection, with or without --ratings, gives the single-collection report. Several "
               "collections, or --packet-ratings or --batch-ratings, give the multi-repeat report, which "
               "reports each decoding profile separately.")
    parser.add_argument("collections", nargs="+", type=Path, metavar="collection",
                        help="Collection to analyze")
    parser.add_argument("--ratings", nargs=2, metavar=("R1_PACKET", "R2_PACKET"), type=Path,
                        help="R1 and R2 returns of the rater packet of a single collection")
    parser.add_argument("--packet-ratings", nargs=3, action="append", type=Path,
                        metavar=("COLLECTION", "R1", "R2"),
                        help="R1 and R2 returns of the A/B/C rater packet of one listed collection; "
                             "repeat the option for each rated collection")
    parser.add_argument("--batch-ratings", nargs=3, action="append", type=Path,
                        metavar=("BATCH_DIR", "R1", "R2"),
                        help="R1 and R2 returns of one rating batch built with review_pilot.py --batch; "
                             "repeat the option for each batch")
    args = parser.parse_args(argv)
    packet_sources, batch_sources = args.packet_ratings or [], args.batch_ratings or []
    repeats_mode = len(args.collections) > 1 or bool(packet_sources or batch_sources)
    if repeats_mode and args.ratings is not None:
        parser.error("--ratings applies to a single collection; in multi-repeat mode give "
                     "--packet-ratings COLLECTION R1 R2 instead")
    try:
        if repeats_mode:
            print(summarize_repeats(args.collections, packet_sources, batch_sources))
        else:
            print(summarize(args.collections[0], args.ratings))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Pilot analysis error: {error}\n")


if __name__ == "__main__":
    main()
