"""Software fixtures only. No held-out cases or independent ratings are generated."""
import json
import tempfile
import unittest
from itertools import product
from pathlib import Path

import analyze_decision_pairs as pairs
import analyze_held_out as primary
import audit_staged_pilot
import audit_stage_one
from held_out_workflow import write_rows


class JournalChecks(unittest.TestCase):
    def test_pilot(self):
        folder = Path(__file__).parent / "research-pack/results"
        report = audit_staged_pilot.audit(folder)
        self.assertEqual(report, json.loads((folder / "pilot-sensitivity.json").read_bytes()))
        self.assertEqual(report["exact_agreements"], 5)
        self.assertEqual(report["mean_difference"], 1.5)
        self.assertEqual(report["hypothetical_D02_A"], {"3": 4/3, "4": 5/3})
        self.assertEqual(report["leave_one_case_out"]["D02"], 1)

    def test_bounds_against_all_binary_completions(self):
        # Enumerate the missing judgments independently of the estimator.
        plan, ratings = [], []
        for arm in sorted(primary.ARMS):
            for i, variant in enumerate(("concordant", "conflicting")):
                key = dict(zip(primary.KEY, ("fixture", "A", str(i), "1", arm)))
                plan.append(dict(key, variant=variant))
                values = {"structured": [(0, 1), ("", "")], "evidence-only": [(1, ""), ("", 1)],
                          "baseline": [("", ""), ("", "")]}
                left, right = values[arm][i]
                ratings.append(dict(key, R1=left, R2=right))
        with tempfile.TemporaryDirectory() as tmp:
            p, r = Path(tmp)/"plan", Path(tmp)/"ratings"
            write_rows(p, plan[0].keys(), plan)
            write_rows(r, ratings[0].keys(), ratings)
            report = pairs.analyze(p, r)["fixture"]
            possible = [(min(0, a) + min(1, b) - min(1, c) - min(d, 1))/2
                        for a, b, c, d in product((0, 1), repeat=4)]
            self.assertEqual(report["missing_score_bounds"], [min(possible), max(possible)])
            self.assertIsNone(report["mean_joint_success_difference"])
            self.assertIsNone(report["bootstrap_95"])

    def test_candidate_scale(self):
        plan, ratings, outcomes = [], [], []
        for i in range(78):
            variants = ("concordant", "conflicting") if i < 39 else ("single",)
            for variant, arm in product(variants, sorted(primary.ARMS)):
                key = dict(zip(primary.KEY, ("fixture", str(i), f"{i}-{variant}", "1", arm)))
                plan.append(dict(key, variant=variant))
                score = 3 + int(arm == "structured")
                outcomes.append(dict(key, status="completed", R1=score, R2=score))
                if variant != "single":
                    value = int(arm == "structured" and i % 3 == 0)
                    ratings.append(dict(key, R1=value, R2=value))
        self.assertEqual((len(plan), len(ratings)), (351, 234))
        with tempfile.TemporaryDirectory() as tmp:
            p, r, o = [Path(tmp)/name for name in ("plan", "ratings", "outcomes")]
            for path, rows in ((p, plan), (r, ratings), (o, outcomes)):
                write_rows(path, rows[0].keys(), rows)
            result = primary.analyze(p, o, 42)["fixture"]
            self.assertEqual((result["planned_families"], result["mean_difference"]), (78, 1))
            report = pairs.analyze(p, r)["fixture"]
            self.assertEqual(report["complete_families"], 39)
            self.assertEqual(report["missing_score_bounds"], [1/3, 1/3])
            self.assertEqual(report["mean_joint_success_difference"], 1/3)
            low, high = report["bootstrap_95"]
            self.assertLess(low, 1/3)
            self.assertGreater(high, 1/3)

    def test_issued_domain_form(self):
        self.assertEqual(audit_stage_one.audit()["packets"], 9)
        with tempfile.TemporaryDirectory() as tmp:
            form = Path(tmp)/"return.csv"
            fields = audit_stage_one.FIELDS
            rows = [dict.fromkeys(fields, "fixture") for _ in range(9)]
            for i, row in enumerate(rows, 1):
                row.update(packet=f"P{i:02}", accept_revise_retire="revise")
            write_rows(form, fields, rows)
            self.assertEqual(audit_stage_one.audit(form)["dispositions"], {"revise": 9})
            rows[0]["reason"] = ""
            write_rows(form, fields, rows)
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                audit_stage_one.audit(form)
