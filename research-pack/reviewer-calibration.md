# Two-stage reviewer calibration

Use this optional workflow before formal collection. The domain expert solves cases independently. R1 and R2 rate responses. Keep the roles and materials separate. Confirm the institutional determination, reviewer arrangements and consent before collecting human judgments.

## Practice

Run `python prepare_calibration.py PRIVATE_DIRECTORY` with an unused destination outside version control. This generates an isolated practice fixture with two published workshop scenarios and six authored examples. The three condition labels are placeholders for software compatibility. No model generated these examples. Keep the fixture, mapping, return files and parent directory private. Do not pool practice scores with pilot or held-out outcomes.

1. Give each rater only their own ZIP under first. They should extract it, read START.txt, read each case and response in the order in ratings.csv, and return the completed CSV privately. Preserve original files in separate directories. Record unexpected blanks and the reason for missing ratings. Never substitute a midpoint for missing data.
2. After both initial returns are archived, run `python release_ratings.py PRIVATE_DIRECTORY/fixture PRIVATE_DIRECTORY/second --practice --returns R1_PATH R2_PATH`. Use the actual paths to the two ratings.csv files in that order. The exporter rejects completely blank forms and swapped labels. It preserves individual missing scores. Verify any gaps before release. Retain SHA256SUMS.txt and both coordinator copies of the returns. These checks detect differences and do not authenticate authorship.
3. Send only each rater's followup ZIP after both initial judgments are preserved. Keep the original scores unchanged. Collect decisions.csv, audit.csv and claims.csv. Retain time across both stages. Do not reveal other scores or the private key. Collect the reviews before discussing disagreements.
4. For discussion, examine whether the answer distinguishes confirmed registrations from attendance, handles differing counts before the deadline, and avoids inventing historical cancellations. Separate unsupported claims from a direct contradiction. A grounded response can still recommend an infeasible action. Record unresolved rubric questions, reasons and version changes before the main study. A six-item exercise cannot establish reliability or justify selecting raters by agreement.

## Formal study

After approvals, collection and masking, use `python release_ratings.py STUDY FIRST_DESTINATION` and later `python release_ratings.py STUDY SECOND_DESTINATION --returns R1_PATH R2_PATH`. Use fresh private destinations. Do not distribute the original annotation folders, which already contain the later rules. The first release contains only the primary anchor, ratings form and masked cases and responses. Followup requires decision rules supplied at freeze. Use the archived initial files for the primary join. Preserve followup returns separately for secondary analysis. This exporter cannot verify when an individual read a document or whether ratings were independent.

Run `python -m unittest -v test_rating_release` to check release contents, unchanged initial scores, mode separation, invalid returns and rule tampering.
