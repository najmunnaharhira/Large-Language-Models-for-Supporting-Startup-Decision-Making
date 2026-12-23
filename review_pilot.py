"""Verify a revised pilot collection and build a masked packet for later scoring."""

import argparse
import csv
import hashlib
from itertools import combinations
import json
import os
from secrets import SystemRandom
import shutil
from pathlib import Path

from collect_pilot import (ARMS, CASES, DIGEST, MODEL, PROFILES, STATUS_FILE, read_series_info,
                          repeat_seed)
from workflow import FIELDS, ROOT


RATERS = ("R1", "R2")
# Batch layout read by analyze_pilot.load_batch_ratings; keep the two modules in step.
BATCH_KEY = "private-batch-key.csv"
BATCH_KEY_FIELDS = ("output_id", "case", "repeat", "decoding_profile", "collection_path",
                    "case_manifest_sha256", "label", "arm", "output_sha256")
BATCH_REVIEW = "Batch review.md"
BATCH_ALPHABET = "CDFGHJKMNPQRTVWXY34679"
BATCH_ID_LENGTH = 4
CLAIM_NOTES_HEADER = "case,output_id,rater,claim_text,evidence_ids,support_label,rationale\n"
RESPONSE_NOTES_HEADER = ("case,output_id,rater,deferral_judgment,feasible_next_action,severe_failure_text,"
                         "rationale,review_minutes,condition_guess\n")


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


def _collection_key(path):
    """Identify a collection directory however its path is spelled."""
    return os.path.normcase(str(Path(path).resolve()))


def find_identical(series):
    """Return the outputs that are byte-identical between repeats of one repeat series.

    `series` lists `check_collection` results. From each collection the recorded prior
    collection is followed back to repeat 1, and each prior is verified with
    `check_collection`, so repeats 2 and 3 are also compared with repeat 1 when only they
    are supplied (Requirement 3.1). Collections are identified by resolved directory path:
    a collection supplied twice or reached through several chains is compared once.

    Returns a sorted list of `(case, arm, later_repeat, earlier_repeat)` tuples, one for
    every pair of repeats with `earlier_repeat < later_repeat` whose outputs for that case
    and arm have equal bytes (Requirement 3.2). Only completed outputs are compared:
    `check_collection` refuses a collection in which any case and arm lacks a completed
    response, so the newline placeholder of a failed pair never enters the comparison.
    Equal SHA-256 digests from `check_collection` select the candidate pairs, and each
    candidate is confirmed by comparing the file bytes.

    Nothing is written. A prior that cannot be read or verified, or that no longer matches
    the repeat and manifest digests recorded for it, raises ValueError naming the prior
    and the collection that records it. This matches `check_collection`, which refuses a
    missing or changed prior manifest: a comparison without every earlier repeat could
    miss an identical pair. ValueError is also raised when the collections mix decoding
    profiles or two collections have the same repeat number, because the returned tuples
    could not say which collection they refer to.
    """
    gathered = {}
    for checked in series:
        gathered.setdefault(_collection_key(checked["path"]), checked)
    pending = list(gathered.values())
    while pending:
        later = pending.pop()
        follows = later["follows"]
        if follows is None:
            continue
        key = _collection_key(follows["path"])
        prior = gathered.get(key)
        if prior is None:
            try:
                prior = check_collection(follows["path"])
            except (ValueError, OSError, KeyError) as error:
                raise ValueError(f"Prior collection {follows['path']} of {later['path']} "
                                 f"cannot be verified: {error}") from error
            gathered[key] = prior
            pending.append(prior)
        digests = {case: info["manifest_sha256"] for case, info in prior["cases"].items()}
        if prior["repeat"] != follows["repeat"] or digests != follows["manifest_sha256"]:
            raise ValueError(f"Prior collection {follows['path']} no longer matches repeat "
                             f"{follows['repeat']} as recorded by {later['path']}")
    collections = sorted(gathered.values(), key=lambda checked: checked["repeat"])
    profiles = {}
    for checked in collections:
        profiles.setdefault(checked["profile"], checked["path"])
    if len(profiles) > 1:
        raise ValueError("Collections from different decoding profiles are not one repeat series: "
                         + "; ".join(f"{path} is {profile}" for profile, path in sorted(profiles.items())))
    for earlier, later in zip(collections, collections[1:]):
        if earlier["repeat"] == later["repeat"]:
            raise ValueError(f"Collections {earlier['path']} and {later['path']} are both "
                             f"repeat {later['repeat']}")
    pairs = []
    for earlier, later in combinations(collections, 2):
        for case in CASES:
            for arm in ARMS:
                first = earlier["cases"][case]["arms"][arm]
                second = later["cases"][case]["arms"][arm]
                if (first["output_sha256"] == second["output_sha256"]
                        and Path(first["output"]).read_bytes() == Path(second["output"]).read_bytes()):
                    pairs.append((case, arm, later["repeat"], earlier["repeat"]))
    return sorted(pairs)


