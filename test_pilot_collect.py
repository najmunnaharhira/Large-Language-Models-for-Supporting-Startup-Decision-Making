"""Collector tests for the pilot repeat collection (Properties 1 to 5 and example tests)."""

import contextlib
from datetime import datetime, timedelta, timezone
import io
import json
import random
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import collect_pilot
import pilot_test_support
import workflow


SEED = 20261221
ITERATIONS = 120
LABELS = {"A", "B", "C"}
ARMS = {"baseline", "evidence-only", "structured"}
PACKETS = tuple(
    (workflow.ROOT / f"research-pack/pilot-{case}-v2.md").read_text(encoding="utf-8")
    for case in ("feature", "pricing", "segmentation")
)


def synthetic_packet(rng):
    """Return a short random case packet with a decision line and evidence IDs."""
    words = ("pricing", "churn", "pilot", "segment", "budget", "founder", "trial", "launch", "cohort")
    lines = [f"# Synthetic case {rng.randrange(10_000)}", "",
             "Decision: " + " ".join(rng.choice(words) for _ in range(rng.randint(3, 10))) + "?"]
    for index in range(1, rng.randint(1, 8) + 1):
        lines.append(f"E{index}: " + " ".join(rng.choice(words) for _ in range(rng.randint(2, 15))) + ".")
    return "\n".join(lines) + "\n" * rng.randint(0, 3)


class LabelPermutationProperty(unittest.TestCase):
    def test_evidence_only_mapping_is_a_permutation(self):
        """Feature: pilot-repeat-collection, Property 1: Label assignment is a permutation.

        **Validates: Requirements 4.3**
        """
        rng = random.Random(SEED)
        for iteration in range(ITERATIONS):
            packet = rng.choice(PACKETS) if rng.random() < 0.5 else synthetic_packet(rng)
            context = f"seed={SEED} iteration={iteration}"
            with tempfile.TemporaryDirectory() as temp:
                run = Path(temp) / "run"
                workflow.prepare(run, packet, evidence_only=True)
                mapping = json.loads((run / "private-run.json").read_text(encoding="utf-8"))["mapping"]
            self.assertEqual(set(mapping), LABELS, f"Label keys differ ({context}): {mapping}")
            self.assertEqual(set(mapping.values()), ARMS, f"Arm values differ ({context}): {mapping}")
            self.assertEqual(len(mapping), 3, f"Mapping is not one-to-one ({context}): {mapping}")


def expected_options(profile, repeat):
    """Profile options with the seed rule applied independently of the collector."""
    seed = 42 + repeat - 1 if profile == "sampled" else 42
    return dict(collect_pilot.PROFILES[profile], seed=seed)


def write_prior(root, profile, repeat):
    """Write a minimal valid collection for `repeat` of `profile` and return its path."""
    settings = expected_options(profile, repeat)
    extra = {"repeat": repeat, "decoding_profile": profile, "repeat_seed": settings["seed"]}
    for case in pilot_test_support.CASES:
        pilot_test_support.write_case(root / case, case, pilot_test_support.LEGACY_MAPPING[case],
                                      settings=settings, extra=extra)
    pilot_test_support.save(root / collect_pilot.STATUS_FILE,
                            {"status": "complete", "repeat": repeat, "decoding_profile": profile})
    return root


