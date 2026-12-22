# Implementation Plan: Pilot Repeat Collection

## Overview

Extend `collect_pilot.py`, `review_pilot.py` and `analyze_pilot.py` in Python with the standard library only, following `design.md`. Test support and the legacy golden report come first so backward compatibility is locked before any analyzer change. The collector comes next, then the reviewer, then the analyzer, then the two documents.

## Tasks

- [x] 1. Lock current behavior with test support
  - [x] 1.1 Create `pilot_test_support.py` and the legacy golden test
    - Implement `FakeOllama` with `tags`, `version` and `chat`, deterministic text from SHA-256 of prompt, temperature and seed, and a failure plan keyed by `(case, label, attempt)`
    - Implement builders for a legacy collection (fixed A/B/C mapping, manifests without repeat fields, attempt records) and two legacy rater returns with fixed evidence scores
    - Implement a tree-hash helper returning sorted `(relative path, sha256)` pairs
    - Create `test_pilot_analyze.py` with a golden test that stores the current `analyze_pilot.summarize(legacy, (r1, r2))` output as a string constant and asserts equality, plus a variant without ratings
    - Run `python -m unittest test_pilot_analyze` against the unmodified analyzer before continuing
    - _Requirements: 5.3, 10.1, 10.2, 10.3, 10.4_

  - [x] 1.2 Write property test for label assignment in `test_pilot_collect.py`
    - **Property 1: Label assignment is a permutation**
    - **Validates: Requirements 4.3**

- [x] 2. Extend the collector
  - [x] 2.1 Add decoding profiles, seed rule and series reader to `collect_pilot.py`
    - Add `PROFILES`, `PER_REPEAT_SEED`, `STATUS_FILE`, keep `OPTIONS = PROFILES["greedy"]`
    - Implement `repeat_seed(profile, repeat, manual)` returning `(seed, seed_source)`
    - Implement `read_series_info(collection)` with legacy normalization (repeat 1, `greedy`, seed from settings, `follows` null) and status file reading
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 5.1_

  - [x] 2.2 Write property test for profile options and seeds in `test_pilot_collect.py`
    - **Property 2: Profile options are frozen except the repeat seed**
    - **Validates: Requirements 2.1, 2.2, 2.3, 2.5**

  - [x] 2.3 Implement `plan_collection` preflight in `collect_pilot.py`
    - Existing-directory check reporting `complete`, `incomplete` or no status
    - Model and digest check, runtime version read, prior repeat, digest, profile and case-set checks
    - Prompt hash comparison against the prior manifests using `workflow.render_prompt`
    - Prior manifest SHA-256 capture and greedy repeat warning
    - No filesystem writes in this function
    - _Requirements: 1.3, 1.4, 1.5, 1.6, 1.7, 2.6, 9.1, 9.7_

  - [x] 2.4 Write property test for preflight rejection in `test_pilot_collect.py`
    - **Property 3: Preflight rejection creates nothing**
    - **Validates: Requirements 1.3, 1.4, 1.5, 1.7, 9.1**

  - [x] 2.5 Refactor `collect` in `collect_pilot.py` to use the plan
    - Add `api` and `now` parameters, call `plan_collection` first
    - Write the status file as `incomplete` immediately after creating the run directory
    - Write the new manifest fields (repeat, profile, repeat seed, seed source, follows, start and finish timestamps) and use `plan.options` in every payload
    - Keep the existing two-attempt loop and failed attempt records
    - Set the status to `complete`, or keep `incomplete` with a `missing` list and print the path with the new-directory instruction before raising
    - _Requirements: 1.1, 1.2, 2.5, 4.1, 4.2, 4.3, 9.2, 9.3, 9.4, 9.5, 9.6_

  - [x] 2.6 Write property test for attempts and status in `test_pilot_collect.py`
    - **Property 4: Attempt history and status match the failure pattern**
    - **Validates: Requirements 1.1, 9.2, 9.3, 9.5, 9.6**

  - [x] 2.7 Write property test for provenance fields in `test_pilot_collect.py`
    - **Property 5: Provenance fields are complete**
    - **Validates: Requirements 2.5, 4.1, 4.2**

  - [x] 2.8 Add collector CLI options in `collect_pilot.py`
    - `--profile {greedy,sampled}`, `--repeat N`, `--follows DIR`, `--seed N`; defaults reproduce today's call
    - Catch `ValueError`, `OSError` and `RuntimeError` and exit 1 with a one-line message
    - _Requirements: 1.1, 1.2, 2.4_

  - [x] 2.9 Write example tests for the collector in `test_pilot_collect.py`
    - Default configuration equals today's model, digest, options and cases; packets read from `pilot-{case}-v2.md`
    - Manual seed recorded as `manual`; greedy repeat warning printed
    - Existing run directory error names its status; an exception raised mid-run leaves status `incomplete`
    - _Requirements: 1.2, 1.6, 2.4, 2.6, 9.4, 9.7_

