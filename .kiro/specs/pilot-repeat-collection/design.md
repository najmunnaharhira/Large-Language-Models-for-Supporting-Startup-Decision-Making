# Design Document: Pilot Repeat Collection

## Overview

This design extends the three pilot scripts so the formative pilot can hold several repeats of the same three synthetic cases. It changes `collect_pilot.py`, `review_pilot.py` and `analyze_pilot.py`, adds one test module, and updates two documents. `workflow.py` is unchanged.

The design keeps today's command lines working with identical results:

| Command today | Behavior after this change |
|---|---|
| `python collect_pilot.py <dir>` | Same requests, same model, digest, options and cases. Writes extra provenance fields and a status file. |
| `python review_pilot.py <dir>` | Same `Collection review.md` table and `rater-packet/` file set. Adds a status check and a prior-digest check for repeats above 1. |
| `python analyze_pilot.py <dir> [--ratings R1 R2]` | Same code path and byte-identical report. |

New behavior is reached only through new options: `--repeat`, `--profile`, `--follows` and `--seed` on the collector, `--batch` on the reviewer, and several collections plus `--packet-ratings` or `--batch-ratings` on the analyzer.

The repository already has one standard-library test module (`test_held_out_workflow.py`) for the held-out workflow, and no tests for the pilot scripts. The new pilot test modules follow its style.

## Decisions

### D1. How repeats get different text (decided by the user: option B)

At `temperature: 0` the runtime picks the highest-probability token at every step, so the seed does not influence the output. Changing only the seed is therefore expected to give identical text. Any remaining difference would come from numerical nondeterminism in the runtime, which is not a sampling design.

| Option | What changes between repeats | Pros | Cons |
|---|---|---|---|
| A. Greedy repeats | Nothing except possibly the seed. Temperature stays 0. | Settings stay exactly as frozen. Existing repeat 1 joins the same series. No new rater work for repeat 1. | Repeats are expected to be byte-identical, so they carry no sampling information. The identical check would block most batches. |
| **B. Separate sampled series (chosen)** | New `sampled` profile: fixed nonzero temperature, explicit `top_k` and `top_p`, per-repeat seed `42 + repeat - 1`. All other settings frozen. Repeats 1 to k form a new series. | Repeats measure output variability under a documented sampler and stay reproducible through recorded seeds. Greedy repeat 1 and its two rater returns stay valid as their own series. No mixing of estimands. | All sampled repeats need new ratings, including sampled repeat 1. Results describe sampled decoding, which differs from the greedy setting used so far. |
| C. Sampled repeats chained to greedy repeat 1 | Repeats 2 to k use temperature above 0. Repeat 1 stays greedy. | Reuses existing ratings as repeat 1. | One series mixes two decoding settings, so repeat differences confound sampling with the decoding change. Contradicts "otherwise frozen". |

The design implements B and keeps A available (the `greedy` profile accepts `--repeat` with a warning) so the identical check can be demonstrated. C is not supported: the collector rejects a prior collection with a different profile.

**Sub-decisions under B (decided by the user, recommended values accepted):**

- **D1a. Temperature: `0.8`.** This is the Ollama default, recorded explicitly in the profile. Lower values such as `0.3` were rejected because they give smaller variation and a higher chance of duplicates.
- **D1b. Sampler options: `top_k: 40` and `top_p: 0.9`.** These are the Ollama defaults, recorded in the profile so a runtime upgrade cannot change them silently. The per-repeat seed is `42 + repeat - 1`.
- **D1c. Repeat count: 3 sampled repeats.** This gives 27 outputs, 9 per case for each rater. Two repeats were rejected because they give one within-case SD estimate per case from two values, which is very unstable.

### D2. Masking unit (decided: one mixed batch per rating round)

| Option | Pros | Cons |
|---|---|---|
| One packet per repeat with fresh A/B/C labels | Smallest change. Analyzer layout matches today's packets. | Each folder reveals that it holds one output per arm, and the packet name or delivery order can reveal the repeat number. |
| **One mixed batch with fresh four-character IDs (chosen)** | Repeat number and per-repeat grouping are hidden. A rater cannot carry A/B/C associations from the repeat-1 packet. IDs cannot collide with legacy labels. | Raters see several near-duplicate texts for one case side by side. The analyzer needs a private batch key to join scores. |

