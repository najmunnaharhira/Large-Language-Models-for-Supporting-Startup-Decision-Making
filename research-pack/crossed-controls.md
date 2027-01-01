# Crossed arithmetic controls for discrepancy size

This is a proposed extension to the [numeric cue audit](numeric-cues.md). Keep all control keys private. The original bank is unchanged. The new cells are numerical specifications, not instructions for case enrollment or model generation.

For a positive reference x and threshold-crossing value y, take the absolute distance between x and the old same-side proposal c. Move this distance away from y starting at x to obtain z. Fail if z is nonpositive. Cross (x, y) and (x, z) with both the original threshold and the midpoint of x and z. Keep the comparator fixed. The two policy limits and two observation pairs create four cells.

Each observation pair occurs once per label. Each threshold also occurs once per label. Thus an observation-only classifier has exactly two correct predictions per complete block. Policy-only prediction has the same constraint. A model that uses both inputs can exceed this score. Other cues, including relative distance to a threshold or unrealistic policy wording, still require investigation.

## Reproduction

Run the synthetic tests from the repository root.

```sh
python -B -m unittest test_crossed_controls test_numeric_cues
```

An authorized coordinator can reproduce the private diagnostic using the same inputs as the original numeric cue audit. Omit --private-key for aggregate output only.

```sh
python -B crossed_controls.py BANK POLICIES.csv CONTROLS.csv --private-key PRIVATE/crossed-control-key.json
```

The original and crossed analyses use the same relative-gap cutoff procedure with whole decision types held out. Never split a family across folds. The new balance holds by construction and offers no evidence of model improvement. The [draft paper](../manuscript/startup-v3-draft.md) describes the audit and the separate planned study.

## Conditions for any later use

Check units, achievable ranges, ties and rounding with a domain expert. Establish that both policies are credible and that all other constraints remain coherent. Check matched text formatting. Randomize the presentation independently of the private key, withhold labels and keep all four cells together for analysis. A missing or reweighted cell can break the guarantee. Recheck margins and report exclusions. Obtain separate approval before changing the planned bank, reviewer workload or protocol.

## Check both record orders

The observation-only guarantee leaves room for a rule that uses some policy information. Test the direction rule (move toward the threshold) and distance rule (move at least the absolute distance to the threshold) in both orders. Reversal applies to equally authoritative numerical records only. It is inappropriate for a chronological update or an explicit source hierarchy.

Run the public synthetic illustration and tests from the repository root.

```sh
python -B audit_control_order.py
python -B -m unittest test_control_order test_crossed_controls
node research-pack/cluster-planning.mjs --check
```

The illustration uses four invented blocks, one per comparator. It demonstrates the mechanism. Reproducing the manuscript counts requires the private key generated from the 39 candidate family mappings. Keep that file outside Git. The command reads it locally and prints aggregate counts.

```sh
python -B audit_control_order.py --private-key PRIVATE/crossed-control-key.json
```

Report forward and reverse correct counts, correct in both orders, prediction changes and blocks correct in all eight presentations. A reversal does not create a new independent case. The exact comparator generates the labels and is a software check only.

For a fixed observation-only classifier, n/2 of n equally weighted cells are correct. With m omitted, retaining all possible correct classifications gives the upper accuracy bound min(n/2,n-m)/(n-m). Retaining as many errors as possible gives the lower bound max(0,n/2-m)/(n-m). These are worst-case bounds. The separate expected count of complete blocks assumes uniform loss without replacement. Never use the loss model to fill missing human scores.

The planning simulation in the paper uses the first three scenarios in research-pack/results/cluster-planning.json. Run `node research-pack/cluster-planning.mjs` to regenerate all six scenarios.

## Test whether equality changes the decision

Run `python -B boundary_controls.py` for a synthetic illustration or `python -B boundary_controls.py --private-key PRIVATE/crossed-control-key.json` inside an authorized workspace. Keep the key and generated cases private. This exploratory arithmetic diagnostic is separate from the proposed 117 packets and requires review before any extension.

For each of two observation pairs, use both orders and each endpoint as a threshold. At each endpoint compare strict and inclusive policies in both directions. This yields 16 matched contrasts per family. The 624 contrasts in the private audit reuse 39 families. Each direction-only or distance-only rule scored 624/1,248 individually and 0/624 on both members. A rule that predicts disagreement whenever equality is included scored 312/624 on both members. These are software controls.

Use `score_actions` with ordered binary decisions aligned to generated presentations. Inverting both decisions preserves disagreement while making both decisions wrong. Report exact ordered decisions alongside disagreement and missingness. A fixed comparator-blind decision vector gets one of four policies right on a complete equally weighted set. These guarantees depend on retaining the matched sets. Since every threshold is an endpoint, also retain ordinary off-boundary cases to detect reliance on equality alone.

## Test policy selection away from equality

Run `python -B policy_selection.py` for invented inputs or add `--private-key PRIVATE/crossed-control-key.json` in an authorized workspace. Keep the inputs and all case-level material private. Both diagnostics are exploratory arithmetic checks outside the 117-packet protocol.

In the first design, switching the applicable position reverses the crossing while preserving every numerical input. Swap the thresholds as well so a position alone cannot predict the label. Pass answers to `score(rows, answers)` in generator order as (zero-based selected position, first eligibility, second eligibility) with integer binary entries or None for a missing answer. The both_blocks count requires joint correctness in all eight presentations across orderings of the policies, selections and comparison directions. It does not measure narrative comprehension.

In the second design, `independent` checks the key for all four combinations of crossing status across policies. Negating the unused policy now succeeds on half the presentations. Always using the first policy still gets 62.5% of ordered vectors right. Use separate denominators for relevant and irrelevant changes. Each presentation participates in both kinds of comparison. Neither design adds independent cases. A future language task needs separate review and must avoid exposing generation order or the active position as an answer field.

## Measure how much credit policy overlap gives a fixed answer

Run `python -B policy_overlap.py` on synthetic inputs or add `--private-key PRIVATE/crossed-control-key.json` inside an authorized workspace. This re-pairs the 4,992 independent-threshold presentations by switching only the applicable policy. It introduces no new cases. The CLI prints aggregate counts only.

For each tuple from `pairs(rows)`, supply `score(rows, responses)` with two ordered record vectors, first for policy 0 and then for policy 1. Use None in place of each missing vector. Restore the matched order after any randomized administration. This order differs from the previous panel generator. Do not reuse positional predictions without matching the records, threshold list, comparator, source family and applicable policy.

A fixed answer can earn half credit plus half the proportion of identical targets. Agreement alone yields a 75% ceiling and exact ordered decisions yield 62.5%. The 1,872 pairs with distinct actions expose this shortcut. Report informative_both_exact divided by informative_pairs, plus both_exact and missing by stratum. Also report the 624 identical-action pairs separately. Sensitive pairs include cases where both actions reverse but agreement stays unchanged. Keep these results separate from policy identification, operational feasibility and the proposed 117-packet study.

The zero paired score applies only to repeated identical answers. Independent draws from a common distribution can achieve at most 25% in expectation on distinct targets. Equal marginal distributions with dependence permit up to 50%. Predictable ordering or identifiers could break those assumptions. These ceilings are design properties, not inferential thresholds or observed model scores.
