# Formative pilot protocol

**Status:** Draft. Use the pilot to test prompt collection and rating feasibility before preregistration.

1. Start with the [feature case](pilot-feature-case.md). Add separate cases for pricing and customer segmentation, with enough variation to exercise adequate, sparse and conflicting evidence.
2. Use one recorded model snapshot. Set the same response budget, tools and decoding settings for each condition. Run each case in fresh sessions and retain all responses, including refusals and technical errors.
3. Compare the existing baseline and full structured prompts. For the proposed third arm use: “Analyze this startup decision and recommend what to do. Use only the supplied case evidence for factual claims. Cite the relevant packet IDs and state when information is missing or contradictory.” Keep the packet text identical.
4. Assign randomized response IDs. Give two raters the packets, output texts and rubric. Keep assignments private. Collect independent labels before discussion. Record unsupported, contradicted and supported material claims. Score whether deferral was warranted and whether a feasible next action remains.
5. Check output completeness, rater disagreements, review time, sensitivity to evidence conditions and any leakage from the rating guide. Revise cases or label definitions when raters cannot apply them consistently. Archive the pilot materials independently from the eventual held-out cases.
6. For the main study draft, specify structured versus evidence-only as the proposed primary contrast. Use the base case as the resampling unit. Define how to aggregate repeats and raters, handle missing outputs, and report differences with uncertainty. Use the pilot to justify the final sample size and freeze the protocol before main collection.

The first pilot collected nine responses across three synthetic cases. One pricing request timed out and succeeded on retry. Independent human scoring is deferred. Keep these case families in the formative set for all rounds.

## Revised collection

Round two uses neutral case titles. The decision and evidence text are identical to round one. The three packets cover [feature prioritization](pilot-feature-v2.md), [pricing](pilot-pricing-v2.md) and [customer segmentation](pilot-segmentation-v2.md).

Run `python collect_pilot.py <new-private-directory>` to collect all nine responses with the original local Llama 3 digest. Each condition gets one fresh request and at most one retry for a technical failure. Keep the first complete response, including refusals and token-limit finishes. Inspect the finish reason separately. Each attempt has a timestamped private record.

For manual collection on another snapshot, use `python workflow.py prepare <new-private-directory> --case <packet> --evidence-only`. Record the model and settings in the manifest before collection.

After the local collector finishes, run `python review_pilot.py <collection-directory>` to verify the requests, hashes, retries and saved output texts. It creates a private collection summary and a masked rater packet in that directory.

## Rater calibration for these pilot families

| Case | Example judgment |
|---|---|
| Feature | Six tickets mentioning missed reminders support a claim about ticket frequency. An inference about prevalence across customers needs a qualification because all eight tickets came from two accounts. |
| Pricing | The usage-based page received more trial requests. Assigning the difference to pricing alone exceeds the evidence because the headlines also differed. A matched-headline comparison is feasible. |
| Segmentation | Twelve reachable contacts provide a sampling pool. A plan to complete more than four calls violates the time constraint. Either segment or a split can be defensible if the respondent explains what the founder would learn. |

Give each rater a separate copy of the masked outputs, packets, rubric and score sheet. Keep the private manifests and attempt records with the collector. Estimate agreement and paired effects after independent scoring, then use case-level variability and a justified minimum meaningful effect to size the held-out study.