def _repeat_list(repeats):
    """Format repeat numbers for prose: "repeat 1", "repeats 1 and 2", "repeats 1, 2 and 3"."""
    numbers = [str(repeat) for repeat in repeats]
    if len(numbers) == 1:
        return f"repeat {numbers[0]}"
    return f"repeats {', '.join(numbers[:-1])} and {numbers[-1]}"


def _rubric_text():
    """Return the rater instructions for `rubric.md`, taken from the framework and the protocol."""
    framework = (ROOT / "research-pack/04_EVALUATION_FRAMEWORK.md").read_text(encoding="utf-8")
    anchors = framework.split("## 3. Primary rubric", 1)[1].split("**Primary score:**", 1)[0].strip()
    safety = framework.split("## 10. Safety gates", 1)[1].split("A candidate prompt", 1)[0].strip()
    protocol = (ROOT / "research-pack/11_PILOT_PROTOCOL.md").read_text(encoding="utf-8")
    examples = protocol.split("## Rater calibration for these pilot families", 1)[1].split("Give each rater", 1)[0].strip()
    return (
        "# Independent pilot scoring\n\nWork in your own copy. Complete your assigned rater rows. "
        "Use each case packet to check material claims. Evidence fidelity is the primary item. "
        "Enter 1 if any high-severity criterion below applies and 0 otherwise. Record the triggering "
        "text. In claim-notes.csv, enter one row per material factual claim and label it supported, "
        "unsupported or contradicted. Use response-notes.csv once per output to explain any deferral "
        "and assess the feasibility of its proposed next action. Record your condition guess last.\n\n"
        + anchors + "\n\n" + safety + "\n\n## Pilot case examples\n\n" + examples + "\n"
    )


def _write_shared_files(masked, rubric):
    """Write `rubric.md` and the two blank note sheets at the top of a rater packet."""
    (masked / "rubric.md").write_text(rubric, encoding="utf-8")
    (masked / "claim-notes.csv").write_text(CLAIM_NOTES_HEADER, encoding="utf-8")
    (masked / "response-notes.csv").write_text(RESPONSE_NOTES_HEADER, encoding="utf-8")


def review(root):
    """Verify one collection and write `Collection review.md` and `rater-packet/` inside it.

    Repeat 1 and legacy collections get today's table and packet. For a repeat above 1,
    `find_identical` compares each output with the same case and condition in every
    earlier repeat of the recorded chain, and the table gains an "Identical to earlier
    repeat" column listing the earlier repeats with byte-identical text (Requirement 3.2).
    The packet is built the same way for every repeat. A prior anywhere in the chain that
    cannot be read or verified raises ValueError before anything is written, as
    `check_collection` does for a missing or changed prior manifest, so a written review
    never leaves out a comparison.
    """
    root = Path(root)
    checked = check_collection(root)
    repeat = checked["repeat"]
    identical = None
    if repeat > 1:
        identical = {}
        for case, condition, later, earlier in find_identical([checked]):
            if later == repeat:
                identical.setdefault((case, condition), []).append(earlier)
    table = ["# Revised pilot collection", "",
             "One local Llama 3 snapshot, three synthetic cases, one response per prompt and case. "
             "Token counts describe response length. Independent scoring is deferred.", ""]
    header = ["| Case | Condition | Masked response | Attempts | Output tokens | Finish |",
              "|---|---|---|---:|---:|---|"]
    if identical is not None:
        table.extend([f"Repeat {repeat} of the {checked['profile']} decoding profile, seed {checked['seed']}. "
                      "Each output was compared byte for byte with the output for the same case and "
                      f"condition in {_repeat_list(range(1, repeat))}. The last column lists the earlier "
                      "repeats with identical text.", ""])
        header = [header[0] + " Identical to earlier repeat |", header[1] + "---|"]
    table.extend(header)
    packet_files = []
    for case in CASES:
        info = checked["cases"][case]
        packet_files.extend([info["packet"], info["ratings"]])
        for label, condition in sorted(info["mapping"].items()):
            arm = info["arms"][condition]
            output = arm["output"]
            packet_files.append(output)
            row = (f"| {case} | {condition} | [{label}]({case}/{output.name}) | {arm['attempts']} "
                   f"| {arm['eval_count']} | {arm['done_reason']} |")
            if identical is not None:
                row += f" {', '.join(map(str, identical.get((case, condition), []))) or 'none'} |"
            table.append(row)
    masked = root / "rater-packet"
    masked.mkdir(exist_ok=False)
    for source in packet_files:
        dest = masked / source.parent.name
        dest.mkdir(exist_ok=True)
        shutil.copyfile(source, dest / source.name)
    _write_shared_files(masked, _rubric_text())
    (root / "Collection review.md").write_text("\n".join(table) + "\n", encoding="utf-8")


