import csv
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import patch

from prepare_calibration import prepare, EXAMPLES
from release_ratings import release, RATERS
import held_out_workflow as w


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "practice"
        prepare(self.root)
        self.study = self.root / "fixture"
        self.returns = []
        for rater in RATERS:
            path = self.study / "annotation" / rater / "ratings.csv"
            rows = list(w.read_rows(path, w.RETURN_FIELDS))
            for row in rows:
                row["evidence"] = "3"
            result = self.root / f"{rater}.csv"
            w.write_rows(result, w.RETURN_FIELDS, rows)
            self.returns.append(result)

    def test_first_pass(self):
        for r in RATERS:
            with ZipFile(self.root / "first" / f"PRACTICE-{r}-evidence.zip") as z:
                self.assertIsNone(z.testzip())
                rows = list(csv.DictReader(z.read("ratings.csv").decode("utf-8-sig").splitlines()))
                self.assertEqual(len(rows), 6)
                self.assertEqual({row["evidence"] for row in rows}, {""})
                labels = {row["output_id"] for row in rows}
                self.assertEqual(labels, {f"{r}-{i:06d}" for i in range(1,7)})
                self.assertEqual(set(z.namelist()), {"START.txt","ratings.csv"} |
                                 {f"{k}/{f}" for k in labels for f in ("case.md","response.txt")})
                self.assertEqual({z.read(f"{k}/response.txt").decode() for k in labels},
                                 {s for group in EXAMPLES.values() for s in group})
                self.assertIn(b"PRACTICE ONLY", z.read("START.txt"))

    def test_lock_and_export(self):
        dest = self.root / "second"
        release(self.study, dest, practice=True, returns=self.returns)
        for r, path in zip(RATERS, self.returns):
            self.assertEqual((dest/f"{r}-initial.csv").read_bytes(), path.read_bytes())
            with ZipFile(dest/f"PRACTICE-{r}-followup.zip") as z:
                self.assertEqual(sum(n.endswith("decision-rule.md") for n in z.namelist()), 6)
                self.assertNotIn("ratings.csv", z.namelist())
                self.assertIn("claims.csv", z.namelist())
        with self.assertRaises(FileExistsError):
            release(self.study, dest, practice=True, returns=self.returns)

    def test_wrong_mode_blank_or_swapped(self):
        dest = self.root / "invalid"
        with self.assertRaises(ValueError):
            release(self.study, dest)
        blank = [self.study/"annotation"/r/"ratings.csv" for r in RATERS]
        for invalid in (blank, self.returns[::-1], [self.returns[0]]):
            with self.assertRaises(ValueError):
                release(self.study, dest, practice=True, returns=invalid)
            self.assertFalse(dest.exists())

    def test_optional_schedule(self):
        dest = self.root / "scheduled"
        with self.assertRaisesRegex(ValueError, "351 jobs"):
            release(self.study, dest, practice=True, balanced=True)
        self.assertFalse(dest.exists())

        def order(jobs, records, rater):
            labels = sorted(row[rater]["output_id"] for row in records.values())
            return [(1 + i//3, label) for i, label in enumerate(reversed(labels))]

        for stage, returns in (("evidence", None), ("followup", self.returns)):
            folder = self.root/stage
            with patch("release_ratings.masked_order", side_effect=order):
                release(self.study, folder, practice=True, returns=returns, balanced=True)
            for r in RATERS:
                with ZipFile(folder/f"PRACTICE-{r}-{stage}.zip") as z:
                    def rows(name):
                        return list(csv.DictReader(z.read(name).decode("utf-8-sig").splitlines()))
                    schedule = rows("schedule.csv")
                    self.assertEqual(set(schedule[0]), {"batch", "output_id"})
                    ids = [row["output_id"] for row in schedule]
                    self.assertEqual(ids, [f"{r}-{i:06d}" for i in range(6,0,-1)])
                    files = ["ratings.csv"] if returns is None else ["decisions.csv", "audit.csv"]
                    for name in files:
                        self.assertEqual(ids, [row["output_id"] for row in rows(name)])

    def test_changed_rule(self):
        rule = self.study/"annotation/R1/R1-000001/decision-rule.md"
        rule.write_text("changed")
        with self.assertRaisesRegex(ValueError, "Masked rule"):
            release(self.study, self.root/"invalid", practice=True, returns=self.returns)

    def test_linked_release_and_canonical_instructions(self):
        first = self.root/"first"
        receipt = first/"private-evidence-receipt.json"
        reference = w.sha256(receipt)
        for r in RATERS:
            for name in ("README.md", "audit-guide.md"):
                (self.study/"annotation"/r/name).write_text("PRIVATE COORDINATOR ENTRY")
            with ZipFile(first/f"PRACTICE-{r}-evidence.zip") as z:
                self.assertNotIn(receipt.name, z.namelist())
        dest = self.root/"verified"
        release(self.study, dest, practice=True, returns=self.returns,
                evidence_archive=first, evidence_sha256=reference)
        self.assertEqual((dest/"private-parent-receipt.sha256").read_text().strip(), reference)
        for r in RATERS:
            with ZipFile(dest/f"PRACTICE-{r}-followup.zip") as z:
                self.assertNotIn(b"PRIVATE COORDINATOR", z.read("START.txt"))
                self.assertIn(b"Score recognition", z.read("START.txt"))
                self.assertEqual(z.read("audit-guide.md"), w.audit_instructions(self.study).encode())
                self.assertNotIn("private-parent-receipt.sha256", z.namelist())

    def test_changed_evidence_package(self):
        first = self.root/"first"
        reference = w.sha256(first/"private-evidence-receipt.json")
        with ZipFile(first/"PRACTICE-R1-evidence.zip", "a") as z:
            z.writestr("extra.txt", "Synthetic unexpected entry")
        with self.assertRaisesRegex(ValueError, "archive or study"):
            release(self.study, self.root/"bad", practice=True, returns=self.returns,
                    evidence_archive=first, evidence_sha256=reference)
        self.assertFalse((self.root/"bad").exists())

    def test_changed_key_and_receipt(self):
        first = self.root/"first"
        path = first/"private-evidence-receipt.json"
        reference = w.sha256(path)
        key = self.study/"annotation/private-rating-key.csv"
        lines = key.read_bytes().splitlines(keepends=True)
        key.write_bytes(b"".join([lines[0], *reversed(lines[1:])]))
        with self.assertRaisesRegex(ValueError, "archive or study"):
            release(self.study, self.root/"bad", practice=True, returns=self.returns,
                    evidence_archive=first, evidence_sha256=reference)
        path.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "receipt digest"):
            release(self.study, self.root/"bad", practice=True, returns=self.returns,
                    evidence_archive=first, evidence_sha256=reference)

    def test_no_partial_link(self):
        for options in ({"evidence_archive": self.root/"first"}, {"evidence_sha256": "0"*64}):
            with self.assertRaisesRegex(ValueError, "Supply both"):
                release(self.study, self.root/"bad", practice=True, returns=self.returns, **options)

    def test_payload_swap_after_validation(self):
        import release_ratings as exporter
        original = exporter.verify_payload
        def swapped(path, study, labels, requests, *args):
            requests[labels[0]], requests[labels[1]] = requests[labels[1]], requests[labels[0]]
            return original(path, study, labels, requests, *args)
        with patch.object(exporter, "verify_payload", side_effect=swapped):
            with self.assertRaisesRegex(ValueError, "Exported"):
                release(self.study, self.root/"swapped", practice=True)
        self.assertFalse((self.root/"swapped").exists())