def quiet_collect(root, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return collect_pilot.collect(root, **kwargs)


class FrozenProfileOptionsProperty(unittest.TestCase):
    PROFILES = ("greedy", "sampled")

    def test_planned_options_replace_only_the_seed(self):
        """Feature: pilot-repeat-collection, Property 2: Profile options are frozen except the repeat seed.

        Planned options for random (profile, repeat in 1..50).

        **Validates: Requirements 2.1, 2.2, 2.3, 2.5**
        """
        rng = random.Random(SEED)
        for iteration in range(ITERATIONS):
            profile = rng.choice(self.PROFILES)
            repeat = rng.randint(1, 50)
            context = f"seed={SEED} iteration={iteration} profile={profile} repeat={repeat}"
            expected = expected_options(profile, repeat)
            seed, source = collect_pilot.repeat_seed(profile, repeat)
            self.assertEqual(seed, expected["seed"], f"Repeat seed differs ({context})")
            self.assertEqual(source, "derived" if profile == "sampled" else "profile", context)
            with tempfile.TemporaryDirectory() as temp:
                temp = Path(temp)
                follows = write_prior(temp / "prior", profile, repeat - 1) if repeat > 1 else None
                api = pilot_test_support.FakeOllama()
                plan = collect_pilot.plan_collection(temp / "run", repeat=repeat, profile=profile,
                                                     follows=follows, api=api)
                self.assertFalse((temp / "run").exists(), f"Plan created the run directory ({context})")
            self.assertEqual(plan.options, expected, f"Planned options differ ({context})")
            self.assertEqual(plan.seed_source, source, context)
            self.assertEqual(api.chat_calls(), [], f"Plan sent a chat request ({context})")

    def test_sampled_seeds_distinct_and_other_settings_equal_across_repeats(self):
        """Feature: pilot-repeat-collection, Property 2: Profile options are frozen except the repeat seed.

        Across repeats 1..50 of each profile.

        **Validates: Requirements 2.1, 2.2, 2.3**
        """
        for profile in self.PROFILES:
            seeds = [collect_pilot.repeat_seed(profile, r)[0] for r in range(1, 51)]
            if profile == "sampled":
                self.assertEqual(len(set(seeds)), 50, f"Sampled seeds repeat: {seeds}")
            else:
                self.assertEqual(set(seeds), {42}, f"Greedy seeds vary: {seeds}")
            for repeat in range(1, 51):
                options = expected_options(profile, repeat)
                self.assertEqual({k: v for k, v in options.items() if k != "seed"},
                                 {k: v for k, v in collect_pilot.PROFILES[profile].items() if k != "seed"},
                                 f"profile={profile} repeat={repeat}")

    def assert_collection(self, run, api, profile, repeat, context):
        expected = expected_options(profile, repeat)
        payloads = api.chat_calls()
        self.assertEqual(len(payloads), 9, f"Expected nine chat requests ({context})")
        for payload in payloads:
            self.assertEqual(payload["options"], expected, f"Request options differ ({context})")
            self.assertEqual(payload["model"], collect_pilot.MODEL, context)
        for case in pilot_test_support.CASES:
            manifest = json.loads((run / case / "private-run.json").read_text(encoding="utf-8"))
            case_context = f"{context} case={case}"
            self.assertEqual(manifest["settings"], expected, f"Manifest settings differ ({case_context})")
            self.assertEqual(manifest["repeat_seed"], expected["seed"], case_context)
            self.assertEqual(manifest["model"], collect_pilot.MODEL, case_context)
            self.assertEqual(manifest["model_digest"], collect_pilot.DIGEST, case_context)
            for attempt in (run / case).glob("private-*-attempt-*.json"):
                record = json.loads(attempt.read_text(encoding="utf-8"))
                self.assertEqual(record["request"]["options"], expected,
                                 f"Recorded request options differ ({case_context} file={attempt.name})")
        return {case: json.loads((run / case / "private-run.json").read_text(encoding="utf-8"))
                for case in pilot_test_support.CASES}

    def test_full_collections_use_frozen_options(self):
        """Feature: pilot-repeat-collection, Property 2: Profile options are frozen except the repeat seed.

        Full `collect` chains of repeats 1..3 per profile, plus collections at random
        repeats up to 50 that follow a minimal prior fixture.

        **Validates: Requirements 2.1, 2.2, 2.3, 2.5**
        """
        rng = random.Random(SEED + 2)
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            for profile in self.PROFILES:
                manifests, follows = [], None
                for repeat in (1, 2, 3):
                    context = f"seed={SEED + 2} chain profile={profile} repeat={repeat}"
                    run = temp / f"{profile}-r{repeat}"
                    api = pilot_test_support.FakeOllama(root=run)
                    quiet_collect(run, repeat=repeat, profile=profile, follows=follows, api=api)
                    manifests.append(self.assert_collection(run, api, profile, repeat, context))
                    follows = run
                for case in pilot_test_support.CASES:
                    seeds = [m[case]["settings"]["seed"] for m in manifests]
                    if profile == "sampled":
                        self.assertEqual(len(set(seeds)), 3, f"profile={profile} case={case} seeds={seeds}")
                    for field in ("model", "model_digest"):
                        self.assertEqual(len({m[case][field] for m in manifests}), 1,
                                         f"{field} varies (profile={profile} case={case})")
                    for key in ("num_ctx", "num_predict"):
                        self.assertEqual(len({m[case]["settings"][key] for m in manifests}), 1,
                                         f"{key} varies (profile={profile} case={case})")
            for iteration in range(6):
                profile = self.PROFILES[iteration % 2]
                repeat = rng.randint(2, 50)
                context = f"seed={SEED + 2} iteration={iteration} profile={profile} repeat={repeat}"
                prior = write_prior(temp / f"prior-{iteration}", profile, repeat - 1)
                run = temp / f"run-{iteration}"
                api = pilot_test_support.FakeOllama(root=run)
                quiet_collect(run, repeat=repeat, profile=profile, follows=prior, api=api)
                self.assert_collection(run, api, profile, repeat, context)


def edit_manifests(collection, change, cases=pilot_test_support.CASES):
    """Apply `change(manifest)` to the private-run.json of each named case."""
    for case in cases:
        path = collection / case / "private-run.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        change(manifest)
        pilot_test_support.save(path, manifest)


class PreflightRejectionProperty(unittest.TestCase):
    PROFILES = ("greedy", "sampled")
    MUTATIONS = ("missing_follows", "wrong_repeat", "digest", "profile",
                 "missing_case", "extra_case", "prompt_hash")

    def build_invalid(self, rng, temp, mutation):
        """Return (repeat, profile, follows, detail) for an input the preflight must reject."""
        profile = rng.choice(self.PROFILES)
        repeat = rng.randint(2, 50)
        if mutation == "missing_follows":
            return repeat, profile, None, ""
        prior = temp / "prior"
        if mutation == "wrong_repeat":
            repeat = rng.randint(1, 50)
            prior_repeat = rng.choice([r for r in range(1, 51) if r != repeat - 1])
            write_prior(prior, profile, prior_repeat)
            return repeat, profile, prior, f"prior_repeat={prior_repeat}"
        write_prior(prior, profile, repeat - 1)
        if mutation == "digest":
            digest = "%064x" % rng.getrandbits(256)
            edit_manifests(prior, lambda m: m.update(model_digest=digest))
            detail = f"digest={digest[:12]}"
        elif mutation == "profile":
            other = next(p for p in self.PROFILES if p != profile)
            edit_manifests(prior, lambda m: m.update(decoding_profile=other))
            detail = f"prior_profile={other}"
        elif mutation == "missing_case":
            case = rng.choice(pilot_test_support.CASES)
            for path in sorted((prior / case).rglob("*"), reverse=True):
                path.unlink() if path.is_file() else path.rmdir()
            (prior / case).rmdir()
            detail = f"removed={case}"
        elif mutation == "extra_case":
            source = rng.choice(pilot_test_support.CASES)
            target = prior / f"extra-{rng.randrange(1000)}"
            target.mkdir()
            for path in (prior / source).iterdir():
                (target / path.name).write_bytes(path.read_bytes())
            detail = f"extra={target.name}"
        else:
            case = rng.choice(pilot_test_support.CASES)
            name = f"03-{rng.choice(sorted(ARMS))}.txt"
            value = "%064x" % rng.getrandbits(256)
            edit_manifests(prior, lambda m: m["prompt_sha256"].update({name: value}), cases=(case,))
            detail = f"prompt={case}/{name}"
        return repeat, profile, prior, detail

    def test_rejected_preflight_creates_nothing(self):
        """Feature: pilot-repeat-collection, Property 3: Preflight rejection creates nothing.

        Random invalid (repeat, prior) pairs: missing follows, wrong prior repeat, or a
        prior whose digest, profile, case set or one prompt hash differs. Both
        `plan_collection` and `collect` must raise before creating the run directory,
        send no chat request and leave the prior collection unchanged.

        **Validates: Requirements 1.3, 1.4, 1.5, 1.7, 9.1**
        """
        rng = random.Random(SEED + 3)
        for iteration in range(ITERATIONS):
            mutation = rng.choice(self.MUTATIONS)
            with tempfile.TemporaryDirectory() as temp:
                temp = Path(temp)
                repeat, profile, follows, detail = self.build_invalid(rng, temp, mutation)
                context = (f"seed={SEED + 3} iteration={iteration} mutation={mutation} "
                           f"profile={profile} repeat={repeat} {detail}").rstrip()
                before = pilot_test_support.tree_hash(follows) if follows is not None else None
                run = temp / "run"
                for name, call in (("plan_collection", collect_pilot.plan_collection),
                                   ("collect", quiet_collect)):
                    api = pilot_test_support.FakeOllama(root=run)
                    with self.assertRaises(ValueError, msg=f"{name} accepted the input ({context})"):
                        call(run, repeat=repeat, profile=profile, follows=follows, api=api)
                    self.assertFalse(run.exists(), f"{name} created the run directory ({context})")
                    self.assertEqual(api.chat_calls(), [], f"{name} sent a chat request ({context})")
                    if follows is not None:
                        self.assertEqual(pilot_test_support.tree_hash(follows), before,
                                         f"{name} changed the prior collection ({context})")


class ArmFailureOllama(pilot_test_support.FakeOllama):
    """FakeOllama whose failures are keyed by `(case, arm, attempt)`.

    The started attempt's label is translated to its arm through the case manifest.
    """

    def chat(self, payload):
        case, label, attempt = self.current_attempt()
        manifest = json.loads((self.root / case / "private-run.json").read_text(encoding="utf-8"))
        outcome = self.failures.get((case, manifest["mapping"][label], attempt))
        if isinstance(outcome, BaseException):
            raise outcome
        if isinstance(outcome, dict):
            return outcome
        return pilot_test_support.fake_response(payload)


def random_failure(rng):
    """Return a raised error or an unusable chat response."""
    kind = rng.choice(("oserror", "valueerror", "not_done", "empty"))
    if kind == "oserror":
        return OSError("timed out")
    if kind == "valueerror":
        return ValueError("bad JSON")
    if kind == "not_done":
        return {"model": collect_pilot.MODEL, "done": False,
                "message": {"role": "assistant", "content": "Partial text"}}
    return {"model": collect_pilot.MODEL, "done": True, "done_reason": "stop",
            "message": {"role": "assistant", "content": rng.choice(("", "  ", "\n\t"))}}


class AttemptHistoryProperty(unittest.TestCase):
    PATTERNS = ("none", "first", "both")

    def test_attempts_and_status_match_failure_pattern(self):
        """Feature: pilot-repeat-collection, Property 4: Attempt history and status match the failure pattern

        Random failure patterns (none, first attempt fails, both attempts fail) for
        each of the nine case and arm pairs, with varied failure types.

        **Validates: Requirements 1.1, 9.2, 9.3, 9.5, 9.6**
        """
        rng = random.Random(SEED + 4)
        for iteration in range(ITERATIONS):
            patterns = {(case, arm): rng.choice(self.PATTERNS)
                        for case in pilot_test_support.CASES for arm in sorted(ARMS)}
            failures = {}
            for (case, arm), pattern in patterns.items():
                if pattern in ("first", "both"):
                    failures[(case, arm, 1)] = random_failure(rng)
                if pattern == "both":
                    failures[(case, arm, 2)] = random_failure(rng)
            failed_twice = sorted(f"{case}/{arm}" for (case, arm), p in patterns.items() if p == "both")
            context = f"seed={SEED + 4} iteration={iteration} failed_twice={failed_twice}"
            with tempfile.TemporaryDirectory() as temp:
                run = Path(temp) / "run"
                api = ArmFailureOllama(root=run, failures=failures)
                if failed_twice:
                    with self.assertRaises(RuntimeError, msg=f"collect did not raise ({context})"):
                        quiet_collect(run, api=api)
                else:
                    quiet_collect(run, api=api)
                self.assert_run(run, patterns, failed_twice, context)

    def assert_run(self, run, patterns, failed_twice, context):
        status = json.loads((run / collect_pilot.STATUS_FILE).read_text(encoding="utf-8"))
        self.assertEqual(status["status"], "incomplete" if failed_twice else "complete",
                         f"Status differs ({context})")
        self.assertEqual(sorted(status["missing"]), failed_twice, f"Missing list differs ({context})")
        for case in pilot_test_support.CASES:
            folder = run / case
            mapping = json.loads((folder / "private-run.json").read_text(encoding="utf-8"))["mapping"]
            for label, arm in mapping.items():
                pattern = patterns[(case, arm)]
                pair = f"{context} case={case} arm={arm} label={label} pattern={pattern}"
                records = sorted(folder.glob(f"private-{label}-attempt-*.json"))
                expected_count = 1 if pattern == "none" else 2
                self.assertEqual([p.name for p in records],
                                 [f"private-{label}-attempt-{n}.json" for n in range(1, expected_count + 1)],
                                 f"Attempt records differ ({pair})")
                records = [json.loads(p.read_text(encoding="utf-8")) for p in records]
                expected_status = {"none": ["completed"], "first": ["failed", "completed"],
                                   "both": ["failed", "failed"]}[pattern]
                self.assertEqual([r["status"] for r in records], expected_status,
                                 f"Attempt statuses differ ({pair})")
                for record in records:
                    if record["status"] == "failed":
                        self.assertTrue(record.get("error"), f"Failed record lacks an error ({pair})")
                if expected_count == 2:
                    self.assertEqual(records[1]["retry_of"], f"private-{label}-attempt-1.json", pair)
                output = (folder / f"output-{label}.txt").read_text(encoding="utf-8")
                if pattern == "both":
                    # `workflow.prepare` leaves a newline-only placeholder for every label.
                    self.assertEqual(output.strip(), "", f"Output written for a missing pair ({pair})")
                else:
                    expected = pilot_test_support.fake_response(records[-1]["request"])["message"]["content"]
                    self.assertEqual(records[-1]["response"]["message"]["content"], expected, pair)
                    self.assertEqual(output, expected, f"Output text differs ({pair})")


ISO_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)")
PROVENANCE_FIELDS = ("repeat", "decoding_profile", "repeat_seed", "seed_source", "settings", "model",
                     "model_digest", "runtime", "collection_started", "collection_finished")


