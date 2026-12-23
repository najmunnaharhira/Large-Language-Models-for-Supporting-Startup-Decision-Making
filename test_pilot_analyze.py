"""Check the pilot analyzer against stored reports and synthetic repeat collections."""

import contextlib
import copy
import csv
import io
import json
import math
import random
import re
import shutil
import statistics
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import analyze_pilot
import collect_pilot
import pilot_test_support as support
import review_pilot
from workflow import FIELDS


# Reports produced by the unmodified analyzer for the legacy fixture. The fake token counts
# are derived from the prompt text, so these depend on the frozen research-pack/pilot-*-v2.md packets.
LEGACY_COSTS = """# Revised pilot analysis

Three synthetic case families, one local model snapshot and one response per condition per family. \
Duration covers completed requests and includes model loading where applicable. It depends on local \
machine conditions.

| Condition | Attempts | Completed | Prompt tokens reported | Output tokens | Completed request seconds |
|---|---:|---:|---:|---:|---:|
| baseline | 3 | 3 | 1157 | 1886 | 13.7 |
| evidence-only | 3 | 3 | 935 | 755 | 10.5 |
| structured | 4 | 3 | 1051 | 919 | 8.7 |
"""
LEGACY_REPORT = LEGACY_COSTS + """
## Independent evidence-fidelity ratings

Exact agreement across masked outputs was 3/9. Linear-weighted Cohen's kappa was 0.460.

| Case | Structured minus evidence-only, mean of two raters |
|---|---:|
| feature | +1.50 |
| pricing | +0.50 |
| segmentation | +2.00 |

Mean paired difference +1.33 rubric points. Sample SD across three case differences 0.76. \
These three pilot cases provide a descriptive estimate."""
LEGACY_UNRATED = LEGACY_COSTS + """
Independent ratings deferred. Agreement, evidence-fidelity differences and case-level score \
variability are pending."""


class LegacyReportTest(unittest.TestCase):
    def test_legacy_report_with_ratings_is_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            collection = support.build_legacy_collection(root / "collection")
            returns = support.write_legacy_returns(root / "returns", collection)
            self.assertEqual(analyze_pilot.summarize(collection, returns), LEGACY_REPORT)

    def test_legacy_report_without_ratings_is_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            collection = support.build_legacy_collection(Path(directory) / "collection")
            self.assertEqual(analyze_pilot.summarize(collection), LEGACY_UNRATED)


