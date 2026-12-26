"""Post-hoc generation-budget sensitivity on the nine public calculation prompts."""
import argparse
import json
from pathlib import Path

from decision_stages import jobs, parse_pair, runner


def calculations():
    return [row for row in jobs() if row["stage"] == "calculation"]


def score(records):
    results = []
    for job, row in zip(calculations(), records, strict=True):
        if row["finish"] not in {"eogToken", "stopGenerationTrigger", "maxTokens"}:
            raise ValueError("Unknown stop")
        parsed = parse_pair(row["text"])
        results.append((parsed is not None, parsed == job["target"], row["finish"] == "maxTokens"))
    return dict(zip(("valid", "exact", "limited"), map(sum, zip(*results))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("worker", type=Path)
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    if args.summary:
        print(json.dumps(runner.summarize(args.folder, args.worker, calculations(), score), indent=2))
    else:
        runner.collect(args.folder, args.worker, calculations())
