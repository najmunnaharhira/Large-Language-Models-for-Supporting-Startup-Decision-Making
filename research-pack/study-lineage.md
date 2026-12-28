# Checking V3 study records before analysis

Use these checks privately with the local V3 collector and the workflow version used for the freeze. Record the original freeze digest in a separate archive before collection. Keep the initial independent returns and any later decision returns separately, in R1 and R2 order. Never derive the expected digest from the analysis copy.

After collection, run the following from the repository root, replacing the placeholders with local paths and the archived digest.

```sh
python -B verify_study_lineage.py STUDY --freeze-sha256 ORIGINAL_SHA256
```

This checks the frozen inventory, planned requests, prompts, attempt sequence and final records. The local protocol permits one retry after an error or empty answer. Elapsed time covers all attempts. Token counts refer to the successful attempt. Both join flags remain false until the corresponding source forms are checked.

After joining scores, repeat the check with the original returns. Omit the entire --decisions option for an initial-only analysis. If a decision table exists, supply both decision returns.

```sh
python -B verify_study_lineage.py STUDY --freeze-sha256 ORIGINAL_SHA256 --ratings R1_ORIGINAL.csv R2_ORIGINAL.csv --decisions R1_DECISIONS.csv R2_DECISIONS.csv
python -B analyze_completion_sensitivity.py STUDY --freeze-sha256 ORIGINAL_SHA256 --ratings R1_ORIGINAL.csv R2_ORIGINAL.csv --decisions R1_DECISIONS.csv R2_DECISIONS.csv
```

Investigate any mismatch against archived originals before reporting results. Keep raw records, review forms and diagnostic paths private. These consistency checks cannot authenticate reviewer identity, confirm approvals, validate manual refusal labels or detect coordinated replacement of the underlying records and their references.

## Interpreting the sensitivity analysis

The primary structured minus evidence-only contrast retains scored responses that reach the token limit or contain a refusal. The script reconstructs that estimate and checks the family count and mean against the primary analysis. A matched repeat needs scores from both reviewers in both arms.

Three descriptive analyses remove the entire matched repeat when either arm reaches the token limit, carries a refusal flag, or meets either condition. Report retained pairs and families alongside the estimates. Compare each restricted estimate with the original estimate on the same surviving families to distinguish changes in family composition from changes within retained families. Restriction can select easier cases and can depend on the method itself. These differences cannot establish a causal effect of truncation or refusal. Keep missing-response sensitivity separate.

The offline tests exercise synthetic records only. They provide no held-out performance evidence.
