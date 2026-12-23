"""Reviewer tests for the pilot repeat collection."""

import contextlib
import csv
import inspect
import io
import json
import os
import random
import re
import tempfile
import unicodedata
import unittest
from pathlib import Path

import collect_pilot
import pilot_test_support as support
import review_pilot
from workflow import FIELDS, render_prompt


SEED = 20261221
ITERATIONS = 100
FIXED_TIME = "2027-01-05T10:00:00+00:00"
CASE_PACKET_FILES = ("01-discover.md", "output-A.txt", "output-B.txt", "output-C.txt", "ratings.csv")
SHARED_PACKET_FILES = ("claim-notes.csv", "response-notes.csv", "rubric.md")
# Files the single-mode reviewer adds to a collection, relative to the collection root.
SINGLE_REVIEW_FILES = sorted(
    ["Collection review.md"]
    + [f"rater-packet/{name}" for name in SHARED_PACKET_FILES]
    + [f"rater-packet/{case}/{name}" for case in support.CASES for name in CASE_PACKET_FILES]
)
TABLE_HEADER = ["| Case | Condition | Masked response | Attempts | Output tokens | Finish |",
                "|---|---|---|---:|---:|---|"]
# The review table of a repeat above 1 adds one column to today's table.
IDENTICAL_HEADER = [TABLE_HEADER[0] + " Identical to earlier repeat |", TABLE_HEADER[1] + "---|"]


def collect_quietly(root, api=None, **options):
    """Run the collector against a fake API with a fixed clock, discarding console output."""
    api = api if api is not None else support.FakeOllama(root=root)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return collect_pilot.collect(root, api=api, now=lambda: FIXED_TIME, **options)


def legacy_label(case, arm):
    """Return the label of `arm` in the fixed legacy mapping for `case`."""
    return next(label for label, value in support.LEGACY_MAPPING[case].items() if value == arm)


def expected_table_rows(root):
    """Rows of today's review table, read from the case manifests and attempt records."""
    rows = []
    for case in support.CASES:
        folder = Path(root) / case
        mapping = json.loads((folder / "private-run.json").read_text(encoding="utf-8"))["mapping"]
        for label, arm in sorted(mapping.items()):
            attempts = sorted(folder.glob(f"private-{label}-attempt-*.json"))
            response = json.loads(attempts[-1].read_text(encoding="utf-8"))["response"]
            rows.append(f"| {case} | {arm} | [{label}]({case}/output-{label}.txt) | {len(attempts)} "
                        f"| {response['eval_count']} | {response['done_reason']} |")
    return rows


class ReviewerTestCase(unittest.TestCase):
    def assert_refused(self, root, pattern):
        """Assert that checking and reviewing `root` fail alike and leave it unchanged.

        Returns the error message.
        """
        before = support.tree_hash(root)
        with self.assertRaisesRegex(ValueError, pattern) as checked:
            review_pilot.check_collection(root)
        with self.assertRaises(ValueError) as reviewed:
            review_pilot.review(root)
        self.assertEqual(str(reviewed.exception), str(checked.exception))
        self.assertFalse((root / "rater-packet").exists(), "review created rater-packet/")
        self.assertFalse((root / "Collection review.md").exists(), "review wrote Collection review.md")
        self.assertEqual(support.tree_hash(root), before, "the refused collection changed")
        return str(checked.exception)


class LegacyCollectionTest(ReviewerTestCase):
    def test_legacy_collection_passes_as_greedy_repeat_1_seed_42(self):
        """No status file and no repeat fields: checked as greedy repeat 1, seed 42.

        Requirements 5.1, 5.6.
        """
        with tempfile.TemporaryDirectory() as temp:
            root = support.build_legacy_collection(Path(temp) / "collection")
            before = support.tree_hash(root)
            checked = review_pilot.check_collection(root)
            self.assertEqual(support.tree_hash(root), before, "check_collection wrote to the collection")
            self.assertIsNone(checked["status"])
            self.assertIsNone(checked["follows"])
            self.assertEqual((checked["repeat"], checked["profile"], checked["seed"]), (1, "greedy", 42))
            self.assertEqual(sorted(checked["cases"]), list(support.CASES))
            for case in support.CASES:
                info = checked["cases"][case]
                self.assertEqual((info["repeat"], info["profile"], info["seed"]), (1, "greedy", 42), case)
                self.assertEqual(info["mapping"], support.LEGACY_MAPPING[case], case)
                for arm in support.ARMS:
                    label, result = legacy_label(case, arm), info["arms"][arm]
                    self.assertEqual(result["label"], label, f"{case}/{arm}")
                    self.assertEqual(result["attempts"], 2 if (case, arm) in support.LEGACY_RETRIES else 1,
                                     f"{case}/{arm}")
                    self.assertEqual(result["output_sha256"],
                                     support.sha256(root / case / f"output-{label}.txt"), f"{case}/{arm}")

    def test_legacy_settings_other_than_greedy_seed_42_are_rejected(self):
        """Legacy manifests are compared with the greedy options and seed 42, as today.

        Requirement 5.1.
        """
        variants = {"sampled options": dict(collect_pilot.PROFILES["sampled"]),
                    "greedy with seed 7": dict(collect_pilot.PROFILES["greedy"], seed=7)}
        for name, settings in variants.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as temp:
                root = Path(temp) / "collection"
                for case in support.CASES:
                    support.write_case(root / case, case, support.LEGACY_MAPPING[case], support.LEGACY_RETRIES,
                                       settings=settings if case == "segmentation" else None)
                self.assert_refused(root, r"Snapshot or settings mismatch in segmentation")

    def test_attempt_history_decides_completeness_without_status(self):
        """Without a status file, a pair lacking a completed attempt is refused by today's rules.

        Requirement 5.6.
        """
        def retry_also_failed(root):
            # The fixture's pricing/structured pair failed once; make its retry fail too.
            label = legacy_label("pricing", "structured")
            path = root / "pricing" / f"private-{label}-attempt-2.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            del record["response"]
            record.update(status="failed", error="timed out")
            support.save(path, record)
            (root / "pricing" / f"output-{label}.txt").write_text("\n", encoding="utf-8")
            return rf"Unexpected request, retry or completion state in private-{label}-attempt-2\.json"

        def no_attempt_record(root):
            label = legacy_label("segmentation", "baseline")
            (root / "segmentation" / f"private-{label}-attempt-1.json").unlink()
            (root / "segmentation" / f"output-{label}.txt").write_text("\n", encoding="utf-8")
            return r"Missing or excess attempts in segmentation/baseline"

        for mutate in (retry_also_failed, no_attempt_record):
            with self.subTest(mutate.__name__), tempfile.TemporaryDirectory() as temp:
                root = support.build_legacy_collection(Path(temp) / "collection")
                pattern = mutate(root)
                self.assertFalse((root / collect_pilot.STATUS_FILE).exists())
                self.assert_refused(root, pattern)


