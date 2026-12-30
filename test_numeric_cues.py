import unittest
from fractions import Fraction
from itertools import product

from check_numeric_cues import change, diagnose, fit_cutoff, transfer


def example(x, y, c, rule):
    row = dict(base_case="fixture", E2=f"At 14:00 we saw {x}.",
               E3_agree=f"Log shows {x}.", E3_disagree=f"Log shows {y}.")
    policy = dict(reference=str(x), changed=str(y), rule=rule)
    ctrl = dict(source_value=str(x), alternative=str(c), proposed_E3=f"Log shows {c}.")
    return diagnose(row, policy, ctrl)


class NumericCues(unittest.TestCase):
    def test_format_and_clock(self):
        self.assertEqual(change("At 12:00, $1,300.50", "At 12:00, $900"), (1300.5, 900))
        self.assertEqual(change("five of 200", "ten of 200"), (5, 10))
        for other in ("At 13:00, 5", "At 12:00, 6", "At 12:00, 1 extra"):
            with self.assertRaises(ValueError):
                change("At 12:00, 6", other)

    def test_all_boundaries_and_directions(self):
        checks = 0
        for x, y, c in product(range(1, 8), repeat=3):
            for op in (">", "<", ">=", "<="):
                if x in (y, c):
                    continue
                side = {">": range(5,8), "<": range(1,4), ">=": range(4,8), "<=": range(1,5)}[op]
                if (x in side) == (y in side) or (x in side) != (c in side):
                    with self.assertRaises(ValueError):
                        example(x,y,c,op+" 4")
                    continue
                d = example(x,y,c,op+" 4")
                self.assertEqual(int(d["candidate_E3"])-int(d["candidate_E2"]), y-x)
                self.assertEqual(d["equality_at_limit"], x == 4)
                checks += 1
        self.assertGreater(checks, 100)

    def test_flags(self):
        self.assertTrue(example(2, 7, 1, "< 3")["negative"])
        self.assertTrue(example(2, 4, 1, "< 3")["zero"])
        self.assertTrue(example(2, 3, 1, "< 3")["equal_gap"])

    def test_unseen_types(self):
        mapping = {k: {"decision_type": k} for k in ("A", "B")}
        rows = [dict(family="A", reference="10", crossing="14", control="11"),
                dict(family="B", reference="10", crossing="18", control="15")]
        result = transfer(rows, mapping)
        self.assertEqual(result["correct"], 2)
        self.assertEqual(result["control_false_alarms"], 1)
        self.assertEqual(fit_cutoff([(Fraction(1,4), Fraction(1,4))]), 0)
        with self.assertRaises(ValueError):
            transfer(rows[:1], mapping)
