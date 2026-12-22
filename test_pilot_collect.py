"""Collector tests for the pilot repeat collection (Properties 1 to 5)."""

import contextlib
import io
import json
import random
import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
