import unittest
from decimal import Decimal as D
from itertools import combinations
from statistics import mean

from audit_control_order import audit, calculations, loss, public_example
from crossed_controls import block


class ControlOrder(unittest.TestCase):
    def test_counterexample(self):
        rows = public_example()
        result = audit(rows)
        self.assertEqual(result["scores"]["direction"]["forward"], 16)
        self.assertEqual(result["scores"]["direction"]["reverse"], 8)
        self.assertEqual(result["scores"]["direction"]["perfect_blocks"], 0)
        self.assertEqual(result["scores"]["policy"]["perfect_blocks"], 4)
        self.assertEqual(result["scores"]["policy"]["flips"], 0)
        self.assertEqual(result, audit(rows[::-1]))

    def test_boundary(self):
        for op, y, c in (("<", 8, 11), ("<=", 12, 9), (">", 12, 9), (">=", 8, 11)):
            rows = block("x", "type", op+" 10", D(10), D(y), D(c))
            self.assertEqual(audit(rows)["reference_ties"], 2)
            for row in rows:
                for rev in (True,False):
                    self.assertEqual(calculations(row, rev)["policy"], row["crossing"])

    def test_every_deletion_pattern(self):
        for missing in range(8):
            retained = list(map(set, combinations(range(8), 8-missing)))
            scores = [len(s & {0,3,4,7})/len(s) for s in retained]
            intact = [int({0,1,2,3} <= s)+int({4,5,6,7} <= s) for s in retained]
            bounds = loss(8, missing)
            self.assertEqual((min(scores), max(scores)), (bounds["minimum"], bounds["maximum"]))
            self.assertAlmostEqual(mean(intact), bounds["expected_intact_blocks"])
            self.assertAlmostEqual(mean(scores), .5)

    def test_reject_incomplete_and_invalid(self):
        with self.assertRaises(ValueError):
            audit(public_example()[:-1])
        for args in ((4,4), (6,1), (0,0), (8,-1)):
            with self.assertRaises(ValueError):
                loss(*args)