Byte-identical outputs are blocked from batches by default (Requirement 3.3) because two identical texts in one packet would be visible to raters and would add no information. `--allow-identical` overrides this and the analyzer reports how many comparisons include an identical output.

## Architecture

```mermaid
flowchart LR
    P[research-pack/pilot-*-v2.md] --> C[collect_pilot.py]
    C -->|repeat r, profile, seed| COL[(Collection r)]
    COL -->|follows: path, repeat, manifest sha256| PREV[(Collection r-1)]
    COL --> RV[review_pilot.py]
    RV -->|single mode| RP1[collection/rater-packet + Collection review.md]
    RV -->|--batch| B[(batch dir)]
    B --> KEY[private-batch-key.csv]
    B --> RP2[rater-packet/]
    B --> BR[Batch review.md]
    RP2 --> R1[R1 return]
    RP2 --> R2[R2 return]
    COL --> A[analyze_pilot.py]
    KEY --> A
    R1 --> A
    R2 --> A
    A --> REP[Markdown report]
```

Data flows one way. Collections are written once by the collector. The reviewer in batch mode and the analyzer only read collections and returns (Requirement 5.5).

## Components and Interfaces

### collect_pilot.py

```python
PROFILES = {
    "greedy": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 768},
    "sampled": {"temperature": 0.8, "top_k": 40, "top_p": 0.9, "seed": 42,
                "num_ctx": 4096, "num_predict": 768},
}
OPTIONS = PROFILES["greedy"]          # kept for review_pilot imports
PER_REPEAT_SEED = {"greedy": False, "sampled": True}
STATUS_FILE = "collection-status.json"

@dataclass(frozen=True)
class Plan:
    root: Path
    repeat: int
    profile: str
    options: dict          # full Ollama options including the repeat seed
    seed_source: str       # "profile", "derived" or "manual"
    follows: dict | None   # {"path", "repeat", "manifest_sha256": {case: hex}}
    runtime: dict
    warnings: list[str]

def repeat_seed(profile: str, repeat: int, manual: int | None) -> tuple[int, str]: ...
def read_series_info(collection: Path) -> dict:   # normalizes legacy manifests
def plan_collection(root, repeat=1, profile="greedy", follows=None, seed=None, api=api) -> Plan: ...
def collect(root, repeat=1, profile="greedy", follows=None, seed=None, api=api, now=utc_now) -> Path: ...
```

**Seed rule.** For a profile with `PER_REPEAT_SEED` true, `seed = PROFILES[profile]["seed"] + repeat - 1`, so sampled repeats 1, 2 and 3 use 42, 43 and 44. For `greedy`, the seed stays 42 for every repeat. `--seed N` overrides either rule and sets `seed_source = "manual"`.

**`plan_collection` preflight** (all before `root.mkdir`, Requirement 9.1):

1. If `root` exists, read its status file if present and raise `ValueError` naming the directory and reporting `complete`, `incomplete` or `no status` (9.7).
2. Check that `MODEL` with `DIGEST` appears in `api("tags")` and read `api("version")`.
3. If `repeat > 1` and `follows` is `None`, raise (1.3).
4. If `follows` is given, call `read_series_info(follows)` for each case. Raise if its repeat is not `repeat - 1` (1.4), or its digest, profile name or case set differ (1.5), or its status file reports `incomplete`.
5. Render each prompt with `workflow.render_prompt(arm, packet)` plus the trailing newline that `workflow.write` adds, hash it, and compare with the prior manifest's `prompt_sha256["03-{arm}.txt"]` (1.7).
6. Record the SHA-256 of each prior `private-run.json` (4.2).
7. If `profile == "greedy"` and `repeat > 1`, add the warning text from Requirement 2.6.

**`collect`** creates `root`, writes the status file with `status: "incomplete"` (9.4), then for each case calls `workflow.prepare(folder, packet, evidence_only=True)`. `prepare` already draws labels with `SystemRandom().shuffle` (4.3). The manifest is then updated with the fields under Data Models. The request loop is the existing two-attempt loop with `"options": plan.options` (9.2, 9.3). After each case, `collection_finished` is written to that case's manifest. After all cases, the status file is set to `complete` (9.5) or left `incomplete` with a `missing` list, and the collector prints the path and "collect into a new directory; this folder is kept for the audit trail" before raising `RuntimeError` (9.6).

