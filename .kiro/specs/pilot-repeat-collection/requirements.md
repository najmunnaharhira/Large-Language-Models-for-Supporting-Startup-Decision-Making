# Requirements Document

## Introduction

The formative pilot collects one response per prompt condition (baseline, evidence-only, structured) for three synthetic case families (feature, pricing, segmentation) from one local Llama 3 snapshot. Packets are `research-pack/pilot-{case}-v2.md`. `collect_pilot.py` writes one collection, `review_pilot.py` verifies it and builds one masked rater packet, and `analyze_pilot.py` summarizes costs and, with two rater returns, agreement and the per-case structured minus evidence-only difference. Each collection is treated as a single repeat.

Step 3 of `research-pack/13_HELD_OUT_ANALYSIS_PLAN.md` averages matched repeat differences within each case and reports the number of complete comparisons at each level. This feature lets the pilot pipeline collect, verify, mask and analyze further repeats of the same three cases, so the pilot provides repeat-sampling data under a recorded and otherwise frozen configuration.

**Identical-repeat risk.** The existing collection uses `temperature: 0` and `seed: 42`. At temperature 0 the runtime selects the most likely token at each step, so the seed has no effect on token choice. A second collection with the same settings is therefore expected to reproduce repeat 1 word for word, apart from occasional numerical nondeterminism. Changing only the seed while keeping temperature 0 is not expected to change outputs. A repeat that reproduces an earlier repeat adds no sampling information. Requirement 2 makes the decoding choice explicit and Requirement 3 requires a byte-identity check. The user chose a separate sampled series; the profile values are recorded in the design under decision D1.

Out of scope: running live collection, producing human ratings, the held-out study and git operations.

## Glossary

- **Collector**: `collect_pilot.py`, which submits frozen prompts to the local Ollama API and records attempts.
- **Reviewer**: `review_pilot.py`, which verifies a collection and builds masked rater material.
- **Analyzer**: `analyze_pilot.py`, which summarizes costs, agreement and paired differences.
- **Case**: One of the three synthetic case families `feature`, `pricing`, `segmentation`.
- **Arm**: One of the three prompt conditions `baseline`, `evidence-only`, `structured`.
- **Collection**: One run directory produced by the Collector, holding one folder per Case.
- **Repeat**: The ordinal number of a Collection within the repeat series for the same Cases, model digest and Decoding_Profile. The existing collection is repeat 1.
- **Legacy_Collection**: A Collection whose case manifests lack repeat fields, such as the existing repeat-1 collection.
- **Manifest**: The `private-run.json` file inside each Case folder of a Collection.
- **Decoding_Profile**: A named, frozen set of Ollama options. `greedy` is the existing `{"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 768}`. A second profile for sampled repeats is defined in the design.
- **Repeat_Seed**: The seed value used for one Repeat and recorded in its Manifest.
- **Label**: The masked output ID (A, B or C) assigned to an Arm within one Case of one Collection.
- **Rater_Packet**: The masked folder given to raters, containing case packets, output texts, rubric and score sheets, and no private files.
- **Private_File**: Any file whose name starts with `private-`, including Manifests, attempt records and batch keys.
- **Batch**: One masking unit that combines outputs from one or more Repeats into a single Rater_Packet with fresh output IDs.
- **Batch_Key**: The private file that maps each Batch output ID to its Collection, Repeat, Case, Label and Arm.
- **Complete_Output_Rating**: An output for which both raters supplied an integer evidence score from 1 to 5.
- **Complete_Comparison**: A Case and Repeat for which both the structured and evidence-only outputs have a Complete_Output_Rating.
- **Status_File**: `collection-status.json` at the Collection root, recording whether collection finished.

## Requirements

### Requirement 1: Repeat collection command

**User Story:** As the pilot coordinator, I want to collect a numbered repeat of the three pilot cases, so that the pilot supplies repeat-sampling data under a recorded configuration.

#### Acceptance Criteria

