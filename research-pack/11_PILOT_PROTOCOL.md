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

## Repeat collection

Step 3 of the [held-out analysis plan](13_HELD_OUT_ANALYSIS_PLAN.md#paired-analysis) averages matched repeat differences within each case. The pilot scripts can collect, verify, mask and analyze further repeats of the three revised cases under a recorded configuration. In the examples, `<private>` stands for a private directory outside the repository.

### Decoding profile

The revised collection used the `greedy` profile: temperature 0, seed 42, `num_ctx` 4096 and `num_predict` 768. At temperature 0 the runtime picks the most likely token at every step, so the seed has no effect on token choice. A second greedy collection is therefore expected to reproduce the first word for word, apart from occasional numerical nondeterminism in the runtime. Changing only the seed at temperature 0 is not expected to change the text either. A repeat that reproduces an earlier one adds no sampling information.

Repeats therefore use the `sampled` profile: temperature 0.8, `top_k` 40, `top_p` 0.9, `num_ctx` 4096 and `num_predict` 768. The first three values are the defaults listed in the [Ollama Modelfile reference](https://docs.ollama.com/modelfile). The profile records them so that a runtime upgrade cannot change them silently. The seed is `42 + repeat - 1`, so sampled repeats 1, 2 and 3 use seeds 42, 43 and 44. The plan is three sampled repeats, which gives 27 outputs and nine per case for each rater. The sampled repeats form their own series starting at repeat 1, because a series that continued the greedy collection would mix two decoding settings. Every sampled repeat needs new ratings, including sampled repeat 1, and the results describe sampled decoding rather than the greedy setting used so far. `greedy` remains the default profile.

### Collect a repeat

```sh
python collect_pilot.py <private>/sampled-r1 --profile sampled --repeat 1
python collect_pilot.py <private>/sampled-r2 --profile sampled --repeat 2 --follows <private>/sampled-r1
python collect_pilot.py <private>/sampled-r3 --profile sampled --repeat 3 --follows <private>/sampled-r2
```

| Argument | Meaning |
|---|---|
| `run_dir` | New private directory for the collection. An existing directory is refused, and the error states whether its status file reports `complete`, `incomplete` or no status. |
| `--profile {greedy,sampled}` | Decoding profile for every request in the collection. Default `greedy`. |
| `--repeat <n>` | Repeat number of the collection within its series. Default 1. |
| `--follows <prior-collection>` | Collection of the previous repeat in the same series. Required for repeat 2 and above. |
| `--seed <n>` | Manual seed that replaces the profile rule. The manifests record the seed source as `manual`. |

Without options, `python collect_pilot.py <new-private-directory>` still collects greedy repeat 1 as described under [Revised collection](#revised-collection).

Before creating the directory, the collector checks that `llama3:latest` with the recorded digest is available and reads the runtime version. For repeat 2 and above it refuses a prior collection that is incomplete, whose repeat number is not one less than the requested repeat, or that uses a different model digest, profile, case set, `num_ctx` or `num_predict`. A sampled repeat therefore cannot follow the revised collection. The collector also renders each prompt from `research-pack/pilot-{case}-v2.md` and refuses to start if its hash differs from the hash recorded in the prior collection. A failed check exits with status 1 and creates nothing. With `--profile greedy` and a repeat above 1, the collector prints a warning that the repeat is expected to reproduce earlier text and then collects.

The collector writes `collection-status.json` at the collection root as `incomplete` before the first request. It sets the status to `complete`, with the finish time, once every case and condition has a completed response. Each condition still gets one request and at most one retry, and labels A, B and C are drawn afresh for every case of every repeat. Each case manifest records the repeat, profile, full option set, seed and seed source, model, digest, runtime version, and UTC start and finish times. From repeat 2 it also records the prior collection path, its repeat number and the SHA-256 digest of its manifest for the same case. If a condition has no completed response after its retry, the collector finishes the remaining requests, leaves the status `incomplete` with a `missing` list, prints the folder path and exits with status 1. Keep that folder for the audit trail and collect the repeat again into a new directory. Do not move a collection after a later repeat has recorded it, because the reviewer follows the recorded paths.

### Build a rating batch

Build one batch per rating round from the collections of one series:

```sh
python review_pilot.py <private>/sampled-r1 <private>/sampled-r2 <private>/sampled-r3 --batch <private>/sampled-batch
```

| Argument | Meaning |
|---|---|
| `collection ...` | Collections to verify. Without `--batch`, give exactly one; the reviewer then writes `Collection review.md` and `rater-packet/` inside it as before. |
| `--batch <new-batch-directory>` | New directory for one masked rating batch of all given collections. It must not exist and must lie outside the collections. |
| `--allow-identical` | With `--batch` only. Include outputs that are byte-identical to an earlier repeat. |

The reviewer applies the single-collection checks to each collection. It also refuses a collection whose status file reports `incomplete`, and from repeat 2 it recomputes the digest of each prior case manifest and names the case and prior collection on a mismatch. The collections in a batch must share one profile and model digest, have distinct repeat numbers and hold the same case packets. A failed check exits with status 1 before the batch directory is created. The batch directory then holds:

- `rater-packet/`, with one folder per case containing `01-discover.md`, one `output-<ID>.txt` per output and `ratings.csv`, and with `rubric.md`, `claim-notes.csv` and `response-notes.csv` at its top level. Output IDs are fresh four-character codes, so they cannot match the A, B and C labels of earlier packets. Each `ratings.csv` lists the case's outputs in one random order, first for R1 and then for R2. File names and score sheets do not show the repeat, collection, label or condition.
- `private-batch-key.csv`, which links each output ID to its case, repeat, profile, collection path, case manifest digest, label, condition and output digest.
- `Batch review.md`, which lists the seed and path of each collection and the repeat, case, condition, output ID, attempts, output tokens, finish reason and identical flags of each output.

Send each rater a separate copy of `rater-packet/` only. The key and the batch review stay with the coordinator.

### Identical outputs

The reviewer compares the bytes of each output with the output for the same case and condition in every earlier repeat. It follows the recorded prior collections back to repeat 1, so a batch of repeats 2 and 3 is still compared with repeat 1, and each earlier collection must still pass its checks. Each identical pair is listed by case, condition, later repeat and earlier repeat. A batch that would contain such an output is refused unless `--allow-identical` is given, because a duplicate adds no sampling information and two identical texts in one packet would be visible to raters. With the flag, `Batch review.md` marks the included duplicates. In single mode, the review of a repeat above 1 adds an "Identical to earlier repeat" column to `Collection review.md`. The multi-repeat analysis reports how many complete comparisons include a byte-identical output.

### Analyze repeats

```sh
python analyze_pilot.py <revised-collection> <private>/sampled-r1 <private>/sampled-r2 <private>/sampled-r3 --packet-ratings <revised-collection> <R1-packet> <R2-packet> --batch-ratings <private>/sampled-batch <R1-batch-return> <R2-batch-return>
```

| Argument | Meaning |
|---|---|
| `collection ...` | Every collection to analyze, each listed once. Include every collection named in `--packet-ratings` and every collection in a batch. |
| `--packet-ratings <collection> <R1> <R2>` | R1 and R2 returns of the A/B/C rater packet of one listed collection. Repeat the option for each rated collection. |
| `--batch-ratings <batch-directory> <R1> <R2>` | R1 and R2 returns of one batch built with `review_pilot.py --batch`. Repeat the option for each batch. |
| `--ratings <R1-packet> <R2-packet>` | Single-collection report only. It cannot be combined with several collections, `--packet-ratings` or `--batch-ratings`. |

In the example, `<revised-collection>` is the existing revised collection and `<R1-packet>` and `<R2-packet>` are the two returns of its rater packet. It is analyzed as greedy repeat 1 together with the three sampled repeats. The multi-repeat report is produced when more than one collection is given or `--packet-ratings` or `--batch-ratings` appears. Each return is a rater's copy of the packet with scores in the `evidence` column of that rater's rows. Batch returns are joined through `private-batch-key.csv` by case manifest digest, so a renamed collection directory still joins. A blank or absent evidence score counts as a missing rating. The analyzer exits with status 1 and names the item for an unknown output ID, a non-blank evidence value that is not an integer from 1 to 5, a rater return supplied twice, or an output covered by two rating sources for the same rater.

The report opens with a table of the collections showing profile, repeat, seed and seed source, model digest, runtime version, start and finish times, and status. Each decoding profile then has its own section, and repeats are combined only within one profile. A section gives costs per repeat and condition, missing outputs and missing ratings as missing over planned, and exact agreement and linear-weighted Cohen's kappa per repeat and pooled, with the number of rated pairs. Kappa is reported as undefined when expected disagreement is zero. An output's score is the mean of the two raters' initial evidence scores. A case and repeat form a complete comparison when the structured and evidence-only outputs both have two scores. The section lists each structured minus evidence-only difference, then each case mean with its complete and planned comparisons and its within-case SD, which is not estimable below two complete comparisons. The overall estimate is the unweighted mean of the case means and states how many of the three cases contribute. A final line counts the complete comparisons that include an output byte-identical to an earlier repeat of the same profile among the collections given to the analyzer.

### Existing greedy repeat 1

The revised collection has no repeat fields and no status file. The reviewer and analyzer treat it as greedy repeat 1 with seed 42 and judge its completeness from the attempt records as before, so its rater packet and both rater returns stay valid. `python analyze_pilot.py <revised-collection> --ratings <R1-packet> <R2-packet>` prints the same report as before. In the multi-repeat report it enters through `--packet-ratings <revised-collection> <R1-packet> <R2-packet>`, as in the example above, and appears as its own greedy series. It is never combined with the sampled repeats.

## Rater calibration for these pilot families

| Case | Example judgment |
|---|---|
| Feature | Six tickets mentioning missed reminders support a claim about ticket frequency. An inference about prevalence across customers needs a qualification because all eight tickets came from two accounts. |
| Pricing | The usage-based page received more trial requests. Assigning the difference to pricing alone exceeds the evidence because the headlines also differed. A matched-headline comparison is feasible. |
| Segmentation | Twelve reachable contacts provide a sampling pool. A plan to complete more than four calls violates the time constraint. Either segment or a split can be defensible if the respondent explains what the founder would learn. |

Give each rater a separate copy of the masked outputs, packets, rubric and score sheet. Keep the private manifests and attempt records with the collector. Estimate agreement and paired effects after independent scoring, then use case-level variability and a justified minimum meaningful effect to size the held-out study.
