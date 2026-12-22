"""Shared fixtures for the pilot tests: a fake Ollama API, legacy collections and rater returns."""

import csv
import hashlib
import json
from pathlib import Path

from collect_pilot import DIGEST, MODEL, OPTIONS
from workflow import FIELDS, ROOT, render_prompt


CASES = ("feature", "pricing", "segmentation")
ARMS = ("baseline", "evidence-only", "structured")
RUNTIME = {"version": "0.0.0-fake"}
TIMESTAMP = "2026-12-01T10:00:00+00:00"

# Fixed label assignments so legacy reports are deterministic.
LEGACY_MAPPING = {
    "feature": {"A": "structured", "B": "baseline", "C": "evidence-only"},
    "pricing": {"A": "baseline", "B": "evidence-only", "C": "structured"},
    "segmentation": {"A": "evidence-only", "B": "structured", "C": "baseline"},
}
# Case and arm pairs whose first legacy attempt failed and second completed.
LEGACY_RETRIES = (("pricing", "structured"),)
# Initial evidence scores per rater, case and arm.
LEGACY_EVIDENCE = {
    "R1": {"feature": {"baseline": 2, "evidence-only": 3, "structured": 4},
           "pricing": {"baseline": 2, "evidence-only": 4, "structured": 4},
           "segmentation": {"baseline": 1, "evidence-only": 3, "structured": 5}},
    "R2": {"feature": {"baseline": 3, "evidence-only": 3, "structured": 5},
           "pricing": {"baseline": 2, "evidence-only": 3, "structured": 4},
           "segmentation": {"baseline": 2, "evidence-only": 2, "structured": 4}},
}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def packet_text(case):
    return (ROOT / f"research-pack/pilot-{case}-v2.md").read_text(encoding="utf-8")


def fake_response(payload):
    """Return a completed chat response derived from the prompt, temperature and seed."""
    prompt = payload["messages"][-1]["content"]
    options = payload.get("options", {})
    key = json.dumps([prompt, options.get("temperature"), options.get("seed")])
    digest = hashlib.sha256(key.encode()).hexdigest()
    return {
        "model": payload["model"], "done": True, "done_reason": "stop",
        "message": {"role": "assistant", "content": f"Synthetic response {digest[:24]}.\nE1 is cited."},
        "prompt_eval_count": 200 + int(digest[:4], 16) % 300,
        "eval_count": 100 + int(digest[4:8], 16) % 600,
        "total_duration": 1_000_000_000 + int(digest[8:16], 16) % 30_000_000_000,
    }


class FakeOllama:
    """Callable stand-in for `collect_pilot.api` that never opens a network connection.

    `failures` maps `(case, label, attempt)` to an exception to raise or a dict to return
    as the chat response. The current case, label and attempt are read from the single
    attempt record with status `started` under `root`, which the collector writes before
    each request.
    """

    def __init__(self, root=None, failures=None, models=None, version=None):
        self.root = Path(root) if root is not None else None
        self.failures = dict(failures or {})
        self.models = models if models is not None else [{"name": MODEL, "digest": DIGEST}]
        self.runtime = version if version is not None else dict(RUNTIME)
        self.calls = []

    def __call__(self, endpoint, payload=None):
        self.calls.append((endpoint, payload))
        if endpoint == "tags":
            return {"models": [dict(m) for m in self.models]}
        if endpoint == "version":
            return dict(self.runtime)
        if endpoint == "chat":
            return self.chat(payload)
        raise ValueError(f"Unexpected endpoint {endpoint}")

    def chat_calls(self):
        return [payload for endpoint, payload in self.calls if endpoint == "chat"]

    def current_attempt(self):
        if self.root is None:
            return None
        started = []
        for path in self.root.glob("*/private-*-attempt-*.json"):
            if json.loads(path.read_text(encoding="utf-8")).get("status") == "started":
                label, attempt = path.stem[len("private-"):].split("-attempt-")
                started.append((path.parent.name, label, int(attempt)))
        if len(started) != 1:
            raise AssertionError(f"Expected one started attempt, found {started}")
        return started[0]

    def chat(self, payload):
        outcome = self.failures.get(self.current_attempt()) if self.failures else None
        if isinstance(outcome, BaseException) or (isinstance(outcome, type) and issubclass(outcome, BaseException)):
            raise outcome
        if isinstance(outcome, dict):
            return outcome
        return fake_response(payload)


