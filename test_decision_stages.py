import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import analyze_held_out as primary
import held_out_workflow as workflow
import decision_stages as stages
import calculation_budget as budget


class StageTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).parent/"research-pack/results"
        self.base = json.loads((self.root/"choice-words.json").read_bytes())

    def test_boundaries_and_pair_format(self):
        self.assertEqual(stages.decide("renewal", 60), "renew")
        self.assertEqual(stages.decide("freight", 500), "express")
        self.assertEqual(stages.decide("battery", 45), "local")
        self.assertEqual(stages.parse_pair(" 60, 56 "), [60,56])
        for text in ("60,56,50", "60%", "60,56.", "60,5.6", "56"):
            self.assertIsNone(stages.parse_pair(text))

    def test_plan_and_scoring(self):
        plan = stages.jobs()
        self.assertEqual(len({j["text"] for j in plan}), 63)
        self.assertEqual(Counter(j["stage"] for j in plan),
                         {"calculation":9, "metrics":27, "decisions":27})
        rows = []
        for j in plan:
            text = j["target"]
            if j["stage"] == "calculation":
                text = ",".join(map(str, text))
            rows.append(dict(text=text, finish="eogToken"))
        summary = stages.score(rows, self.base)
        self.assertEqual(summary["calculation"]["exact_pair"],9)
        self.assertEqual(summary["arms"]["metrics"]["triples_correct"],9)
        self.assertEqual(summary["transitions"]["metrics_to_decisions"],[[0,0],[0,27]])
        with self.assertRaises(ValueError):
            stages.score(rows[:-1], self.base)

    def test_budget_replay(self):
        report = json.loads((self.root/"calculation-budget.json").read_bytes())
        self.assertEqual(len(budget.calculations()), 9)
        self.assertEqual(report["plan_sha256"], stages.runner.fingerprint(budget.calculations()))
        self.assertEqual(report["model_sha256"], stages.runner.MODEL_SHA256)
        self.assertEqual(report["results"], budget.score(report["responses_in_job_order"]))

    def test_replay(self):
        data = json.loads((self.root/"decision-stages.json").read_bytes())
        self.assertEqual(data["reference_sha256"], stages.runner.fingerprint(self.base))
        self.assertEqual(data["plan_sha256"], stages.runner.fingerprint(stages.jobs()))
        result = stages.score(data["responses_in_job_order"], self.base)
        self.assertEqual(result, data["results"])
        self.assertEqual(result["arms"]["unassisted"]["correct"], self.base["results"]["total"]["correct"])
        for table in result["transitions"].values():
            self.assertEqual(sum(map(sum,table)),27)


class IntegrityTests(unittest.TestCase):
    def test_duplicate_columns(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"scores.csv"
            p.write_text(",".join(primary.KEY)+",R1,R1,R2\nm,a,b,1,baseline,3,4,2\n")
            with self.assertRaisesRegex(ValueError, "Duplicate CSV"):
                primary.read_index(p, ("R1","R2"))
            with self.assertRaisesRegex(ValueError, "Duplicate CSV"):
                list(workflow.read_rows(p, ("R1","R2")))

    def test_design_errors(self):
        def validate(rows):
            primary.validate_families({("m", family, packet, "1", "baseline"): dict(variant=v)
                                       for family,packet,v in rows})
        first = ("a","p","concordant")
        validate([first, ("a","q","conflicting"), ("b","r","single")])
        for bad in ([first], [first,("a","q","single")], [first,("a","q","concordant")],
                    [("a","p","single"),("b","p","single")], [("a","p","unknown")]):
            with self.assertRaises(ValueError):
                validate(bad)
