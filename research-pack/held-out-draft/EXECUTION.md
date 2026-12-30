# Run the held-out study

The two staged-pilot returns are documented in the [review record](../results/2026-12-21-review-reconciliation.md). D02–A still needs a confirmed resolution. The public Stage 1 examples are excluded from the [private candidate design](2026-12-21-diversity-v2-and-cluster-sensitivity.md). Record the [study decisions](2026-12-21-approval-and-execution-gates.md) before freezing the final bank.

Review the [proposed V3 amendment](precollection-amendment.md) before independent review or collection.

Check [ethics and data handling](ethics-and-data-handling.md) before further reviewer contact or data collection.

> The historical approval packet lists an earlier 768-token cap and runtime status. The [current proposal](precollection-amendment.md) uses 1400 tokens, pending final approval.

For the secondary paired comparison, review the proposed [joint success sensitivity by decision type](../joint-type-sensitivity.md) before freeze.

Consider the proposed [balanced review schedule](../rating-batches.md) before locking the reviewer procedure.

## Finalize the protocol

- Preserve both initial ratings for agreement. The staged workflow includes operator verification, so its observed variability has limited relevance to the single-turn comparison. Record the smallest meaningful improvement, plausible variability, missingness, power simulation and the resulting case count using the [analysis plan](../13_HELD_OUT_ANALYSIS_PLAN.md).
- Expand the bank to the approved size. Have a domain reviewer independently solve the packets and record the evidence and constraint checks, acceptable alternatives, and the scoring key for concordant and conflicting packets.
- Record the final case bank, approved model snapshots, repeat count, runtime and decoding settings, per-arm token budget, disabled tools and retrieval, retry rules, rating and exclusion rules, and analysis seed. Finalize and timestamp this record before collecting responses.

## Freeze and collect

From the repository root, run the following using the reviewed bank, final protocol, exact model snapshot, and registered repeat count. Repeat `--snapshot` for each model.

```sh
python held_out_workflow.py freeze reviewed-bank/run-list.csv final-protocol.md runs/held-out --snapshot MODEL_SNAPSHOT --repeats 1 --decision-rules reviewed-bank/decision-rules.csv
python held_out_workflow.py verify runs/held-out
```

Prepare a private UTF-8 CSV with columns `packet_id,rule` and exactly one approved rule for each packet. The rule should specify decisive facts, feasible actions and acceptable alternatives. Remove assignment labels, identifiers and references to the other variant from the text. The freeze command hashes the rule table. Only the matched rule text goes into each masked review folder. Model requests exclude the rules. The flag is optional for evidence-only scoring or when approved rules are distributed separately.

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

## Join the independent decision judgments

Reviewers finish evidence scoring first, then complete `decisions.csv` for every masked response. Keep both returned forms and their notes privately. Enter 1 or 0 for recognition, feasibility and the composite decision judgment. A pass requires both component checks and the approved case rule. Leave missing judgments blank. Record the evidence IDs, advised action, excerpt and rationale for each composite judgment.

```sh
python held_out_workflow.py join-decisions runs/held-out returns/R1/decisions.csv returns/R2/decisions.csv
python analyze_decision_pairs.py runs/held-out/frozen-run-list.csv runs/held-out/decision-ratings.csv
```

The coordinator joins by masked ID. Only paired families enter this export. Missing responses retain their planned rows with empty scores. The primary and decision joins run independently and each refuses to overwrite an existing export.

## Render manuscript results tables

After both joins, render model-specific evidence fidelity, agreement, missingness and joint decision success in Markdown. Use the seed specified by the final protocol.

```sh
python render_held_out_results.py runs/held-out --seed 42 --decisions > private/held-out-tables.md
```

Omit the decision flag for a primary-only report. The command requires at least one complete primary family and does not export case-level identifiers or response text. Preserve the JSON analysis outputs and add the separate claim audit and any registered cluster sensitivity to the manuscript.

## Audit factual claims, deferral and review time

For newly prepared studies, each reviewer receives an audit guide, an output checklist and a claim ledger. Keep `decisions.csv`, `audit.csv` and `claims.csv` together in each private return directory. Use the original masked output IDs. A blank material-claim count means missing review. A zero confirms that the reviewer found no material claims. Enter one ledger row per distinct material factual claim, using an ID unique within its output. Classify a claim against the supplied packet as supported, unsupported or contradicted.

```sh
python analyze_response_audit.py runs/held-out returns/R1 returns/R2
```

