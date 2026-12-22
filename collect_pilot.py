"""Collect the revised synthetic pilot using the original local Ollama snapshot."""

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

from workflow import ROOT, prepare, render_prompt


MODEL = "llama3:latest"
DIGEST = "365c0bd3c000a25d28ddbf732fe1c6add414de7275464c4e4d1c3b5fcb5d8ad1"
CASES = ("feature", "pricing", "segmentation")
ARMS = ("baseline", "evidence-only", "structured")
GREEDY_REPEAT_WARNING = ("Warning: repeats at temperature 0 are expected to reproduce earlier "
                         "text word for word; use --profile sampled for sampling variation.")
PROFILES = {
    "greedy": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 768},
    "sampled": {"temperature": 0.8, "top_k": 40, "top_p": 0.9, "seed": 42,
                "num_ctx": 4096, "num_predict": 768},
}
OPTIONS = PROFILES["greedy"]  # kept for review_pilot imports
PER_REPEAT_SEED = {"greedy": False, "sampled": True}
STATUS_FILE = "collection-status.json"


def repeat_seed(profile, repeat, manual=None):
    """Return (seed, seed_source) for one repeat of a decoding profile.

    A manual seed always wins. Profiles with a per-repeat seed use
    base seed + repeat - 1; other profiles keep their base seed.
    """
    if profile not in PROFILES:
        raise ValueError(f"Unknown decoding profile: {profile}")
    if isinstance(repeat, bool) or not isinstance(repeat, int) or repeat < 1:
        raise ValueError(f"Repeat must be an integer of at least 1, got {repeat!r}")
    if manual is not None:
        if isinstance(manual, bool) or not isinstance(manual, int):
            raise ValueError(f"Seed must be an integer, got {manual!r}")
        return manual, "manual"
    base = PROFILES[profile]["seed"]
    if PER_REPEAT_SEED[profile]:
        return base + repeat - 1, "derived"
    return base, "profile"


