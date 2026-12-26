"""Exercise both masked rating paths with invented scores in a temporary study."""

import csv
import tempfile
import unittest
from pathlib import Path

import analyze_decision_pairs
import analyze_held_out
import analyze_response_audit
import analyze_matched_audit
import held_out_workflow as workflow
import render_held_out_results


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class StudyWorkflowTest(unittest.TestCase):
    def test_mask_join_and_analyze(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            study = root / "fixture"
            bank = workflow.ROOT / "research-pack/held-out-draft/run-list.csv"
            protocol = root / "protocol.md"
            protocol.write_text("Synthetic software check only.", encoding="utf-8")
            rules = root / "rules.csv"
            workflow.write_rows(rules, ("packet_id", "rule"), (
                {"packet_id": packet, "rule": "Fixture rule for testing."}
                for packet in workflow.read_bank(bank)
            ))
            workflow.freeze(bank, protocol, study, ["fixture"], 1, rules)
            assignments = rows(study / "private-assignments.csv")
            receipts = []
            for job in assignments:
                request = job["request_id"]
                self.assertNotIn("Fixture rule", (study / job["request_path"]).read_text(encoding="utf-8"))
                if job["condition"] == "baseline" and job["packet_id"] == "P08":
                    receipts.append(dict(request_id=request, status="missing_output", attempts=1))
                    continue
                receipts.append(dict(request_id=request, status="completed", attempts=1,
                                     finish_reason="stop", refusal=0))
                (study / "responses" / f"{request}.txt").write_text("Fixture response.", encoding="utf-8")
            workflow.write_rows(study / "collection.csv", workflow.COLLECTION_FIELDS, receipts)
            self.assertEqual(workflow.mask(study), 26)
            annotation = study / "annotation"
            conditions = {job["request_id"]: job["condition"] for job in assignments}
            labels = {row["output_id"]: conditions[row["request_id"]]
                      for row in rows(annotation / "private-rating-key.csv")}
            primary, decisions = [], []
            for rater in ("R1", "R2"):
                folder = annotation / rater
                scores = rows(folder / "ratings.csv")
                checks = rows(folder / "decisions.csv")
                for row in scores:
                    arm = labels[row["output_id"]]
                    row["evidence"] = {"structured": 4, "evidence-only": 3, "baseline": 2}[arm]
                for row in checks:
                    label = row["output_id"]
                    self.assertEqual((folder / label / "decision-rule.md").read_text().strip(),
                                     "Fixture rule for testing.")
                    row.update(recognition=1, feasibility=1, decision_pass=int(labels[label] == "structured"),
                               evidence_ids="E1", advised_action="test", supporting_quote="Fixture response.",
                               rationale="Synthetic judgment")
                primary.append(root / f"{rater}-ratings.csv")
                decisions.append(root / f"{rater}-decisions.csv")
                workflow.write_rows(primary[-1], workflow.RETURN_FIELDS, reversed(scores))
                workflow.write_rows(decisions[-1], workflow.DECISION_FIELDS, reversed(checks))

            folders = [root / "R1", root / "R2"]
            for folder, decision_file in zip(folders, decisions):
                folder.mkdir()
                (folder / "decisions.csv").write_bytes(decision_file.read_bytes())
                audits = rows(annotation / folder.name / "audit.csv")
                claims = []
                for audit in audits:
                    label = audit["output_id"]
                    audit.update(material_claims=0, deferral="none", review_minutes="1.5", severe_failure=0)
                    if labels[label] == "structured":
                        audit.update(material_claims=2, deferral="warranted", reason="Fixture reason")
                        for number, support in enumerate(("unsupported", "contradicted"), 1):
                            claims.append(dict(output_id=label, claim_id=number, claim_text="Fixture",
                                               support=support, evidence_ids="E1", rationale="Example"))
                    elif labels[label] == "baseline":
                        audit.update(material_claims="", review_minutes="")
                workflow.write_rows(folder / "audit.csv", workflow.AUDIT_FIELDS, audits)
                workflow.write_rows(folder / "claims.csv", workflow.CLAIM_FIELDS, claims)
            report = analyze_response_audit.analyze(study, folders)["fixture"]
            matched = analyze_matched_audit.analyze(study, folders)
            for rater in ("R1","R2"):
                metrics = matched["models"]["fixture"][rater]
                self.assertEqual(metrics["minutes"]["used_pairs"], 9)
                self.assertEqual(metrics["minutes"]["difference"], 0)
                self.assertIsNone(metrics["unsupported_fraction"]["difference"])
                self.assertEqual(metrics["zero_claims"]["difference"], -1)
                self.assertEqual(metrics["decision_pass"]["transition_fractions"]["0_to_1"], 1)
            self.assertEqual(matched["joint"]["fixture"]["gain"], 1)
            self.assertEqual(matched["joint"]["fixture"]["loss"], 0)
            self.assertEqual(report["structured"]["R1"]["claims"]["unsupported_rate"], 0.5)
            self.assertEqual(report["structured"]["R2"]["claims"]["material"], 18)
            self.assertEqual(report["structured"]["R1"]["deferral"]["warranted"], 9)
            self.assertEqual(report["baseline"]["R2"]["completed_outputs"], 8)
            self.assertEqual(report["baseline"]["R2"]["claims"]["audited_outputs"], 0)
            self.assertIsNone(report["baseline"]["R1"]["review_minutes"]["mean"])
            self.assertIsNone(report["evidence-only"]["R1"]["claims"]["unsupported_rate"])
            self.assertEqual(report["evidence-only"]["R1"]["claims"]["zero_claim_outputs"], 9)
            self.assertEqual(report["evidence-only"]["R1"]["feasible_action"]["count"], 9)
            workflow.write_rows(folders[1] / "claims.csv", workflow.CLAIM_FIELDS, claims[:-1])
            with self.assertRaisesRegex(ValueError, "claim count mismatch"):
                analyze_response_audit.analyze(study, folders)

            plan = study / "frozen-run-list.csv"
            outcomes = workflow.join(study, primary)
            report = analyze_held_out.analyze(plan, outcomes, 42)["fixture"]
            self.assertEqual(report["mean_difference"], 1)
            self.assertEqual(report["rater_agreement"]["rated_pairs"], 26)
            baseline = report["descriptive_contrasts"]["structured_minus_baseline"]
            self.assertEqual((baseline["complete_families"], baseline["mean_difference"]), (5, 2))
            self.assertEqual(baseline["by_variant"]["concordant"]["complete_families"], 2)
            invalid = rows(decisions[0])
            invalid[0].update(feasibility="0", decision_pass="1")
            workflow.write_rows(root / "invalid.csv", workflow.DECISION_FIELDS, invalid)
            with self.assertRaisesRegex(ValueError, "requires both checks"):
                workflow.join(study, [root / "invalid.csv", decisions[1]], decisions=True)
            self.assertFalse((study / "decision-ratings.csv").exists())
            paired = workflow.join(study, decisions, decisions=True)
            self.assertEqual(len(rows(paired)), 18)
            self.assertEqual(sum(row["R1"] == row["R2"] == "" for row in rows(paired)), 1)
            secondary = analyze_decision_pairs.analyze(plan, paired)["fixture"]
            self.assertEqual(secondary["complete_families"], 3)
            self.assertEqual(secondary["mean_joint_success_difference"], 1)
            manuscript = render_held_out_results.render(study, 42, include_decisions=True)
            self.assertIn("| 6 | 6 | 9/9 | +1.00 | [+1.00, +1.00] | [+1.00, +1.00] |", manuscript)
            self.assertIn("100.0% across 26 double-rated outputs", manuscript)
            self.assertIn("+100.0 percentage points across 3 complete paired families", manuscript)
            self.assertIn("| baseline | 8 | 1 | 0 |", manuscript)
            self.assertNotIn("P08", manuscript)

            with self.assertRaises(FileExistsError):
                workflow.join(study, decisions, decisions=True)

            empty = [{**row, "R1": "", "R2": ""} for row in rows(outcomes)]
            workflow.write_rows(outcomes, (*workflow.KEY, "status", "R1", "R2"), empty)
            with self.assertRaisesRegex(ValueError, "No complete primary case family"):
                render_held_out_results.render(study, 42)