- [~] 3. Checkpoint
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 4. Extend the reviewer
  - [x] 4.1 Extract `check_collection` in `review_pilot.py`
    - Move the current verification loop into `check_collection` without file writes
    - Add status check, profile-based settings check with legacy normalization, prior manifest digest check and per-output SHA-256
    - Make `review(root)` call it and keep today's outputs and layout
    - _Requirements: 4.4, 4.5, 5.1, 5.4, 5.6, 9.8_

  - [x] 4.2 Write unit tests for `check_collection` in `test_pilot_review.py`
    - Legacy collection without status passes and single-mode review writes today's file set
    - Incomplete status refuses before writing; tampered prior manifest error names case and prior path
    - _Requirements: 4.4, 4.5, 5.1, 5.4, 5.6, 9.8_

  - [x] 4.3 Implement `find_identical` in `review_pilot.py`
    - Walk each collection's `follows` chain and compare output bytes per case and arm
    - Return `(case, arm, later_repeat, earlier_repeat)` tuples and show them in the review output
    - _Requirements: 3.1, 3.2_

  - [x] 4.4 Write property test for identical detection in `test_pilot_review.py`
    - **Property 6: Identical detection is exact**
    - **Validates: Requirements 3.1, 3.2**

  - [x] 4.5 Implement `build_batch` in `review_pilot.py`
    - Refuse an existing batch directory, mixed profiles or digests, and duplicate repeat numbers
    - Refuse identical outputs unless `allow_identical` is true
    - Draw unique four-character IDs from the fixed alphabet with an injectable `rng`, shuffle rows per case
    - Write `rater-packet/` (case packets, outputs, `ratings.csv`, rubric, note sheets) by explicit path, and write `private-batch-key.csv` and `Batch review.md` outside it
    - _Requirements: 3.3, 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_

  - [-] 4.6 Write property test for batch blinding in `test_pilot_review.py`
    - **Property 7: Batch packets are blind**
    - **Validates: Requirements 6.1, 6.2, 6.3, 6.5**

  - [-] 4.7 Add reviewer CLI options in `review_pilot.py`
    - Accept one or more collections, `--batch DIR` and `--allow-identical`; one collection without options keeps today's behavior
    - Exit 1 with a one-line message on `ValueError`, `OSError` or `KeyError`
    - _Requirements: 3.3, 5.4_

  - [~] 4.8 Write example tests for batch edge cases in `test_pilot_review.py`
    - Identical outputs refused without the flag and accepted with it
    - Existing batch directory refused; injected `rng` produces the expected row order
    - _Requirements: 3.3, 6.4, 6.6_