The `api` and `now` parameters exist so tests can inject a fake API and clock (10.2).

**CLI**

```text
python collect_pilot.py <run_dir>
python collect_pilot.py <run_dir> --profile sampled --repeat 1
python collect_pilot.py <run_dir> --profile sampled --repeat 2 --follows <repeat-1-dir> [--seed N]
```

`main()` catches `ValueError`, `OSError` and `RuntimeError` and exits with status 1 and a one-line message, matching the other scripts.

### review_pilot.py

```python
def check_collection(root: Path) -> dict:          # shared verification, returns per-case info
def find_identical(series: list[dict]) -> list[tuple[str, str, int, int]]:
def review(root: Path) -> None:                     # unchanged outputs, uses check_collection
def build_batch(collections: list[Path], batch_dir: Path,
                allow_identical=False, rng=SystemRandom()) -> Path:
```

`check_collection` contains today's verification loop without the file writes. It adds:

- Status check: an `incomplete` status file raises before any write (9.8). No status file means a legacy collection and today's attempt-history rule applies (5.6).
- Settings check against the recorded profile: `manifest["settings"] == PROFILES[profile] with seed replaced by repeat_seed`. Legacy manifests normalize to `greedy`, repeat 1, seed 42 (5.1), so today's comparison with `OPTIONS` still holds.
- Prior check for repeat above 1: recompute the SHA-256 of the prior case manifest and compare with `follows.manifest_sha256[case]`, raising with the case and prior path on mismatch (4.4, 4.5).
- Output SHA-256 per case and arm, used by `find_identical`.

`review(root)` calls `check_collection` and then writes exactly what it writes today (5.4). If the collection has repeat above 1, the review table gains an "Identical to earlier repeat" column only when the prior chain is readable, and the single-mode packet is still built under `root/rater-packet/`.

`find_identical` walks the `follows` chain of every collection, so a batch with repeats 2 and 3 is still compared with repeat 1 (3.1). It returns `(case, arm, later_repeat, earlier_repeat)` for every byte-equal pair (3.2).

`build_batch`:

1. Refuse if `batch_dir` exists (6.6). Verify every collection with `check_collection`. Require one profile and digest across the batch and unique repeat numbers.
2. Run `find_identical`. If the list is not empty and `allow_identical` is false, raise and name each pair (3.3).
3. Draw a four-character ID for every output from the alphabet `CDFGHJKMNPQRTVWXY34679` with `rng`, redrawing on collision. Single letters A, B and C cannot occur (6.2).
4. Write `batch_dir/rater-packet/{case}/01-discover.md`, `output-{ID}.txt` and `ratings.csv` with the `workflow.FIELDS` header, rows for R1 and then R2, output IDs in an `rng.shuffle` order per case (6.4). Write the same `rubric.md`, `claim-notes.csv` and `response-notes.csv` as single mode.
5. Write `batch_dir/private-batch-key.csv` and `batch_dir/Batch review.md` outside the packet (6.5). The review lists repeat, case, arm, ID, attempts, output tokens, finish reason and identical flags.
6. Copy files by explicit path only, so no `private-*` file reaches the packet (6.1). Packet file names contain only case names, fixed file names and IDs (6.3).

**CLI**

```text
python review_pilot.py <collection>
python review_pilot.py <collection> [<collection> ...] --batch <new-batch-dir> [--allow-identical]
```

### analyze_pilot.py

`summarize(root, packets)` and `read_scores` stay unchanged. The legacy invocation (one collection, optional `--ratings`) calls `summarize` directly, so its report is byte-identical (5.3).

New functions:

```python
@dataclass(frozen=True)
class OutputKey:
    profile: str
    repeat: int
    case: str
    arm: str

def load_collection(path: Path) -> dict:        # repeat info, mapping, costs, output hashes, status
def load_packet_ratings(collection, r1, r2) -> dict[OutputKey, dict[str, int | None]]:
def load_batch_ratings(batch_dir, r1, r2, collections) -> dict[OutputKey, dict[str, int | None]]:
def merge_ratings(sources) -> dict[OutputKey, dict[str, int | None]]:
def output_scores(ratings) -> dict[OutputKey, float]:         # mean of R1 and R2, complete only
def repeat_differences(scores, profile, repeats) -> dict[tuple[str, int], float]:
def case_summary(differences) -> dict[str, dict]:              # mean, n, sd or None
def overall_estimate(case_summary) -> float | None:            # equal case weight
def agreement(pairs) -> tuple[int, int, float | None]:         # exact, n, kappa
def summarize_repeats(collections, packet_sources, batch_sources) -> str:
```

