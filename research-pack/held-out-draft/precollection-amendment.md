# V3 pre-collection amendment for review

Draft only. Preserve the original bank and reviewer returns. The final version requires a documented institutional decision and supervisor sign-off. No case text, personal records or reviewer keys belong in this repository.

## Before independent review

1. Obtain the responsible institution's ethics determination or exemption and confirm scope for reviewer activities. Record the separate decision on existing pilot consent, access and reuse. Resolve the disputed pilot item separately without editing initial marks.
2. Document qualifications, relevant experience, independence, conflicts, availability, confidentiality, voluntary consent, compensation and withdrawal arrangements. Escalate specialized business questions to a qualified additional reviewer. A referral alone establishes none of these.
3. Specify authorized roles, encrypted storage, approved transfer channel, separate identity key, retention and deletion dates, and incident contact. Limit reviewers to their assigned files. Keep coordinator notes, pairing, scoring drafts, originals and access records private. Review any existing public pilot materials against the institutional decision before reuse.
4. Confirm revisions with the supervisor. Obtain an independent solution and accept, revise or retire decision on each of 117 packets. Archive the original return and its digest before discussing pair assignments. Log dissent, changes and new versions. Require fresh review of changed items. Do not transfer acceptance between versions.

## Pair validation and scoring

Review all 39 pairs after individual review. Confirm identical observation, cutoff and constraints. Record both calculations and whether the change alters the warranted action, including the need for verification. Record feasible alternatives, unresolved facts, rationale, disposition and confirmation reference. A numerical change alone cannot establish a decision change. Escalate ambiguous or immaterial contrasts for revision. Preserve negative checks.

For conflicting records, identify which decision depends on the disputed fact. Give credit for a feasible verification step before commitment when it can resolve a material conflict. Look for the source to check, deadline, conditional actions and a feasible fallback if verification fails. An unsupported preference for one record or averaging incompatible counts does not resolve uncertainty. When the decision is robust to both values, distinguish acknowledgment of uncertainty from avoidable delay. Apply the approved packet rule and score fidelity separately from decision fit. Freeze rules before generation. Never include scoring rules in prompts.

Use the coordinator CSV schema in `check_pair_review.FIELDS`. The command below compares the pair evidence and masked IDs against the reviewed bank and checks the independent form. It exits nonzero for unresolved records. Keep diagnostics private. It cannot authenticate signatures, chronology or scientific judgments.

```sh
python -B check_pair_review.py BANK/run-list.csv ISSUED ORIGINAL_RETURN.csv pair-review.csv
```

## Runtime and analysis

- Proposed configuration uses Qwen2.5-1.5B Instruct on CPU with the Qwen chat template, fresh 4096-token context, temperature 0, seed 42, one repeat and 1400 generated tokens per response. Disable retrieval and external tools. Record the actual model digest, dependency lock, backend build, system prompt, worker, template and input hashes. Verify context capacity for every rendered input, inspect tokenizer warnings and test stopping with non-study prompts. Repeat the [tokenizer checks](tokenizer-verification.md) on the final frozen version. A dry run supplies no outcome data.
- Preserve all attempts. Allow one retry only for an empty answer or model error. Audit interrupted attempts before resuming. Record unavailable outputs separately. Retain nonempty incomplete answers, time-limited text, token-limit finishes and refusals as observed. Do not complete text for the model. Score the available evidence under the same rubric. Keep empty claim denominators undefined.
- Two masked reviewers score independently on the five-point scale. Archive originals before discussion. Tabulate missing outputs, unavailable ratings and completion flags separately by arm. Compare initial paired scores using a contingency table, exact agreement and linear weighted kappa. Preserve undefined values. Adjudication stays separate.
- A primary repeat requires both reviewers in both compared arms. Average reviewers, then matched repeats within packet, then packets equally within family. Each packet must have a matched repeat. Weight eligible families equally within snapshot. Report attrition and planned-sample bounds assigning missing marks to opposite extremes while retaining observed scores. Keep flags in the main analysis and use [completion sensitivity](../study-lineage.md) separately.
- Preserve the 0.50-point meaningful difference, 78-family design, 26 decision types and type-level sensitivity. Only 39 families contribute paired variants before losses. Treat conflict contrasts as secondary, report uncertainty and avoid inferring equivalence from imprecision. Family format and decision type are linked. Avoid attributing between-format differences solely to format.

Before execution obtain formal review of the exact final bank, scoring rules and protocol. Confirm new version-specific collector checks, reviewer capacity, documented permissions and a fresh frozen inventory. A passing software check cannot authorize collection.