class SingleModeReviewTest(ReviewerTestCase):
    def test_single_mode_review_writes_todays_file_set(self):
        """One collection and no options: today's packet file set, verbatim copies and table.

        Requirement 5.4.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            sources = {"legacy fixture": support.build_legacy_collection(temp / "legacy"),
                       "collector greedy repeat 1": collect_quietly(temp / "greedy-r1")}
            for name, root in sources.items():
                with self.subTest(name):
                    before = dict(support.tree_hash(root))
                    review_pilot.review(root)
                    after = dict(support.tree_hash(root))
                    self.assertEqual(sorted(set(after) - set(before)), SINGLE_REVIEW_FILES)
                    self.assertEqual({path: after.get(path) for path in before}, before,
                                     "review changed or removed collection files")
                    packet = [path for path in after if path.startswith("rater-packet/")]
                    self.assertEqual([p for p in packet if p.rsplit("/", 1)[-1].startswith("private-")], [])
                    for case in support.CASES:
                        for file_name in CASE_PACKET_FILES:
                            self.assertEqual(after[f"rater-packet/{case}/{file_name}"],
                                             before[f"{case}/{file_name}"],
                                             f"{case}/{file_name} is not a verbatim copy")
                    lines = (root / "Collection review.md").read_text(encoding="utf-8").splitlines()
                    self.assertEqual(lines[0], "# Revised pilot collection")
                    start = lines.index(TABLE_HEADER[0])
                    self.assertEqual(lines[start:start + 2], TABLE_HEADER)
                    self.assertEqual(lines[start + 2:], expected_table_rows(root))


class StatusFileTest(ReviewerTestCase):
    def test_incomplete_status_refuses_before_writing(self):
        """An `incomplete` status file stops the reviewer before any output is written.

        Requirement 9.8.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            # One pair failed twice, so the collector left the status incomplete.
            failed = temp / "failed-run"
            api = support.FakeOllama(root=failed, failures={("pricing", "A", 1): OSError("timed out"),
                                                            ("pricing", "A", 2): OSError("timed out")})
            with self.assertRaises(RuntimeError):
                collect_quietly(failed, api=api)
            # Every response completed, but the run stopped before setting the status to complete.
            interrupted = collect_quietly(temp / "interrupted-run")
            self.assertEqual(review_pilot.check_collection(interrupted)["status"], "complete")
            status_file = interrupted / collect_pilot.STATUS_FILE
            status = json.loads(status_file.read_text(encoding="utf-8"))
            status.update(status="incomplete", finished=None)
            support.save(status_file, status)
            for root in (failed, interrupted):
                with self.subTest(root.name):
                    state = json.loads((root / collect_pilot.STATUS_FILE).read_text(encoding="utf-8"))
                    self.assertEqual(state["status"], "incomplete")
                    self.assert_refused(root, "incomplete")


