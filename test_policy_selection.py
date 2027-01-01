import unittest
from fractions import Fraction

from policy_selection import independent, evaluate, generate, public_example, score


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.rows = public_example()
        self.cells = list(generate(self.rows))

    def test_hold_numeric_input_fixed(self):
        self.assertEqual(len(self.cells), 256)
        for k in range(0, len(self.cells), 2):
            a, b = self.cells[k:k+2]
            self.assertEqual(dict(a, active=1), b)
            self.assertEqual(a["active"], 0)
            x, y = sorted((a["x"], a["y"]))
            self.assertEqual(sum(x < t < y for t in a["limits"]), 1)
            self.assertTrue(all(t > 0 and t not in (x, y) for t in a["limits"]))

    def test_extreme_ratio_and_decimal_inputs(self):
        from crossed_controls import block
        from decimal import Decimal
        rows = block("f", "d", "> 1", Decimal(".01"), Decimal("50"), Decimal(".009"))
        self.assertEqual(min(min(c["limits"]) for c in generate(rows)), Fraction(3, 400))
        self.assertEqual(evaluate(rows)["policy"]["full_blocks"], 16)

    def test_distinguish_shortcuts(self):
        results = evaluate(self.rows)
        self.assertEqual(results["first_policy"]["crossing"], 128)
        self.assertEqual(results["first_policy"]["both_crossings"], 0)
        self.assertEqual(results["slot_as_crossing"]["crossing"], 128)
        self.assertEqual(results["slot_as_crossing"]["both_crossings"], 64)
        self.assertEqual(results["always_greater"]["crossing"], 256)
        self.assertEqual(results["always_greater"]["joint"], 128)
        self.assertEqual(results["always_greater"]["full_blocks"], 32)
        self.assertEqual(results["policy"]["full_blocks"], 64)

    def test_both_operators_required(self):
        for method, result in evaluate(self.rows).items():
            self.assertEqual(result["operator_pairs"], 32)
            self.assertEqual(result["both_blocks"], 32 if method == "policy" else 0)

    def test_independent_policy_changes(self):
        counts = independent(self.rows)
        self.assertEqual(counts["planned"], 512)
        for name in ("negate_other", "relevant_pairs", "irrelevant_pairs"):
            self.assertEqual(counts[name], 256)

    def test_missing_retained(self):
        out = score(self.rows, [None]*256)
        self.assertEqual((out["missing"], out["pairs"], out["full_blocks"]), (256, 128, 0))

    def test_bad_or_truncated_answers(self):
        for bad in ([], [None]*257, [(1, 0)]*256, [(True, 0, 1)]*256, [(0, 2, 1)]*256):
            with self.assertRaises(ValueError):
                score(self.rows, bad)
