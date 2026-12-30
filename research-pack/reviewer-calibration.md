# Two-stage reviewer calibration

Use this optional workflow before formal collection. The domain expert solves cases independently. R1 and R2 rate responses. Keep the roles and materials separate. Confirm the institutional determination, reviewer arrangements and consent before collecting human judgments.

## Practice

Run `python prepare_calibration.py PRIVATE_DIRECTORY` with an unused destination outside version control. This generates an isolated practice fixture with two published workshop scenarios and six authored examples. The three condition labels are placeholders for software compatibility. No model generated these examples. Keep the fixture, mapping, return files and parent directory private. Do not pool practice scores with pilot or held-out outcomes.

1. Give each rater only their own ZIP under first. They should extract it, read START.txt, read each case and response in the order in ratings.csv, and return the completed CSV privately. Preserve original files in separate directories. Record unexpected blanks and the reason for missing ratings. Never substitute a midpoint for missing data.
2. After both initial returns are archived, run `python release_ratings.py PRIVATE_DIRECTORY/fixture PRIVATE_DIRECTORY/second --practice --returns R1_PATH R2_PATH`. Use the actual paths to the two ratings.csv files in that order. The exporter rejects completely blank forms and swapped labels. It preserves individual missing scores. Verify any gaps before release. Retain SHA256SUMS.txt and both coordinator copies of the returns. These checks detect differences and do not authenticate authorship.
3. Send only each rater's followup ZIP after both initial judgments are preserved. Keep the original scores unchanged. Collect decisions.csv, audit.csv and claims.csv. Retain time across both stages. Do not reveal other scores or the private key. Collect the reviews before discussing disagreements.
4. For discussion, examine whether the answer distinguishes confirmed registrations from attendance, handles differing counts before the deadline, and avoids inventing historical cancellations. Separate unsupported claims from a direct contradiction. A grounded response can still recommend an infeasible action. Record unresolved rubric questions, reasons and version changes before the main study. A six-item exercise cannot establish reliability or justify selecting raters by agreement.

## Formal study

After approvals, collection and masking, use `python release_ratings.py STUDY FIRST_DESTINATION` and later `python release_ratings.py STUDY SECOND_DESTINATION --returns R1_PATH R2_PATH --evidence-archive FIRST_DESTINATION --evidence-sha256 SAVED_DIGEST`. Use fresh private destinations. Do not distribute the original annotation folders, which already contain the later rules. The first release contains only the primary anchor, ratings form and masked cases and responses. Followup requires decision rules supplied at freeze. Use the archived initial files for the primary join. Preserve followup returns separately for secondary analysis. This exporter cannot verify when an individual read a document or whether ratings were independent.

Run `python -m unittest -v test_rating_release` to check release contents, unchanged initial scores, mode separation, invalid returns and rule tampering.

## Verify the original release before linking scores

Use a fresh private folder for each stage. The initial export writes private-evidence-receipt.json beside the ZIPs. The record binds both ZIP files, freeze manifest, collection log and private rating key. Save its SHA-256 separately in the restricted study log before issuing either ZIP. Keep the exact files. For practice releases created by prepare_calibration.py, record the receipt digest directly from the newly created first folder at issuance.

Only distribute the individual assigned ZIP. Never distribute the release folder, receipt, checksum list, coordinator key or archived returns. Confirm the recipient and the issued file against the restricted log. The ZIP format provides no transfer confidentiality.

Use the saved digest to verify the original release before the primary join and again before follow-up. For practice data add --practice to both commands.

```sh
python -B evidence_receipt.py STUDY FIRST_DESTINATION SAVED_DIGEST
python -B release_ratings.py STUDY SECOND_DESTINATION --returns R1_PATH R2_PATH --evidence-archive FIRST_DESTINATION --evidence-sha256 SAVED_DIGEST
```

The linked follow-up checks the first release before and after export. It saves the first receipt digest outside the reviewer ZIPs. Each export reads back the archive inventory, checks its entries for read errors and compares each case and response to the coordinator originals. Decision rules are compared with the frozen version. Reviewer instructions are regenerated from code and frozen rubric and severity text. Keep the exact code revision in the study log.

The legacy command without both reference options cannot establish continuity with the issued first release. Do not reconstruct an issuance digest from a current copy after the fact. Record any missing reference or mismatch as an exception for investigation. These checks cannot establish who received an archive, whether consent is valid, whether a human read the materials independently or whether unstructured text contains indirect clues.
