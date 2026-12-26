import itertools
import math
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import analyze_held_out as primary
import analyze_missing_sensitivity as sensitivity
from held_out_workflow import write_rows
from stress_pilot_missing import stress


class MissingSensitivity(unittest.TestCase):
    def test_exhaustive_pilot(self):
        report = stress(Path(__file__).parent/"research-pack/results")
        cells = report["by_hidden_count"]
        self.assertEqual(sum(row["patterns"] for row in cells), 4096)
        for k, row in enumerate(cells):
            self.assertEqual(row["patterns"], math.comb(12, k))
            self.assertEqual(row["strictly_positive_lower"] + row["allows_zero_or_below"], row["patterns"])
        self.assertEqual(cells[2]["allows_zero_or_below"], 0)
        self.assertEqual(cells[3]["allows_zero_or_below"], 116)
        self.assertEqual(cells[3]["no_complete_case"], 4**3)
        self.assertEqual(cells[3]["positive_complete_case_but_not_guaranteed"], 84)
        self.assertEqual((cells[12]["minimum_lower"],cells[12]["maximum_upper"]), (-4,4))

    def test_mixed_design_against_all_completions(self):
        rows = {}
        for family, packet, repeat in (("a","x","1"), ("a","x","2"), ("a","y","1"), ("b","z","1")):
            for arm in sensitivity.SIGNS:
                rows[family,packet,repeat,arm] = dict(status="completed", R1="3", R2="3")
        rows["a","x","1","structured"]["R1"] = ""
        rows["a","y","1","evidence-only"]["R2"] = ""
        rows["b","z","1","structured"] = dict(status="missing_output",R1="",R2="")
        result = sensitivity.bounds_for_model(rows, Fraction(1,2))
        # Direct enumeration over every admissible assignment to four blank marks.
        values = []
        for x,y,z1,z2 in itertools.product(range(1,6), repeat=4):
            first_packet = (((x+3)/2 - 3) + 0)/2
            second_packet = 3 - (3+y)/2
            values.append(((first_packet + second_packet)/2 + (z1+z2)/2 - 3)/2)
        self.assertEqual(result["bounds"], [min(values),max(values)])
        self.assertEqual(result["width_by_source"], {"output":2, "rating":.75})
        self.assertEqual(result["unknown_marks"], 4)
        self.assertEqual(result["minimum_extreme_marks_from_midpoint_to_nonpositive"],0)

    def test_tipping_and_deletion(self):
        moves = [Fraction(1,4),Fraction(1,2),Fraction(1,8)]
        self.assertEqual(sensitivity.min_changes(Fraction(3,4), moves, 0),2)
        self.assertEqual(sensitivity.min_changes(Fraction(3,4), moves, Fraction(1,2)),1)
        self.assertIsNone(sensitivity.min_changes(1, moves, 0))
        self.assertIsNone(sensitivity.deletion({"x":1}))
        self.assertEqual(sensitivity.deletion({"x":1,"y":2,"z":-3}), {"x":-.5,"y":-1,"z":1.5})

    def test_complete_sample_separate_from_all_planned(self):
        plan, scores = [], []
        for model in ("one","two"):
            for family in ("a","b","c"):
                for arm in sorted(primary.ARMS):
                    key = dict(zip(primary.KEY,(model,family,family,"1",arm)))
                    plan.append(dict(key,variant="single"))
                    missing = model == "two" or arm == "baseline" or (family=="c" and arm=="structured")
                    v = "" if missing else (4 if arm=="structured" else 3)
                    scores.append(dict(key,status="missing_output" if missing else "completed",R1=v,R2=v))
        with tempfile.TemporaryDirectory() as tmp:
            p,q = Path(tmp)/"plan",Path(tmp)/"scores"
            write_rows(p,plan[0].keys(),plan)
            write_rows(q,scores[0].keys(),reversed(scores))
            result = sensitivity.analyze(p,q)
            self.assertEqual(result["one"]["complete_case_mean"],1)
            self.assertEqual(result["one"]["all_planned"]["bounds"],[0,4/3])
            self.assertFalse(result["one"]["all_planned"]["above_zero_for_all_completions"])
            self.assertEqual(result["one"]["all_planned"]["minimum_extreme_marks_from_midpoint_to_nonpositive"],2)
            self.assertIsNone(result["two"]["complete_case_mean"])
            self.assertEqual(result["two"]["all_planned"]["bounds"],[-4,4])
            self.assertEqual(result["two"]["all_planned"]["unknown_marks"],12)
            with self.assertRaises(ValueError):
                sensitivity.analyze(p,q,target="0")
