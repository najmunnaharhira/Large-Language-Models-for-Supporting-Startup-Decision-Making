# Held-out benchmark analysis plan

**Draft, 30 November 2026.** The revised pilot contains three synthetic case families. All versions of those families are reserved for development. The held-out benchmark requires distinct cases and a prospective protocol freeze.

The [Stage 1 case bank and run list](held-out-draft/README.md) contain draft packets reserved for the held-out benchmark.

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