class PriorManifestTest(ReviewerTestCase):
    def test_tampered_prior_manifest_names_case_and_prior_collection(self):
        """Repeat 2 passes against its prior; editing one prior case manifest is refused.

        Requirements 4.4, 4.5.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            first = collect_quietly(temp / "sampled-r1", profile="sampled")
            second = collect_quietly(temp / "sampled-r2", profile="sampled", repeat=2, follows=first)
            prior = first.resolve()
            checked = review_pilot.check_collection(second)
            self.assertEqual((checked["status"], checked["repeat"], checked["profile"], checked["seed"]),
                             ("complete", 2, "sampled", 43))
            self.assertEqual(Path(checked["follows"]["path"]), prior)
            self.assertEqual(checked["follows"]["repeat"], 1)
            self.assertEqual(checked["follows"]["manifest_sha256"],
                             {case: support.sha256(first / case / "private-run.json") for case in support.CASES})
            for case in support.CASES:
                with self.subTest(case=case):
                    manifest_file = first / case / "private-run.json"
                    original = manifest_file.read_bytes()
                    try:
                        manifest = json.loads(original)
                        manifest["provenance"] = "Edited after repeat 2 was collected"
                        support.save(manifest_file, manifest)
                        prior_before = support.tree_hash(first)
                        message = self.assert_refused(second, "Prior manifest digest mismatch")
                        self.assertEqual(support.tree_hash(first), prior_before,
                                         "review changed the prior collection")
                        named = [form for form in (str(prior), prior.as_posix()) if form in message]
                        self.assertTrue(named, f"Error does not name the prior collection: {message}")
                        rest = message.replace(named[0], "")
                        self.assertEqual([c for c in support.CASES if c in rest], [case], message)
                    finally:
                        manifest_file.write_bytes(original)
            self.assertEqual(review_pilot.check_collection(second)["repeat"], 2)


class IdenticalRepeatTest(ReviewerTestCase):
    def review_lines(self, root):
        """Review `root`, check that today's file set was added and return the review lines."""
        before = dict(support.tree_hash(root))
        review_pilot.review(root)
        after = dict(support.tree_hash(root))
        self.assertEqual(sorted(set(after) - set(before)), SINGLE_REVIEW_FILES)
        return (root / "Collection review.md").read_text(encoding="utf-8").splitlines()

    def assert_identical_column(self, lines, root, paragraph, cell):
        """Assert the repeat paragraph, the extended header and `cell` in every row's last column."""
        start = lines.index(IDENTICAL_HEADER[0])
        self.assertEqual(lines[start - 2:start], [paragraph, ""])
        self.assertEqual(lines[start:start + 2], IDENTICAL_HEADER)
        self.assertEqual(lines[start + 2:], [f"{row} {cell} |" for row in expected_table_rows(root)])

    def test_greedy_chain_lists_every_earlier_identical_repeat(self):
        """Greedy repeat 3 reaches repeats 2 and 1 through its chain; temperature 0 reproduces text.

        Requirements 3.1, 3.2.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            first = collect_quietly(temp / "greedy-r1")
            second = collect_quietly(temp / "greedy-r2", repeat=2, follows=first)
            third = collect_quietly(temp / "greedy-r3", repeat=3, follows=second)
            priors = {root: support.tree_hash(root) for root in (first, second)}
            expected = sorted((case, arm, later, earlier) for case in support.CASES for arm in support.ARMS
                              for later, earlier in ((2, 1), (3, 1), (3, 2)))
            checked = {root: review_pilot.check_collection(root) for root in (second, third)}
            # Repeat 3 alone is compared with repeat 1 through repeat 2.
            self.assertEqual(review_pilot.find_identical([checked[third]]), expected)
            # Overlapping chains still give each pair once.
            self.assertEqual(review_pilot.find_identical([checked[second], checked[third]]), expected)
            lines = self.review_lines(third)
            self.assertEqual({root: support.tree_hash(root) for root in priors}, priors,
                             "a prior collection changed")
            self.assert_identical_column(
                lines, third,
                "Repeat 3 of the greedy decoding profile, seed 42. Each output was compared byte for byte "
                "with the output for the same case and condition in repeats 1 and 2. The last column lists "
                "the earlier repeats with identical text.", "1, 2")

    def test_sampled_repeat_without_identical_text_shows_none(self):
        """Sampled repeats 1 and 2 use seeds 42 and 43, so no output matches and every row shows none.

        Requirements 3.1, 3.2.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            first = collect_quietly(temp / "sampled-r1", profile="sampled")
            second = collect_quietly(temp / "sampled-r2", profile="sampled", repeat=2, follows=first)
            self.assertEqual(review_pilot.find_identical([review_pilot.check_collection(second)]), [])
            self.assert_identical_column(
                self.review_lines(second), second,
                "Repeat 2 of the sampled decoding profile, seed 43. Each output was compared byte for byte "
                "with the output for the same case and condition in repeat 1. The last column lists the "
                "earlier repeats with identical text.", "none")

    def test_collections_outside_one_repeat_series_are_refused(self):
        """Mixed decoding profiles, or two collections with one repeat number, are refused.

        The returned tuples carry no profile or path, so they must describe one series.
        Requirement 3.1.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            legacy = [review_pilot.check_collection(support.build_legacy_collection(temp / name))
                      for name in ("legacy-a", "legacy-b")]
            sampled = review_pilot.check_collection(collect_quietly(temp / "sampled-r1", profile="sampled"))
            with self.assertRaisesRegex(ValueError, "different decoding profiles"):
                review_pilot.find_identical([legacy[0], sampled])
            with self.assertRaisesRegex(ValueError, "both repeat 1"):
                review_pilot.find_identical(legacy)

    def test_unreadable_prior_refuses_review_before_writing(self):
        """A prior whose output is missing stops the comparison and the review before any write.

        The prior case manifests are intact, so `check_collection` still accepts repeat 2.
        Requirements 3.1, 5.5.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            first = collect_quietly(temp / "greedy-r1")
            second = collect_quietly(temp / "greedy-r2", repeat=2, follows=first)
            next(first.glob("pricing/output-*.txt")).unlink()
            checked = review_pilot.check_collection(second)
            before = {root: support.tree_hash(root) for root in (first, second)}
            with self.assertRaisesRegex(ValueError, "cannot be verified") as compared:
                review_pilot.find_identical([checked])
            with self.assertRaises(ValueError) as reviewed:
                review_pilot.review(second)
            message = str(compared.exception)
            self.assertEqual(str(reviewed.exception), message)
            self.assertIn(first.resolve().as_posix(), message)
            self.assertFalse((second / "rater-packet").exists(), "review created rater-packet/")
            self.assertFalse((second / "Collection review.md").exists(), "review wrote Collection review.md")
            self.assertEqual({root: support.tree_hash(root) for root in before}, before,
                             "a collection changed")


SLOTS = tuple((case, arm) for case in support.CASES for arm in support.ARMS)
# The collector sends `render_prompt(arm, packet)`, so each prompt identifies its case and arm.
PROMPT_SLOTS = {render_prompt(arm, support.packet_text(case)): (case, arm) for case, arm in SLOTS}
# One-character edits. A comparison that strips whitespace, folds case or normalizes
# Unicode would call each edited text identical to the original; a byte comparison must not.
NEAR_DUPLICATES = (
    lambda text: text + " ",
    lambda text: text + "\n",
    lambda text: text.replace("\n", " \n", 1),
    lambda text: text.replace("café", "cafe\u0301"),  # e followed by a combining acute accent
    lambda text: text[0].lower() + text[1:],
)


class PlantedOllama(support.FakeOllama):
    """FakeOllama that replies to each case and arm with a planted text."""

    def __init__(self, texts):
        super().__init__()
        self.texts = texts

    def chat(self, payload):
        slot = PROMPT_SLOTS.get(payload["messages"][-1]["content"])
        if slot is None:  # AssertionError is not one of the errors the collector retries
            raise AssertionError("The prompt matches no case and arm")
        response = support.fake_response(payload)
        response["message"]["content"] = self.texts[slot]
        return response