1. WHEN the coordinator invokes the Collector with a run directory and a repeat number greater than 1 and a prior Collection path, THE Collector SHALL collect one completed response per Arm for each of the three Cases into the new run directory.
2. WHEN the coordinator invokes the Collector with only a run directory, THE Collector SHALL collect with the `greedy` Decoding_Profile, model `llama3:latest`, the recorded digest and the three Cases, as the current Collector does.
3. IF the repeat number is greater than 1 and no prior Collection path is supplied, THEN THE Collector SHALL exit with an error before creating the run directory.
4. IF the prior Collection's Repeat is not exactly one less than the requested repeat number, THEN THE Collector SHALL exit with an error before creating the run directory.
5. IF the prior Collection uses a different model digest, Decoding_Profile name or Case set than the requested repeat, THEN THE Collector SHALL exit with an error before creating the run directory.
6. THE Collector SHALL use the case packet text from `research-pack/pilot-{case}-v2.md` for every Repeat.
7. IF the prompt text rendered for a Repeat differs from the prompt text recorded in the prior Collection for the same Case and Arm, THEN THE Collector SHALL exit with an error before submitting any request.

### Requirement 2: Decoding profile and seed

**User Story:** As the pilot coordinator, I want each repeat's decoding settings fixed and recorded, so that repeats differ only in the documented sampling source.

#### Acceptance Criteria

1. THE Collector SHALL apply one named Decoding_Profile to every request in a Collection.
2. THE Collector SHALL keep `num_ctx`, `num_predict`, the model name and the model digest identical across all Repeats of one repeat series.
3. WHERE the selected Decoding_Profile defines a per-repeat seed, THE Collector SHALL derive the Repeat_Seed from the profile's base seed and the repeat number by the rule stated in the design.
4. WHEN the coordinator supplies an explicit seed, THE Collector SHALL use that seed as the Repeat_Seed and record that the seed was supplied manually.
5. THE Collector SHALL record the Decoding_Profile name, the full option set and the Repeat_Seed in every Manifest of the Collection.
6. IF the coordinator requests a Repeat greater than 1 with the `greedy` Decoding_Profile, THEN THE Collector SHALL print a warning that repeats at temperature 0 are expected to reproduce earlier text.

### Requirement 3: Identical-repeat detection

**User Story:** As the pilot coordinator, I want repeats that duplicate earlier text flagged, so that duplicates are not reported as independent samples.

#### Acceptance Criteria

1. WHEN the Reviewer verifies a set of Collections from one repeat series, THE Reviewer SHALL compare each output's text with the outputs of the same Case and Arm in every earlier Repeat.
2. WHEN an output's bytes equal the bytes of an output from an earlier Repeat for the same Case and Arm, THE Reviewer SHALL list the Case, Arm, the later Repeat and the earlier Repeat in the collection review.
3. IF any output in a Batch is byte-identical to an earlier Repeat and the coordinator has not passed the allow-identical option, THEN THE Reviewer SHALL exit with an error before writing the Rater_Packet.
4. WHEN the Analyzer reports repeat-level results, THE Analyzer SHALL report the number of Complete_Comparisons that include a byte-identical output alongside the total number of Complete_Comparisons.

### Requirement 4: Repeat provenance

**User Story:** As a reader of the pilot record, I want each repeat traceable to its configuration and predecessor, so that the repeat series can be audited.

#### Acceptance Criteria

1. THE Collector SHALL record in each Manifest the repeat number, Decoding_Profile name, Repeat_Seed, model name, model digest, runtime version reported by the API, collection start timestamp and collection finish timestamp in UTC ISO 8601 format.
2. WHEN the Repeat is greater than 1, THE Collector SHALL record in each Manifest the prior Collection path, the prior repeat number and the SHA-256 digest of the prior Collection's Manifest for the same Case.
3. THE Collector SHALL assign Labels for each Case of each Repeat by a fresh draw from the operating system random source.
4. WHEN the Reviewer verifies a Repeat greater than 1, THE Reviewer SHALL confirm that the recorded prior Manifest digest matches the prior Collection's current Manifest for each Case.
5. IF a recorded prior Manifest digest does not match, THEN THE Reviewer SHALL exit with an error that names the Case and the prior Collection.

