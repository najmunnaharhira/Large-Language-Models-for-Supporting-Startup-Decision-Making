"""Reviewer tests for the pilot repeat collection."""

import contextlib
import io
import json
import os
import random
import tempfile
import unicodedata
import unittest
from pathlib import Path

import collect_pilot
import pilot_test_support as support
import review_pilot
from workflow import render_prompt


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


if __name__ == "__main__":
    unittest.main()