def plant_texts(rng, count):
    """Return {repeat: {(case, arm): text}} for repeats 1 to `count`.

    With a random probability each slot draws from a small pool of base texts and their
    near-duplicates, so equal texts recur across adjacent and non-adjacent repeats and in
    other cases and arms, often next to a text one character away. The other slots get a
    text no other slot has. No text contains a carriage return: the collector writes each
    line feed as the platform line ending, so equal texts give equal output bytes and
    different texts give different bytes.
    """
    pool = []
    for _ in range(rng.randint(1, 3)):
        base = (f"Planted response {rng.randrange(10_000)}: test the café offer with "
                f"E{rng.randint(1, 5)}.\nNo purchase was observed.")
        pool.append(base)
        pool.extend(edit(base) for edit in rng.sample(NEAR_DUPLICATES, rng.randint(1, 2)))
    share = rng.random()
    return {repeat: {slot: rng.choice(pool) if rng.random() < share
                     else f"Unique response for {slot[0]}/{slot[1]} in repeat {repeat}."
                     for slot in SLOTS}
            for repeat in range(1, count + 1)}


def slot_pairs(texts, repeats):
    """Yield (case, arm, later, earlier, later text, earlier text) for every earlier < later."""
    for later in repeats:
        for earlier in repeats:
            if earlier < later:
                for case, arm in SLOTS:
                    yield case, arm, later, earlier, texts[later][(case, arm)], texts[earlier][(case, arm)]


def identical_pairs(texts, repeats):
    """Sorted (case, arm, later, earlier) tuples among `repeats` whose planted texts have equal bytes."""
    return sorted((case, arm, later, earlier)
                  for case, arm, later, earlier, text, other in slot_pairs(texts, repeats)
                  if text.encode("utf-8") == other.encode("utf-8"))


def loosely_equal(text, other):
    """True for different texts that match once Unicode form, letter case and whitespace are normalized."""
    def loose(value):
        return " ".join(unicodedata.normalize("NFC", value).casefold().split())
    return text != other and loose(text) == loose(other)


def layout(texts):
    """Show which outputs share bytes: for each case and arm, one text number per repeat."""
    numbers = {}
    return " ".join(f"{case}/{arm}=" + ",".join(str(numbers.setdefault(texts[repeat][(case, arm)], len(numbers)))
                                                for repeat in sorted(texts))
                    for case, arm in SLOTS)


def collect_chain(directory, profile, texts):
    """Collect repeats 1 to len(texts) of `profile`, each following the one before.

    Every reply is the planted text for its repeat, case and arm. Returns {repeat: path}.
    """
    roots, prior = {}, None
    for repeat in sorted(texts):
        prior = collect_quietly(directory / f"r{repeat}", api=PlantedOllama(texts[repeat]),
                                profile=profile, repeat=repeat, follows=prior)
        roots[repeat] = prior
    return roots


def draw_selection(rng, roots):
    """Return [(repeat, path)]: a random non-empty subset of the chain in random order.

    Sometimes one of the chosen collections is supplied a second time through a path
    spelled with "..", which names the same directory.
    """
    entries = [(repeat, roots[repeat]) for repeat in rng.sample(sorted(roots), rng.randint(1, len(roots)))]
    if rng.random() < 1 / 3:
        repeat, root = rng.choice(entries)
        entries.append((repeat, root / ".." / root.name))
    rng.shuffle(entries)
    return entries


class IdenticalDetectionProperty(unittest.TestCase):
    # Situations the generated inputs must produce at least once for the property to be tested.
    COVERAGE = ("identical pair", "identical pair across a skipped repeat", "near-duplicate in one case and arm",
                "equal text in another case or arm", "call without identical pairs",
                "identical pair beyond the supplied repeats", "collection supplied twice")

    def test_find_identical_returns_exactly_the_byte_equal_pairs(self):
        """Feature: pilot-repeat-collection, Property 6: Identical detection is exact.

        Each iteration collects a chain of 2 to 5 repeats of a random profile, each
        following the one before, through a fake API that replies with a planted text per
        case and arm. Equal texts recur across adjacent and non-adjacent repeats and in other
        cases and arms, often next to near-duplicates one character away. `find_identical`
        receives the last collection alone, as `review` passes it, and then a random
        non-empty subset of the chain in random order, sometimes with one collection twice
        under a path spelled with "..". The result must be the sorted list, without repeats,
        of every (case, arm, later, earlier) with earlier < later, both repeats reachable
        from the supplied collections and byte-equal planted texts. No file may change.

        **Validates: Requirements 3.1, 3.2**
        """
        seed = SEED + 6
        rng = random.Random(seed)
        seen = set()
        for iteration in range(ITERATIONS):
            profile = rng.choice(("greedy", "sampled"))
            count = rng.randint(2, 5)
            texts = plant_texts(rng, count)
            context = f"seed={seed} iteration={iteration} profile={profile} repeats={count} texts {layout(texts)}"
            with tempfile.TemporaryDirectory() as temp:
                roots = collect_chain(Path(temp), profile, texts)
                self.assert_planted(roots, texts, context)
                calls = [[(count, roots[count])], draw_selection(rng, roots)]
                checked = [[review_pilot.check_collection(path) for _, path in entries] for entries in calls]
                before = support.tree_hash(temp)
                for entries, results in zip(calls, checked):
                    supplied = [repeat for repeat, _ in entries]
                    call = f"{context} supplied=" + ",".join(
                        f"r{repeat}" + (" via .." if ".." in path.parts else "") for repeat, path in entries)
                    reachable = range(1, max(supplied) + 1)
                    expected = identical_pairs(texts, reachable)
                    try:
                        found = review_pilot.find_identical(results)
                    except Exception as error:
                        self.fail(f"find_identical raised {error!r} ({call})")
                    self.assertEqual(len(found), len(set(found)), f"Repeated tuples ({call})")
                    self.assertEqual(found, expected, f"Identical pairs differ ({call})")
                    seen.update(self.situations(texts, supplied, reachable, expected))
                self.assertEqual(support.tree_hash(temp), before, f"find_identical changed a file ({context})")
        missing = [name for name in self.COVERAGE if name not in seen]
        self.assertEqual(missing, [], f"seed={seed}: no generated input produced {missing}")

    def assert_planted(self, roots, texts, context):
        """Fixture check: each output file holds its planted text in the bytes the collector writes."""
        for repeat, root in roots.items():
            for case in support.CASES:
                mapping = json.loads((root / case / "private-run.json").read_text(encoding="utf-8"))["mapping"]
                for label, arm in mapping.items():
                    self.assertEqual((root / case / f"output-{label}.txt").read_bytes(),
                                     texts[repeat][(case, arm)].replace("\n", os.linesep).encode("utf-8"),
                                     f"Planted text missing from repeat {repeat} {case}/{arm} ({context})")

    def situations(self, texts, supplied, reachable, expected):
        """Return the COVERAGE names that one find_identical call exercised."""
        slots_by_text = {}
        for repeat in reachable:
            for slot in SLOTS:
                slots_by_text.setdefault(texts[repeat][slot], set()).add(slot)
        hits = {
            "identical pair": bool(expected),
            "identical pair across a skipped repeat": any(later - earlier > 1 for *_, later, earlier in expected),
            "near-duplicate in one case and arm": any(loosely_equal(text, other)
                                                      for *_, text, other in slot_pairs(texts, reachable)),
            "equal text in another case or arm": any(len(slots) > 1 for slots in slots_by_text.values()),
            "call without identical pairs": not expected,
            "identical pair beyond the supplied repeats": len(identical_pairs(texts, sorted(texts))) > len(expected),
            "collection supplied twice": len(supplied) > len(set(supplied)),
        }
        return {name for name, hit in hits.items() if hit}