def _within(path, folder):
    """Return True when `path` is `folder` or lies below it, however either path is spelled."""
    path, folder = _collection_key(path), _collection_key(folder)
    return path == folder or path.startswith(os.path.join(folder, ""))


def _series_roots(checked):
    """Return the given collections and every prior their chains record, each once.

    Called after `find_identical` has verified the chains, so every prior can be read.
    """
    roots, pending = {}, [result["path"] for result in checked]
    while pending:
        path = Path(pending.pop())
        key = _collection_key(path)
        if key in roots:
            continue
        roots[key] = path
        for case in read_series_info(path)["cases"].values():
            follows = case["follows"]
            if isinstance(follows, dict) and follows.get("path"):
                pending.append(follows["path"])
    return list(roots.values())


def _draw_id(rng, taken):
    """Draw an output ID from `BATCH_ALPHABET` with `rng`, redrawing while it is in `taken`."""
    while True:
        output_id = "".join(rng.choice(BATCH_ALPHABET) for _ in range(BATCH_ID_LENGTH))
        if output_id not in taken:
            return output_id


def build_batch(collections, batch_dir, allow_identical=False, rng=SystemRandom()):
    """Verify collections of one repeat series and write them as one masked rating batch.

    Every check runs before `batch_dir` is created, so a refused batch leaves nothing
    behind (Requirement 6.6), and nothing is written inside the collections or the priors
    their chains record (5.5). ValueError is raised when:

    - `batch_dir` already exists or lies inside a collection of the series;
    - no collection is given, or a collection is listed twice or fails `check_collection`;
    - the collections mix decoding profiles or model digests, share a repeat number, or
      hold different case packet texts for one case;
    - a prior recorded in a chain cannot be verified, or the chains do not form one series
      (`find_identical`);
    - an output of a batched repeat has the same bytes as the output for its case and
      condition in an earlier repeat of the series (`find_identical`) and `allow_identical`
      is false (3.3). The message names each case, condition and pair of repeats.

    Files written, each by explicit path so no `private-` file reaches the packet (6.1):

        batch_dir/rater-packet/{case}/01-discover.md    case packet, copied verbatim
        batch_dir/rater-packet/{case}/output-{ID}.txt   each output, copied verbatim
        batch_dir/rater-packet/{case}/ratings.csv       workflow.FIELDS header, R1 rows then R2 rows
        batch_dir/rater-packet/rubric.md, claim-notes.csv, response-notes.csv   as in single mode
        batch_dir/private-batch-key.csv                 BATCH_KEY_FIELDS, one row per output (6.5)
        batch_dir/Batch review.md                       repeat, case, condition, ID, attempts,
                                                        output tokens, finish and identical flags

    Packet file names and score sheets hold only case names, fixed file names, output IDs
    and rater codes, never a repeat number, collection path, label or condition (6.3). In
    the key, `collection_path` is the resolved POSIX path and `case_manifest_sha256` the
    SHA-256 of the case's `private-run.json`, which `analyze_pilot.load_batch_ratings`
    uses to join the returns.

    `rng` defaults to the operating system random source (6.2, 6.4); None also selects it.
    It makes every random draw, in a fixed order so a seeded `random.Random` reproduces a
    batch whatever order the collections are listed in. First one ID per
    output, for collections in ascending repeat order, cases in `CASES` order and conditions
    in `ARMS` order: four `rng.choice` draws from `BATCH_ALPHABET`, repeated while the ID is
    already taken. Then one `rng.shuffle` per case, cases in `CASES` order, of that case's
    outputs in draw order; the result is the row order of both raters in `ratings.csv`.
    Four-character IDs never equal the labels A, B and C.

    Returns `batch_dir`.
    """
    batch_dir = Path(batch_dir)
    rng = SystemRandom() if rng is None else rng
    if os.path.lexists(batch_dir):
        raise ValueError(f"Batch directory already exists: {batch_dir}; choose a new directory")
    roots, seen = [], {}
    for path in collections:
        root = Path(path)
        key = _collection_key(root)
        if key in seen:
            raise ValueError(f"Collection {root} is listed more than once")
        seen[key] = root
        roots.append(root)
    if not roots:
        raise ValueError("A batch needs at least one collection")
    checked = []
    for root in roots:
        try:
            checked.append(check_collection(root))
        except (ValueError, OSError, KeyError) as error:
            raise ValueError(f"Collection {root} cannot be verified: {error}") from error
    checked.sort(key=lambda result: result["repeat"])
    for field, name in (("profile", "decoding profile"), ("model_digest", "model digest")):
        found = {}
        for result in checked:
            found.setdefault(str(result[field]), result["path"])
        if len(found) > 1:
            raise ValueError(f"Collections in one batch must share one {name}: "
                             + "; ".join(f"{path} has {value}" for value, path in sorted(found.items())))
    for earlier, later in zip(checked, checked[1:]):
        if earlier["repeat"] == later["repeat"]:
            raise ValueError(f"Collections {earlier['path']} and {later['path']} are both "
                             f"repeat {later['repeat']}")
    # Each case folder of the packet holds one copy of the case packet for every repeat.
    for case in CASES:
        first = checked[0]["cases"][case]["packet"]
        for result in checked[1:]:
            other = result["cases"][case]["packet"]
            if other.read_text(encoding="utf-8").strip() != first.read_text(encoding="utf-8").strip():
                raise ValueError(f"Case packet {case}/01-discover.md differs between {checked[0]['path']} "
                                 f"and {result['path']}")
    pairs = find_identical(checked)  # also verifies every prior in the recorded chains
    for root in _series_roots(checked):
        if _within(batch_dir, root):
            raise ValueError(f"Batch directory {batch_dir} lies inside collection {root}; "
                             "choose a directory outside the collections")
    repeats = [result["repeat"] for result in checked]
    # Pairs between two earlier repeats outside the batch put no batched output at issue.
    identical = [pair for pair in pairs if pair[2] in repeats]
    if identical and not allow_identical:
        raise ValueError("Outputs byte-identical to an earlier repeat: "
                         + "; ".join(f"{case}/{arm} in repeat {later} matches repeat {earlier}"
                                     for case, arm, later, earlier in identical)
                         + ". Use --allow-identical to batch them anyway")
    rubric = _rubric_text()

    entries, taken = [], set()
    for result in checked:
        collection_path = Path(result["path"]).resolve().as_posix()
        for case in CASES:
            info = result["cases"][case]
            for arm in ARMS:
                details = info["arms"][arm]
                output_id = _draw_id(rng, taken)
                taken.add(output_id)
                entries.append({
                    "id": output_id, "repeat": result["repeat"], "case": case, "arm": arm,
                    "details": details,
                    "key": {"output_id": output_id, "case": case, "repeat": result["repeat"],
                            "decoding_profile": result["profile"], "collection_path": collection_path,
                            "case_manifest_sha256": info["manifest_sha256"], "label": details["label"],
                            "arm": arm, "output_sha256": details["output_sha256"]}})
    sheets = {}
    for case in CASES:
        sheets[case] = [entry for entry in entries if entry["case"] == case]
        rng.shuffle(sheets[case])

    flags = {}
    for case, arm, later, earlier in identical:
        flags.setdefault((later, case, arm), []).append(earlier)
    lines = ["# Pilot rating batch", "",
             f"{len(entries)} outputs from {_repeat_list(repeats)} of the {checked[0]['profile']} decoding "
             f"profile, model {MODEL} with digest {checked[0]['model_digest']}. Give raters only "
             "rater-packet/, where each case lists its outputs in a random order under fresh "
             f"four-character IDs. This review and {BATCH_KEY} link each ID to its repeat and "
             "condition and stay with the coordinator.", "",
             "| Repeat | Seed | Collection |", "|---:|---:|---|"]
    lines.extend(f"| {result['repeat']} | {result['seed']} | {Path(result['path']).resolve().as_posix()} |"
                 for result in checked)
    lines.extend(["", "Each output was compared byte for byte with the output for the same case and "
                  "condition in every earlier repeat of the series. The last column lists the earlier "
                  "repeats with identical text.", ""])
    if flags:
        lines.extend([f"{len(flags)} of {len(entries)} outputs are identical to an earlier repeat and "
                      "were included because identical outputs were allowed.", ""])
    lines.extend(["| Repeat | Case | Condition | Output ID | Attempts | Output tokens | Finish "
                  "| Identical to earlier repeat |",
                  "|---:|---|---|---|---:|---:|---|---|"])
    for entry in entries:
        details = entry["details"]
        earlier = flags.get((entry["repeat"], entry["case"], entry["arm"]), [])
        lines.append(f"| {entry['repeat']} | {entry['case']} | {entry['arm']} "
                     f"| [{entry['id']}](rater-packet/{entry['case']}/output-{entry['id']}.txt) "
                     f"| {details['attempts']} | {details['eval_count']} | {details['done_reason']} "
                     f"| {', '.join(map(str, earlier)) or 'none'} |")

    packet = batch_dir / "rater-packet"
    batch_dir.mkdir(parents=True)
    packet.mkdir()
    for case in CASES:
        folder = packet / case
        folder.mkdir()
        # One copy serves every repeat; the checks above confirmed the packets agree.
        shutil.copyfile(checked[0]["cases"][case]["packet"], folder / "01-discover.md")
        # Outputs are copied in score-sheet order, so file creation order reveals nothing more.
        for entry in sheets[case]:
            shutil.copyfile(entry["details"]["output"], folder / f"output-{entry['id']}.txt")
        with (folder / "ratings.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(FIELDS)
            for rater in RATERS:
                for entry in sheets[case]:
                    writer.writerow([entry["id"], rater, *[""] * (len(FIELDS) - 2)])
    _write_shared_files(packet, rubric)
    with (batch_dir / BATCH_KEY).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, BATCH_KEY_FIELDS)
        writer.writeheader()
        writer.writerows(entry["key"] for entry in entries)
    (batch_dir / BATCH_REVIEW).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return batch_dir


def main(argv=None):
    """Review one collection, or build one rating batch from several with --batch.

    Two combinations are usage errors (exit status 2, as for any argparse error) because
    single mode reviews one collection and only lists identical outputs: several
    collections without --batch, and --allow-identical without --batch.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("collections", nargs="+", type=Path, metavar="collection",
                        help="Collection to verify. Without --batch, give one collection; its "
                             "review and rater-packet/ are written inside it")
    parser.add_argument("--batch", type=Path, default=None, metavar="DIR",
                        help="New directory for one masked rating batch of all given collections")
    parser.add_argument("--allow-identical", action="store_true",
                        help="With --batch, include outputs byte-identical to an earlier repeat")
    args = parser.parse_args(argv)
    if args.batch is None and len(args.collections) > 1:
        parser.error("several collections need --batch DIR; single mode reviews one collection")
    if args.batch is None and args.allow_identical:
        parser.error("--allow-identical needs --batch DIR; single mode only lists identical outputs")
    try:
        if args.batch is None:
            review(args.collections[0])
        else:
            build_batch(args.collections, args.batch, allow_identical=args.allow_identical)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"Pilot review error: {error}\n")


if __name__ == "__main__":
    main()
