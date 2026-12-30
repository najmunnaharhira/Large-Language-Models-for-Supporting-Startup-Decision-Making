import unittest
from decimal import Decimal as D
from itertools import product
from collections import defaultdict

from audit_control_order import public_example
from boundary_controls import generate, target, score, score_actions, evaluate
from crossed_controls import block, OPS


class EndpointControls(unittest.TestCase):
    def setUp(self):
        self.cells = generate(public_example())

    def test_all_operators_and_orders(self):
        by_input = defaultdict(set)
        for c in self.cells:
            a, b, t = [D(c[k]) for k in ("first", "second", "limit")]
            eq = OPS[c["op"]]
            pair = int(eq(a, t)), int(eq(b, t))
            self.assertEqual(target(c), pair[0] ^ pair[1])
            by_input[c["family"], a, b, t].add(pair)
        for observed in by_input.values():
            self.assertEqual(observed, set(product((0, 1), repeat=2)))

    def test_ablations(self):
        result = evaluate(public_example())
        for method in ("direction", "distance", "inclusive_symbol"):
            self.assertEqual(result[method]["correct"], 64)
            self.assertEqual(result[method]["perfect_families"], 0)
        self.assertEqual(result["direction"]["both_correct"], 0)
        self.assertEqual(result["distance"]["both_correct"], 0)
        self.assertEqual(result["inclusive_symbol"]["both_correct"], 32)
        self.assertEqual(result["policy"]["both_correct"], 64)
        self.assertEqual(result["always_ineligible"]["exact_vectors"], 32)

    def test_inverted_action_preserves_crossing(self):
        inverted = []
        for c in self.cells:
            inverted.append([int(not OPS[c["op"]](D(c[k]), D(c["limit"])))
                             for k in ("first", "second")])
        result = score_actions(self.cells, inverted)
        self.assertEqual(result["correct"], len(self.cells))
        self.assertEqual(result["exact_vectors"], 0)
        self.assertEqual(result["perfect_action_families"], 0)

    def test_missingness_and_invalid_entries(self):
        answers = [target(c) for c in self.cells]
        answers[0] = None
        result = score(self.cells, answers)
        self.assertEqual((result["pairs"], result["answered_pairs"], result["both_correct"]),
                         (64, 63, 63))
        self.assertEqual(result["perfect_families"], 3)
        for bad in (self.cells[:-1], self.cells[:-1]+self.cells[:1]):
            with self.assertRaises(ValueError):
                score(bad, [0]*len(bad))
        with self.assertRaises(ValueError):
            score_actions(self.cells, [(1, 2)]*len(self.cells))

    def test_decimal_thresholds(self):
        rows = block("a", "fixture", ">= 2.5", D("2.5"), D("1.5"), D("2.6"))
        self.assertEqual(evaluate(rows)["policy"]["perfect_families"], 1)
        self.assertEqual(generate(rows), generate(rows[::-1]))