### Requirement 5: Backward compatibility

**User Story:** As the pilot coordinator, I want the existing repeat-1 collection and the two completed rater returns to stay valid, so that completed work is not redone or rewritten.

#### Acceptance Criteria

1. THE Reviewer SHALL treat a Legacy_Collection as Repeat 1 with the `greedy` Decoding_Profile and seed 42.
2. THE Analyzer SHALL treat a Legacy_Collection as Repeat 1 with the `greedy` Decoding_Profile and seed 42.
3. WHEN the Analyzer is invoked with one Collection and the existing `--ratings R1_PACKET R2_PACKET` arguments, THE Analyzer SHALL print a report identical to the report produced by the current Analyzer for the same inputs.
4. WHEN the Reviewer is invoked with one Collection path and no new options, THE Reviewer SHALL write `Collection review.md` and `rater-packet/` with the same file set and layout as the current Reviewer.
5. WHILE the Collector reads a prior Collection, the Reviewer runs in Batch mode, or the Analyzer runs, THE Collector, Reviewer and Analyzer SHALL read Collections and rater returns without creating, modifying or deleting any file inside them.
6. IF a Legacy_Collection has no Status_File, THEN THE Reviewer SHALL determine completeness from the attempt history rules the current Reviewer applies.

### Requirement 6: Blinded rater material

**User Story:** As a rater, I want masked outputs that do not reveal arm or repeat, so that my scores are independent of condition and of earlier repeats.

#### Acceptance Criteria

1. THE Reviewer SHALL exclude every Private_File from every Rater_Packet.
2. WHEN the Reviewer builds a Batch, THE Reviewer SHALL assign each output a fresh output ID drawn from the operating system random source, unique within the Batch and distinct from the Labels A, B and C.
3. THE Reviewer SHALL omit the repeat number, Collection path, Label and Arm from every file name and file content inside a Batch Rater_Packet.
4. WHEN the Reviewer builds a Batch, THE Reviewer SHALL list outputs within each Case folder's score sheet in an order drawn from the operating system random source.
5. THE Reviewer SHALL write the Batch_Key outside the Rater_Packet directory.
6. IF the Rater_Packet or Batch_Key destination already exists, THEN THE Reviewer SHALL exit with an error before writing any Batch file.

### Requirement 7: Multi-repeat analysis

**User Story:** As the pilot analyst, I want structured minus evidence-only differences averaged over repeats within case with equal case weight, so that the pilot follows step 3 of the analysis plan.

#### Acceptance Criteria

1. THE Analyzer SHALL accept two or more Collections together with the rater returns that cover them.
2. WHEN both raters supply an evidence score for an output, THE Analyzer SHALL use the mean of the two scores as that output's score.
3. WHEN a Case and Repeat forms a Complete_Comparison, THE Analyzer SHALL compute the structured output score minus the evidence-only output score for that Case and Repeat.
4. THE Analyzer SHALL compute each Case mean as the unweighted mean of that Case's Complete_Comparison differences.
5. THE Analyzer SHALL compute the overall estimate as the unweighted mean of Case means over Cases with at least one Complete_Comparison.
6. THE Analyzer SHALL report, per Case and in total, the number of planned Case-Repeat comparisons and the number of Complete_Comparisons, and the number of Cases contributing to the overall estimate out of three.
7. WHEN a Case has two or more Complete_Comparisons, THE Analyzer SHALL report the sample standard deviation of that Case's repeat differences.
8. WHEN a Case has fewer than two Complete_Comparisons, THE Analyzer SHALL report that Case's within-case repeat standard deviation as not estimable.
9. THE Analyzer SHALL report exact agreement and linear-weighted Cohen's kappa on paired initial evidence scores for each Repeat and pooled across Repeats, each with the number of rated pairs.
10. IF expected disagreement is zero for a kappa computation, THEN THE Analyzer SHALL report that kappa is undefined for that group.
11. THE Analyzer SHALL report results separately for each Decoding_Profile and combine Repeats only within one Decoding_Profile.
12. THE Analyzer SHALL report per-Arm attempt counts, completed counts, prompt tokens, output tokens and completed-request seconds for each Repeat.