def parse_utc(value):
    """Return the aware datetime for an ISO 8601 UTC timestamp, or None for any other value."""
    if not isinstance(value, str) or not ISO_UTC.fullmatch(value):
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.utcoffset() == timedelta(0) else None


class FakeClock:
    """Strictly increasing UTC clock for the collector's injectable `now` parameter."""

    def __init__(self, rng):
        self.rng = rng
        self.current = datetime(rng.randint(2026, 2030), rng.randint(1, 12), rng.randint(1, 28),
                                rng.randint(0, 23), rng.randint(0, 59), rng.randint(0, 59),
                                tzinfo=timezone.utc)

    def __call__(self):
        self.current += timedelta(seconds=self.rng.randint(0, 900), microseconds=self.rng.randint(1, 999_999))
        return self.current.isoformat()


def draw_seed(rng, repeat):
    """Return None to use the profile seed rule, or a manual seed that may equal a rule value."""
    if rng.random() < 2 / 3:
        return None
    return rng.choice((42, 42 + repeat - 1, rng.randint(0, 2**31 - 1)))


class ProvenanceProperty(unittest.TestCase):
    PROFILES = ("greedy", "sampled")

    def test_manifests_record_complete_provenance(self):
        """Feature: pilot-repeat-collection, Property 5: Provenance fields are complete.

        Successful collections for a random profile, repeat (1, 2, 3 or 4..50) and seed
        source (profile rule or a manual seed, sometimes equal to the rule value), with a
        random runtime version and either a fake strictly increasing UTC clock or the
        default clock. Repeats above 1 follow a prior in the same temporary directory: a
        minimal fixture, a collection made by the collector (its provenance is checked
        too) or, for greedy repeat 2, a legacy collection without repeat fields.

        **Validates: Requirements 2.5, 4.1, 4.2**
        """
        rng = random.Random(SEED + 5)
        for iteration in range(ITERATIONS):
            profile = rng.choice(self.PROFILES)
            repeat = rng.choice((1, 2, 3, rng.randint(4, 50)))
            kinds = ("legacy", "fixture", "collected") if (profile, repeat) == ("greedy", 2) else (
                "fixture", "collected")
            prior_kind = rng.choice(kinds) if repeat > 1 else "none"
            context = f"seed={SEED + 5} iteration={iteration} profile={profile} repeat={repeat} prior={prior_kind}"
            with tempfile.TemporaryDirectory() as temp:
                temp = Path(temp)
                prior = None
                if prior_kind == "legacy":
                    prior = pilot_test_support.build_legacy_collection(temp / "r1")
                elif prior_kind == "fixture":
                    prior = write_prior(temp / f"r{repeat - 1}", profile, repeat - 1)
                elif prior_kind == "collected":
                    earlier = write_prior(temp / f"r{repeat - 2}", profile, repeat - 2) if repeat > 2 else None
                    prior = self.collect_and_check(rng, temp, profile, repeat - 1, earlier, context)
                self.collect_and_check(rng, temp, profile, repeat, prior, context)

    def collect_and_check(self, rng, temp, profile, repeat, follows, context):
        """Collect `repeat` into `temp`, assert Property 5 for every case manifest and return the run."""
        manual = draw_seed(rng, repeat)
        runtime = {"version": f"0.{rng.randint(1, 30)}.{rng.randint(0, 20)}"}
        clock = FakeClock(random.Random(rng.getrandbits(64))) if rng.random() < 0.75 else None
        run = temp / f"r{repeat}"
        context = (f"{context} run={run.name} manual_seed={manual} "
                   f"clock={'fake' if clock else 'utc_now'} runtime={runtime['version']}")
        expected = expected_options(profile, repeat)
        if manual is not None:
            expected["seed"] = manual
        source = "manual" if manual is not None else "derived" if profile == "sampled" else "profile"
        prior_hashes = {case: pilot_test_support.sha256(follows / case / "private-run.json")
                        for case in pilot_test_support.CASES} if follows is not None else {}
        api = pilot_test_support.FakeOllama(version=runtime)
        before = datetime.now(timezone.utc)
        quiet_collect(run, repeat=repeat, profile=profile, follows=follows, seed=manual, api=api,
                      **({} if clock is None else {"now": clock}))
        after = datetime.now(timezone.utc)
        for case in pilot_test_support.CASES:
            case_context = f"{context} case={case}"
            manifest = json.loads((run / case / "private-run.json").read_text(encoding="utf-8"))
            self.assertEqual([field for field in PROVENANCE_FIELDS if field not in manifest], [],
                             f"Manifest lacks provenance fields ({case_context})")
            self.assertEqual(manifest["repeat"], repeat, f"Repeat differs ({case_context})")
            self.assertEqual(manifest["decoding_profile"], profile, f"Profile differs ({case_context})")
            self.assertEqual(manifest["repeat_seed"], expected["seed"], f"Repeat seed differs ({case_context})")
            self.assertEqual(manifest["seed_source"], source, f"Seed source differs ({case_context})")
            self.assertEqual(manifest["settings"], expected, f"Recorded option set differs ({case_context})")
            self.assertEqual(manifest["model"], collect_pilot.MODEL, f"Model differs ({case_context})")
            self.assertEqual(manifest["model_digest"], collect_pilot.DIGEST, f"Digest differs ({case_context})")
            self.assertEqual(manifest["runtime"], runtime, f"Runtime differs from the API report ({case_context})")
            started = parse_utc(manifest["collection_started"])
            finished = parse_utc(manifest["collection_finished"])
            self.assertIsNotNone(started, f"collection_started {manifest['collection_started']!r} "
                                          f"is not ISO 8601 UTC ({case_context})")
            self.assertIsNotNone(finished, f"collection_finished {manifest['collection_finished']!r} "
                                           f"is not ISO 8601 UTC ({case_context})")
            self.assertLessEqual(started, finished, f"Collection finishes before it starts ({case_context})")
            if clock is None:
                self.assertTrue(before <= started and finished <= after,
                                f"Timestamps lie outside the real run window ({case_context})")
            attempts = sorted((run / case).glob("private-*-attempt-*.json"))
            self.assertEqual(len(attempts), 3, f"Expected one attempt per arm ({case_context})")
            for path in attempts:
                record = json.loads(path.read_text(encoding="utf-8"))
                attempt_context = f"{case_context} file={path.name}"
                self.assertEqual(record["request"]["options"], manifest["settings"],
                                 f"Request options differ from the manifest ({attempt_context})")
                for key in ("started", "finished"):
                    moment = parse_utc(record[key])
                    self.assertTrue(moment is not None and started <= moment <= finished,
                                    f"Attempt {key} {record[key]!r} lies outside the recorded collection "
                                    f"start and finish ({attempt_context})")
            if follows is None:
                self.assertIsNone(manifest.get("follows"), f"Repeat 1 records a prior ({case_context})")
                continue
            recorded = manifest.get("follows")
            self.assertIsInstance(recorded, dict, f"Prior collection not recorded ({case_context})")
            self.assertIsInstance(recorded.get("path"), str, f"Prior path not recorded ({case_context})")
            self.assertEqual(Path(recorded["path"]).resolve(), follows.resolve(),
                             f"Prior path differs ({case_context})")
            self.assertEqual(recorded.get("repeat"), repeat - 1, f"Prior repeat differs ({case_context})")
            self.assertEqual(recorded.get("manifest_sha256"), prior_hashes[case],
                             f"Prior manifest SHA-256 differs from {follows / case / 'private-run.json'} "
                             f"({case_context})")
        return run


