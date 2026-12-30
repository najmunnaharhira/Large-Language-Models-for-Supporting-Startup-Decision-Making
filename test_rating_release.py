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
