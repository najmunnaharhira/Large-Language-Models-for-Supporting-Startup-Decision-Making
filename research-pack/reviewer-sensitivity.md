# Reviewer sensitivity and clustered planning checks

Prospective design work. No model responses, held-out packets or actual ratings entered these simulations. The checks do not authorize a change in enrollment or analysis.

## Why the unit matters

The candidate structure has 26 decision types, three families per type, split equally between paired and single formats at the type level. Repeated reasoning patterns may correlate results within type. A missing rating in either compared arm can remove an entire family when only one repeat is planned. For independent per-output availability q and per-reviewer completion r conditional on an output, retention for a family of k packets is (q x r^2)^(2k). At q = r = 0.99 this is about 94.1% for singles and 88.6% for pairs. Baseline availability does not affect this contrast.

Run `node research-pack/cluster-planning.mjs --check` for the built-in checks. Run `node research-pack/cluster-planning.mjs` to reproduce [the JSON](results/cluster-planning.json). Tested with Node 24.11.1. Each of six scenarios uses 2,000 simulated studies and 1,000 percentile resamples per method per study, seed 20261226. The intended study analysis still uses 10,000 draws. The largest Monte Carlo standard error of a single estimated rate is about 1.12 percentage points. Cells share random streams to reduce simulation noise.

We simulate bounded family differences directly. The centered distribution has support -2.5 to 2.5 in unit steps with probabilities 0.12, 0.15, 0.23, 0.23, 0.15, 0.12 and variance 2.29. Shifting each draw by 0.5 reproduces the middle scenario of the earlier [bounded planning exercise](held-out-draft/2026-12-21-power-sensitivity.md). For target within-type correlation rho, each family takes a shared type draw with probability sqrt(rho) and otherwise gets an independent draw. This mechanism gives correlation rho before missingness. A draw is retained with the probability above. The selective scenario uses reviewer completion 0.96 below the assumed effect and 1 above it. The two effect scenarios use identical centered draws and missingness, so the alternative interval is the null interval shifted by 0.5.

The family method resamples retained families. The type method averages retained families within each observed type and resamples those type means equally. These methods can weight incomplete types differently. Coverage means the two-sided nominal 95% interval contains the true effect. Positive means its lower limit exceeds zero when the true difference is +0.50. These rates depend on the assumed distribution and missingness.

| Families | Correlation | Rating completion | Coverage, family / type | Positive, family / type |
|---:|---:|---:|---:|---:|
| 78 | 0 | 99% | 94.75% / 93.90% | 79.80% / 78.70% |
| 78 | 0.25 | 99% | 89.55% / 93.45% | 73.90% / 64.20% |
| 78 | 0.50 | 99% | 83.25% / 92.85% | 71.30% / 53.55% |
| 78 | 0.25 | 98% | 89.65% / 93.60% | 72.15% / 61.50% |
| 78 | 0.25 | selective | 80.90% / 90.70% | 90.05% / 79.20% |
| 144 | 0.25 | 99% | 89.55% / 94.00% | 93.70% / 88.40% |

With selective loss the family estimate averaged 0.150 points above the true value. Even under zero effect, 18.15% of family intervals excluded zero in the positive direction. Treat apparent gains under selective loss with caution. Monitor missing scores by reviewer before unmasking. Preserve actual missingness and report bounds. The simulation does not model individual reviewer severity, correlated reviewer dropout, retries or the distribution of individual scores.

**Before freeze**, decide whether the target is the fixed set of cases or a wider population of decision types. For broader inference, agree on the type mapping and inference method before collection. Report the family and type analyses together. When they differ materially, qualify any claim of generalization. Consider the 78-family design exploratory for wider claims if the clustered sensitivity is plausible. The 144-family scenario preserves the exact format balance with 48 distinct types and would require 648 requests and 1,296 initial ratings at one repeat. It is a hypothetical resource tradeoff. Additional near-duplicates would not create independent types.

## Reviewer checks after masking and independent scoring

Run `python analyze_reviewer_sensitivity.py frozen-run-list.csv outcomes.csv` on the same validated inputs as the primary analysis. Use `python -m unittest -v test_reviewer_sensitivity` for software fixtures.

- Agreement uses every doubly rated output by arm, including those outside complete comparisons. Inspect the 5 by 5 table, exact agreement, linearly weighted kappa, signed reviewer gap, gaps of two or more points and missing counts. A missing output is counted separately from missing reviewer judgments. Undefined kappa remains null.
- Each reviewer's structured minus evidence-only difference uses the same eligible families and matched repeats as the primary analysis. The average of the two reviewer estimates should recover the primary difference. Strictly opposite signs flag comparisons where averaging could conceal disagreement. Ties are separate.
- Ordinal win, tie and loss fractions compare scores within reviewer without using the size of the score gap. Average reviewer indicators, repeats within packet, packets within family and then families. Empty samples return null. These descriptive checks preserve original marks and do not select raters, replace the primary outcome or authorize post hoc exclusions.

## Sensitivity to the spacing of evidence scores

The reviewer report includes `ordinal_thresholds` for each snapshot. It uses the primary matched sample and the same nested weights as the win fractions. For each threshold k from 2 through 5, compute the difference in fractions scoring at least k (structured minus evidence-only). Sum the four gaps to recover the ordinary score difference. The implementation checks this identity separately in every included family. An empty sample returns null.

For any common strictly increasing scoring rule, multiply each gap by the corresponding adjacent step size and sum. Positive and negative gaps together imply the direction can reverse. If every gap is nonnegative and at least one is positive, every such scoring rule gives a positive difference. The reverse holds for nonpositive gaps. All zero gaps imply a tie. This check assumes identical scoring rules across reviewers and arms.

With endpoints fixed at 1 and 5 the positive step sizes sum to 4. Concentrating nearly all of that span on one step gives limiting differences of four times the smallest and largest gaps. These limits describe scale choices and carry no sampling uncertainty information. Keep the registered equal-step estimate and report all four gaps together.

### Archived formative pilot DD-PE-003

Run `python -B ordinal_thresholds.py` to replay the initial R1 and R2 scores with the archived staged assignment. The three cases give six paired reviewer comparisons. Staged minus comparator gaps at thresholds 2, 3, 4 and 5 are respectively 6/6, 2/6, 1/6 and 0/6. The equal-step difference is +1.5 points. Its direction remains positive, but scoring rules can bring it arbitrarily close to 0 or 4. Most of the equal-step difference comes from crossing the lowest threshold. These three formative cases cannot establish generalization to held-out cases.

Run `python -B -m unittest test_ordinal_thresholds test_reviewer_sensitivity` for the archive replay, a nonlinear scoring check across all 625 four-score combinations, and synthetic checks including a possible reversal and incomplete ratings.
