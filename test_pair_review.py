import tempfile
import unittest
from pathlib import Path

import domain_review
from check_pair_review import FIELDS, audit, sources
from held_out_workflow import ROOT, read_rows, write_rows


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.bank = ROOT / "research-pack/held-out-draft/run-list.csv"
        self.issued = Path(tmp.name) / "review"
        domain_review.prepare(self.bank, self.issued)
        self.returned = self.issued / "reviewer/review.csv"
        self.rows = list(sources(self.bank, self.issued).values())
        self.pairs = Path(tmp.name) / "pairs.csv"
        count = len(list(read_rows(self.returned, domain_review.FIELDS)))
        self.design = (count, len(self.rows))

    def report(self):
        write_rows(self.pairs, FIELDS, self.rows)
        return audit(self.bank, self.issued, self.returned, self.pairs, design=self.design)

    def test_unresolved_and_wrong_design(self):
        result = self.report()
        self.assertGreater(result["pairs"], 0)
        self.assertEqual(result["unresolved_pairs"], result["pairs"])
        self.assertEqual(result["dispositions"], {"incomplete": self.design[0]})
        with self.assertRaisesRegex(ValueError, "count"):
            audit(self.bank, self.issued, self.returned, self.pairs)

    def test_stale_source_or_duplicate(self):
        self.rows[0]["E2"] += " changed"
        with self.assertRaisesRegex(ValueError, "mapping"):
            self.report()
        self.rows.append(self.rows[0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.report()

    def test_documented_pair_does_not_complete_independent_review(self):
        for row in self.rows:
            row.update(same_observation="yes", constraints_fixed="yes", action_changes="yes",
                       disposition="accept", rationale="Fixture rationale", confirmation_ref="test")
        self.assertEqual(self.report()["unresolved_pairs"], 0)
        self.rows[0]["confirmation_ref"] = "pending"
        self.assertEqual(self.report()["unresolved_pairs"], 1)
        self.rows[0]["confirmation_ref"] = "test"
        self.rows[0]["action_changes"] = "no"
        self.assertEqual(self.report()["unresolved_pairs"], 1)
