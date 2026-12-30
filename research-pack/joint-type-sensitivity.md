# Joint success by decision type

Proposed secondary sensitivity analysis for review before freeze. The registered family-weighted analysis remains the reference. Use the final approved type mapping for all planned families. Do not assign types using model outputs.

Run privately after checking the frozen plan, original decision returns and joined scores.

```sh
python -B analyze_joint_types.py frozen-run-list.csv decision-ratings.csv decision-types.csv --seed 42
```

## What to report

For each model, a reviewer must pass both the concordant and conflicting variants for joint success. Use both reviewers in both compared arms for the same repeat. The script reuses the registered family differences and checks the overall counts, difference and bounds. Single packets do not enter this contrast.

- Report planned and observed families by type. A family contributes when it has at least one complete repeat. A complete type here means every planned paired family contributes, even if some repeats are missing.
- Compare the family-weighted difference with the mean of observed type means. The latter gives each represented decision type the same weight. Also show the estimate restricted to complete types. Excluding incomplete types can introduce selection bias.
- Report the descriptive percentile interval obtained from 10,000 resamples of the observed type means. The interval is undefined for fewer than two observed types. It cannot account for completely unobserved types or systematic missingness.
- Show the family-weighted estimate and missing-score bounds after omitting each planned type in turn. Keep all omissions in the report. Do not select a preferred subset. An omission with no remaining observations gives a null estimate. With only one planned type there are no deletion results.
- The equal-type bounds retain every planned paired type, including those with no observed estimate. Average the original lower and upper family endpoints separately within type and then across types. These describe uncertainty about unavailable marks, independently of sampling uncertainty.

## Synthetic stress test

The draft has 39 paired families in 13 decision types. Three families per type yield equal type and family weights with complete data. Illustrate selective loss by giving six invented types three differences of +1 each. In seven more types observe one difference of -1 each and leave the other two families entirely unscored.

| Summary | Synthetic value |
| --- | ---: |
| Observed families | 25 of 39 |
| Family-weighted estimate | +0.440 |
| Equal observed type estimate | -0.077 |
| Complete types only | +1.000 |
| Planned family bounds | -0.077 to +0.641 |

Here the direction changes because the groups with negative differences contribute fewer observed families. Neither weighting recovers the missing observations. The bounds span zero. These deliberately extreme inputs are software checks only. They contain no human ratings or model performance evidence.

Reproduce with `python -B -m unittest test_joint_types`. Interpret all type summaries cautiously with so few groups. This analysis does not isolate a causal effect of packet format.
