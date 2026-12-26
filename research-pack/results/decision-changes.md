# What changes when the average stays the same?

Exploratory reanalysis of [previously recorded public short answers](decision-stages.md). The unit being matched here is a particular family, evidence variant and option order. The 27 matched layouts reuse three fictional families. This analysis made no new model calls and used no private benchmark data.

## Changes in the selected action

| Earlier prompt to later prompt | Both correct | Corrected | Lost a correct decision | Both wrong | Net correct |
|---|---:|---:|---:|---:|---:|
| Unassisted to supplied metrics | 5 | 0 | 2 | 20 | -2 |
| Supplied metrics to metrics plus record decisions | 3 | 2 | 2 | 20 | 0 |
| Unassisted to metrics plus record decisions | 3 | 2 | 4 | 18 | -2 |

In the middle comparison both prompts produced five correct answers. Two wrong direct actions became correct, while two correct answers became wrong direct actions. All six unnecessary requests to reconcile and all six missed reconciliations persisted. Omitting the renewal family gives a net change of -2/18, omitting freight gives 0/18 and omitting battery gives +2/18. The direction depends on which families are included.

When metrics alone replaced the unassisted prompt, three unnecessary reconciliation requests became wrong direct decisions. Both newly lost correct decisions missed necessary reconciliation. A reduction in requests to check records therefore cannot establish better decision quality by itself.

Run `python replay_decision_changes.py` to reproduce [the transition counts and sensitivity results](decision-changes.json). Rows represent the earlier answer, columns the later one. Wrong direct action means choosing the wrong operational option when both records imply the same decision. Missed reconciliation means choosing an operational option when the two records imply opposite decisions. Invalid responses are kept in a distinct category. Option orders are repeated measurements. This small post-hoc comparison cannot establish a population effect or a causal mechanism.

## Proposed additional checks for future ratings

After the approved study and independent scoring, run these commands from the project root on restricted local data. Keep the output private for disclosure review.

```sh
python check_review_returns.py STUDY R1_FOLDER R2_FOLDER
python analyze_response_audit.py STUDY R1_FOLDER R2_FOLDER
python analyze_matched_audit.py STUDY R1_FOLDER R2_FOLDER
```

The matched report compares structured against evidence-only, separately by model. The review folders must contain decisions.csv, claims.csv and audit.csv. Preserve the initial ratings. This exploratory comparison supplements the registered analyses. Decide on inclusion before inspecting held-out results.

- For each reviewer and measure, first match the same packet and repeat across arms. Ignore a comparison if either value is unavailable. Include a family only if each of its planned packets has a matched repeat. Average across eligible repeats in each packet, packets within a family and finally families. Report planned, matched and actually used repeat pairs. The eligible samples can differ across measures.
- Differences are comparison minus reference. A positive difference in minutes indicates longer review. For binary metrics, 0_to_1 and 1_to_0 are fractions of the weighted sample. An increase in severe failures is adverse. An increase in decision passes is favorable. Read metric direction before interpreting changes.
- The response-level claim fractions give each eligible output equal weight within a packet. Compare these with the separate pooled claim counts in the original audit. No material claims means an undefined error fraction. An audited zero still counts for the zero-claim indicator. Missing audit fields remain unavailable. The wrong-claim indicator includes either unsupported or contradicted claims. Do not match individual claim IDs across reviewers.
- For joint success, rows and columns distinguish neither variant passed, conflicting only, concordant only and both passed. Use both initial reviewers on both variants in both compared arms for a complete repeat. Average their transition matrices, then average repeats within each family and families equally. Gain counts transitions into both passed. Loss counts transitions out. Their difference should reproduce the joint contrast from analyze_decision_pairs.py on the same data. No complete family gives null estimates.
- Do not combine costs and benefits from different eligible subsets into a single efficiency ratio. Review mismatched denominators and missingness before interpretation. The aggregate report excludes response texts, reviewer comments, case IDs and claim excerpts.

Software checks use `python -m unittest -v test_matched_audit test_held_out_workflow`. They cover reversals hidden by equal means, different repeat counts, missing paired variants, empty claim denominators, replay against the earlier totals and a synthetic masked workflow.
