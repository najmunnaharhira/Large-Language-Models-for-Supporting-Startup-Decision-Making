import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import analyze_matched_audit as audit
import analyze_decision_pairs as decisions
from held_out_workflow import PLAN_FIELDS, KEY, write_rows
from replay_decision_changes import replay


class MatchedTests(unittest.TestCase):
    def test_balanced_gains_and_losses(self):
        rows = [("a","p","1",0,1), ("a","p","2",0,1), ("a","q","1",1,0),
                ("b","r","1",1,1), ("c","s","1",0,1), ("c","t","1",None,1)]
        result = audit.contrast(rows, True)
        self.assertEqual((result["planned_pairs"],result["matched_pairs"],result["used_pairs"]), (6,5,4))
        self.assertEqual(result["transition_fractions"],
                         {"0_to_0":0, "0_to_1":.25, "1_to_0":.25, "1_to_1":.5})
        self.assertEqual(result["difference"],0)
        with self.assertRaises(ValueError):
            audit.contrast(rows+rows)

    def test_no_claims_or_missing(self):
        row = dict(severe_failure="0", deferral="none", review_minutes="0",
                   material_claims="0", claims=Counter())
        decision = dict(decision_pass="0", recognition="", feasibility="1")
        zero = audit.values(row, decision)
        self.assertIsNone(zero["any_claim_error"])
        self.assertIsNone(zero["recognition"])
        self.assertEqual((zero["zero_claims"],zero["minutes"]),(1,0))
        missing = audit.values(dict(row,material_claims="",review_minutes=""),decision)
        self.assertIsNone(missing["zero_claims"])
        self.assertIsNone(missing["minutes"])
        some = audit.values(dict(row,material_claims="4",claims=Counter(unsupported=1,supported=3)),decision)
        self.assertEqual(some["unsupported_fraction"],.25)
        self.assertEqual(some["any_claim_error"],1)
        self.assertIsNone(audit.contrast([("a","p","1",None,0)])["difference"])

    def test_joint_matches_secondary_with_missing(self):
        jobs, records, scores = [], {}, []
        for case,repeat,start,end in [("a","1","01","11"), ("a","2","10","11"),
                                      ("b","1","11","00"), ("c","1","11","11")]:
            for arm in ("baseline","evidence-only","structured"):
                for pos,variant in enumerate(("concordant","conflicting")):
                    ident = str(len(jobs))
                    job = dict(zip(PLAN_FIELDS, ("fixture",case,case+str(pos),repeat,arm,variant)))
                    jobs.append(dict(job,request_id=ident))
                    mark = (end if arm=="structured" else start)[pos]
                    other = "" if case=="c" and arm=="structured" and pos else mark
                    records[ident] = {"R1":{"decision_pass":mark},"R2":{"decision_pass":other}}
                    scores.append({**{k:job[k] for k in KEY},"R1":mark,"R2":other})
        result = audit.joint_transitions(jobs,records)["fixture"]
        self.assertEqual((result["gain"],result["loss"],result["included_families"]),(.5,.5,2))
        self.assertEqual(result["fractions"][1][3],.25)
        self.assertEqual(result["fractions"][2][3],.25)
        with tempfile.TemporaryDirectory() as tmp:
            p,r = Path(tmp)/"plan",Path(tmp)/"scores"
            write_rows(p, (*PLAN_FIELDS,"request_id"),jobs)
            write_rows(r, (*KEY,"R1","R2"),scores)
            ref = decisions.analyze(p,r)["fixture"]
            self.assertEqual(result["net"],ref["mean_joint_success_difference"])
        with self.assertRaises(ValueError):
            audit.joint_transitions(jobs[:-1],records)

    def test_public_replay(self):
        folder = Path(__file__).parent/"research-pack/results"
        data = replay(folder)
        self.assertEqual(data,json.loads((folder/"decision-changes.json").read_bytes()))
        reference = json.loads((folder/"decision-stages.json").read_bytes())["results"]["transitions"]
        for name, report in data["contrasts"].items():
            matrix = report["transitions"]
            self.assertEqual(sum(map(sum,matrix)),27)
            self.assertEqual(sum(matrix[0][1:]),reference[name][1][0])
            self.assertEqual(sum(row[0] for row in matrix[1:]),reference[name][0][1])