# Batch layout from the design (review_pilot.build_batch).
BATCH_ALPHABET = "CDFGHJKMNPQRTVWXY34679"
BATCH_ROOT_ENTRIES = ["Batch review.md", "private-batch-key.csv", "rater-packet"]


class NarrowRandom(random.Random):
    """A seeded random.Random whose choice() returns one of the first three items.

    build_batch draws each output ID with four choice() calls and redraws an ID that is
    already taken, so IDs drawn from three letters collide often. The 81 possible IDs
    exceed the 36 outputs of a four-repeat batch. `draws` counts the choice() calls; more
    than four per output means an ID was redrawn.
    """

    def __init__(self, seed):
        super().__init__(seed)
        self.draws = 0

    def choice(self, seq):
        self.draws += 1
        return seq[self.randrange(min(3, len(seq)))]


def collect_named_chains(directory, rng):
    """Collect a sampled chain of repeats 1 to 4 and a greedy chain of repeats 1 to 3.

    Each repeat follows the one before. Directory names carry a random token, so a packet
    file that contains one names a collection. Greedy repeat 1 is the legacy fixture, and
    the fake API gives greedy repeats 2 and 3 the same text at temperature 0 and seed 42.
    Returns {profile: {repeat: path}}.
    """
    chains = {}
    for profile, count in (("sampled", 4), ("greedy", 3)):
        token = f"{rng.getrandbits(32):08x}"
        chain, prior = {}, None
        for repeat in range(1, count + 1):
            root = directory / f"{profile}-{token}-repeat-{repeat}"
            if profile == "greedy" and repeat == 1:
                prior = support.build_legacy_collection(root)
            else:
                prior = collect_quietly(root, profile=profile, repeat=repeat, follows=prior)
            chain[repeat] = prior
        chains[profile] = chain
    return chains


def output_bytes(root):
    """Return {(case, arm): bytes} for the outputs of one collection, found through its manifests."""
    found = {}
    for case in support.CASES:
        mapping = json.loads((root / case / "private-run.json").read_text(encoding="utf-8"))["mapping"]
        for label, arm in mapping.items():
            found[(case, arm)] = (root / case / f"output-{label}.txt").read_bytes()
    return found


def path_spellings(path):
    """Forms in which a file could name `path`: as given or resolved, with either separator, or by name."""
    path = Path(path)
    return {str(path), path.as_posix(), str(path.resolve()), path.resolve().as_posix(), path.name}