# Today's collector configuration: the `greedy` Decoding_Profile in requirements.md and the
# llama3:latest digest recorded in research-pack/results/conflict-probe-v1.json.
TODAY_MODEL = "llama3:latest"
TODAY_DIGEST = "365c0bd3c000a25d28ddbf732fe1c6add414de7275464c4e4d1c3b5fcb5d8ad1"
TODAY_OPTIONS = {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 768}
TODAY_CASES = ("feature", "pricing", "segmentation")
# Option sets per profile; the sampled values are design decisions D1a and D1b.
DESIGN_OPTIONS = {
    "greedy": TODAY_OPTIONS,
    "sampled": {"temperature": 0.8, "top_k": 40, "top_p": 0.9, "seed": 42, "num_ctx": 4096, "num_predict": 768},
}
STATUS_WORDS = re.compile(r"\b(?:incomplete|complete|no status)\b")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def case_manifests(run):
    """Return the case manifests of collection `run`, keyed by case."""
    return {case: read_json(run / case / "private-run.json") for case in TODAY_CASES}


def captured_collect(root, **kwargs):
    """Run `collect_pilot.collect` and return (result, stdout, stderr)."""
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        result = collect_pilot.collect(root, **kwargs)
    return result, stdout.getvalue(), stderr.getvalue()