The JSON groups initial judgments by model snapshot, prompt and reviewer. Each claim rate divides the count in its category by all audited material claims for that group. A zero denominator gives null. Reviewers may divide a response into claims differently, so interpret their counts separately. Each output with zero claims still contributes to observed feasibility, deferral, severity and timing summaries. The report shows the number of judgments available for each measure. Review time includes all active scoring tasks for an output. These are descriptive summaries of initial reviews. Keep quotes and explanations in restricted records.

## Precision for the secondary decision comparison

The candidate includes 39 paired families. A joint pass requires acceptable advice on both the agreeing and conflicting versions. Discordance here means that exactly one of the two prompt conditions achieves that joint pass for the same reviewer and family. It measures a difference between conditions, separate from reviewer disagreement.

For a reviewer, the paired difference D takes values −1, 0 and 1. With discordance q, its variance is q minus the squared mean difference. Using q bounds that variance for a given q. By convexity the same second-moment bound applies to the mean of two reviewer differences with average discordance q. For planning, multiply q by an assumed design effect and divide by the expected number of complete families. The approximate 95% half-width is 1.96 times the square root of that quantity. This assumes independent 90% whole-family retention and uses expected counts. It provides a rough precision check. With few discordant outcomes the normal approximation can have poor coverage.

| Assumed discordance | Margin at 39 families, independent | Margin at 39, design effect 1.5 | Paired families for ±10 points, independent / clustered |
|---|---:|---:|---:|
| 10% | 10.5 points | 12.8 points | 43 / 65 |
| 25% | 16.5 points | 20.3 points | 107 / 161 |
| 50% | 23.4 points | 28.7 points | 214 / 321 |

Run `python research-pack/plan_conflict_precision.py` from the repository root. All margins use percentage points. The 10-point precision target, discordance rates and design effects are illustrative. The 39-family comparison would have wide uncertainty under all six scenarios. Treat it as exploratory unless the research team prospectively justifies the target and verifies coverage under the selected case mix.

## Local runtime check

A local Ollama 0.40.25 chat request returned READY with finish reason `stop` using the Llama 3 digest and settings in `collect_pilot.py`. The input asked only for that word. This verifies local API access to the original pilot snapshot. The private collector and final benchmark configuration still require an integration check in the approved environment. This request contributes zero research observations.

## Prepare an independent domain review before freeze

Run these commands from the repository root with private paths. The input bank uses the same three-arm run list as the freeze command. Each packet contains four ordered, single-line evidence items E1 through E4. Paired packets may differ only in E3.

```sh
python domain_review.py prepare private-bank/run-list.csv private-review
python domain_review.py check private-bank/run-list.csv private-review returned/review.csv
```

Send only the reviewer subfolder through the agreed private channel. Keep the original issued directory and the mapping unchanged. The checker compares the normalized packet text (outer whitespace removed, UTF-8 and LF with one final newline) against the issued copy and both digest fields. It rejects missing or duplicate IDs and changed texts. Exit code 2 flags incomplete forms or requests to revise or retire a case. Exit code 1 indicates a file or validation error. Exit code 0 means all rows are complete and marked accept. The coordinator must independently confirm reviewer identity, the recorded approval and whether each E3 change actually affects the decision. Reissue changed cases for review. Never use a software-test return as review evidence.

## Screen for case reuse and measure sensitivity to shared decision types

Before domain review, run `python screen_case_overlap.py private-bank/run-list.csv --reference private-development/another-case.md`. Repeat the reference flag for other private cases. Built-in references include the public Stage 1 examples, the demonstration, pilot Markdown cases and the three development diagnostics. The scanner normalizes numbers, case and evidence labels and compares consecutive four-word sequences. It divides shared sequences by the smaller set size. A ratio of 0.5 or more triggers manual review and exit code 2. The threshold is a heuristic. Inspect meaning, constraints and source provenance even when wording differs. Within-family variants are intentionally related and excluded from cross-family checks. Keep reports private because they contain packet IDs and paths.

Assign a single decision type to each base case before collection. Archive a private CSV with columns `base_case,decision_type` alongside the approved protocol and record its hash. Run `python analyze_decision_types.py frozen-run-list.csv outcomes.csv types.csv --seed 42`. Compare the initial family-weighted estimate with equal weighting of observed decision types. The latter first averages contributing families within each type, then resamples whole type means 10,000 times. It changes the weighting when type sizes differ. The output also reports missing families, a complete-type estimate and the result after dropping each observed type in turn. One contributing type gives no interval. With few types, treat the percentile limits as descriptive. The method assumes exchangeable independent types. Decide the inference target and treatment of missingness prospectively.

These commands support sensitivity checks and leave the registered primary estimator intact.
