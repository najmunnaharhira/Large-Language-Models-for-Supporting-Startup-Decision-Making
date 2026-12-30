import unittest
from decimal import Decimal as D
from itertools import product

from crossed_controls import block, verify, gap_score


class Controls(unittest.TestCase):
    def test_example(self):
        rows = block("a","t","< 10",D(8),D(12),D(9))
        self.assertEqual([r["crossing"] for r in rows], [1,0,0,1])
        self.assertEqual({r["second"] for r in rows}, {"12","7"})
        self.assertEqual({r["limit"] for r in rows}, {"10","7.5"})

    def test_inequalities_and_boundaries(self):
        for op in ("<","<=",">",">="):
            for sign in (-1, 1):
                x = D(10)
                for threshold in [x, x + sign*D("0.5")]:
                    y = x + sign
                    c = x - sign*D("0.1")
                    rule = f"{op} {threshold}"
                    if threshold == x and ((sign == 1) == (op in ("<", ">="))):
                        with self.assertRaises(ValueError):
                            block("a","t",rule,x,y,c)
                    else:
                        rows = block("a","t",rule,x,y,c)
                        self.assertEqual(sum(r["crossing"] for r in rows),2)

    def test_all_gap_classifiers_and_group_holdout(self):
        rows = block("a","A",">= 10",D(8),D(12),D(9))
        rows += block("b","B","<= 10",D(12),D(8),D(11))
        for name in ("limit","second"):
            keys = sorted({(r["family"],r[name]) for r in rows})
            for guesses in product((0,1), repeat=len(keys)):
                lookup = dict(zip(keys,guesses))
                hits = sum(lookup[r["family"],r[name]] == r["crossing"] for r in rows)
                self.assertEqual(hits,4)
        self.assertEqual(gap_score(rows[::-1]),dict(correct=4,total=8,types=2))

    def test_corruption(self):
        rows = block("a","t","< 10",D(8),D(12),D(9))
        for bad in (rows[:-1],rows[:3]+[rows[0]],rows[:3]+[dict(rows[3],crossing=0)]):
            with self.assertRaises(ValueError):
                verify(bad)
        with self.assertRaises(ValueError):
            block("a","t","< 10",D(2),D(12),D(6))