def run_main(argv, api):
    """Run `collect_pilot.main(argv)` with `api` injected; return (collect calls, exit code, stderr).

    `collect` binds its default `api` when the module loads, so patching `collect_pilot.api`
    would not reach it from `main`. The fake is injected by wrapping `collect` instead, and
    `urlopen` is patched to fail so the command line path cannot open a network connection.
    """
    real_collect = collect_pilot.collect
    calls = []

    def injected(*args, **kwargs):
        calls.append((args, dict(kwargs)))
        return real_collect(*args, **dict(kwargs, api=api))

    stderr = io.StringIO()
    code = 0
    with mock.patch.object(collect_pilot, "collect", injected), \
            mock.patch.object(collect_pilot, "urlopen", side_effect=AssertionError("network access attempted")), \
            contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
        try:
            collect_pilot.main([str(arg) for arg in argv])
        except SystemExit as error:
            code = error.code
    return calls, code, stderr.getvalue()


class Interrupted(Exception):
    """Stands in for an unexpected error that the collector's attempt loop does not handle."""


class InterruptingOllama(pilot_test_support.FakeOllama):
    """FakeOllama that reads the status file at every chat request and raises at request `stop_at`."""

    def __init__(self, root, stop_at):
        super().__init__(root=root)
        self.stop_at = stop_at
        self.statuses = []

    def chat(self, payload):
        path = self.root / collect_pilot.STATUS_FILE
        self.statuses.append(read_json(path) if path.is_file() else None)
        if len(self.statuses) == self.stop_at:
            raise Interrupted(f"stopped at chat request {self.stop_at}")
        return super().chat(payload)