def read_series_info(collection):
    """Read repeat-series information from a collection without modifying it.

    Legacy manifests without repeat fields are normalized to repeat 1, the
    greedy profile, the seed recorded in settings and no prior collection.
    Returns collection-level fields plus one entry per case folder.
    """
    collection = Path(collection)
    if not collection.is_dir():
        raise ValueError(f"Collection not found: {collection}")
    status_path = collection / STATUS_FILE
    status = json.loads(status_path.read_text(encoding="utf-8")) if status_path.is_file() else None
    cases = {}
    for folder in sorted(p for p in collection.iterdir() if p.is_dir()):
        manifest_file = folder / "private-run.json"
        if not manifest_file.is_file():
            continue
        raw = manifest_file.read_bytes()
        manifest = json.loads(raw.decode("utf-8"))
        settings = manifest.get("settings") or {}
        cases[folder.name] = {
            "repeat": manifest.get("repeat", 1),
            "decoding_profile": manifest.get("decoding_profile", "greedy"),
            "repeat_seed": manifest.get("repeat_seed", settings.get("seed")),
            "seed_source": manifest.get("seed_source"),
            "follows": manifest.get("follows"),
            "model": manifest.get("model"),
            "model_digest": manifest.get("model_digest"),
            "settings": settings,
            "prompt_sha256": manifest.get("prompt_sha256", {}),
            "mapping": manifest.get("mapping", {}),
            "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        }
    if not cases:
        raise ValueError(f"No case manifests found in {collection}")
    info = {"path": str(collection), "status": status["status"] if status else None,
            "status_record": status, "cases": cases, "case_set": sorted(cases)}
    for field in ("repeat", "decoding_profile", "model", "model_digest"):
        values = {json.dumps(case[field]) for case in cases.values()}
        if len(values) != 1:
            raise ValueError(f"Case manifests in {collection} disagree on {field}")
        info[field] = next(iter(cases.values()))[field]
    return info


def api(endpoint, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request("http://127.0.0.1:11434/api/" + endpoint, data=data,
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=900) as response:
        return json.load(response)


@dataclass(frozen=True)
class Plan:
    """Checked settings for one collection, produced before anything is written."""
    root: Path
    repeat: int
    profile: str
    options: dict          # full Ollama options including the repeat seed
    seed_source: str       # "profile", "derived" or "manual"
    follows: dict | None   # {"path", "repeat", "manifest_sha256": {case: hex}}
    runtime: dict
    warnings: list


def packet_for(case):
    return (ROOT / f"research-pack/pilot-{case}-v2.md").read_text(encoding="utf-8")


def prompt_hashes(arm, packet):
    """SHA-256 values a prompt file can have as `workflow.prepare` writes it.

    `workflow.write` appends a newline and `Path.write_text` translates newlines to the
    platform line ending, so both the LF and the CRLF byte forms are accepted.
    """
    text = render_prompt(arm, packet) + "\n"
    return {hashlib.sha256(form.encode("utf-8")).hexdigest()
            for form in (text, text.replace("\n", "\r\n"))}


def plan_collection(root, repeat=1, profile="greedy", follows=None, seed=None, api=api):
    """Run every preflight check for a collection and return its Plan.

    Reads the API, the case packets and the prior collection only; writes nothing.
    Raises ValueError on any failed check.
    """
    root = Path(root)
    if root.exists():
        status_path = root / STATUS_FILE
        if status_path.is_file():
            state = json.loads(status_path.read_text(encoding="utf-8")).get("status")
            state = state if state in ("complete", "incomplete") else "no status"
        else:
            state = "no status"
        raise ValueError(f"Run directory already exists: {root} (status: {state}); "
                         "choose a new directory")
    repeat_value, seed_source = repeat_seed(profile, repeat, seed)
    if not any(m.get("name") == MODEL and m.get("digest") == DIGEST
               for m in api("tags").get("models", [])):
        raise ValueError("The pilot model snapshot is unavailable.")
    runtime = api("version")
    if repeat > 1 and follows is None:
        raise ValueError(f"Repeat {repeat} requires --follows with the repeat-{repeat - 1} collection")
    options = dict(PROFILES[profile], seed=repeat_value)
    prior = None
    if follows is not None:
        follows = Path(follows)
        info = read_series_info(follows)
        if info["status"] == "incomplete":
            raise ValueError(f"Prior collection {follows} is incomplete")
        if info["repeat"] != repeat - 1:
            raise ValueError(f"Prior collection {follows} is repeat {info['repeat']}, "
                             f"expected repeat {repeat - 1}")
        if info["model"] != MODEL or info["model_digest"] != DIGEST:
            raise ValueError(f"Prior collection {follows} uses a different model or digest")
        if info["decoding_profile"] != profile:
            raise ValueError(f"Prior collection {follows} uses profile "
                             f"{info['decoding_profile']}, not {profile}")
        if info["case_set"] != sorted(CASES):
            raise ValueError(f"Prior collection {follows} has cases {info['case_set']}, "
                             f"expected {sorted(CASES)}")
        for case in CASES:
            settings = info["cases"][case]["settings"]
            for key in ("num_ctx", "num_predict"):
                if settings.get(key) != options[key]:
                    raise ValueError(f"Prior collection {follows} uses a different {key} for {case}")
            recorded = info["cases"][case]["prompt_sha256"]
            packet = packet_for(case)
            for arm in ARMS:
                name = f"03-{arm}.txt"
                if recorded.get(name) not in prompt_hashes(arm, packet):
                    raise ValueError(f"Prompt {case}/{name} differs from prior collection {follows}")
        prior = {"path": follows.resolve().as_posix(), "repeat": info["repeat"],
                 "manifest_sha256": {case: info["cases"][case]["manifest_sha256"] for case in CASES}}
    else:
        for case in CASES:
            packet_for(case)  # fail before creating anything if a packet is missing
    warnings = [GREEDY_REPEAT_WARNING] if profile == "greedy" and repeat > 1 else []
    return Plan(root=root, repeat=repeat, profile=profile, options=options,
                seed_source=seed_source, follows=prior, runtime=runtime, warnings=warnings)


def save(path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def collect(root, repeat=1, profile="greedy", follows=None, seed=None, api=api, now=utc_now):
    """Collect one repeat into a new run directory and return its path.

    All preflight checks run in `plan_collection` before the directory is created.
    The status file is written as `incomplete` first and set to `complete` only when
    every case and arm has a completed response.
    """
    plan = plan_collection(root, repeat=repeat, profile=profile, follows=follows, seed=seed, api=api)
    root = plan.root
    for warning in plan.warnings:
        print(warning, file=sys.stderr, flush=True)
    started = now()
    root.mkdir(parents=True, exist_ok=False)
    status_file = root / STATUS_FILE
    status = {"status": "incomplete", "repeat": plan.repeat, "decoding_profile": plan.profile,
              "started": started, "finished": None, "missing": []}
    save(status_file, status)
    missing = []
    for case in CASES:
        folder = root / case
        prepare(folder, packet_for(case), evidence_only=True)
        manifest_file = folder / "private-run.json"
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        case_follows = None
        if plan.follows is not None:
            case_follows = {"path": plan.follows["path"], "repeat": plan.follows["repeat"],
                            "manifest_sha256": plan.follows["manifest_sha256"][case]}
        manifest.update(model=MODEL, model_digest=DIGEST, settings=dict(plan.options),
                        runtime=plan.runtime, tools=[], prior_messages=0,
                        provenance="Synthetic formative pilot v2", repeat=plan.repeat,
                        decoding_profile=plan.profile, repeat_seed=plan.options["seed"],
                        seed_source=plan.seed_source, follows=case_follows,
                        collection_started=started, collection_finished=None)
        save(manifest_file, manifest)
        for label, arm in sorted(manifest["mapping"].items()):
            prompt = (folder / f"03-{arm}.txt").read_text(encoding="utf-8").rstrip()
            payload = {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                       "options": dict(plan.options), "stream": False}
            for attempt in (1, 2):
                path = folder / f"private-{label}-attempt-{attempt}.json"
                record = {"request": payload, "started": now(),
                          "retry_of": None if attempt == 1 else f"private-{label}-attempt-1.json",
                          "status": "started"}
                save(path, record)
                try:
                    response = api("chat", payload)
                    record["response"] = response
                    if not response.get("done") or not response["message"]["content"].strip():
                        raise ValueError("Incomplete response")
                except (OSError, ValueError, KeyError) as error:
                    record.update(status="failed", error=str(error))
                else:
                    record["status"] = "completed"
                record["finished"] = now()
                save(path, record)
                if record["status"] == "completed":
                    (folder / f"output-{label}.txt").write_text(response["message"]["content"], encoding="utf-8")
                    print(case, arm, response.get("done_reason"), flush=True)
                    break
            else:
                missing.append(f"{case}/{arm}")
        manifest["collection_finished"] = now()
        save(manifest_file, manifest)
    if missing:
        status["missing"] = missing
        save(status_file, status)
        print(f"Collection incomplete: {root}\n"
              "collect into a new directory; this folder is kept for the audit trail",
              file=sys.stderr, flush=True)
        raise RuntimeError("No completed response for " + ", ".join(missing))
    status.update(status="complete", finished=now(), missing=[])
    save(status_file, status)
    return root


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="New private directory for the collection")
    parser.add_argument("--profile", choices=sorted(PROFILES), default="greedy",
                        help="Decoding profile (default: greedy)")
    parser.add_argument("--repeat", type=int, default=1,
                        help="Repeat number of this collection (default: 1)")
    parser.add_argument("--follows", type=Path, default=None,
                        help="Prior collection this repeat follows (required for repeat 2 and above)")
    parser.add_argument("--seed", type=int, default=None,
                        help="Manual seed overriding the profile seed rule")
    args = parser.parse_args(argv)
    try:
        collect(args.run_dir, repeat=args.repeat, profile=args.profile,
                follows=args.follows, seed=args.seed)
    except (ValueError, OSError, RuntimeError) as error:
        parser.exit(1, f"Pilot collection error: {error}\n")


if __name__ == "__main__":
    main()
