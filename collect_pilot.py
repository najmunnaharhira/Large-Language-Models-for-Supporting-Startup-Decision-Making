"""Collect the revised synthetic pilot using the original local Ollama snapshot."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen

from workflow import ROOT, prepare


MODEL = "llama3:latest"
DIGEST = "365c0bd3c000a25d28ddbf732fe1c6add414de7275464c4e4d1c3b5fcb5d8ad1"
OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 768}


def api(endpoint, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request("http://127.0.0.1:11434/api/" + endpoint, data=data,
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=900) as response:
        return json.load(response)


def save(path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def collect(root):
    if not any(m["name"] == MODEL and m["digest"] == DIGEST for m in api("tags")["models"]):
        raise ValueError("The pilot model snapshot is unavailable.")
    runtime = api("version")
    root.mkdir(parents=True, exist_ok=False)
    missing = []
    for case in ("feature", "pricing", "segmentation"):
        folder = root / case
        packet = (ROOT / f"research-pack/pilot-{case}-v2.md").read_text(encoding="utf-8")
        prepare(folder, packet, evidence_only=True)
        manifest_file = folder / "private-run.json"
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
        manifest.update(model=MODEL, model_digest=DIGEST, settings=OPTIONS, runtime=runtime,
                        tools=[], prior_messages=0, provenance="Synthetic formative pilot v2")
        save(manifest_file, manifest)
        for label, arm in sorted(manifest["mapping"].items()):
            prompt = (folder / f"03-{arm}.txt").read_text(encoding="utf-8").rstrip()
            payload = {"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                       "options": OPTIONS, "stream": False}
            for attempt in (1, 2):
                path = folder / f"private-{label}-attempt-{attempt}.json"
                record = {"request": payload, "started": datetime.now(timezone.utc).isoformat(),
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
                record["finished"] = datetime.now(timezone.utc).isoformat()
                save(path, record)
                if record["status"] == "completed":
                    (folder / f"output-{label}.txt").write_text(response["message"]["content"], encoding="utf-8")
                    print(case, arm, response.get("done_reason"), flush=True)
                    break
            else:
                missing.append(f"{case}/{arm}")
    if missing:
        raise RuntimeError("No completed response for " + ", ".join(missing))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="New private directory for the collection")
    collect(parser.parse_args().run_dir)
