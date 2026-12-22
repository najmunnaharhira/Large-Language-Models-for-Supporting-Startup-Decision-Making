"""Check the pilot analyzer against stored reports and synthetic repeat collections."""

import tempfile
import unittest
from pathlib import Path

import analyze_pilot
import pilot_test_support as support


# Reports produced by the unmodified analyzer for the legacy fixture. The fake token counts
# are derived from the prompt text, so these depend on the frozen research-pack/pilot-*-v2.md packets.
LEGACY_COSTS = """# Revised pilot analysis

Three synthetic case families, one local model snapshot and one response per condition per family. \
Duration covers completed requests and includes model loading where applicable. It depends on local \
machine conditions.

| Condition | Attempts | Completed | Prompt tokens reported | Output tokens | Completed request seconds |
|---|---:|---:|---:|---:|---:|
| baseline | 3 | 3 | 1157 | 1886 | 13.7 |
| evidence-only | 3 | 3 | 935 | 755 | 10.5 |
| structured | 4 | 3 | 1051 | 919 | 8.7 |
"""
LEGACY_REPORT = LEGACY_COSTS + """
## Independent evidence-fidelity ratings

Exact agreement across masked outputs was 3/9. Linear-weighted Cohen's kappa was 0.460.

| Case | Structured minus evidence-only, mean of two raters |
|---|---:|
| feature | +1.50 |
| pricing | +0.50 |
| segmentation | +2.00 |

Mean paired difference +1.33 rubric points. Sample SD across three case differences 0.76. \
These three pilot cases provide a descriptive estimate."""
LEGACY_UNRATED = LEGACY_COSTS + """
Independent ratings deferred. Agreement, evidence-fidelity differences and case-level score \
variability are pending."""


class LegacyReportTest(unittest.TestCase):
    def test_legacy_report_with_ratings_is_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            collection = support.build_legacy_collection(root / "collection")
            returns = support.write_legacy_returns(root / "returns", collection)
            self.assertEqual(analyze_pilot.summarize(collection, returns), LEGACY_REPORT)

    def test_legacy_report_without_ratings_is_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            collection = support.build_legacy_collection(Path(directory) / "collection")
            self.assertEqual(analyze_pilot.summarize(collection), LEGACY_UNRATED)


if __name__ == "__main__":
    unittest.main()