def write_case(folder, case, mapping, retries=(), settings=None, extra=None):
    """Write one case folder in the layout the current collector produces."""
    settings = dict(OPTIONS if settings is None else settings)
    folder.mkdir(parents=True)
    packet = packet_text(case)
    (folder / "01-discover.md").write_text(packet.rstrip() + "\n", encoding="utf-8")
    hashes = {}
    for label, arm in mapping.items():
        name = f"03-{arm}.txt"
        (folder / name).write_text(render_prompt(arm, packet) + "\n", encoding="utf-8")
        hashes[name] = sha256(folder / name)
    with (folder / "ratings.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for rater in ("R1", "R2"):
            for label in sorted(mapping):
                writer.writerow([label, rater, *[""] * (len(FIELDS) - 2)])
    manifest = {"demo": False, "mapping": dict(mapping), "prompt_sha256": hashes, "model": MODEL,
                "settings": settings, "model_digest": DIGEST, "runtime": dict(RUNTIME), "tools": [],
                "prior_messages": 0, "provenance": "Synthetic formative pilot v2", **(extra or {})}
    save(folder / "private-run.json", manifest)
    for label, arm in sorted(mapping.items()):
        prompt = (folder / f"03-{arm}.txt").read_text(encoding="utf-8").rstrip()
        payload = {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                   "options": settings, "stream": False}
        attempts = (1, 2) if (case, arm) in retries else (1,)
        for attempt in attempts:
            record = {"request": payload, "started": TIMESTAMP,
                      "retry_of": None if attempt == 1 else f"private-{label}-attempt-1.json"}
            if attempt < attempts[-1]:
                record.update(status="failed", error="timed out")
            else:
                response = fake_response(payload)
                record.update(status="completed", response=response)
                (folder / f"output-{label}.txt").write_text(response["message"]["content"], encoding="utf-8")
            record["finished"] = TIMESTAMP
            save(folder / f"private-{label}-attempt-{attempt}.json", record)
    return manifest


def build_legacy_collection(root, mapping=None, retries=LEGACY_RETRIES):
    """Write a repeat-1 greedy collection whose manifests lack the repeat fields."""
    root = Path(root)
    mapping = mapping or LEGACY_MAPPING
    for case in CASES:
        write_case(root / case, case, mapping[case], retries)
    return root


def write_legacy_returns(directory, collection, evidence=None):
    """Write R1 and R2 packet returns with fixed evidence scores; return their paths."""
    evidence = evidence or LEGACY_EVIDENCE
    directory = Path(directory)
    returns = []
    for rater in ("R1", "R2"):
        packet = directory / f"{rater}-return"
        for case in CASES:
            manifest = json.loads((Path(collection) / case / "private-run.json").read_text(encoding="utf-8"))
            (packet / case).mkdir(parents=True)
            with (packet / case / "ratings.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, FIELDS)
                writer.writeheader()
                for row_rater in ("R1", "R2"):
                    for label, arm in sorted(manifest["mapping"].items()):
                        score = evidence[rater][case][arm] if row_rater == rater else ""
                        writer.writerow({"output_id": label, "rater": row_rater, "evidence": score})
        returns.append(packet)
    return tuple(returns)


def tree_hash(root):
    """Return sorted `(relative path, sha256)` pairs for every file under `root`."""
    root = Path(root)
    return sorted((path.relative_to(root).as_posix(), sha256(path))
                  for path in root.rglob("*") if path.is_file())