class BatchBlindingProperty(unittest.TestCase):
    # Situations the generated inputs must produce at least once for the property to be tested.
    COVERAGE = ("sampled batch", "identical outputs in one batch", "legacy collection in batch",
                "batch without repeat 1", "batch skipping a repeat", "whole chain in batch",
                "colliding ID redrawn")

    def test_batch_packets_are_blind(self):
        """Feature: pilot-repeat-collection, Property 7: Batch packets are blind.

        A sampled chain of four repeats and a greedy chain of three (the legacy fixture,
        then two collector repeats with the same text) are collected once under directory
        names that occur nowhere else. Each iteration builds a fresh batch from a random
        non-empty subset of one chain in random order, with a seeded `random.Random` as
        `rng`. Greedy batches pass `allow_identical=True`. Some iterations draw IDs from
        three letters, so drawn IDs collide and must be redrawn.

        The batch root must hold only `rater-packet/`, the batch key and the batch review.
        The packet must hold no `private-` file, only the shared files and, per case,
        `01-discover.md`, `ratings.csv` and one `output-{ID}.txt` per output the key lists.
        Each ID is four characters of the batch alphabet, unique in the batch, never A, B
        or C. Below the `workflow.FIELDS` header, each `ratings.csv` row holds an ID of that
        case, R1 or R2 and blank cells, one row per ID and rater. Case packets, outputs and
        shared files are verbatim copies of the case packet, the collected output and the
        single-mode files. No packet file contains a collection path or directory name.

        **Validates: Requirements 6.1, 6.2, 6.3, 6.5**
        """
        seed = SEED + 7
        rng = random.Random(seed)
        seen = set()
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            chains = collect_named_chains(temp / "collections", rng)
            sources = {profile: {repeat: output_bytes(root) for repeat, root in chain.items()}
                       for profile, chain in chains.items()}
            roots = [temp] + [root for chain in chains.values() for root in chain.values()]
            forbidden = sorted({form.casefold() for root in roots for form in path_spellings(root)})
            reference = support.build_legacy_collection(temp / "single-mode-reference")
            review_pilot.review(reference)
            shared = {name: (reference / "rater-packet" / name).read_bytes() for name in SHARED_PACKET_FILES}
            for iteration in range(ITERATIONS):
                profile = rng.choice(("greedy", "sampled"))
                chain = chains[profile]
                supplied = rng.sample(sorted(chain), rng.randint(1, len(chain)))
                rng_seed = rng.getrandbits(32)
                narrow = rng.random() < 0.3
                batch_rng = NarrowRandom(rng_seed) if narrow else random.Random(rng_seed)
                context = (f"seed={seed} iteration={iteration} profile={profile} supplied={supplied} "
                           f"rng={type(batch_rng).__name__}({rng_seed})")
                batch = temp / "batches" / f"batch-{iteration}"
                try:
                    review_pilot.build_batch([chain[repeat] for repeat in supplied], batch,
                                             allow_identical=profile == "greedy", rng=batch_rng)
                except Exception as error:
                    self.fail(f"build_batch raised {error!r} ({context})")
                self.assert_blind(batch, sorted(supplied), sources[profile], shared, forbidden, context)
                texts = [sources[profile][repeat][slot] for repeat in supplied for slot in SLOTS]
                hits = {
                    "sampled batch": profile == "sampled",
                    "identical outputs in one batch": len(set(texts)) < len(texts),
                    "legacy collection in batch": profile == "greedy" and 1 in supplied,
                    "batch without repeat 1": 1 not in supplied,
                    "batch skipping a repeat": max(supplied) - min(supplied) >= len(supplied),
                    "whole chain in batch": len(supplied) == len(chain),
                    "colliding ID redrawn": narrow and batch_rng.draws > 4 * len(texts),
                }
                seen.update(name for name, hit in hits.items() if hit)
        missing = [name for name in self.COVERAGE if name not in seen]
        self.assertEqual(missing, [], f"seed={seed}: no generated input produced {missing}")

    def assert_blind(self, batch, repeats, sources, shared, forbidden, context):
        """Check one batch of `repeats` from a chain whose outputs are `sources` ({repeat: output_bytes})."""
        self.assertEqual(sorted(path.name for path in batch.iterdir()), BATCH_ROOT_ENTRIES,
                         f"The batch key and review must sit beside rater-packet/ ({context})")
        with (batch / "private-batch-key.csv").open(newline="", encoding="utf-8") as stream:
            key = list(csv.DictReader(stream))
        ids = [row["output_id"] for row in key]
        self.assertEqual(len(ids), len(set(ids)), f"Output IDs repeat within the batch ({context})")
        self.assertEqual(sorted((int(row["repeat"]), row["case"], row["arm"]) for row in key),
                         [(repeat, case, arm) for repeat in repeats for case, arm in SLOTS],
                         f"The key does not list each batched output once ({context})")
        for output_id in ids:
            self.assertTrue(len(output_id) == 4 and set(output_id) <= set(BATCH_ALPHABET)
                            and output_id not in ("A", "B", "C"),
                            f"Output ID {output_id!r} is not four characters of the batch alphabet ({context})")
        packet = batch / "rater-packet"
        names = sorted(path.relative_to(packet).as_posix() for path in packet.rglob("*"))
        self.assertEqual([name for name in names if name.rsplit("/", 1)[-1].startswith("private-")], [],
                         f"Private files in the rater packet ({context})")
        self.assertEqual(names, sorted([*support.CASES, *SHARED_PACKET_FILES]
                                       + [f"{case}/{name}" for case in support.CASES
                                          for name in ("01-discover.md", "ratings.csv")]
                                       + [f"{row['case']}/output-{row['output_id']}.txt" for row in key]),
                         f"Packet names other than case names, fixed names and output IDs ({context})")
        for case in support.CASES:
            case_ids = {row["output_id"] for row in key if row["case"] == case}
            with (packet / case / "ratings.csv").open(newline="", encoding="utf-8") as stream:
                header, *rows = csv.reader(stream)
            self.assertEqual(header, list(FIELDS), f"{case}/ratings.csv header ({context})")
            for row in rows:
                self.assertTrue(len(row) == len(FIELDS) and row[0] in case_ids and row[1] in ("R1", "R2")
                                and not any(row[2:]), f"{case}/ratings.csv row {row} ({context})")
            self.assertEqual(sorted(row[:2] for row in rows),
                             sorted([output_id, rater] for output_id in case_ids for rater in ("R1", "R2")),
                             f"{case}/ratings.csv does not list each output once per rater ({context})")
            self.assertEqual((packet / case / "01-discover.md").read_text(encoding="utf-8"),
                             support.packet_text(case).rstrip() + "\n",
                             f"{case}/01-discover.md is not the case packet ({context})")
        for row in key:
            self.assertEqual((packet / row["case"] / f"output-{row['output_id']}.txt").read_bytes(),
                             sources[int(row["repeat"])][(row["case"], row["arm"])],
                             f"{row['case']}/output-{row['output_id']}.txt is not a verbatim copy ({context})")
        for name, content in shared.items():
            self.assertEqual((packet / name).read_bytes(), content, f"{name} differs from single mode ({context})")
        for path in packet.rglob("*"):
            if path.is_file():
                text = path.read_text(encoding="utf-8").casefold()
                self.assertEqual([form for form in forbidden if form in text], [],
                                 f"{path.relative_to(packet).as_posix()} names a collection ({context})")


# build_batch names each refused pair as "{case}/{condition} in repeat {later} matches repeat {earlier}".
REFUSED_PAIR = re.compile(r"([a-z-]+)/([a-z-]+) in repeat (\d+) matches repeat (\d+)")


def refused_pairs(message):
    """Return the sorted (case, arm, later, earlier) tuples that a refusal message names."""
    return sorted((case, arm, int(later), int(earlier))
                  for case, arm, later, earlier in REFUSED_PAIR.findall(message))