Aggregation rules:

- Output score is `(R1 + R2) / 2` only when both are present (7.2).
- A difference exists for `(case, repeat)` only when the structured and evidence-only outputs both have scores (7.3).
- Case mean is `statistics.mean` of that case's differences. SD is `statistics.stdev` when there are at least two, otherwise "not estimable" (7.4, 7.7, 7.8).
- Overall estimate is the mean of available case means, so a case with three repeats and a case with one repeat carry equal weight (7.5).
- Agreement uses initial paired scores where both raters scored the output, per repeat and pooled. The existing `weighted_kappa` is reused and `None` prints as undefined (7.9, 7.10).
- Everything is grouped by profile. Repeats from different profiles never share a computation (7.11).

`load_batch_ratings` matches each key row to a supplied collection by recomputing the case manifest SHA-256 stored in the key, so a renamed directory still joins correctly. Blank evidence fields become `None` (8.2). A non-blank field outside `1`..`5` raises naming rater, case and ID (8.7). An ID missing from the key raises (8.5). The same returns used twice raise (8.6). `merge_ratings` raises when one output receives a score from two sources for the same rater (8.8).

**Report sections** (multi-repeat mode):

1. Collections: profile, repeat, seed, digest, runtime version, start and finish times, status.
2. Costs per profile, repeat and arm (7.12).
3. Missing outputs and ratings: `missing / planned` per arm and in total, for outputs and for each rater (8.1 to 8.4).
4. Agreement per repeat and pooled, with `n` rated pairs (7.9).
5. Differences: a case-by-repeat table, case mean, `n` complete of planned, SD, and overall estimate with "k of 3 cases" (7.6). A line states how many complete comparisons include a byte-identical output (3.4).

**CLI**

```text
python analyze_pilot.py <collection> [--ratings R1 R2]                     # legacy, unchanged
python analyze_pilot.py <col> [<col> ...] \
    [--packet-ratings <collection> <R1> <R2>]... \
    [--batch-ratings <batch-dir> <R1> <R2>]...
```

Multi-repeat mode starts when more than one collection is given or a new ratings option appears. `--ratings` together with more than one collection is an error. The completed greedy repeat-1 returns enter multi-repeat mode through `--packet-ratings <repeat-1> <R1> <R2>`, read with the same column rules as today.

## Data Models

### Case manifest `private-run.json` (new fields; existing fields unchanged)

```json
{
  "demo": false,
  "mapping": {"A": "structured", "B": "baseline", "C": "evidence-only"},
  "prompt_sha256": {"03-baseline.txt": "...", "03-structured.txt": "...", "03-evidence-only.txt": "..."},
  "model": "llama3:latest",
  "model_digest": "365c0bd3...",
  "settings": {"temperature": 0.8, "top_k": 40, "top_p": 0.9, "seed": 43, "num_ctx": 4096, "num_predict": 768},
  "runtime": {"version": "..."},
  "tools": [],
  "prior_messages": 0,
  "provenance": "Synthetic formative pilot v2",
  "repeat": 2,
  "decoding_profile": "sampled",
  "repeat_seed": 43,
  "seed_source": "derived",
  "follows": {"path": "D:/private/pilot-sampled-r1", "repeat": 1, "manifest_sha256": "..."},
  "collection_started": "2027-01-05T10:00:00+00:00",
  "collection_finished": "2027-01-05T10:12:31+00:00"
}
```

Legacy normalization in both reviewer and analyzer: missing `repeat` means 1, missing `decoding_profile` means `greedy`, missing `repeat_seed` means `settings["seed"]`, and missing `follows` means `null`.

### Status file `collection-status.json`

```json
{"status": "incomplete", "repeat": 2, "decoding_profile": "sampled",
 "started": "...", "finished": null, "missing": ["pricing/structured"]}
```

### Batch key `private-batch-key.csv`

```text
output_id,case,repeat,decoding_profile,collection_path,case_manifest_sha256,label,arm,output_sha256
K7QM,pricing,2,sampled,D:/private/pilot-sampled-r2,4f1c...,B,structured,9a0e...
```

### Rater return layout

