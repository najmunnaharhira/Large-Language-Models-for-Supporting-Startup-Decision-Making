"""Offline research checks using only repository files and the Python standard library."""
import json
import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULES = (
    "test_choice_rotation", "test_decision_stages", "test_field_probe",
    "test_held_out_workflow", "test_journal_checks", "test_matched_audit",
    "test_missing_sensitivity", "test_rating_release", "test_research_quality",
    "test_review_returns", "test_reviewer_sensitivity", "test_study_lineage",
    "test_ordinal_thresholds", "test_pair_review", "test_qwen_control", "test_reconcile_review", "test_staged_research",
    "test_joint_types", "test_rating_batches", "test_numeric_cues", "test_crossed_controls", "test_control_order", "test_boundary_controls", "test_policy_selection", "test_policy_overlap",
)


class ArchiveReplay(unittest.TestCase):
    def test_fresh_probe(self):
        folder = ROOT / "research-pack/results/qwen-fresh-probe"
        analyze = runpy.run_path(str(folder / "summarize.py"))["analyze"]
        source = json.loads((folder / "run.json").read_bytes())
        self.assertEqual(len(source["records"]), 18)
        report = {"strict": analyze(source), "single_json_fence_removed": analyze(source, True)}
        self.assertEqual(report, json.loads((folder / "summary.json").read_bytes()))


if __name__ == "__main__":
    if sys.version_info < (3, 11):
        raise SystemExit("Run with Python 3.11 or newer")
    loader = unittest.defaultTestLoader
    suite = loader.loadTestsFromNames(MODULES)
    suite.addTests(loader.loadTestsFromTestCase(ArchiveReplay))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