class DefaultConfigurationExamples(unittest.TestCase):
    def assert_todays_collection(self, run, api):
        """Assert the requests, case folders and manifests of `run` match today's collector."""
        payloads = api.chat_calls()
        self.assertEqual(len(payloads), 9, "Expected one request per case and arm")
        for payload in payloads:
            self.assertEqual(sorted(payload), ["messages", "model", "options", "stream"])
            self.assertEqual(payload["model"], TODAY_MODEL)
            self.assertEqual(payload["options"], TODAY_OPTIONS)
            self.assertIs(payload["stream"], False)
            self.assertEqual([message["role"] for message in payload["messages"]], ["user"])
        self.assertEqual(sorted(path.name for path in run.iterdir() if path.is_dir()), list(TODAY_CASES))
        for case, manifest in case_manifests(run).items():
            self.assertEqual(manifest["model"], TODAY_MODEL, case)
            self.assertEqual(manifest["model_digest"], TODAY_DIGEST, case)
            self.assertEqual(manifest["settings"], TODAY_OPTIONS, case)
            self.assertEqual(sorted(manifest["mapping"].values()), sorted(ARMS), case)
            self.assertEqual((manifest["tools"], manifest["prior_messages"]), ([], 0), case)
            series = {field: manifest[field] for field in
                      ("decoding_profile", "repeat", "repeat_seed", "seed_source", "follows")}
            self.assertEqual(series, {"decoding_profile": "greedy", "repeat": 1, "repeat_seed": 42,
                                      "seed_source": "profile", "follows": None}, case)
        status = read_json(run / collect_pilot.STATUS_FILE)
        self.assertEqual((status["status"], status["repeat"], status["decoding_profile"]),
                         ("complete", 1, "greedy"))

    def test_collect_with_only_a_run_directory_uses_todays_configuration(self):
        """`collect(run)` uses llama3:latest, the recorded digest, the greedy options and three cases.

        Requirement 1.2.
        """
        self.assertEqual((collect_pilot.MODEL, collect_pilot.DIGEST, collect_pilot.CASES),
                         (TODAY_MODEL, TODAY_DIGEST, TODAY_CASES))
        self.assertEqual(collect_pilot.OPTIONS, TODAY_OPTIONS)
        self.assertEqual(collect_pilot.PROFILES["greedy"], TODAY_OPTIONS)
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp) / "run"
            api = pilot_test_support.FakeOllama(root=run)
            self.assertEqual(quiet_collect(run, api=api, now=FakeClock(random.Random(SEED))), run)
            self.assert_todays_collection(run, api)

    def test_collect_requires_the_recorded_model_snapshot(self):
        """Without llama3:latest at the recorded digest in `tags`, nothing is created or sent.

        Requirement 1.2.
        """
        for name, models in (("other digest", [{"name": TODAY_MODEL, "digest": "0" * 64}]),
                             ("other model", [{"name": "llama3:8b", "digest": TODAY_DIGEST}]),
                             ("no models", [])):
            with self.subTest(name), tempfile.TemporaryDirectory() as temp:
                run = Path(temp) / "run"
                api = pilot_test_support.FakeOllama(root=run, models=models)
                with self.assertRaises(ValueError):
                    quiet_collect(run, api=api)
                self.assertFalse(run.exists(), "Run directory created without the model snapshot")
                self.assertEqual(api.chat_calls(), [])

    def test_cli_with_only_a_run_directory_uses_todays_configuration(self):
        """`python collect_pilot.py <run_dir>` collects today's configuration.

        Requirement 1.2.
        """
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp) / "run"
            api = pilot_test_support.FakeOllama(root=run)
            calls, code, stderr = run_main([run], api)
            self.assertEqual(code, 0, stderr)
            self.assertEqual(len(calls), 1)
            self.assert_todays_collection(run, api)


