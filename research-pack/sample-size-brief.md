# Sample-size decision brief

Planning illustration for the registered structured minus evidence-only contrast, per model snapshot. The assumed target is half a point on the 1-5 evidence-fidelity scale. The team still needs to judge whether that gain would justify generation and review cost. In the three-case revised pilot the structured arm used 1,739 output tokens against 1,214 for evidence-only, an additional 175 per case on average. Independent scores and observed review times are pending.

The calculation uses one independent aggregate difference per family. It assumes the difference is either +d or -d, with probabilities chosen to give mean +0.5, and 90% independent family retention. For each possible retained count and number of positive differences it computes whether the ideal two-sided percentile-bootstrap interval has a strictly positive lower limit. It averages that event over both binomial distributions. This models whole-family attrition. Partial ratings, asymmetric differences, ceiling effects and correlated missingness require further sensitivity work when pilot ratings are available. The production analysis approximates percentiles with 10,000 draws. This calculation uses the limiting bootstrap distribution.

| Difference magnitude d | Paired SD | First enrolled family count reaching 80% | Probability |
|---:|---:|---:|---:|
| 1.0 | 0.866 | 33 | 0.8185 |
| 1.5 | 1.414 | 78 | 0.8078 |
| 2.0 | 1.936 | 141 | 0.8011 |

At 78 independent families, with half using two packets and half one, three prompts and one repeat, collection would require 351 responses per model and 702 individual output ratings. This is an illustrative workload for budgeting. Increasing the number of responses on the same six families does not supply 78 independent decisions. The secondary test of conflict handling uses only paired families and needs its own precision assessment for a confirmatory claim.

Run python plan_case_count.py to reproduce the table. Before freeze, record the team's cost-based target, expected retention, credible range of paired SDs, case mix, available reviewer time and selected enrollment. Maintain distinct development and held-out families.
