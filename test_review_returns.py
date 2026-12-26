import json
import analyze_pilot_agreement as pilot
import tempfile
import unittest
from pathlib import Path

import held_out_workflow as w
from prepare_calibration import prepare
from check_review_returns import agreement, audit, check_headers, inspect_output


class ReturnChecks(unittest.TestCase):
    def test_pilot_applicability(self):
        result = pilot.summarize(Path(__file__).parent/"research-pack/results")
        self.assertEqual(result[pilot.FIELDS[0]]["matched"], 2)
        self.assertEqual(result[pilot.FIELDS[0]]["inapplicable"], 4)
        self.assertIsNone(result[pilot.FIELDS[0]]["kappa"])
        self.assertIsNone(result[pilot.FIELDS[-1]]["kappa"])
        self.assertEqual(result[pilot.FIELDS[1]]["kappa"], 1)

    def test_missing_and_agreement(self):
        result = agreement([("1","1"),("1","0"),("0","0"),("0","1"),
                            ("","0"),("",""),("1","")], ("0","1"))
        self.assertEqual(result["exact"], .5)
        self.assertEqual(result["kappa"], 0)
        self.assertEqual(result["matched"], 4)
        for name in ("missing_only_R1","missing_only_R2","missing_both"):
            self.assertEqual(result[name], 1)
        self.assertIsNone(agreement([], ("0","1"))["exact"])
        self.assertIsNone(agreement([("0","0")], ("0","1"))["kappa"])
        self.assertEqual(agreement([("1","0"),("0","1")], ("0","1"))["kappa"], -1)
        self.assertEqual(agreement([("a","a"),("b","b"),("c","c")], ("a","b","c"))["kappa"], 1)

    def test_claim_and_quote_checks(self):
        decision = dict(decision_pass="1", supporting_quote="Use  room", advised_action="book",
                        evidence_ids="E1, E2")
        case = "- E1. A\n- E2. B"
        self.assertEqual(inspect_output(case, "Use\nroom", decision, []), [])
        claim = dict(claim_text="Backed", support="supported", evidence_ids="none")
        decision.update(supporting_quote="Wrong", evidence_ids="E1,E11")
        self.assertEqual(inspect_output(case, "Use room", decision, [claim,claim]),
                         ["claim_missing_evidence","decision_unknown_evidence",
                          "quote_not_found","repeated_claim_text"])
        decision.update(supporting_quote="none", evidence_ids="none", advised_action="none")
        self.assertEqual(len(inspect_output(case, "", decision, [])), 3)
        decision["decision_pass"] = "0"
        self.assertEqual(inspect_output(case, "", decision, [dict(claim,support="unsupported")]), [])

    def test_duplicate_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"form.csv"
            path.write_text("output_id,evidence,evidence\n")
            with self.assertRaises(ValueError):
                check_headers(path, w.RETURN_FIELDS)

    def test_private_queue_and_aggregate(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"practice"
            prepare(folder)
            study = folder/"fixture"
            dirs = []
            for rater in ("R1","R2"):
                d = folder/rater
                d.mkdir()
                dirs.append(d)
                base = study/"annotation"/rater
                decisions = list(w.read_rows(base/"decisions.csv", w.DECISION_FIELDS))
                audits = list(w.read_rows(base/"audit.csv", w.AUDIT_FIELDS))
                for row in decisions:
                    text = (base/row["output_id"]/"response.txt").read_text(encoding="utf8")
                    row.update(recognition=1, feasibility=1, decision_pass=1, evidence_ids="E1",
                               advised_action="fixture", supporting_quote=text, rationale="PRIVATE_NOTE")
                if rater == "R1":
                    decisions[0]["supporting_quote"] = "MISMATCH"
                for row in audits:
                    row.update(material_claims=0, severe_failure=0, deferral="none")
                w.write_rows(d/"decisions.csv", w.DECISION_FIELDS, reversed(decisions))
                w.write_rows(d/"audit.csv", w.AUDIT_FIELDS, audits)
                w.write_rows(d/"claims.csv", w.CLAIM_FIELDS, [])
            summary, flags = audit(study, dirs)
            self.assertEqual(flags,[dict(output_id="R1-000001", checks=["quote_not_found"])])
            for private in ("R1-000001","PRIVATE_NOTE","MISMATCH"):
                self.assertNotIn(private, json.dumps(summary))
            for arm in summary["agreement"]["PRACTICE-ONLY"].values():
                self.assertEqual(arm["completed"],2)
                self.assertEqual(arm["measures"]["recognition"]["matched"],2)