class PacketSourceExamples(unittest.TestCase):
    def test_every_repeat_uses_the_v2_case_packets(self):
        """Greedy and sampled repeats 1 and 2 copy `research-pack/pilot-{case}-v2.md` into each
        case folder and send prompts rendered from it.

        Requirement 1.6.
        """
        packets = {case: (workflow.ROOT / f"research-pack/pilot-{case}-v2.md").read_text(encoding="utf-8")
                   for case in TODAY_CASES}
        self.assertEqual(len(set(packets.values())), 3, "Case packets must differ to tell cases apart")
        expected_prompts = sorted(workflow.render_prompt(arm, packets[case])
                                  for case in TODAY_CASES for arm in ARMS)
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            legacy = pilot_test_support.build_legacy_collection(temp / "legacy-r1")
            series = (("greedy", 1, None), ("greedy", 2, legacy),
                      ("sampled", 1, None), ("sampled", 2, temp / "sampled-r1"))
            for profile, repeat, follows in series:
                with self.subTest(profile=profile, repeat=repeat):
                    run = temp / f"{profile}-r{repeat}"
                    api = pilot_test_support.FakeOllama(root=run)
                    quiet_collect(run, repeat=repeat, profile=profile, follows=follows, api=api)
                    self.assertEqual(sorted(payload["messages"][0]["content"] for payload in api.chat_calls()),
                                     expected_prompts)
                    for case, manifest in case_manifests(run).items():
                        folder = run / case
                        self.assertEqual((folder / "01-discover.md").read_text(encoding="utf-8"),
                                         packets[case].rstrip() + "\n", case)
                        for label, arm in manifest["mapping"].items():
                            request = read_json(folder / f"private-{label}-attempt-1.json")["request"]
                            expected = workflow.render_prompt(arm, packets[case])
                            self.assertEqual(request["messages"], [{"role": "user", "content": expected}],
                                             f"{case}/{arm}")


class ManualSeedExamples(unittest.TestCase):
    def assert_seed(self, run, api, profile, seed, source):
        """Assert every request and manifest of `run` uses `seed` and otherwise the profile options."""
        expected = dict(DESIGN_OPTIONS[profile], seed=seed)
        payloads = api.chat_calls()
        self.assertEqual(len(payloads), 9)
        for payload in payloads:
            self.assertEqual(payload["options"], expected)
        for case, manifest in case_manifests(run).items():
            self.assertEqual(manifest["settings"], expected, case)
            self.assertEqual((manifest["repeat_seed"], manifest["seed_source"]), (seed, source), case)

    def test_manual_seed_is_used_and_recorded_as_manual(self):
        """An explicit seed replaces the seed rule for both profiles and is recorded as `manual`,
        also when it equals the rule value. Without one, greedy records `profile` and sampled
        records `derived`.

        Requirement 2.4.
        """
        examples = (
            # (profile, repeat, manual seed, recorded seed, recorded seed source)
            ("greedy", 1, 7, 7, "manual"),
            ("greedy", 1, 42, 42, "manual"),
            ("sampled", 2, 1234, 1234, "manual"),
            ("greedy", 1, None, 42, "profile"),
            ("sampled", 2, None, 43, "derived"),
        )
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            prior = write_prior(temp / "sampled-r1", "sampled", 1)
            for index, (profile, repeat, manual, seed, source) in enumerate(examples):
                with self.subTest(profile=profile, repeat=repeat, manual=manual):
                    run = temp / f"run-{index}"
                    api = pilot_test_support.FakeOllama(root=run)
                    quiet_collect(run, repeat=repeat, profile=profile, seed=manual,
                                  follows=prior if repeat > 1 else None, api=api)
                    self.assert_seed(run, api, profile, seed, source)

    def test_cli_seed_option_is_recorded_as_manual(self):
        """`python collect_pilot.py <run_dir> --seed 7` collects with seed 7 recorded as `manual`.

        Requirement 2.4.
        """
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp) / "run"
            api = pilot_test_support.FakeOllama(root=run)
            _, code, stderr = run_main([run, "--seed", "7"], api)
            self.assertEqual(code, 0, stderr)
            self.assert_seed(run, api, "greedy", 7, "manual")


