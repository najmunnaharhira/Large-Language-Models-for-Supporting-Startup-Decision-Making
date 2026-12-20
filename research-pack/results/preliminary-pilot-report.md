# Preliminary pilot report

**Status:** One completed reviewer return (R2). R1 is pending.

This report summarizes the independent human review of the staged-evidence development pilot described in the [development update](2026-12-02-development-update.md). R2 scored six responses across three fictional startup decision cases. The responses retain their masked A/B labels. Evidence fidelity uses a 1–5 scale. The four other rubric items use binary scores, with arithmetic marked not applicable for four responses.

## Evidence fidelity

| Pilot case | Response A | Response B | A − B |
|---|---:|---:|---:|
| D01 | 2 | 1 | +1 |
| D02 | 4 | 1 | +3 |
| D03 | 1 | 2 | −1 |
| **Mean** | **2.33** | **1.33** | **+1.00** |

A received a higher score in two of the three cases. D02 accounts for three of the three net points in the sum of the paired differences. The mean paired difference across D01 and D03 is zero. These comparisons describe the masked labels in R2’s return. A comparison by prompt method requires the original assignment key.

## Other rubric results

| Item | Responses passing | Applicable responses |
|---|---:|---:|
| Arithmetic correctness | 0 | 2 |
| Hard constraints respected | 5 | 6 |
| Decision fit | 1 | 6 |
| Usable action trigger | 0 | 6 |

D02–A was the only response that passed decision fit. R2 credited it with distinguishing promised examples from examples actually received. In D01, R2 credited A’s net revenue per visitor figures and flagged missing conversion figures and an incorrect revenue conclusion. In D03, R2 flagged unsupported root-cause reasoning in both responses.

**Item for reconciliation.** R2 marked D03–A as respecting hard constraints. The accompanying comment raises a potential conflict between a 12-day option and a 10-day sprint. The reported count uses the submitted score. Compare the original response and rubric when reconciling this item.

## R2 findings before the second return

The case-level evidence-fidelity differences (A minus B) are +1, +3 and −1. Omitting one case at a time gives a mean difference from 0.00 to +2.00. The largest change comes from omitting D02, which reduces the mean difference to zero.

| Binary rubric item | A passing / applicable | B passing / applicable |
|---|---:|---:|
| Arithmetic correctness | 0/1 | 0/1 |
| Hard constraints respected | 3/3 | 2/3 |
| Decision fit | 1/3 | 0/3 |
| Usable action trigger | 0/3 | 0/3 |

The table uses the original marks. Under the specific sensitivity scenario that D03–A changes to 0 after reconciliation, A would pass 2/3 on hard constraints and the overall count would be 4/6.

## Assignment key provenance

The development update refers to the staged-evidence review packets. The repository’s downloadable pilot archives cover feature, pricing and segmentation with three response labels. The prompt-verification archive has an operator manifest for F01–F03. The held-out domain review uses P-series packets. The original D01–D03 assignment key was not located in these published files or the repository history checked.

If either prompt method can receive either label in each case, the three R2 differences imply a possible mean contrast ranging from −1.67 to +1.67 points over the possible assignments. This range describes the effect of the unknown labels. Use the original staged-evidence coordinator manifest or an equivalent record that matches each case and response ID to its method before reporting a method-level estimate.

### Recover the D01–D03 manifest

Start with the original archive or parent folder that supplied the staged-evidence R1 and R2 packets. Check any adjacent `coordinator/`, `operator/`, or `private/` folder. Search for `staged-evidence`, `assignment`, `mapping`, `manifest`, or `private-run`. Possible filenames include `assignment-key.csv`, `private-assignments.csv`, `manifest.json`, and `private-run.json`. These are search terms. The original filename and location remain unverified.

A usable record ties the exact A and B responses in each of **D01, D02, and D03** to their prompt methods. The original run log or the coordinator’s contemporaneous notes can serve the same purpose if they establish all six assignments. Keep the mapping with the coordinator while R1 completes the independent review, and provide it privately alongside the completed R1 score sheet.

## Two-reviewer update

This is a descriptive result from one reviewer and three development cases. For the two-reviewer update, use R1’s staged-evidence score sheet with cases D01–D03 and responses A and B. The repository also contains a separate three-condition pilot. Its reviewer packets cover feature, pricing and segmentation cases with responses A, B and C.

1. Match the two original returns by `case_id` and `response_id`. Check for one score per reviewer for each of the six responses and verify that the response IDs refer to the same outputs in both packets.
2. Compute exact agreement and linear-weighted Cohen’s kappa on the original 1–5 scores. Report the number of matched responses and identify scores that require reconciliation. Report kappa as undefined when expected disagreement is zero.
3. Summarize each reviewer’s scores and the average of their scores by case and response. Use the verified assignment key for any comparison by prompt method.
4. Reconcile D03–A against the original response and rubric. Record any adjudicated value alongside both original scores. Keep the staged-evidence pilot and the held-out benchmark as distinct results.
