import tempfile
import unittest
from itertools import product
from pathlib import Path
from statistics import mean

from analyze_joint_types import run, summarize
from held_out_workflow import ARMS, KEY, write_rows


def item(x, bounds=None):
    return {"difference": x, "missing_score_bounds": bounds or [x, x]}


class JointTypes(unittest.TestCase):
    def test_unequal_weights_and_deletion(self):
        cases = dict(a=item(1), b=item(1), c=item(-1), d=item(None, [0, 1]))
        r = summarize(cases, dict(a="x", b="x", c="y", d="y"))
        self.assertEqual(r["family_weighted"]["estimate"], 1/3)
        self.assertEqual(r["equal_type_estimate"], 0)
        self.assertEqual(r["complete_type_estimate"], 1)
        self.assertEqual(r["family_weighted_without_type"]["x"]["estimate"], -1)
        self.assertEqual(r["equal_type_bounds"], [.25, .5])
        self.assertEqual(r["type_bootstrap_95"], [-1, 1])

    def test_absent_type_and_exhaustive_bounds(self):
        cases = dict(a=item(None, [-1, 0]), b=item(None, [0, .5]), c=item(.5))
        r = summarize(cases, dict(a="x", b="x", c="y"))
        values = [mean([mean([a, b]), .5]) for a, b in product([-1, -.5, 0], [0, .5])]
        self.assertEqual(r["equal_type_bounds"], [min(values), max(values)])
        self.assertIsNone(r["type_bootstrap_95"])
        self.assertIsNone(r["family_weighted_without_type"]["y"]["estimate"])
        self.assertEqual(r["observed_types"], 1)

    def test_no_complete_families(self):
        r = summarize({"a": item(None, [0, 0])}, {"a": "x"})
        self.assertIsNone(r["equal_type_estimate"])
        self.assertEqual(r["equal_type_bounds"], [0, 0])
        self.assertEqual(r["family_weighted_without_type"], {})

    def test_csv_and_missing_mark(self):
        plan, ratings = [], []
        for case, variant in [("A","concordant"), ("A","conflicting"), ("B","single")]:
            for arm in sorted(ARMS):
                key = dict(zip(KEY, ("fixture", case, case+variant, "1", arm)))
                plan.append(dict(key, variant=variant))
                if case == "A":
                    r1 = "" if arm == "structured" and variant == "conflicting" else "1"
                    ratings.append(dict(key, R1=r1, R2="1"))
        with tempfile.TemporaryDirectory() as tmp:
            p, r, t = [Path(tmp)/name for name in ("plan", "marks", "types")]
            write_rows(p, plan[0].keys(), plan)
            write_rows(r, ratings[0].keys(), reversed(ratings))
            fields = ("base_case", "decision_type")
            write_rows(t, fields, [dict(zip(fields, pair)) for pair in [("A","x"), ("B","y")]])
            result = run(p, r, t)["fixture"]
            self.assertEqual(result["planned_types"], 1)
            self.assertEqual(result["equal_type_bounds"], [-.5, 0])
            write_rows(t, fields, [dict(base_case="A", decision_type="x")])
            with self.assertRaises(ValueError):
                run(p, r, t)

    def test_selective_loss_in_candidate_dimensions(self):
        cases, mapping = {}, {}
        for group in range(13):
            for i in range(3):
                key = f"{group}-{i}"
                mapping[key] = str(group)
                cases[key] = (item(1) if group < 6 else
                              item(-1) if i == 0 else item(None, [-1, 1]))
        result = summarize(cases, mapping)
        self.assertEqual(result["family_weighted"]["estimate"], 11/25)
        self.assertEqual(result["equal_type_estimate"], -1/13)
        self.assertEqual(result["family_weighted"]["bounds"], [-3/39, 25/39])
        self.assertEqual(result["complete_types"], 6)
        self.assertEqual(len(result["family_weighted_without_type"]), 13)
