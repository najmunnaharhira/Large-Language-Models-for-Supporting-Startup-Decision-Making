# Numeric cues in proposed conflict controls

Exploratory design diagnostic for the coordinator after initial review materials are separated. Use a private working directory. Keep raw quantities, draft controls, mappings and results away from raters and independent reviewers during their first assessment.

An inconsistency between two records may warrant acknowledgment even when both imply the same action. To test whether a response distinguishes disagreement from a change in the warranted action, consider a separate control that changes the quantity while keeping both observations on the same side of a policy threshold. A larger discrepancy in every crossing example would give a reader an alternative cue.

## Inputs and checks

Run from the repository root with private paths. The tool requires the draft run list, packet files, issued mapping and decision types under BANK. POLICIES is a CSV with family, reference, changed and rule (for example, `>= 20`). CONTROLS requires family, source_value, alternative and proposed_E3. Use the already reviewed version inventory and confirm the mappings before interpreting any output.

```sh
python -B check_numeric_cues.py BANK POLICIES.csv CONTROLS.csv --private-details PRIVATE/numeric-cue-draft.json
python -B -m unittest test_numeric_cues
```

The tool compares the E3 texts with the agreeing reference. It expects one changed numeric expression, an unambiguous reference in E2 and a manually specified comparator. Its limited English parser handles unsigned decimal quantities, grouped thousands and number words zero to twelve, skipping clock times. Do not apply to signed amounts, dates as structured quantities, fractions or unreviewed units. Independent review must verify the comparator, assumptions and feasible decisions.

1. For each family, compare the absolute gaps of the crossing and same-side examples relative to the original value. Report larger gaps, ties and direction matches. This diagnostic sees both examples at once.
2. For a separate single-example check, use absolute gap divided by the positive reference. Hold out every family of one decision type together. On other types, choose a cutoff that maximizes the number of correct labels across crossings and controls. Search zero and the observed training gaps, favoring the lowest cutoff in a tie. Predict crossing strictly above the cutoff. Pool held-out hits and false alarms across types. Each family supplies one example of each class. This assumes access to the relevant quantity, which can itself require judgment.
3. For arithmetic screening, let x be the reference and y the conflicting value. The alternative observations 2x minus y and x preserve the signed difference y minus x and stay on the original policy side for a single monotone threshold. For example, with a rule of at least 20, the original 24 and 16 can be compared with 32 and 24. Both changes are -8. The relative changes differ. This alternative also changes E2, so it cannot silently replace an original pair.

Check negative and zero values, thresholds at equality, realism, formatting, deadlines and secondary constraints. No generated quantity is automatically eligible. The design check cannot establish model behavior, causal effects or generalization. Do not treat the diagnostic as confirmatory, choose exclusions using its scores or expand the registered bank without fresh review and authorization.
