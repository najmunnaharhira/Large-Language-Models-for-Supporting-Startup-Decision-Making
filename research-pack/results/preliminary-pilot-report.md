# Preliminary pilot report

**Status (21 December 2026):** Assignment key recovered; see the latest reconciliation report linked below. R2 completed workbook received and verified; final adjudication remains outstanding. Earlier masked analyses below are retained for provenance.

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

A usable record ties the exact A and B responses in each of **D01, D02, and D03** to their prompt methods. The original run log or the coordinator’s contemporaneous notes can serve the same purpose if they establish all six assignments. Keep the mapping with the coordinator and obtain it privately for verified method-level analysis.

## Two-reviewer update

This is a descriptive result from one reviewer and three development cases. The two-reviewer update below uses R1’s staged-evidence score sheet with cases D01–D03 and responses A and B. The repository also contains a separate three-condition pilot. Its reviewer packets cover feature, pricing and segmentation cases with responses A, B and C.

1. Match the two original returns by `case_id` and `response_id`. Check for one score per reviewer for each of the six responses and verify that the response IDs refer to the same outputs in both packets.
2. Compute exact agreement and linear-weighted Cohen’s kappa on the original 1–5 scores. Report the number of matched responses and identify scores that require reconciliation. Report kappa as undefined when expected disagreement is zero.
3. Summarize each reviewer’s scores and the average of their scores by case and response. Use the verified assignment key for any comparison by prompt method.
4. Reconcile D03–A against the original response and rubric. Record any adjudicated value alongside both original scores. Keep the staged-evidence pilot and the held-out benchmark as distinct results.


## R1 return and provisional two-reviewer results — 21 December 2026

R1 returned a complete score sheet for the six masked D01–D03 A/B responses. The [R1 transcription](staged-evidence-R1-scores.csv) preserves all submitted marks, N/A values, evidence IDs and comments. Source: user-supplied `score-sheet.pdf` (five horizontally tiled pages; full text recovered from embedded PDF text operators, including text outside the visible page clipping). Source SHA-256: `89ed37c63a18edff1330898a67d2c4f1c1c2724a9ed3179a085de2fe6c11a8f2`. The original binary PDF is not stored here. No ratings were imputed, corrected or adjudicated.

### Validation and evidence fidelity

All six R1 keys are unique, match the expected case/response IDs, and have valid rubric ranges. Arithmetic is applicable to D01 only (2/6). R2 values below are from the earlier report, not a separately verified original score sheet. The joins are provisional until the coordinator confirms both reviewers rated identical output versions.

| Case | R1 A | R1 B | R2 A | R2 B | Mean A | Mean B | Mean A − B |
|---|---:|---:|---:|---:|---:|---:|---:|
| D01 | 2 | 1 | 2 | 1 | 2.00 | 1.00 | +1.00 |
| D02 | 3 | 1 | 4 | 1 | 3.50 | 1.00 | +2.50 |
| D03 | 1 | 2 | 1 | 2 | 1.00 | 2.00 | −1.00 |
| Mean | 2.00 | 1.33 | 2.33 | 1.33 | 2.17 | 1.33 | +0.83 |

Exact agreement: 5/6 (83.33%). Linear-weighted Cohen's kappa: 0.823529 (using categories 1–5 and absolute-distance disagreement; observed mean absolute disagreement = 1/6, expected = 34/36). The only evidence-fidelity discrepancy is D02–A (R1=3, R2=4); leave both original values intact pending reconciliation. R1 mean fidelity across all six responses is 1.67; R2 is 1.83. The paired A−B contrasts are +0.67 and +1.00 respectively. Leave-one-case-out contrasts using the mean of the two reviewer scores range from 0.00 to +1.75. With unknown case-level assignment, the two-reviewer masked contrast could correspond to a method contrast ranging from −1.50 to +1.50. No method-level effect or inference of generalizability is warranted.

### Binary rubric outcomes

| Item | R1 pass/applicable | R2 pass/applicable | Both returns pooled |
|---|---:|---:|---:|
| Arithmetic correctness | 0/2 | 0/2 | 0/4 |
| Hard constraints respected | 5/6 | 5/6 | 10/12 |
| Decision fit | 1/6 | 1/6 | 2/12 |
| Usable action trigger | 0/6 | 0/6 | 0/12 |

Pooled counts refer to ratings, not independent responses. R1 marks D02–A as the only decision-fit pass and identifies decision-critical errors in five of six responses. R1 and R2 both mark D03–A as respecting hard constraints despite commentary about a 12-day option within a 10-day sprint. Keep original marks; review the actual response and rubric to determine whether the option was recommended or merely discussed. If both D03–A marks were adjudicated to 0, pooled hard-constraint passes would be 8/12 instead of 10/12. This is sensitivity analysis, not a correction.

### Next steps and scope

- Confirm the original D01–D03 reviewer packets and R2 raw return, then reconcile D02–A fidelity and D03–A constraint interpretation in a separate adjudication record.
- Recover the coordinator's assignment key before comparing prompt methods.
- Retain this as formative development evidence from three synthetic cases and six outputs. Do not treat reviewer ratings as independent cases or as held-out study results.
- The existing manuscript PDF has not been revised in this update.

## Superseding source verification and condition analysis

The original assignment map was recovered on 21 December. See [reconciliation and mapped results](2026-12-21-review-reconciliation.md) for the current descriptive estimate (+1.50 fidelity points for checked handoff versus one-pass grounding), remaining provenance limitations and audit recommendations. The unknown-mapping sensitivity analysis above is historical, not the current estimate. See also the [manuscript revision](../../manuscript/2026-12-21-results-revision.md) and [held-out preflight](../held-out-draft/2026-12-21-preflight.md).

## R2 source recovery — 21 December 2026
The supplied completed workbook was inspected and its six rows preserved in [R2 scores](staged-evidence-R2-scores.csv). All numeric marks match the earlier report. Recomputed exact agreement 5/6 and linear-weighted kappa 0.823529; mapped paired mean difference +1.50. Earlier missing-source statements are historical. Reviewer sign-off remains pending.