def snapshot(directory):
    """Return every path under `directory`, with the SHA-256 of each file.

    Unlike `support.tree_hash` this also lists directories, so an empty directory left
    behind by a refused batch counts as a change.
    """
    directory = Path(directory)
    return sorted((path.relative_to(directory).as_posix(), support.sha256(path) if path.is_file() else None)
                  for path in directory.rglob("*"))


def run_review_main(argv):
    """Run `review_pilot.main(argv)` and return (exit status, stderr); the status is 0 when main returns."""
    stderr = io.StringIO()
    code = 0
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
        try:
            review_pilot.main([str(arg) for arg in argv])
        except SystemExit as error:
            code = 0 if error.code is None else error.code
    return code, stderr.getvalue()


def read_key(batch):
    """Return the rows of a batch's private-batch-key.csv."""
    with (batch / "private-batch-key.csv").open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def sheet_rows(batch, case):
    """Return [output_id, rater] for each row below the header of one case's ratings.csv, in file order."""
    with (batch / "rater-packet" / case / "ratings.csv").open(newline="", encoding="utf-8") as stream:
        return [row[:2] for row in list(csv.reader(stream))[1:]]


def identical_column(batch):
    """Return {(repeat, case, condition): last cell} for the output rows of a batch's review table."""
    cells = {}
    for line in (batch / "Batch review.md").read_text(encoding="utf-8").splitlines():
        row = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(row) == 8 and row[0].isdigit():
            cells[(int(row[0]), row[1], row[2])] = row[-1]
    return cells


def expected_identical_column(repeats, pairs):
    """Return the identical column for a batch of `repeats` whose outputs match earlier repeats as `pairs` says."""
    matches = {}
    for case, arm, later, earlier in pairs:
        matches.setdefault((later, case, arm), []).append(earlier)
    return {(repeat, case, arm): ", ".join(map(str, sorted(matches.get((repeat, case, arm), [])))) or "none"
            for repeat in repeats for case, arm in SLOTS}


class RecordingRandom(random.Random):
    """A seeded random.Random that records a copy of each list it shuffles, before and after."""

    def __init__(self, seed):
        super().__init__(seed)
        self.shuffles = []

    def shuffle(self, x, *args, **kwargs):
        before = list(x)
        super().shuffle(x, *args, **kwargs)
        self.shuffles.append((before, list(x)))


def held_id(item, ids):
    """Return the one output ID from `ids` that a shuffled item is or holds as a value, else None.

    build_batch shuffles one item per output. The item may be the ID itself or a record
    with the ID among its values, so no field name is assumed.
    """
    if isinstance(item, dict):
        values = item.values()
    elif isinstance(item, (list, tuple)):
        values = item
    else:
        values = (item,)
    found = [value for value in values if isinstance(value, str) and value in ids]
    return found[0] if len(found) == 1 else None


