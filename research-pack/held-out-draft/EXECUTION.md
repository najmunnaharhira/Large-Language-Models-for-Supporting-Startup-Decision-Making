# Run the held-out study

The case bank is a Stage 1 draft. The December 2 update records that independent pilot scores were still pending. Resolve the study decisions below before collecting held-out responses. The command records a protocol supplied by the study team and preserves its execution inputs.

## Finalize the protocol

- Collect the two independent pilot returns and record agreement and case-level variability. Record the smallest meaningful improvement, plausible variability, missingness, power simulation and the resulting case count using the [analysis plan](../13_HELD_OUT_ANALYSIS_PLAN.md).
- Expand the bank to the approved size. Have a domain reviewer independently solve the packets and record the evidence and constraint checks, acceptable alternatives, and the scoring key for concordant and conflicting packets.
- Record the final case bank, approved model snapshots, repeat count, runtime and decoding settings, per-arm token budget, disabled tools and retrieval, retry rules, rating and exclusion rules, and analysis seed. Finalize and timestamp this record before collecting responses.

## Freeze and collect

From the repository root, run the following using the reviewed bank, final protocol, exact model snapshot, and registered repeat count. Repeat `--snapshot` for each model.

```sh
python held_out_workflow.py freeze reviewed-bank/run-list.csv final-protocol.md runs/held-out --snapshot MODEL_SNAPSHOT --repeats 1
python held_out_workflow.py verify runs/held-out
```

Keep the run directory private. The freeze command expands the bank across snapshots and repeat numbers, randomizes request order and hashes the resulting plan, protocol, rubric, case copies, rendered prompts and assignments. The commands use Python 3.10 or later and the standard library.

Use `private-assignments.csv` in row order to collect each request in a fresh session with the registered model and settings. Submit the exact text under `requests/`. Save raw attempt logs, including the requested and resolved snapshot, settings, timestamps, provider response and any error. Save the full terminal response in `responses/<request_id>.txt`. Use the provider's completion reason as returned and retain completed refusals and token-limit responses.

Complete one `collection.csv` row per request. Use `completed` with at least one attempt, a finish reason and a refusal flag of 0 or 1. Use `missing_output` with the number of attempts, blank finish and refusal fields, and no response file. Record the reason for missingness in the attempt log even when a request was never sent.

## Collect initial ratings and run the primary analysis

```sh
python held_out_workflow.py mask runs/held-out
python held_out_workflow.py join runs/held-out returns/rater-1.csv returns/rater-2.csv
python analyze_held_out.py runs/held-out/frozen-run-list.csv runs/held-out/outcomes.csv --seed 42
```

After masking, give each rater only their own `annotation/R1` or `annotation/R2` directory. Each receives their own order, IDs, case packets and scoring form. The directories omit model, condition and variant labels. Response formatting may still suggest an assignment. Retain both original returns before adjudication. Keep all assigned rows in each return and leave an individual score blank if it is unavailable. The join validates the IDs and scores and preserves every planned arm, including missing outputs.

The primary analysis reports matched evidence-fidelity differences by snapshot, case-level bootstrap intervals, missing-score bounds and initial agreement. Descriptive results cover the two baseline comparisons and the packet variants. The private `annotation/collection-audit.json` reports attempts, retries, refusals, finish reasons and missing outputs by model and condition. Use the seed registered in the protocol. Use the case-specific judgments and claim-level instruments in the analysis plan for the secondary outcomes.

Keep pilot results, design approvals and the eventual benchmark findings traceable to their respective inputs and reviewers.