class AggregationTest(unittest.TestCase):
    def test_one_greedy_repeat_reproduces_legacy_case_differences(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            info = analyze_pilot.load_collection(support.build_legacy_collection(root / "collection"))
            returns = support.write_legacy_returns(root / "returns", root / "collection")
            ratings = analyze_pilot.merge_ratings([analyze_pilot.load_packet_ratings(info, *returns)])
        differences = analyze_pilot.repeat_differences(analyze_pilot.output_scores(ratings), "greedy", [1])
        self.assertEqual(differences, {("feature", 1): 1.5, ("pricing", 1): 0.5, ("segmentation", 1): 2.0})
        summary = analyze_pilot.case_summary(differences)
        self.assertEqual(summary["pricing"], {"mean": 0.5, "n": 1, "sd": None})
        self.assertAlmostEqual(analyze_pilot.overall_estimate(summary), 4 / 3)
        counts = analyze_pilot.comparison_counts(differences, [1])
        self.assertEqual(counts["total"], {"complete": 3, "planned": 3})
        self.assertEqual(counts["cases"], {"contributing": 3, "planned": 3})
        missing = analyze_pilot.missing_counts(analyze_pilot.planned_outputs([info]), ratings)
        self.assertEqual([missing["greedy"][m]["total"] for m in analyze_pilot.MISSING_MEASURES],
                         [{"missing": 0, "planned": 9}] * 3)

    def test_missing_data_is_counted_and_profiles_stay_apart(self):
        key = analyze_pilot.OutputKey
        planned = {key(profile, repeat, case, arm): True
                   for profile, repeat in (("greedy", 1), ("sampled", 1), ("sampled", 2))
                   for case in support.CASES for arm in support.ARMS}
        lost = key("sampled", 2, "pricing", "structured")
        blank = key("sampled", 1, "feature", "evidence-only")
        planned[lost] = False
        base = {"baseline": 3, "evidence-only": 2, "structured": 4}
        ratings = {k: {"R1": base[k.arm], "R2": base[k.arm]} for k, done in planned.items() if done}
        ratings[blank]["R2"] = None
        ratings[key("sampled", 2, "segmentation", "structured")]["R2"] = 5

        sampled = analyze_pilot.missing_counts(planned, ratings)["sampled"]
        self.assertEqual(sampled["outputs"]["total"], {"missing": 1, "planned": 18})
        self.assertEqual(sampled["outputs"]["by_arm"]["structured"], {"missing": 1, "planned": 6})
        self.assertEqual(sampled["R1"]["missing_keys"], [lost])
        self.assertEqual(sampled["R2"]["missing_keys"], [blank, lost])
        self.assertEqual(sampled["R2"]["by_repeat"], {1: {"missing": 1, "planned": 9},
                                                      2: {"missing": 1, "planned": 9}})

        scores = analyze_pilot.output_scores(ratings)
        repeats = analyze_pilot.profile_repeats(planned)
        self.assertEqual(repeats, {"greedy": [1], "sampled": [1, 2]})
        differences = analyze_pilot.repeat_differences(scores, "sampled", repeats["sampled"])
        self.assertEqual(differences, {("feature", 2): 2.0, ("pricing", 1): 2.0,
                                       ("segmentation", 1): 2.0, ("segmentation", 2): 2.5})
        summary = analyze_pilot.case_summary(differences)
        self.assertIsNone(summary["feature"]["sd"])
        self.assertAlmostEqual(summary["segmentation"]["sd"], 0.5 ** 0.5 / 2)
        self.assertAlmostEqual(analyze_pilot.overall_estimate(summary), (2.0 + 2.0 + 2.25) / 3)
        self.assertEqual(analyze_pilot.comparison_counts(differences, repeats["sampled"])["total"],
                         {"complete": 4, "planned": 6})
        greedy = analyze_pilot.repeat_differences(scores, "greedy", repeats["greedy"])
        self.assertEqual(greedy, {(case, 1): 2.0 for case in support.CASES})

    def test_inconsistent_inputs_raise(self):
        first = {"path": "first", "decoding_profile": "sampled", "repeat": 2, "cases": {}}
        with self.assertRaisesRegex(ValueError, "both sampled repeat 2"):
            analyze_pilot.planned_outputs([first, dict(first, path="second")])
        planned = analyze_pilot.planned_outputs([first])
        lost = analyze_pilot.OutputKey("sampled", 2, "pricing", "structured")
        with self.assertRaisesRegex(ValueError, "sampled/repeat 2/pricing/structured has no completed"):
            analyze_pilot.missing_counts(planned, {lost: {"R1": 3, "R2": None}})
        unplanned = analyze_pilot.OutputKey("sampled", 3, "pricing", "structured")
        with self.assertRaisesRegex(ValueError, "no supplied collection plans"):
            analyze_pilot.missing_counts(planned, {unplanned: {"R1": None, "R2": None}})


# Batch layout from the design (review_pilot.build_batch). The helpers below write it by hand
# without the analyzer, so a batch that joins shows the analyzer reads the designed layout.
BATCH_KEY = "private-batch-key.csv"
BATCH_KEY_FIELDS = ("output_id", "case", "repeat", "decoding_profile", "collection_path",
                    "case_manifest_sha256", "label", "arm", "output_sha256")
BATCH_ALPHABET = "CDFGHJKMNPQRTVWXY34679"
RATERS = ("R1", "R2")


def collect_quietly(root, **options):
    """Run the collector against a fake API with a fixed clock, discarding console output."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return collect_pilot.collect(root, api=support.FakeOllama(root=root),
                                     now=lambda: support.TIMESTAMP, **options)


def write_sheet(path, rows):
    """Write a score sheet with the `workflow.FIELDS` header from (output_id, rater, evidence) rows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        writer.writerows({"output_id": output_id, "rater": rater, "evidence": evidence}
                         for output_id, rater, evidence in rows)


def add_row(packet, case, output_id, rater, evidence):
    """Append one row to the score sheet of `case` in a rater return."""
    row = {"output_id": output_id, "rater": rater, "evidence": evidence}
    with (Path(packet) / case / "ratings.csv").open("a", newline="", encoding="utf-8") as stream:
        csv.DictWriter(stream, FIELDS).writerow(row)


def write_batch(batch_dir, collections, rng=None):
    """Write a batch by hand: the private key at the batch root and blank sheets in rater-packet/.

    Every output with a text gets a fresh four-character ID drawn with `rng`. Profile and
    repeat come from the case manifests, with the legacy defaults greedy and repeat 1. Each
    `rater-packet/{case}/ratings.csv` lists R1 rows and then R2 rows in a shuffled ID order.
    Returns {OutputKey: output_id}.
    """
    rng = rng or random.Random(0)
    batch_dir = Path(batch_dir)
    ids, rows = {}, []
    for collection in map(Path, collections):
        for case in support.CASES:
            manifest_file = collection / case / "private-run.json"
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            profile, repeat = manifest.get("decoding_profile", "greedy"), manifest.get("repeat", 1)
            for label, arm in sorted(manifest["mapping"].items()):
                output = collection / case / f"output-{label}.txt"
                if not output.is_file():
                    continue
                output_id = ""
                while not output_id or output_id in ids.values():
                    output_id = "".join(rng.choice(BATCH_ALPHABET) for _ in range(4))
                ids[analyze_pilot.OutputKey(profile, repeat, case, arm)] = output_id
                rows.append({"output_id": output_id, "case": case, "repeat": repeat,
                             "decoding_profile": profile, "collection_path": collection.resolve().as_posix(),
                             "case_manifest_sha256": support.sha256(manifest_file), "label": label,
                             "arm": arm, "output_sha256": support.sha256(output)})
    batch_dir.mkdir(parents=True)
    with (batch_dir / BATCH_KEY).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, BATCH_KEY_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    for case in support.CASES:
        order = [output_id for key, output_id in ids.items() if key.case == case]
        rng.shuffle(order)
        write_sheet(batch_dir / "rater-packet" / case / "ratings.csv",
                    [(output_id, rater, "") for rater in RATERS for output_id in order])
    return ids


def write_batch_returns(directory, batch_dir, ids, scores):
    """Fill copies of the batch score sheets as R1 and R2 return them; return the two return paths.

    `ids` is a `write_batch` result and `scores` maps OutputKey to {"R1": value, "R2": value}.
    Each rater fills only their own rows. Values are written as given; None, or an absent
    output or rater, leaves the cell blank.
    """
    keys = {output_id: key for key, output_id in ids.items()}
    returns = []
    for rater in RATERS:
        packet = Path(directory) / f"{rater}-return"
        for sheet in sorted((Path(batch_dir) / "rater-packet").glob("*/ratings.csv")):
            with sheet.open(encoding="utf-8", newline="") as stream:
                rows = [(row["output_id"], row["rater"]) for row in csv.DictReader(stream)]
            write_sheet(packet / sheet.parent.name / "ratings.csv",
                        [(output_id, row_rater,
                          scores.get(keys[output_id], {}).get(rater) if row_rater == rater else "")
                         for output_id, row_rater in rows])
        returns.append(packet)
    return tuple(returns)


def fixture_scores(keys):
    """Valid scores for `keys`, taken from the legacy fixture's scores for the same case and arm."""
    return {key: {rater: support.LEGACY_EVIDENCE[rater][key.case][key.arm] for rater in RATERS}
            for key in keys}


class RatingErrorTest(unittest.TestCase):
    """Returns that cannot be joined or scored raise ValueError, which the CLI reports with exit 1."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        # Greedy repeat 1 is rated through A/B/C packets and sampled repeat 1 through a batch.
        self.legacy = support.build_legacy_collection(self.temp / "greedy-r1")
        self.packet_returns = support.write_legacy_returns(self.temp / "packet-returns", self.legacy)
        self.sampled = collect_quietly(self.temp / "sampled-r1", profile="sampled")
        self.batch = self.temp / "batch"
        self.ids = write_batch(self.batch, [self.sampled])
        self.batch_scores = fixture_scores(self.ids)
        self.batch_returns = write_batch_returns(self.temp / "batch-returns", self.batch, self.ids,
                                                 self.batch_scores)

    def load_packet(self, r1, r2):
        return analyze_pilot.load_packet_ratings(self.legacy, r1, r2)

    def load_batch(self, r1, r2):
        return analyze_pilot.load_batch_ratings(self.batch, r1, r2, [self.sampled])

    def test_unknown_output_id_is_named(self):
        """An ID outside the case mapping or the batch key raises naming the ID.

        Requirement 8.5.
        """
        self.load_packet(*self.packet_returns)
        self.load_batch(*self.batch_returns)
        add_row(self.packet_returns[1], "pricing", "D", "R2", "3")
        with self.assertRaisesRegex(ValueError, re.escape("Unknown output ID 'D'")):
            self.load_packet(*self.packet_returns)
        # Z is outside the batch alphabet, so no drawn ID equals this one.
        add_row(self.batch_returns[0], "feature", "ZZZZ", "R1", "3")
        with self.assertRaisesRegex(ValueError, re.escape("Unknown output ID 'ZZZZ'")):
            self.load_batch(*self.batch_returns)

    def test_invalid_evidence_names_rater_case_and_id(self):
        """A non-blank score that is not an integer from 1 to 5 raises naming rater, case and ID.

        Requirement 8.7.
        """
        label = next(found for found, arm in support.LEGACY_MAPPING["pricing"].items() if arm == "structured")
        target = analyze_pilot.OutputKey("sampled", 1, "segmentation", "baseline")
        for number, value in enumerate(("0", "6", "-1", "3.5", "x")):
            with self.subTest(loader="packet", value=value):
                evidence = copy.deepcopy(support.LEGACY_EVIDENCE)
                evidence["R2"]["pricing"]["structured"] = value
                returns = support.write_legacy_returns(self.temp / f"packet-{number}", self.legacy, evidence)
                with self.assertRaisesRegex(ValueError, re.escape(f"R2/pricing/{label}")):
                    self.load_packet(*returns)
            with self.subTest(loader="batch", value=value):
                scores = dict(self.batch_scores)
                scores[target] = dict(scores[target], R1=value)
                returns = write_batch_returns(self.temp / f"batch-{number}", self.batch, self.ids, scores)
                with self.assertRaisesRegex(ValueError, re.escape(f"R1/segmentation/{self.ids[target]}")):
                    self.load_batch(*returns)

    def test_blank_or_padded_evidence_is_not_an_error(self):
        """Blank and whitespace-only scores load as None; spaces around a valid score are ignored.

        Requirements 8.2, 8.7.
        """
        edits = {("pricing", "structured", "R2"): "", ("feature", "baseline", "R1"): "  ",
                 ("segmentation", "structured", "R1"): " 4 "}
        expected = {("pricing", "structured"): {"R1": 4, "R2": None},
                    ("feature", "baseline"): {"R1": None, "R2": 3},
                    ("segmentation", "structured"): {"R1": 4, "R2": 4}}
        evidence = copy.deepcopy(support.LEGACY_EVIDENCE)
        scores = copy.deepcopy(self.batch_scores)
        for (case, arm, rater), value in edits.items():
            evidence[rater][case][arm] = value
            scores[analyze_pilot.OutputKey("sampled", 1, case, arm)][rater] = value
        loaded = {
            "greedy": self.load_packet(*support.write_legacy_returns(self.temp / "packet-padded",
                                                                     self.legacy, evidence)),
            "sampled": self.load_batch(*write_batch_returns(self.temp / "batch-padded", self.batch,
                                                            self.ids, scores)),
        }
        for profile, ratings in loaded.items():
            for (case, arm), value in expected.items():
                self.assertEqual(ratings[analyze_pilot.OutputKey(profile, 1, case, arm)], value,
                                 f"{profile} {case}/{arm}")

    def test_same_return_twice_raises(self):
        """Two returns that resolve to one directory raise, however the second path is spelled.

        Requirement 8.6.
        """
        loaders = {"packet": (self.load_packet, self.packet_returns),
                   "batch": (self.load_batch, self.batch_returns)}
        for name, (load, (r1, r2)) in loaders.items():
            load(r1, r2)
            spellings = {"same path": r1, "through the other return": r2 / ".." / r1.name,
                         "relative": Path(r1.name)}
            for spelling, again in spellings.items():
                with self.subTest(loader=name, spelling=spelling), contextlib.chdir(r1.parent):
                    with self.assertRaisesRegex(ValueError, "two separate independent rater returns"):
                        load(r1, again)

    def test_output_covered_by_two_sources_for_one_rater_raises(self):
        """An output read from two rating sources raises naming the output.

        Requirement 8.8.
        """
        packet = self.load_packet(*self.packet_returns)
        batch = self.load_batch(*self.batch_returns)
        self.assertEqual(batch, self.batch_scores)
        self.assertEqual(analyze_pilot.merge_ratings([packet, batch]), {**packet, **batch})
        # The greedy repeat-1 outputs read a second time: through another pair of A/B/C returns,
        # and through a greedy batch that holds them again.
        again = self.load_packet(*support.write_legacy_returns(self.temp / "packet-returns-2", self.legacy))
        greedy_batch = self.temp / "greedy-batch"
        greedy_ids = write_batch(greedy_batch, [self.legacy], random.Random(1))
        greedy_returns = write_batch_returns(self.temp / "greedy-batch-returns", greedy_batch, greedy_ids,
                                             fixture_scores(greedy_ids))
        rebatched = analyze_pilot.load_batch_ratings(greedy_batch, *greedy_returns, [self.legacy])
        covered = (r"greedy/repeat 1/(feature|pricing|segmentation)/(baseline|evidence-only|structured)"
                   r" is covered by more than one rating source")
        for name, source in {"two packet sources": again, "packet and batch sources": rebatched}.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, covered):
                analyze_pilot.merge_ratings([packet, batch, source])
        # With a single shared output, the error names exactly that output.
        shared = analyze_pilot.OutputKey("greedy", 1, "segmentation", "evidence-only")
        with self.assertRaisesRegex(ValueError, re.escape("greedy/repeat 1/segmentation/evidence-only")):
            analyze_pilot.merge_ratings([{shared: rebatched[shared]}, batch, packet])


# Property tests loop ITERATIONS times over inputs from random.Random(SEED). Failure messages name
# the seed and iteration, so a failing input can be regenerated.
SEED = 20261221
ITERATIONS = 200
# Output scores and differences are multiples of 1/2 no larger than 5 in magnitude, which floats
# represent exactly, so they are compared exactly. Means divide by a count and the SD takes a square
# root, so both are compared with the exact value within TOLERANCE. The exact means are fractions
# with denominators below 4000, so two different means differ by far more than TOLERANCE.
TOLERANCE = 1e-12


def complete_ratings(rng, profile, counts):
    """Integer R1 and R2 scores from 1 to 5 for every arm of repeats 1..counts[case] of each case."""
    key = analyze_pilot.OutputKey
    return {key(profile, repeat, case, arm): {rater: rng.randint(1, 5) for rater in RATERS}
            for case in support.CASES for repeat in range(1, counts[case] + 1) for arm in support.ARMS}


def duplicate_repeats(ratings, case, count):
    """Copy repeats 1..count of `case` to new repeats count+1..2*count with the same scores."""
    copies = {analyze_pilot.OutputKey(key.profile, key.repeat + count, key.case, key.arm): dict(scores)
              for key, scores in ratings.items() if key.case == case}
    return {**ratings, **copies}


def exact_mean(values):
    values = list(values)
    return sum(values, Fraction(0)) / len(values)


def exact_aggregates(ratings):
    """Property 9 values for one profile's ratings, computed with Fractions without the analyzer.

    Returns the structured minus evidence-only difference per (case, repeat); per case the exact
    mean, the count and `statistics.stdev` of the differences, or None below two; and the exact
    mean of the case means.
    """
    score = {(key.case, key.repeat, key.arm): Fraction(scores["R1"] + scores["R2"], 2)
             for key, scores in ratings.items()}
    differences = {(case, repeat): value - score[case, repeat, "evidence-only"]
                   for (case, repeat, arm), value in score.items() if arm == "structured"}
    by_case = {}
    for (case, _), difference in differences.items():
        by_case.setdefault(case, []).append(difference)
    cases = {case: {"mean": exact_mean(found), "n": len(found),
                    "sd": statistics.stdev(found) if len(found) >= 2 else None}
             for case, found in by_case.items()}
    return differences, cases, exact_mean(entry["mean"] for entry in cases.values())


class EqualCaseWeightProperty(unittest.TestCase):
    def assert_close(self, actual, expected, message):
        self.assertIsNotNone(actual, message)
        self.assertTrue(math.isclose(actual, expected, rel_tol=0, abs_tol=TOLERANCE),
                        f"{message}: {actual!r} is not within {TOLERANCE} of {float(expected)!r}")

    def check(self, ratings, profile, context):
        """Compare the analyzer's differences, case summary and overall estimate with `exact_aggregates`.

        Returns the analyzer's case summary and overall estimate, and the exact differences.
        """
        repeats = sorted({key.repeat for key in ratings})
        scores = analyze_pilot.output_scores(ratings)
        differences = analyze_pilot.repeat_differences(scores, profile, repeats)
        summary = analyze_pilot.case_summary(differences)
        overall = analyze_pilot.overall_estimate(summary)
        expected_differences, expected_cases, expected_overall = exact_aggregates(ratings)
        self.assertEqual(differences, expected_differences, f"Differences differ ({context})")
        self.assertEqual(set(summary), set(expected_cases), f"Summarized cases differ ({context})")
        for case, expected in expected_cases.items():
            entry, where = summary[case], f"{context} case={case}"
            self.assertEqual(entry["n"], expected["n"], f"Comparison count differs ({where})")
            self.assert_close(entry["mean"], expected["mean"], f"Case mean differs ({where})")
            if expected["sd"] is None:
                self.assertIsNone(entry["sd"], f"SD should be not estimable ({where})")
            else:
                self.assert_close(entry["sd"], expected["sd"], f"Case SD differs ({where})")
        self.assert_close(overall, expected_overall, f"Overall estimate differs ({context})")
        return summary, overall, expected_differences

    def test_case_means_and_overall_estimate_weight_cases_equally(self):
        """Feature: pilot-repeat-collection, Property 9: Aggregation gives equal case weight.

        Complete R1 and R2 scores from 1 to 5 for all three arms, with each case's repeat count
        drawn independently from 1 to 5. Each input is checked again after every repeat of one
        random case is copied to new repeat numbers.

        **Validates: Requirements 7.3, 7.4, 7.5, 7.7**
        """
        rng = random.Random(SEED)
        pooled_changes = 0
        for iteration in range(ITERATIONS):
            profile = rng.choice(("greedy", "sampled"))
            counts = {case: rng.randint(1, 5) for case in support.CASES}
            duplicated = rng.choice(support.CASES)
            context = (f"seed={SEED} iteration={iteration} profile={profile} repeats={counts} "
                       f"duplicated={duplicated}")
            ratings = complete_ratings(rng, profile, counts)
            summary, overall, differences = self.check(ratings, profile, context)
            doubled = duplicate_repeats(ratings, duplicated, counts[duplicated])
            context += " after duplication"
            doubled_summary, doubled_overall, doubled_differences = self.check(doubled, profile, context)
            before, after = summary[duplicated], doubled_summary[duplicated]
            self.assertEqual(after["n"], 2 * before["n"], f"Comparison count did not double ({context})")
            self.assert_close(after["mean"], before["mean"], f"Duplicated case mean changed ({context})")
            self.assert_close(doubled_overall, overall, f"Overall estimate changed ({context})")
            # A mean pooled over all comparisons would give the duplicated case twice its former weight.
            if exact_mean(doubled_differences.values()) != exact_mean(differences.values()):
                pooled_changes += 1
        # Pooling would have moved the estimate in most iterations, so the unchanged estimate
        # shows equal case weight rather than a coincidence of the inputs.
        self.assertGreater(pooled_changes, ITERATIONS // 2,
                           f"Too few inputs separate equal case weight from pooling (seed={SEED})")


# Property 8 writes a real batch and two rater returns in every iteration, so it runs the minimum
# of 100 iterations to keep the suite's run time modest.
ROUND_TRIP_ITERATIONS = 100


def collect_chains(directory):
    """Collect a greedy and a sampled chain of repeats 1 to 3, each repeat following the one before.

    Greedy repeat 1 is the legacy fixture. The fake API gives greedy repeats 2 and 3 the same text
    at temperature 0 and seed 42, so greedy batches hold byte-identical outputs. Sampled repeats use
    seeds 42 to 44, so their texts differ. Returns {profile: {repeat: path}}.
    """
    chains = {}
    for profile in ("greedy", "sampled"):
        chain, prior = {}, None
        for repeat in (1, 2, 3):
            root = Path(directory) / f"{profile}-repeat-{repeat}"
            if profile == "greedy" and repeat == 1:
                prior = support.build_legacy_collection(root)
            else:
                prior = collect_quietly(root, profile=profile, repeat=repeat, follows=prior)
            chain[repeat] = prior
        chains[profile] = chain
    return chains


def read_batch_ids(batch_dir):
    """Read a batch key's readable columns as the coordinator would.

    Returns {OutputKey: output_id} and the list of output IDs, one per key row.
    """
    with (Path(batch_dir) / BATCH_KEY).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    ids = {analyze_pilot.OutputKey(row["decoding_profile"], int(row["repeat"]), row["case"], row["arm"]):
           row["output_id"] for row in rows}
    return ids, [row["output_id"] for row in rows]


def write_packet_returns(directory, batch_dir, ids, scores):
    """Copy the batch's rater-packet/ once per rater with that rater's evidence filled in by output ID.

    Each copy keeps the case packets, outputs, rubric and note sheets. The score sheets are written
    by `write_batch_returns`, so `ids` and `scores` take its forms and None leaves a cell blank.
    Returns the R1 and R2 return paths.
    """
    for rater in RATERS:
        shutil.copytree(Path(batch_dir) / "rater-packet", Path(directory) / f"{rater}-return",
                        ignore=shutil.ignore_patterns("ratings.csv"))
    return write_batch_returns(directory, batch_dir, ids, scores)


class BatchRoundTripProperty(unittest.TestCase):
    # Situations the generated inputs must produce at least once for the property to be tested.
    COVERAGE = ("greedy batch", "sampled batch", "identical outputs in one batch",
                "legacy collection in batch", "batch without repeat 1", "moved copy joined",
                "every batched collection moved", "collection outside the batch supplied",
                "blank score", "output scored by one rater", "output scored by both raters",
                "two or more batched collections analyzed")

    def call(self, context, function, *args, **kwargs):
        """Return `function(*args, **kwargs)`, failing with `context` when it raises."""
        try:
            return function(*args, **kwargs)
        except Exception as error:
            self.fail(f"{function.__name__} raised {error!r} ({context})")

    def test_scores_written_by_output_id_read_back_unchanged(self):
        """Feature: pilot-repeat-collection, Property 8: Batch key round trip.

        A greedy and a sampled chain of three repeats are collected once, and every collection is
        copied once under another name and parent directory. Each iteration builds a batch with
        `review_pilot.build_batch` from a random non-empty subset of one chain in random order, with
        a seeded `random.Random` as `rng`. Greedy batches pass `allow_identical=True`. Every batched
        output gets an R1 and an R2 score from 1 to 5 or blank, written by output ID into one copy
        of the batch's rater-packet/ per rater. The analyzer receives each batched collection at its
        original path or as its copy, sometimes with collections outside the batch, in random order.

        The batch key must list every batched output once, under an ID that is unique in the batch
        and is not A, B or C. `load_batch_ratings` must return the written scores for every batched
        output, with None for each blank, and `output_scores` the mean of R1 and R2 for every output
        both raters scored. With two or more collections, `analyze_repeats` must accept them with the
        returns and report the same scores.

        **Validates: Requirements 6.2, 7.1, 7.2**
        """
        seed = SEED + 8
        rng = random.Random(seed)
        key = analyze_pilot.OutputKey
        seen = set()
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            chains = collect_chains(temp / "collections")
            moved = {profile: {repeat: Path(shutil.copytree(root, temp / "moved" / f"archived-{profile}-{repeat}"))
                               for repeat, root in chain.items()}
                     for profile, chain in chains.items()}
            for iteration in range(ROUND_TRIP_ITERATIONS):
                profile = rng.choice(sorted(chains))
                chain = chains[profile]
                supplied = rng.sample(sorted(chain), rng.randint(1, len(chain)))
                rng_seed = rng.getrandbits(32)
                context = (f"seed={seed} iteration={iteration} profile={profile} supplied={supplied} "
                           f"rng=Random({rng_seed})")
                batch = temp / "batches" / f"batch-{iteration}"
                self.call(context, review_pilot.build_batch, [chain[repeat] for repeat in supplied], batch,
                          allow_identical=profile == "greedy", rng=random.Random(rng_seed))

                expected = [key(profile, repeat, case, arm)
                            for repeat in sorted(supplied) for case in support.CASES for arm in support.ARMS]
                ids, output_ids = self.call(context, read_batch_ids, batch)
                self.assertEqual(len(set(output_ids)), len(output_ids),
                                 f"Output IDs repeat within the batch ({context})")
                self.assertEqual(set(output_ids) & {"A", "B", "C"}, set(), f"An output ID is a label ({context})")
                self.assertEqual(len(ids), len(output_ids), f"The key lists an output twice ({context})")
                self.assertEqual(set(ids), set(expected), f"The key does not list the batched outputs ({context})")

                blank_rate = rng.choice((0.0, 0.2, 0.5))
                scores = {output: {rater: None if rng.random() < blank_rate else rng.randint(1, 5)
                                   for rater in RATERS}
                          for output in expected}
                returns = self.call(context, write_packet_returns, temp / "returns" / f"batch-{iteration}",
                                    batch, ids, scores)

                # True marks a collection given to the analyzer as its moved copy.
                given = {(profile, repeat): rng.random() < 0.5 for repeat in supplied}
                others = [(p, r) for p in sorted(chains) for r in sorted(chains[p]) if (p, r) not in given]
                given.update((other, rng.random() < 0.5) for other in rng.sample(others, rng.randint(0, 2)))
                collections = [(moved if is_moved else chains)[p][r] for (p, r), is_moved in given.items()]
                rng.shuffle(collections)
                context += f" blank_rate={blank_rate} analyzer={[path.name for path in collections]}"

                loaded = self.call(context, analyze_pilot.load_batch_ratings, batch, *returns, collections)
                self.assertEqual(loaded, scores, f"Scores read back differ from the scores written ({context})")
                means = {output: (pair["R1"] + pair["R2"]) / 2 for output, pair in scores.items()
                         if None not in pair.values()}
                self.assertEqual(analyze_pilot.output_scores(loaded), means,
                                 f"Output scores are not the mean of the two raters' scores ({context})")
                if len(collections) >= 2:
                    analysis = self.call(context, analyze_pilot.analyze_repeats, collections,
                                         batch_sources=[(batch, *returns)])
                    self.assertEqual(len(analysis["collections"]), len(collections),
                                     f"analyze_repeats left out a collection ({context})")
                    reported = {output: pair for result in analysis["profiles"].values()
                                for output, pair in result["ratings"].items()}
                    self.assertEqual(reported, scores, f"analyze_repeats reports other scores ({context})")

                pairs = [tuple(pair.values()) for pair in scores.values()]
                hits = {
                    "greedy batch": profile == "greedy",
                    "sampled batch": profile == "sampled",
                    "identical outputs in one batch": profile == "greedy" and len(supplied) >= 2,
                    "legacy collection in batch": profile == "greedy" and 1 in supplied,
                    "batch without repeat 1": 1 not in supplied,
                    "moved copy joined": any(given[profile, repeat] for repeat in supplied),
                    "every batched collection moved": all(given[profile, repeat] for repeat in supplied),
                    "collection outside the batch supplied": len(given) > len(supplied),
                    "blank score": any(None in pair for pair in pairs),
                    "output scored by one rater": any(pair.count(None) == 1 for pair in pairs),
                    "output scored by both raters": bool(means),
                    "two or more batched collections analyzed": len(supplied) >= 2,
                }
                seen.update(name for name, hit in hits.items() if hit)
        missing = [name for name in self.COVERAGE if name not in seen]
        self.assertEqual(missing, [], f"seed={seed}: no generated input produced {missing}")


if __name__ == "__main__":
    unittest.main()