class BatchEdgeCaseTest(unittest.TestCase):
    def refused_command(self, argv):
        """Run the reviewer command line, assert exit status 1 with one error line, and return stderr."""
        code, stderr = run_review_main(argv)
        self.assertEqual(code, 1, stderr)
        self.assertRegex(stderr, r"\APilot review error: [^\n]+\n\Z")
        return stderr

    def assert_written(self, batch, repeats, pairs):
        """Assert that `batch` keys every output of `repeats` and that its review lists exactly `pairs`."""
        self.assertEqual(sorted(path.name for path in batch.iterdir()), BATCH_ROOT_ENTRIES)
        self.assertEqual(sorted((int(row["repeat"]), row["case"], row["arm"]) for row in read_key(batch)),
                         sorted((repeat, case, arm) for repeat in repeats for case, arm in SLOTS))
        self.assertEqual(identical_column(batch), expected_identical_column(repeats, pairs))

    def test_identical_outputs_are_refused_unless_allowed(self):
        """A batch with an output byte-identical to an earlier repeat is written only with allow_identical.

        A sampled chain of three repeats replies with planted texts: pricing/structured is
        the same in repeats 1 and 2, feature/baseline in repeats 1 and 3, and
        segmentation/evidence-only in repeats 2 and 3. All other outputs are unique. A
        batched output is at issue when it matches any earlier repeat, batched or not. A
        match whose later repeat is outside the batch puts no batched output at issue, so
        batches (3,) and (1, 3) do not name the pricing/structured pair. Without the flag
        the refusal names every pair at issue and no other, and nothing is written. With
        the flag the batch keys every output and its review lists the same pairs.

        Requirement 3.3.
        """
        planted = {("pricing", "structured"): (1, 2), ("feature", "baseline"): (1, 3),
                   ("segmentation", "evidence-only"): (2, 3)}
        texts = {repeat: {slot: f"Unique response for {slot[0]}/{slot[1]} in repeat {repeat}." for slot in SLOTS}
                 for repeat in (1, 2, 3)}
        for (case, arm), repeats in planted.items():
            for repeat in repeats:
                texts[repeat][(case, arm)] = f"Shared response for {case}/{arm}.\nE2 is cited."
        third = [("feature", "baseline", 3, 1), ("segmentation", "evidence-only", 3, 2)]
        batches = {(1,): [], (1, 2): [("pricing", "structured", 2, 1)], (3,): third, (1, 3): third,
                   (1, 2, 3): sorted(third + [("pricing", "structured", 2, 1)])}
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            roots = collect_chain(temp / "collections", "sampled", texts)
            for repeats, pairs in batches.items():
                with self.subTest(batch=repeats):
                    collections = [roots[repeat] for repeat in repeats]
                    batch = temp / "batches" / "-".join(f"r{repeat}" for repeat in repeats)
                    if pairs:
                        before = snapshot(temp)
                        with self.assertRaises(ValueError) as refused:
                            review_pilot.build_batch(collections, batch, rng=random.Random(SEED))
                        message = str(refused.exception)
                        self.assertEqual(refused_pairs(message), pairs, message)
                        self.assertFalse(os.path.lexists(batch), "The refused batch directory was created")
                        self.assertEqual(snapshot(temp), before, "The refused batch wrote or changed a file")
                    # Batch (1,) has no pair at issue, so it is written without the flag.
                    written = review_pilot.build_batch(collections, batch, allow_identical=bool(pairs),
                                                       rng=random.Random(SEED))
                    self.assertEqual(written, batch)
                    self.assert_written(batch, repeats, pairs)

    def test_command_line_needs_allow_identical_for_identical_outputs(self):
        """Greedy repeat 2 reproduces the legacy repeat 1, so `--batch` exits 1 until `--allow-identical` is added.

        Like the runtime at temperature 0, the fake API returns the repeat-1 text for every
        case and condition. Without the flag the command exits 1 with one line that names
        all nine pairs, and writes nothing. `--allow-identical` without `--batch`, and two
        collections without `--batch`, are usage errors: exit status 2 and nothing written.
        With both options the batch is written and its review flags every repeat-2 output.

        Requirement 3.3.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            first = support.build_legacy_collection(temp / "greedy-r1")
            second = collect_quietly(temp / "greedy-r2", repeat=2, follows=first)
            batch = temp / "batch"
            pairs = sorted((case, arm, 2, 1) for case, arm in SLOTS)
            before = snapshot(temp)
            stderr = self.refused_command([first, second, "--batch", batch])
            self.assertEqual(refused_pairs(stderr), pairs, stderr)
            self.assertEqual(snapshot(temp), before, "The refused command wrote or changed a file")
            for argv in ([second, "--allow-identical"], [first, second]):
                with self.subTest(argv=" ".join(arg.name if isinstance(arg, Path) else arg for arg in argv)):
                    code, stderr = run_review_main(argv)
                    self.assertEqual(code, 2, stderr)
                    self.assertEqual(snapshot(temp), before, "A usage error wrote or changed a file")
            code, stderr = run_review_main([first, second, "--batch", batch, "--allow-identical"])
            self.assertEqual(code, 0, stderr)
            self.assert_written(batch, (1, 2), pairs)

    def test_existing_batch_destination_is_refused_before_writing(self):
        """A batch path that already exists is refused before anything is written.

        The destinations are an earlier batch of the same collections, an empty directory
        and a file. build_batch raises ValueError naming the path, and the command line
        exits 1 with one line naming it. The destination and the collections stay byte for
        byte as they were, and nothing new appears.

        Requirement 6.6.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            first = collect_quietly(temp / "collections" / "sampled-r1", profile="sampled")
            second = collect_quietly(temp / "collections" / "sampled-r2", profile="sampled",
                                     repeat=2, follows=first)
            collections = [first, second]
            earlier = review_pilot.build_batch(collections, temp / "earlier-batch", rng=random.Random(SEED))
            self.assertEqual(sorted(path.name for path in earlier.iterdir()), BATCH_ROOT_ENTRIES)
            empty = temp / "empty-directory"
            empty.mkdir()
            occupied = temp / "existing-file"
            occupied.write_text("Not a batch.\n", encoding="utf-8")
            for destination in (earlier, empty, occupied):
                with self.subTest(destination=destination.name):
                    before = snapshot(temp)
                    with self.assertRaisesRegex(ValueError, "already exists") as refused:
                        review_pilot.build_batch(collections, destination, rng=random.Random(SEED))
                    self.assertIn(str(destination), str(refused.exception))
                    self.assertEqual(snapshot(temp), before, "build_batch wrote or changed a file")
                    stderr = self.refused_command([*collections, "--batch", destination])
                    self.assertIn(str(destination), stderr)
                    self.assertEqual(snapshot(temp), before, "The command wrote or changed a file")

    def recorded_order(self, rng, ids):
        """Return the (before, after) ID lists of the last shuffle `rng` made of exactly the outputs `ids`."""
        found = None
        for before, after in rng.shuffles:
            order = [held_id(item, ids) for item in after]
            if None not in order and sorted(order) == sorted(ids):
                found = [held_id(item, ids) for item in before], order
        self.assertIsNotNone(found, f"No shuffle of the outputs {sorted(ids)} was drawn from the injected rng")
        return found

    def test_score_sheets_follow_the_injected_shuffle(self):
        """Each ratings.csv lists the R1 rows and then the R2 rows in the order the injected rng shuffled.

        A recording random.Random supplies the expected order, so the test does not rebuild
        the calls build_batch makes. The same seed gives a byte-identical batch, also with
        the collections listed in reverse. Without `rng`, build_batch draws from the
        operating system random source.

        Requirement 6.4.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            collections, prior = [], None
            for repeat in (1, 2, 3):
                prior = collect_quietly(temp / "collections" / f"sampled-r{repeat}", profile="sampled",
                                        repeat=repeat, follows=prior)
                collections.append(prior)
            rng = RecordingRandom(SEED)
            batch = review_pilot.build_batch(collections, temp / "batch", rng=rng)
            key = read_key(batch)
            reordered = []
            for case in support.CASES:
                with self.subTest(case=case):
                    ids = {row["output_id"] for row in key if row["case"] == case}
                    before, order = self.recorded_order(rng, ids)
                    reordered.append(before != order)
                    self.assertEqual(sheet_rows(batch, case),
                                     [[output_id, "R1"] for output_id in order]
                                     + [[output_id, "R2"] for output_id in order])
            self.assertTrue(any(reordered), f"Seed {SEED} left every case in its unshuffled order, so rows "
                                            "written before the shuffle would pass")
            again = review_pilot.build_batch(collections[::-1], temp / "batch-again", rng=RecordingRandom(SEED))
            self.assertEqual(support.tree_hash(again), support.tree_hash(batch), "The same seed gave another batch")
            default = inspect.signature(review_pilot.build_batch).parameters["rng"].default
            self.assertIsInstance(default, random.SystemRandom)


if __name__ == "__main__":
    unittest.main()