### Requirement 8: Missing outputs and ratings

**User Story:** As the pilot analyst, I want missing outputs and ratings counted with denominators, so that gaps are visible instead of silently dropped.

#### Acceptance Criteria

1. WHEN an output has no completed response, THE Analyzer SHALL count the output as a missing output for its Case, Repeat and Arm.
2. WHEN a rater return has an empty evidence field for an output, or has no row for that output, THE Analyzer SHALL count the rating as missing for that rater, Case, Repeat and Arm.
3. THE Analyzer SHALL report missing outputs and missing ratings as counts with the number of planned outputs or planned ratings as the denominator.
4. THE Analyzer SHALL exclude an output without a Complete_Output_Rating from difference and agreement computations and include the output in the missing counts.
5. IF a rater return contains an output ID absent from the Batch_Key or the Collection Manifests, THEN THE Analyzer SHALL exit with an error that names the output ID.
6. IF the two rater returns resolve to the same directory, THEN THE Analyzer SHALL exit with an error.
7. IF a non-empty evidence field is not an integer from 1 to 5, THEN THE Analyzer SHALL exit with an error that names the rater, Case and output ID.
8. IF one output is covered by more than one rating source for the same rater, THEN THE Analyzer SHALL exit with an error that names the output.

### Requirement 9: Failure handling during collection

**User Story:** As the pilot coordinator, I want collection failures recorded and explained, so that a failed run does not silently block or corrupt a rerun.

#### Acceptance Criteria

1. THE Collector SHALL complete all preflight checks, including model availability, prior Collection validation and seed derivation, before creating the run directory.
2. THE Collector SHALL submit at most two attempts per Case and Arm, with the second attempt only after a failed first attempt.
3. THE Collector SHALL keep every failed attempt record in the Collection.
4. WHEN collection starts, THE Collector SHALL write a Status_File with status `incomplete`.
5. WHEN every Case and Arm has a completed response, THE Collector SHALL set the Status_File status to `complete` with the finish timestamp.
6. IF any Case and Arm lacks a completed response after its attempts, THEN THE Collector SHALL leave the Status_File status `incomplete`, list each missing Case and Arm in the Status_File, and print the run directory path with an instruction to collect into a new directory.
7. IF the run directory already exists, THEN THE Collector SHALL exit with an error that names the directory and states whether its Status_File reports `complete`, `incomplete` or no status.
8. IF a Status_File reports `incomplete`, THEN THE Reviewer SHALL exit with an error before writing any output.

### Requirement 10: Automated tests

**User Story:** As a maintainer, I want standard-library tests that run without Ollama, so that the repeat pipeline can be checked on any machine.

#### Acceptance Criteria

1. THE test suite SHALL use only the Python standard library and run with `python -m unittest`.
2. THE test suite SHALL exercise the Collector through an injectable API function so that no test opens a network connection.
3. THE test suite SHALL build every Collection and rater return inside a temporary directory.
4. THE test suite SHALL include a backward-compatibility test that compares the Analyzer's single-collection `--ratings` report against a stored expected report.

### Requirement 11: Documentation

**User Story:** As a new coordinator, I want the repeat commands documented, so that I can run a repeat without reading the code.

#### Acceptance Criteria

1. THE pilot protocol `research-pack/11_PILOT_PROTOCOL.md` SHALL describe the repeat collection, batch review and multi-repeat analysis commands with their arguments.
2. THE pilot protocol SHALL state the selected Decoding_Profile for repeats and the reason identical text is expected at temperature 0.
3. THE README quick start SHALL include the repeat collection command and a link to the pilot protocol section.
