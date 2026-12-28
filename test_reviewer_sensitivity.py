import tempfile
import unittest
from pathlib import Path

from analyze_held_out import ARMS, KEY
from analyze_reviewer_sensitivity import summarize
from held_out_workflow import write_rows


class ReviewerSensitivity(unittest.TestCase):
    def compute(self, records):
        plan, scores = [], []
        for case, packet, repeat, variant, structured in records:
            for arm in sorted(ARMS):
                key = dict(zip(KEY, ("fixture", case, packet, repeat, arm)))
                plan.append(dict(key, variant=variant))
                marks = structured if arm == "structured" else (3, 3)
                scores.append(dict(key, status="completed" if marks else "missing_output",
                                   R1=marks[0] if marks else "", R2=marks[1] if marks else ""))
        with tempfile.TemporaryDirectory() as tmp:
            p, s = Path(tmp)/"plan", Path(tmp)/"scores"
            write_rows(p, plan[0].keys(), plan)
            write_rows(s, scores[0].keys(), reversed(scores))
            return summarize(p, s)["fixture"]

    def test_nested_weights_and_opposition(self):
        result = self.compute([
            ("A", "x", "1", "concordant", (5, 1)),
            ("A", "x", "2", "concordant", (5, 1)),
            ("A", "y", "1", "conflicting", (3, 3)),
            ("B", "z", "1", "single", (4, 4))])
        self.assertEqual(result["R1_difference"], 1)
        self.assertEqual(result["R2_difference"], 0)
        self.assertEqual(result["primary_difference"], .5)
        self.assertEqual(result["ordinal_thresholds"]["equal_step_difference"], .5)
        self.assertEqual(result["ordinal_thresholds"]["strictly_increasing_direction"],
                         "spacing_dependent")
        self.assertEqual(result["opposite_directions"], .25)
        self.assertEqual(result["ordinal_fractions"], {"win": .625, "tie": .25, "loss": .125})
        self.assertEqual(result["by_arm"]["structured"]["gaps_at_least_two"], 2)

    def test_partial_and_absent(self):
        result = self.compute([
            ("A", "x", "1", "concordant", (5, 5)),
            ("A", "y", "1", "conflicting", (5, "")),
            ("B", "z", "1", "single", None)])
        self.assertEqual(result["included_families"], 0)
        self.assertIsNone(result["R1_difference"])
        self.assertIsNone(result["ordinal_fractions"]["tie"])
        arm = result["by_arm"]["structured"]
        self.assertEqual((arm["missing_R1"], arm["missing_R2"], arm["missing_outputs"]), (0, 1, 1))
        self.assertEqual(arm["rated_pairs"], 1)
        self.assertIsNone(arm["linear_weighted_kappa"])

    def test_reject_invalid_rating(self):
        with self.assertRaises(ValueError):
            self.compute([("A", "z", "1", "single", (6, 4))])
