# Review checks before joining results

Work in a restricted folder outside Git. Keep original files unchanged. After both independent second-stage returns arrive, run from the repository root with the actual private paths.

```sh
python check_review_returns.py STUDY R1_RETURN R2_RETURN --private-flags PRIVATE/review-flags.json
python analyze_response_audit.py STUDY R1_RETURN R2_RETURN
```

Each return directory contains decisions.csv, audit.csv and claims.csv. The first command verifies masked assignments, response and case hashes, rule versions, headers, audit counts and form values. It reports aggregate counts. The optional private file uses masked IDs and issue codes and refuses to replace an existing file. Keep both outputs private until disclosure review.

Check each flagged quotation against the response. Matching preserves case and punctuation and collapses whitespace. Review missing actions or quotes on passed decisions, unknown evidence numbers, missing evidence on supported or contradicted claims and repeated normalized claim text. Use explicit IDs such as E1, E2. Explain absent support using none. Formatting differences may trigger flags. Review unflagged examples as well. The code cannot establish whether a quotation is relevant, a citation supports the claim, or a reviewer was independent. Record corrections separately, retain the original judgments and document any reason to rerun an analysis.

## Interpretation

For recognition, feasibility, composite decision, deferral and severe failure, the tables use one matched pair per completed output within a snapshot and arm. Rows identify R1 and columns R2. Report output failures separately from missing assessments. Exact agreement and unweighted Cohen's kappa exclude missing pairs. A null kappa means expected disagreement was zero or no paired ratings were available. Examine category frequencies and the disagreements themselves. The tables are descriptive because responses share case families. Do not match reviewer-specific claim numbers or pool independent claim counts.

For the older formative pilot run `python analyze_pilot_agreement.py`. Its binary fields differ from the later decision-response rubric. Exclude jointly inapplicable arithmetic checks, retain blank counts and resolve applicability mismatches separately before interpretation. Never use pilot agreement as a substitute for agreement on new outputs.

The Git exclusions reduce accidental staging of common generated files. They do not protect already tracked material or arbitrary filenames. Review staged paths and file contents before publishing. Use only authorized, disclosure-reviewed research artifacts. The integration test uses public cases and synthetic marks only for software validation.
