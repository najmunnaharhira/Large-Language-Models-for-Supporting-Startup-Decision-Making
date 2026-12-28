import unittest
from itertools import product
from pathlib import Path

from ordinal_thresholds import pilot, threshold_report


def pair(s, e):
    return {"structured": (s, s), "evidence-only": (e, e)}


class ThresholdTests(unittest.TestCase):
    def test_all_two_reviewer_combinations(self):
        for a, b, c, d in product(range(1, 6), repeat=4):
            arms = {"structured": (a, b), "evidence-only": (c, d)}
            result = threshold_report({("x", "p", 1): arms}, {"x": (a+b-c-d)/2})
            gaps = result["gap_at_or_above"].values()
            # Independent nonlinear recoding with adjacent steps 3, 5, 7, 9.
            self.assertEqual(sum(g*w for g, w in zip(gaps, (3, 5, 7, 9))),
                             (a*a+b*b-c*c-d*d)/2)

    def test_nested_weights_and_reversal(self):
        pairs = {("x", "a", 1): pair(2, 1), ("x", "a", 2): pair(2, 1),
                 ("x", "b", 1): pair(3, 3), ("y", "c", 1): pair(4, 5),
                 ("y", "c", 2): {"structured": (5, 5)}, ("z", "d", 1): pair(1, 5)}
        result = threshold_report(pairs, {"x": .5, "y": -1})
        self.assertEqual(result["matched_repeats"], 4)
        self.assertEqual(result["normalized_limits"], [-2, 1])
        self.assertEqual(result["strictly_increasing_direction"], "spacing_dependent")

    def test_absent_and_mismatched(self):
        self.assertIsNone(threshold_report({}, {}))
        with self.assertRaises(ValueError):
            threshold_report({}, {"x": 0})
        with self.assertRaises(ValueError):
            threshold_report({("x", "p", 1): pair(3, 2)}, {"x": 0})

    def test_archive(self):
        result = pilot(Path(__file__).parent / "research-pack/results")["ordinal"]
        self.assertEqual(result["gap_at_or_above"], {"2": 1, "3": 1/3, "4": 1/6, "5": 0})
        self.assertEqual(result["strictly_increasing_direction"], "positive")
        self.assertEqual(result["equal_step_difference"], 1.5)
