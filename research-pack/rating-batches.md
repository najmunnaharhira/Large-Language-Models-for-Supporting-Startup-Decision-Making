# Proposed V3 reviewer schedule

This optional procedure requires prospective approval. The default release stays unchanged. The design addresses repeated exposure and order effects. It cannot guarantee reviewer independence or prevent recognition of similar content.

## Allocation

One snapshot, one repeat, 39 paired and 39 single families give 351 planned answers per reviewer. Construct 13 batches of 27. Each of three consecutive nine-item blocks per batch has one answer from every combination of prompt condition and packet variant. A family appears at most once in a batch and skips at least one batch before its next appearance.

Shuffle families separately by format. Assign three families to each starting batch. Cycle through offsets 0, 2, 4, 6, 8 and 10 for paired families and 0, 4 and 8 for singles, wrapping modulo 13. Alternate paired variants. Rotate randomized condition assignments across each triple for each variant. Randomize the positions of the three items in each condition-by-variant cell, then shuffle each block of nine. Neither response text nor rating values enter allocation.

Schedule all planned requests first. Remove unavailable responses without replacing them. Consequently actual block balance may change. If a whole batch is unavailable, keep its break in the work plan. Record actual coverage and deviations separately. Score eligible refusals and truncated text as planned. Do not add missing scores or drop hard cases to balance workload.

## Operation

If approved, append `--balanced-v3` to each existing `release_ratings.py` invocation. Use fresh private destinations. Independent random draws are made for each reviewer and stage. Archive the first valid release and its checksums immediately. Redistribute the same authorized archive if needed. Regenerating the schedule changes the order. Record any necessary replacement and its rationale. Never select a draw based on responses or scores.

The reviewer ZIP includes schedule.csv with only batch and masked output ID. Rating and audit forms follow that order. Keep the assignment key, other reviewer files and coordinator records private. Collect the original evidence scores before releasing decision aids. Pauses and withdrawal remain available throughout. A batch is an ordering unit, not a requirement to work continuously. Confirm capacity for both stages, breaks, training and any follow-up.

## Design-only checks

With all 351 items, uniform shuffling has an expected four same-family neighboring pairs per order. Each of 39 paired families contributes 6 x 5 ordered pairs and each of 39 single families contributes 3 x 2. Each ordered pair has adjacency probability 1/351. The proposed schedule excludes those neighbors by construction.

Run `python -B -m unittest test_rating_batches test_rating_release` for synthetic checks of balance, spacing, missing items, masked labels and export. The checks do not establish effects on human fatigue, agreement or accuracy. Aggregated before-and-after comparisons of reviewer behavior would require separate justification and permission.
