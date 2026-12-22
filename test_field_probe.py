import json
import unittest
from collections import defaultdict
from tempfile import TemporaryDirectory
from pathlib import Path

import field_probe as probe
from screen_case_overlap import known_cases, shingles


class FieldProbeTests(unittest.TestCase):
    def test_pairs_and_controls(self):
        groups = defaultdict(list)
        references = {frozenset(shingles(body)) for name, body in known_cases(())
                      if name.startswith("field/")}
        self.assertEqual(len(references), 8)
        for job in probe.jobs():
            case, variant, order = (job[key] for key in ("case", "variant", "order"))
            groups[case, variant].append(job)
            packet, field = job["packet"], job["field"]
            self.assertIn(frozenset(shingles(packet)), references)
            self.assertTrue(probe.field_match(packet, field, job["expected"]))
            wrong = next(row[-1] for row in probe.CASES if row[0] == case)
            self.assertTrue(probe.traceable(packet, *wrong))
            self.assertFalse(probe.field_match(packet, field, wrong))
            self.assertEqual(probe.action(case, job["expected"]) == "reconcile", variant == "switch")
        self.assertEqual(len(groups), 12)
        for rows in groups.values():
            self.assertEqual(len(rows), 4)
            self.assertEqual(len({tuple(row["expected"]) for row in rows}), 1)
            for order in ("target_first", "target_last"):
                pair = [row for row in rows if row["order"] == order]
                self.assertEqual({row["arm"] for row in pair}, {"direct", "named"})
                self.assertEqual(pair[0]["packet"], pair[1]["packet"])

    def test_invalid_evidence(self):
        text = "E2. free capacity = 30 GB.\nE3. free capacity = 24 GB."
        for value in ("30 MB", "30.1 GB", "30 GB, free capacity = 30 GB"):
            self.assertFalse(probe.field_match(text.replace("30 GB", value), "free capacity", [30, 24]))
        for values in ([], [30], [30, 24, 1], [30.0, 24]):
            self.assertFalse(probe.field_match(text, "free capacity", values))
        for raw in ('{"first":true,"second":1}', '{"first":1,"second":1,"second":2}', '{}'):
            self.assertIsNone(probe.read_values(raw))

    def test_incomplete_batch(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            probe.write_once(folder / "plan.json", dict(jobs=probe.jobs(), model_digest=probe.MODELS[probe.MODEL]))
            with self.assertRaisesRegex(ValueError, "Missing"):
                probe.summarize(folder)

    def test_published_counts(self):
        source = Path(__file__).parent / "research-pack/results/field-probe.json"
        report = json.loads(source.read_bytes())
        predictions = report["predictions_in_job_order"]
        self.assertEqual(len(predictions), 48)
        for arm, counts in report["by_prompt"].items():
            rows = [(job, pair) for job, pair in zip(probe.jobs(), predictions) if job["arm"] == arm]
            self.assertEqual(len(rows), 24)
            self.assertEqual(sum(pair == job["expected"] for job, pair in rows), counts["exact"])
            correct = [(job, pair) for job, pair in rows if pair is not None and
                       probe.action(job["case"], pair) == probe.action(job["case"], job["expected"])]
            self.assertEqual(len(correct), counts["correct_action"])
            self.assertEqual(sum(pair != job["expected"] for job, pair in correct),
                             counts["correct_action_bad_inputs"])
            for name, check in (("literal", lambda j, p: probe.traceable(j["packet"], *p)),
                                ("field", lambda j, p: probe.field_match(j["packet"], j["field"], p))):
                accepted = [(j, p) for j, p in rows if p is not None and check(j, p)]
                self.assertEqual(len(accepted), counts[name + "_accepted"])
                self.assertEqual(sum(p != j["expected"] for j, p in accepted), counts[name + "_wrong_accepted"])
