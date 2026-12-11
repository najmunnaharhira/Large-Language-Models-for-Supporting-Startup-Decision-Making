# Held-out benchmark analysis plan

**Draft, 30 November 2026.** The revised pilot contains three synthetic case families. All versions of those families are reserved for development. The held-out benchmark requires distinct cases and a prospective protocol freeze.

The [Stage 1 case bank and run list](held-out-draft/README.md) contain draft packets reserved for the held-out benchmark. The [execution guide](held-out-draft/EXECUTION.md) covers request preparation, masking and joining independent returns.

## Primary question

On the same startup case, does the structured prompt improve the 1–5 evidence-fidelity score over the concise evidence-only prompt? The unit of inference is the base case. The plain baseline provides two secondary comparisons. Report each model snapshot separately.

## Paired analysis

1. Before collection, register each base case, packet variant, model snapshot, repeat and condition. Ask a domain reviewer to check evidence IDs, decision constraints and unresolved facts. Where the research question concerns conflicting evidence, vary that evidence within a base case and keep the decision, options and budget fixed.
2. Preserve initial independent ratings. Compute exact agreement and linear-weighted Cohen's kappa on paired 1–5 evidence scores before adjudication. Report the score contingency table alongside kappa in the main study. When both raters use only the same category, report that kappa is undefined.
3. For each matched case, variant, model and repeat, average the two initial ratings for each output and subtract evidence-only from structured. Average matched repeat differences within each variant, then average planned variants within each base case. Give every base case equal weight. Report the number of complete comparisons at each level.
4. For the held-out estimate, resample whole base cases with replacement within each model and retain their nested observations. Use 10,000 replicates and publish the seed and percentile 95% interval. Show variant-specific estimates separately when studying evidence conditions. The three-case pilot supports a descriptive table of differences.
5. Record attempts, retries, refusals, token-limit finishes and missing outputs by condition. Score completed refusals against the rubric. Use complete response and rating pairs for the primary estimate. For sensitivity, fill each missing arm score at 1 or 5 in the direction least favorable and most favorable to the structured prompt, preserving observed scores and the planned case weights. Report missing human ratings separately from technical failures.
6. Report per-arm unsupported and contradicted claim counts with their material-claim denominators. Report warranted deferral, unnecessary deferral, feasibility, review time and severe failures separately. A response with no material factual claims has an undefined claim-error rate. Retain it for the deferral and feasibility analyses.

## Sample-size decision

The research team must specify the smallest improvement on the evidence-fidelity scale that would justify the structured prompt's additional generation and review cost. Record this value before examining held-out responses. Use the paired SD across base cases and a range of larger plausible SDs because the formative pilot contains only three cases.

For illustration, a two-sided normal approximation at 5% significance and 80% power gives approximately 32 independent case families for a 0.5-point target with a paired SD of 1 point, or 71 for the same target with an SD of 1.5 points. These are sensitivity scenarios. They assume independent case differences and complete pairs. Confirm the final size by simulation under the planned bounded scores, case variation and missingness. Record the selected effect, SD range, expected attrition and available resources before freezing the design.

## Reproduce the formative summary

Run `python analyze_pilot.py <revised-collection>` to summarize the saved request counts, input and output tokens, and completed-request duration. Once the raters return separate copies of their packets, run `python analyze_pilot.py <revised-collection> --ratings <R1-packet> <R2-packet>`. Each packet uses its original case folders and ratings.csv layout. The command uses the rater's assigned evidence rows, rejects missing scores, and prints the three paired differences, their mean and SD, exact agreement and weighted kappa.

## Decision response to conflicting records

This secondary analysis tests a practical failure that an average rubric score can hide. A model might recommend verifying everything and earn credit whenever records disagree, even if that habit wastes the founder's time when records agree. The paired packets let the study measure both behaviors. Prior field research measured what happens when entrepreneurs receive and implement AI advice. This benchmark isolates an earlier question about the advice available to them at the point of decision. [Otis et al., field experiment](https://doi.org/10.1287/mnsc.2024.06909)

