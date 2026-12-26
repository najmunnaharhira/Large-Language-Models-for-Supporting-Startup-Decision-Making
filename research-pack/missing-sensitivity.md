# How sensitive is the evidence score to missing reviews?

This exploratory diagnostic preserves the original primary estimate. It uses all planned comparisons to bound the effect of missing data. Keep participant-level inputs and outputs private.

## Formative pilot stress test

All twelve original evidence marks are present. The three-family staged minus one-pass difference was +1.50 points. The code temporarily hides each possible subset of the twelve marks, keeps the rest unchanged and allows each hidden mark to range from 1 to 5. It checks all 4,096 subsets without editing the source files. Each row below describes hypothetical data loss. Counts are exhaustive pattern counts and do not estimate the probability of missingness.

| Hidden marks | Possible subsets | Lowest possible difference across subsets | Subsets allowing zero or lower | No complete family |
|---:|---:|---:|---:|---:|
| 0 | 1 | 1.50 | 0 | 0 |
| 1 | 12 | 0.83 | 0 | 0 |
| 2 | 66 | 0.17 | 0 | 0 |
| 3 | 220 | -0.50 | 116 | 64 |
| 4 | 495 | -1.17 | 420 | 288 |

With three hidden marks, 84 subsets still produced a positive complete-case estimate while the all-planned difference could be zero or lower. Sixty-four subsets left no complete family. These categories should not be added to 116 because one describes the availability of a complete-case estimate and the other describes the lower bound.

Even with all marks present, this exercise says nothing about sampling uncertainty beyond the three pilot cases. Pilot procedures and the proposed single-turn comparison differ. Never use the pilot's tolerance of two hidden ratings as an enrollment, exclusion or stopping rule.

## Prospective use

Run from the repository root with Python 3.11 or newer. The first command is a focused offline test suite. It checks archived analyses, including the 18-response development probe, without model downloads or live ratings. It does not run new inference, verify reviewer identities or rerun the large planning simulations.

```sh
python -E -s -B verify_research.py
python -B stress_pilot_missing.py
python -B analyze_missing_sensitivity.py frozen-run-list.csv outcomes.csv --target 0.5
```

The last command requires the actual joined study files. It validates inputs through the primary analysis and recomputes the missing-score bounds independently with exact rational weights. An inconsistency stops the report. A single rating in one arm has weight 1 / (2 F P R), with F planned families, P packets in its family and R planned repeats for that packet within the model. The sign is positive for structured and negative for evidence-only. Baseline scores do not enter this contrast.

- **Complete cases.** Compare the primary mean with the range after dropping each eligible family once. A null deletion result indicates fewer than two eligible families. Do not remove influential cases from the main result on this basis.
- **All planned rows.** Replacing each unavailable mark by 3 defines the midpoint of the possible range. It is an illustration, not a replacement for observed ratings. The reported limits place missing marks at opposite scale endpoints while keeping every known score fixed. Report interval width from technical output loss separately from width due to missing human ratings. The two widths add to the total. These are identification bounds, separate from a bootstrap confidence interval.
- **Tipping counts.** Starting at the midpoint, each unknown mark can reduce the contrast by twice its weight. Sorting these capacities from largest to smallest gives the fewest extreme replacements needed to reach zero or the chosen threshold. Zero means the midpoint is already at or below that cutoff. Null means even all adverse endpoints cannot reach it. A missing output contributes two hypothetical marks. This does not license assigning scores to absent responses. A lower bound equal to the target satisfies the inclusive target criterion but can still reach the target exactly.
- **Interpretation.** The default half-point target remains a planning assumption. Choose the meaningful threshold before collection. With 78 families and one repeat, one unknown mark widens the possible range by 2/78 points for a single packet or 1/78 for a paired family. An absent output doubles each amount. Record actual technical failures, preserve individual initial marks and inspect unequal missingness by arm before attributing differences to prompting.

The tests enumerate all 625 score assignments for four missing marks in a synthetic design with unequal repeats and both packet types. Other tests cover complete loss of one model's outcomes, baseline-only exclusions, equality at zero and invalid targets.
