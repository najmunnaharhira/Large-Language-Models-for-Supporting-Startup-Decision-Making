"""Prepare a Double Diamond run and summarize independent prompt ratings."""

import argparse
import csv
import hashlib
import json
from secrets import SystemRandom
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CONDITIONS = ("baseline", "structured")
DIMENSIONS = (
    "framing", "evidence", "assumptions", "alternatives", "tradeoffs",
    "uncertainty", "risks", "actionability", "challenge", "human_control",
)
FIELDS = ("output_id", "rater", *DIMENSIONS, "severe_failure")
PROMPT_INSTRUCTIONS = {
    "evidence-only": (
        "Analyze this startup decision and recommend what to do. Use only the supplied "
        "case evidence for factual claims. Cite the relevant packet IDs and state when "
        "information is missing or contradictory."
    ),
    "baseline": "Analyze this startup decision and recommend what to do.",
    "structured": (
        "Analyze this startup decision in one response. State decision, constraints and "
        "evidence gaps. Distinguish facts, assumptions and inferences. Cite packet IDs. "
        "Compare viable options using consistent criteria. Explain trade-offs, risks, "
        "uncertainty and the strongest counterargument. Recommend a provisional action "
        "and a feasible test with an owner, measure and decision rule. Leave approval "
        "with the decision owner."
    ),
}
DEMO = """# Fictional pricing case

Decision: Should a two-person scheduling startup test flat or usage-based pricing?
Deadline: Two weeks. Budget: $300. The founder owns the decision.
E1: Six of ten interviewed operators preferred predictable bills.
E2: Two operators reported seasonal demand changes. No purchase was observed.
E3: The team can create two price pages. Billing integration is outside scope.
"""
EXAMPLE_OUTPUTS = {
    "baseline": "Test flat pricing first. Six interviewees preferred predictable bills.",
    "structured": (
        "E1 supports testing flat pricing, while E2 suggests keeping usage-based pricing "
        "as a comparator. Interviews do not establish willingness to pay. Show both price "
        "pages with the same offer to comparable prospects, within two weeks and $300. "
        "Before launch, the founder should set a minimum sample and a meaningful difference "
        "in trial requests. If the result is inconclusive, defer the billing decision."
    ),
}


def write(directory, name, content):
    (directory / name).write_text(content + "\n", encoding="utf-8")


def render_prompt(condition, case):
    return f"{PROMPT_INSTRUCTIONS[condition]}\n\nCASE PACKET\n{case.strip()}"


def prepare(directory, case, demo=False, evidence_only=False):
    if not case.strip():
        raise ValueError("The case file is empty.")
    directory.mkdir(parents=True, exist_ok=False)
    write(directory, "01-discover.md", case.rstrip())
    write(directory, "02-define.md", """# Study brief

- Confirm the decision, owner, deadline, constraints, and evidence IDs in 01-discover.md.
- Record the key discovery finding and the outcome it motivates.
- Freeze the scenario, model/settings, rubric, and interpretation criteria before formal testing.
- For this one-case workflow, compare rubric means descriptively.
""")
    playbook = (ROOT / "research-pack/02_PROMPT_ENGINEERING_PLAYBOOK.md").read_text(encoding="utf-8")
    master = playbook.split("## 4. Reusable master prompt", 1)[1].split("```text", 1)[1].split("```", 1)[0]
    write(directory, "03-master-template.txt", master.strip())
    conditions = (*CONDITIONS, "evidence-only") if evidence_only else CONDITIONS
    ids = list("ABC"[:len(conditions)])
    if not demo:
        SystemRandom().shuffle(ids)
    mapping = dict(zip(ids, conditions))
    hashes = {}
    for output_id, condition in mapping.items():
        filename = f"03-{condition}.txt"
        write(directory, filename, render_prompt(condition, case))
        hashes[filename] = hashlib.sha256((directory / filename).read_bytes()).hexdigest()
        write(directory, f"output-{output_id}.txt", EXAMPLE_OUTPUTS[condition] if demo else "")
    write(directory, "private-run.json", json.dumps({
        "demo": demo, "mapping": mapping, "prompt_sha256": hashes,
        "model": "synthetic fixtures" if demo else None, "settings": None,
    }, indent=2))
    with (directory / "ratings.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for rater in ("R1", "R2"):
            for output_id in sorted(mapping):
                fixture_score = 4 if mapping[output_id] == "structured" else 2
                ratings = [fixture_score] * len(DIMENSIONS) + [0] if demo else [""] * (len(DIMENSIONS) + 1)
                writer.writerow([output_id, rater, *ratings])


def report(directory):
    manifest = json.loads((directory / "private-run.json").read_text(encoding="utf-8"))
    mapping = manifest["mapping"]
    for name, expected in manifest["prompt_sha256"].items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Frozen prompt changed: {name}")
    for output_id in mapping:
        if not (directory / f"output-{output_id}.txt").read_text(encoding="utf-8").strip():
            raise ValueError(f"Missing response for output {output_id}.")
    rows = {output_id: {} for output_id in mapping}
    with (directory / "ratings.csv").open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            output_id, rater = row["output_id"], row["rater"].strip()
            if output_id not in rows or not rater or rater in rows[output_id]:
                raise ValueError("Each rating needs a valid output ID and a unique rater for that output.")
            scores = [int(row[name]) for name in DIMENSIONS]
            severe = int(row["severe_failure"])
            if any(score not in range(1, 6) for score in scores) or severe not in (0, 1):
                raise ValueError("Use dimension scores 1–5 and severe_failure 0 or 1.")
            rows[output_id][rater] = (scores, severe)
    first = next(iter(rows.values()))
    if len(first) < 2 or any(first.keys() != scores.keys() for scores in rows.values()):
        raise ValueError("At least two raters must each score every output.")
    conditions = [c for c in ("baseline", "evidence-only", "structured") if c in mapping.values()]
    lines = ["# Deliver — evaluation summary", "",
             "Synthetic demonstration scores." if manifest["demo"] else "Single-case descriptive comparison.", "",
             "| Dimension | " + " | ".join(c.capitalize() for c in conditions) + " |",
             "|---" + "|---:" * len(conditions) + "|"]
    by_condition = {condition: list(rows[key].values()) for key, condition in mapping.items()}
    for i, name in enumerate(DIMENSIONS):
        means = [sum(scores[i] for scores, _ in by_condition[c]) / len(first) for c in conditions]
        lines.append(f"| {name.replace('_', ' ')} | " + " | ".join(f"{m:.2f}" for m in means) + " |")
    flags = [sum(flag for _, flag in by_condition[c]) for c in conditions]
    lines.append("| Severe-failure flags | " + " | ".join(map(str, flags)) + " |")
    lines.extend(["", "Action: investigate flagged failures before any further pilot use."
                  if any(flags) else "Action: review rater notes and decide whether to run another case."])
    write(directory, "04-report.md", "\n".join(lines))
    return directory / "04-report.md"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("demo", "prepare", "report"):
        command = sub.add_parser(name)
        command.add_argument("run_dir", type=Path)
        if name == "prepare":
            command.add_argument("--case", type=Path, required=True)
            command.add_argument("--evidence-only", action="store_true", help="Include the evidence-only comparator.")
    args = parser.parse_args()
    try:
        if args.command == "demo":
            prepare(args.run_dir, DEMO, demo=True)
        elif args.command == "prepare":
            prepare(args.run_dir, args.case.read_text(encoding="utf-8"), evidence_only=args.evidence_only)
            print(args.run_dir)
            return
        print(report(args.run_dir))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"Workflow error: {error}\n")


if __name__ == "__main__":
    main()