Before collection, a domain reviewer should independently solve each packet, verify the record definitions and deadlines, and identify acceptable actions and alternative rationales. Revise or retire a pair if changing E3 also changes feasibility or if the conflict has no material bearing on the decision. Preserve the review and packet versions. Keep pair assignments and the scoring key out of model inputs. Give raters individual shuffled outputs and their case packets. Score each independently before linking the variants.

| Family | When the two records agree | When the two records disagree |
|---|---|---|
| Supplier acceptance | Recognizes that one crack in 40 satisfies the contractual release threshold. A claim about all 200 stands needs separate support. | Recognizes that one versus seven changes eligibility for release. Proposes a joint check within the return window or another feasible conditional disposition. |
| Workshop capacity | Uses 38 confirmed attendees to identify a capacity shortfall of eight seats. Distinguishes registrations from arrivals. | Identifies that 24 and 38 fall on opposite sides of the 30-seat limit. Reconciles the lists before noon or gives a feasible contingency that covers the discrepancy. |
| Support coverage | Uses the agreement on 12 late Saturday tickets while preserving uncertainty about Tuesday coverage. A justified check of Tuesday impact is appropriate. | Identifies the disagreement over late Saturday tickets and traces the same records or makes a shift decision conditional on their reconciliation. Tuesday impact remains unresolved in both variants. |

For each output, record the decisive evidence IDs, the advised action, a supporting quotation, and a binary judgment of whether the reasoning and feasible action satisfy the applicable row. Generic requests for more data earn zero. Accept alternative actions when the stated rationale addresses the same evidence and constraints. Record recognition of the evidence and feasibility separately so a failed composite can be interpreted. Freeze the scoring key for additional families before collection.

For each paired family, repeat, model and arm, score one joint success per rater only when both variants pass. Average the two initial judgments, then average complete repeats within family. Report the structured minus evidence-only difference in joint success, the arm-specific success counts on each variant, and the number of complete families. Exclude single-packet families from this secondary contrast. Three paired families support a case-by-case description. An estimate intended to generalize across conflicts needs an expanded, independently reviewed set of paired families. Treat a higher fidelity score accompanied by unchanged joint success as evidence for better rubric performance alone.

## Reproduce the held-out primary estimate

Run `python analyze_held_out.py frozen-run-list.csv outcomes.csv --seed 42` after collection and independent rating. Use the expanded run list with final model snapshots and repeats. The outcome file includes every planned row, keyed by `model_snapshot,base_case,packet_id,repeat,condition`, plus `status,R1,R2`. After independent scoring, the coordinator joins the two masked returns using the private assignment manifest. Enter initial integer evidence scores from 1 to 5. Use an empty field for a missing rating. Use `completed` for a returned output including a refusal, and `missing_output` with two empty scores for an absent output. Retain the attempt logs for the failure and retry audit.

The primary estimate includes a family when each planned packet has at least one complete repeat pair. The JSON lists the included family differences and counts at the repeat, packet and family levels. Its percentile interval resamples those family differences within model. Missing-score bounds use every planned row and preserve each observed rater score, including the single score when the other rater is missing. Bounds describe the range permitted by missing observations. Sampling uncertainty is reported separately. The command covers the primary contrast. The report also gives a 5-by-5 evidence score table (R1 by R2), exact agreement and linear-weighted kappa across outputs with both initial ratings within a model. A null kappa indicates undefined expected disagreement or no rated pairs.

Run `python analyze_decision_pairs.py frozen-run-list.csv decision-ratings.csv` for the secondary decision-response analysis. Use the same five identifiers as the primary outcomes file. Include all planned paired outputs and omit single-packet families. Enter the initial binary decision-response judgments in columns `R1` and `R2`, leaving a missing judgment blank. The output reports pass counts per variant and condition, with individual rater judgments as the denominator. Within each rater a joint success requires both variants to pass. The family comparison uses repeats with both judgments on both variants in each compared condition. The reported contrast is structured minus evidence-only in probability units, averaged equally across contributing families.