- [~] 5. Checkpoint
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 6. Extend the analyzer
  - [x] 6.1 Implement `load_collection` in `analyze_pilot.py`
    - Read manifests with legacy normalization, mapping, status, per-arm attempt and token costs, completed flags and output SHA-256
    - _Requirements: 5.2, 7.12, 8.1_

  - [x] 6.2 Implement rating loaders and `merge_ratings` in `analyze_pilot.py`
    - `load_packet_ratings` for A/B/C packets and `load_batch_ratings` joining through the batch key by case manifest SHA-256
    - Blank or absent scores become missing; invalid non-blank scores, unknown IDs, identical return paths and double coverage raise named errors
    - _Requirements: 7.1, 8.2, 8.5, 8.6, 8.7, 8.8_

  - [~] 6.3 Write property test for the batch key round trip in `test_pilot_analyze.py`
    - **Property 8: Batch key round trip**
    - **Validates: Requirements 6.2, 7.1, 7.2**

  - [x] 6.4 Write unit tests for rating errors in `test_pilot_analyze.py`
    - Unknown ID, score outside 1 to 5, same return twice, double coverage
    - _Requirements: 8.5, 8.6, 8.7, 8.8_

  - [x] 6.5 Implement aggregation functions in `analyze_pilot.py`
    - `output_scores`, `repeat_differences`, `case_summary` (mean, n, SD or not estimable), `overall_estimate` with equal case weight
    - Missing output and missing rating counts with planned denominators
    - Group every computation by decoding profile
    - _Requirements: 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8, 7.11, 8.1, 8.2, 8.3, 8.4_

  - [x] 6.6 Write property test for equal case weight in `test_pilot_analyze.py`
    - **Property 9: Aggregation gives equal case weight**
    - **Validates: Requirements 7.3, 7.4, 7.5, 7.7**

  - [-] 6.7 Write property test for missing-data accounting in `test_pilot_analyze.py`
    - **Property 10: Missing data is counted, not dropped**
    - **Validates: Requirements 7.6, 8.1, 8.2, 8.3, 8.4**

  - [x] 6.8 Implement `agreement` per repeat and pooled in `analyze_pilot.py`
    - Reuse `weighted_kappa`; return exact agreement, pair count and kappa or undefined
    - _Requirements: 7.9, 7.10_

  - [~] 6.9 Write property test for agreement statistics in `test_pilot_analyze.py`
    - **Property 11: Agreement statistics**
    - **Validates: Requirements 7.9, 7.10**

  - [-] 6.10 Implement `summarize_repeats` and CLI routing in `analyze_pilot.py`
    - Report sections: collections, costs per repeat and arm, missing counts, agreement, differences with counts, SD, overall estimate and identical-output count
    - Route one collection with optional `--ratings` to the unchanged `summarize`; route multiple collections or `--packet-ratings` / `--batch-ratings` to `summarize_repeats`; reject `--ratings` with several collections
    - _Requirements: 3.4, 5.3, 7.1, 7.6, 7.9, 7.11, 7.12, 8.3_

  - [~] 6.11 Write property test for profile separation in `test_pilot_analyze.py`
    - **Property 12: Profiles never mix**
    - **Validates: Requirements 7.11**

  - [~] 6.12 Write property test for read-only inputs in `test_pilot_analyze.py`
    - **Property 13: Analysis and batch review are read-only**
    - Cover `build_batch` and `summarize_repeats` with the tree-hash helper
    - **Validates: Requirements 5.5**

- [ ] 7. Update documentation
  - [~] 7.1 Update `research-pack/11_PILOT_PROTOCOL.md`
    - Add a "Repeat collection" section with the collector, batch review and multi-repeat analysis commands and their arguments
    - State the chosen decoding profile, why temperature 0 reproduces text, the identical check and how the existing greedy repeat 1 and its returns are analyzed
    - _Requirements: 11.1, 11.2_

  - [~] 7.2 Update the README quick start
    - Add the repeat collection command and a link to the new protocol section
    - _Requirements: 11.3_

- [~] 8. Final checkpoint
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Every task is required, including all property, unit and example test tasks. Task 1.1 runs first because it locks the legacy report before the analyzer changes.
- Property tests loop at least 100 times over `random.Random(seed)` inputs and carry the tag `Feature: pilot-repeat-collection, Property N: <title>` in their docstrings.
- Run tests with `python -m unittest discover -p "test_pilot_*.py" -v`. No test contacts Ollama.
- Live collection, human rating, the held-out study and git operations are out of scope.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "2.1"] },
    { "id": 1, "tasks": ["1.2", "2.3"] },
    { "id": 2, "tasks": ["2.2", "2.5"] },
    { "id": 3, "tasks": ["2.4", "2.8", "6.1"] },
    { "id": 4, "tasks": ["2.6", "4.1", "6.2"] },
    { "id": 5, "tasks": ["2.7", "4.2", "6.5"] },
    { "id": 6, "tasks": ["2.9", "4.3", "6.4"] },
    { "id": 7, "tasks": ["4.4", "4.5", "6.6", "6.8"] },
    { "id": 8, "tasks": ["4.6", "4.7", "6.7", "6.10"] },
    { "id": 9, "tasks": ["4.8", "6.3", "7.1"] },
    { "id": 10, "tasks": ["6.9", "7.2"] },
    { "id": 11, "tasks": ["6.11"] },
    { "id": 12, "tasks": ["6.12"] }
  ]
}
```