Batch returns keep today's packet shape: `{case}/ratings.csv` with `workflow.FIELDS` columns. The analyzer reads only `output_id`, `rater` and `evidence`, as today.

## Error Handling

| Condition | Component | Behavior |
|---|---|---|
| Run directory exists | Collector | Exit 1 naming the directory and its status. Nothing is created. |
| Model digest unavailable, prior repeat mismatch, prompt drift | Collector | Exit 1 during preflight. Nothing is created. |
| A request fails twice | Collector | Both attempt records kept. Status `incomplete` with `missing`. Path printed with an instruction to use a new directory. Exit 1. |
| Unexpected exception mid-run | Collector | Status file still says `incomplete` because it is written first. |
| Status `incomplete` | Reviewer | Exit 1 before writing. |
| Prior manifest digest mismatch | Reviewer | Exit 1 naming case and prior path. |
| Identical outputs without `--allow-identical` | Reviewer | Exit 1 listing each case, arm and repeat pair. Batch directory not created. |
| Batch directory exists | Reviewer | Exit 1 before writing. |
| Unknown ID, invalid score, same return twice, double coverage | Analyzer | Exit 1 with a message naming the item. |
| Blank score or missing output | Analyzer | Counted in the missing section with denominators. Not an error. |

Partial folders are never deleted automatically. They are part of the attempt audit trail, and the status file tells the next coordinator why the folder cannot be reused.

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system, essentially a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Label assignment is a permutation

For any call to `workflow.prepare` with `evidence_only=True`, the manifest mapping has keys exactly `{"A", "B", "C"}` and values exactly `{"baseline", "evidence-only", "structured"}`.

**Validates: Requirements 4.3**

### Property 2: Profile options are frozen except the repeat seed

For any profile and any repeat number from 1 to 50, every request payload and every case manifest in the collection uses options equal to the profile options with only `seed` replaced. The seed equals `42 + repeat - 1` for `sampled` and 42 for `greedy`. Sampled seeds are distinct across repeats, and `num_ctx`, `num_predict`, model and digest are equal across repeats.

**Validates: Requirements 2.1, 2.2, 2.3, 2.5**

### Property 3: Preflight rejection creates nothing

For any requested repeat and prior collection where the prior repeat is not `repeat - 1`, or the digest, profile, case set or a prompt hash differs, `plan_collection` raises, the run directory does not exist afterwards, and the fake API receives no `chat` call.

**Validates: Requirements 1.3, 1.4, 1.5, 1.7, 9.1**

### Property 4: Attempt history and status match the failure pattern

For any assignment of a failure pattern (none, first attempt fails, both attempts fail) to each of the nine case and arm pairs, each pair has one attempt record when the first succeeds and two otherwise. Every failed record is kept with status `failed`. `output-{label}.txt` exists exactly for pairs with a completed attempt. The status file reports `complete` exactly when no pair failed twice, and its `missing` list equals the set of pairs that failed twice.

**Validates: Requirements 1.1, 9.2, 9.3, 9.5, 9.6**

### Property 5: Provenance fields are complete

For any successful collection with any repeat, profile and seed source, every case manifest contains `repeat`, `decoding_profile`, `repeat_seed`, `seed_source`, `model`, `model_digest`, `runtime`, `collection_started` and `collection_finished` with ISO 8601 UTC timestamps. When the repeat is above 1, `follows.manifest_sha256` equals the SHA-256 of the prior case manifest.

**Validates: Requirements 2.5, 4.1, 4.2**

### Property 6: Identical detection is exact

For any series of repeats whose output texts are generated with some deliberately duplicated texts, `find_identical` returns exactly the set of `(case, arm, later, earlier)` tuples with byte-equal texts and `earlier < later`.

**Validates: Requirements 3.1, 3.2**

### Property 7: Batch packets are blind

For any set of verified collections in one series, the batch rater packet contains no file whose name starts with `private-`. Every output ID is four characters, unique within the batch and not in `{"A", "B", "C"}`. Packet file names consist only of case names, fixed file names and output IDs. Below the `workflow.FIELDS` header, every `ratings.csv` cell is an output ID, a rater code (`R1` or `R2`) or blank. No packet file contains a collection path. The batch key lies outside the packet directory.

**Validates: Requirements 6.1, 6.2, 6.3, 6.5**

### Property 8: Batch key round trip