class GreedyRepeatWarningExamples(unittest.TestCase):
    def test_greedy_repeat_above_one_prints_the_warning(self):
        """Greedy repeats 2 and 3 print one warning that temperature 0 repeats are expected to
        reproduce earlier text. Greedy repeat 1 and sampled repeat 2 print no such warning.

        Requirement 2.6.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            legacy = pilot_test_support.build_legacy_collection(temp / "legacy-r1")
            sampled_prior = write_prior(temp / "sampled-r1", "sampled", 1)
            runs = (("greedy", 2, legacy, True), ("greedy", 3, temp / "greedy-r2", True),
                    ("greedy", 1, None, False), ("sampled", 2, sampled_prior, False))
            for profile, repeat, follows, warned in runs:
                with self.subTest(profile=profile, repeat=repeat):
                    run = temp / f"{profile}-r{repeat}"
                    _, stdout, stderr = captured_collect(run, repeat=repeat, profile=profile, follows=follows,
                                                         api=pilot_test_support.FakeOllama(root=run))
                    output = stdout + stderr
                    lines = [line for line in output.splitlines()
                             if re.search(r"(?i)warning|temperature 0", line)]
                    if not warned:
                        self.assertEqual(lines, [], output)
                        continue
                    self.assertEqual(len(lines), 1, output)
                    self.assertRegex(lines[0], r"(?i)\bwarning\b")
                    self.assertIn("temperature 0", lines[0])
                    self.assertIn("reproduce earlier text", lines[0])


class ExistingRunDirectoryExamples(unittest.TestCase):
    def assert_refusal(self, message, run, status):
        self.assertIn(str(run), message, "Error does not name the run directory")
        self.assertEqual(STATUS_WORDS.findall(message.replace(str(run), "")), [status], message)

    def test_existing_run_directory_is_refused_with_its_status(self):
        """`collect` and the command line refuse an existing run directory, name it and report
        `complete`, `incomplete` or `no status`. The directory is unchanged and no request is sent.

        Requirement 9.7.
        """
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            finished = temp / "finished"
            quiet_collect(finished, api=pilot_test_support.FakeOllama(root=finished))
            failed = temp / "failed"
            twice = {("pricing", "A", 1): OSError("timed out"), ("pricing", "A", 2): OSError("timed out")}
            with self.assertRaises(RuntimeError):
                quiet_collect(failed, api=pilot_test_support.FakeOllama(root=failed, failures=twice))
            interrupted = temp / "interrupted"
            with self.assertRaises(Interrupted):
                quiet_collect(interrupted, api=InterruptingOllama(interrupted, stop_at=4))
            legacy = pilot_test_support.build_legacy_collection(temp / "legacy")
            empty = temp / "empty"
            empty.mkdir()
            for run, status in ((finished, "complete"), (failed, "incomplete"), (interrupted, "incomplete"),
                                (legacy, "no status"), (empty, "no status")):
                with self.subTest(directory=run.name):
                    before = pilot_test_support.tree_hash(run)
                    api = pilot_test_support.FakeOllama()
                    with self.assertRaises(ValueError) as caught:
                        quiet_collect(run, api=api)
                    self.assert_refusal(str(caught.exception), run, status)
                    _, code, stderr = run_main([run], api)
                    self.assertEqual(code, 1, stderr)
                    self.assert_refusal(stderr, run, status)
                    self.assertEqual(api.chat_calls(), [])
                    self.assertEqual(pilot_test_support.tree_hash(run), before, "Existing directory changed")


class InterruptedCollectionExamples(unittest.TestCase):
    def test_unhandled_error_mid_run_leaves_status_incomplete(self):
        """The status file says `incomplete` before the first request and still does after an
        unhandled error stops collection at the first, fifth or last request.

        Requirement 9.4.
        """
        for stop_at in (1, 5, 9):
            with self.subTest(stop_at=stop_at), tempfile.TemporaryDirectory() as temp:
                run = Path(temp) / "run"
                api = InterruptingOllama(run, stop_at)
                with self.assertRaises(Interrupted):
                    quiet_collect(run, api=api, now=FakeClock(random.Random(SEED + stop_at)))
                self.assertEqual(len(api.chat_calls()), stop_at, "Collection continued after the error")
                self.assertIsNotNone(api.statuses[0], "No status file before the first request")
                self.assertIsNone(api.statuses[0]["finished"])
                self.assertEqual([seen and seen.get("status") for seen in api.statuses], ["incomplete"] * stop_at)
                status = read_json(run / collect_pilot.STATUS_FILE)
                self.assertEqual(status["status"], "incomplete")
                self.assertIsNone(status["finished"])


if __name__ == "__main__":
    unittest.main()
