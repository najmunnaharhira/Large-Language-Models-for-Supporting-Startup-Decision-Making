# Fresh development check of decision response

**Scope**. An exploratory follow-up to the [earlier decision-sensitivity diagnostic](conflict-probe.md). Each of three fictional decisions has an agreeing-record variant, a disagreement that preserves the action and a disagreement that crosses the action threshold. The model completed two prompts for each of the nine packets. These families are reserved for development and must be included in overlap screening before the held-out case bank is frozen.

The three decisions concerned usable labels, pallet capacity and average assembly output. They exercise subtraction, rounding up and division by two, respectively. The correct response letter occurs three times for each of A, B and C among the nine packets. Both instructions received the same cases, evidence, action rule and JSON field request. The conditional instruction added explicit steps to compute and apply the rule under both records. We used the pinned Qwen2.5-1.5B-Instruct Q4_K_M file, CPU inference, fresh sessions, a 4,096-token context and a 96-token generation limit. Temperature was 0 and seed was 42. The trace archives the raw text, prompts, targets, completion reasons and runtime versions.

## Observed results

| Instruction | Valid format | Both values correct | Correct action | Both values and action correct | All three actions correct within a family |
|---|---:|---:|---:|---:|---:|
| Grounded | 0/9 | 0/9 | 0/9 | 0/9 | 0/3 |
| Conditional | 0/9 | 0/9 | 0/9 | 0/9 | 0/3 |

| Instruction | Agreeing records | Disagreement, same action | Disagreement, changes action |
|---|---:|---:|---:|
| Grounded | 0/3 | 0/3 | 0/3 |
| Conditional | 0/3 | 0/3 | 0/3 |

All 18 requests returned a response. The generation limit was reached in 0 requests. The automatic scorer used all planned requests in the denominators and required the two expected integer values and the expected action to pass the joint check. Neither instruction selected the correct action in all three variants of any family. The number of answers with the correct action despite a wrong or missing computed value was Grounded 0/9, Conditional 0/9. These judgments come from a fixed scoring rule. The run contains three development families and no independent human review.

## Sensitivity to Markdown wrapping

For diagnosis, we scored a second copy after removing an outer Markdown fence only when it enclosed a single JSON object response. This was a post-hoc check. It neither creates missing fields nor corrects incorrect values.

| Instruction | Complete format after unwrapping | Both values correct | Correct action | Both values and action correct | All three actions correct within a family |
|---|---:|---:|---:|---:|---:|
| Grounded | 1/9 | 0/9 | 1/9 | 0/9 | 0/3 |
| Conditional | 3/9 | 0/9 | 2/9 | 0/9 | 0/3 |

After unwrapping, all 18 responses cited E2 and E3, yet none reported both correct values. For example, one answer gave 98 and 97 as the two pallet counts, copying the box counts in the records rather than dividing by eight and rounding up. Its expected values were 13 and 13. The correct actions after unwrapping came with a wrong or absent computed value in all three of those answers.

## Existing reviewer results and held-out status

The separate staged-evidence pilot retains both reviewers' initial judgments. Recomputing from the two transcriptions gives five exact matches among six evidence-fidelity ratings, weighted κ of 0.824, and case differences of +1.00, +2.50 and +1.00 in favor of checked handoff. The mean is +1.50. D02–A is the sole difference in initial reviewer scores and awaits reconciliation. See the [two-reviewer record](2026-12-21-review-reconciliation.md).

The prospective benchmark has no observed estimates in this update. Its primary design compares structured and evidence-only single-turn prompts. Its family-level estimate and independent review still depend on the frozen bank, actual model outputs and the two sets of held-out ratings.

## Reproduction

From the repository root, the runner accepts the path to a Node project with node-llama-cpp 3.22.4 installed, the pinned GGUF file and an existing private output directory. The scorer uses the same automatic rule as the earlier diagnostic.

```sh
node research-pack/results/qwen-fresh-probe/run.mjs /path/to/node-runtime /path/to/model.gguf /path/to/private-run
PYTHONPATH=. python research-pack/results/qwen-fresh-probe/summarize.py /path/to/private-run/run.json
```

See the [observed run](qwen-fresh-probe/run.json) and [score summary](qwen-fresh-probe/summary.json).