For any set of collections and any synthetic score assignment per `(profile, repeat, case, arm, rater)`, writing those scores into the batch returns by output ID and reading them back with `load_batch_ratings` yields the original assignment for every output.

**Validates: Requirements 6.2, 7.1, 7.2**

### Property 9: Aggregation gives equal case weight

For any complete set of output scores over three cases with independently chosen repeat counts from 1 to 5, each case mean equals the arithmetic mean of that case's structured minus evidence-only differences, the SD equals `statistics.stdev` when at least two differences exist, and the overall estimate equals the mean of the three case means. Duplicating every repeat of one case leaves that case mean and the overall estimate unchanged.

**Validates: Requirements 7.3, 7.4, 7.5, 7.7**

### Property 10: Missing data is counted, not dropped

For any planned set of outputs and ratings with a random subset of outputs removed and a random subset of ratings blanked, the reported complete count plus missing count equals the planned count for outputs and for each rater. The differences used in the estimate are exactly those computable from outputs with both ratings, and the reported number of complete comparisons equals the count of such differences.

**Validates: Requirements 7.6, 8.1, 8.2, 8.3, 8.4**

### Property 11: Agreement statistics

For any list of paired scores, exact agreement equals the number of equal pairs. When both raters give identical scores and at least two categories occur, kappa equals 1. When only one category occurs, kappa is reported as undefined. The pooled pair count equals the sum of per-repeat pair counts.

**Validates: Requirements 7.9, 7.10**

### Property 12: Profiles never mix

For any set of collections drawn from both profiles, every computed group (costs, agreement, differences, case means, overall estimate) contains outputs from one profile only.

**Validates: Requirements 7.11**

### Property 13: Analysis and batch review are read-only

For any batch build or multi-repeat analysis run, the sorted list of `(relative path, SHA-256)` for every file under the input collections and rater returns is the same before and after the run.

**Validates: Requirements 5.5**

## Testing Strategy

Tests use only `unittest`, `tempfile`, `random`, `hashlib`, `json`, `csv` and `pathlib` (10.1). They are split by component so they can be written in parallel:

| File | Contents |
|---|---|
| `pilot_test_support.py` | `FakeOllama`, legacy and repeat collection builders, rater-return writers, tree hashing helper |
| `test_pilot_collect.py` | Collector tests, Properties 1 to 5 |
| `test_pilot_review.py` | Reviewer tests, Properties 6 and 7 |
| `test_pilot_analyze.py` | Golden test, analyzer tests, Properties 8 to 13 |

Run with:

```powershell
python -m unittest discover -p "test_pilot_*.py" -v
```

Plain `python -m unittest` also discovers them together with `test_held_out_workflow.py`.

**Fake API.** `FakeOllama` implements `api(endpoint, payload)`. `tags` returns the frozen model and digest, `version` returns a fixed version, and `chat` returns text derived from the SHA-256 of the prompt, temperature and seed. Greedy requests therefore repeat text across repeats and sampled requests with different seeds do not, which exercises the identical check. A failure plan maps `(case, label, attempt)` to an exception (10.2).

**Fixtures.** Collections, batch directories and rater returns are built under `tempfile.TemporaryDirectory()` (10.3). A legacy fixture is written by hand with a fixed A/B/C mapping and manifests without the new fields, so its report is deterministic.

**Golden test.** Before any change to `analyze_pilot.py`, the legacy fixture report produced by the current `summarize` is stored as a string constant in the test module. After the change the same call must return the same string (5.3, 10.4).

**Property tests.** The standard library has no property-testing package, so each property test loops at least 100 times over inputs from `random.Random(seed)` with a fixed seed and reports the seed and iteration in the failure message. Each test docstring carries the tag `Feature: pilot-repeat-collection, Property N: <title>`.

**Example and edge tests** cover the default collector configuration (1.2), packet sources (1.6), manual seed (2.4), greedy warning (2.6), batch refusal on identical text (3.3), identical count in the report (3.4), prior digest tampering (4.4, 4.5), legacy normalization (5.1, 5.2), single-mode reviewer file set (5.4), legacy completeness without status (5.6), existing destinations (6.6, 9.7), rating errors (8.5 to 8.8), interrupted collection (9.4) and reviewer refusal of incomplete collections (9.8).

Documentation changes (Requirement 11) are checked by reading the updated sections, not by tests.
