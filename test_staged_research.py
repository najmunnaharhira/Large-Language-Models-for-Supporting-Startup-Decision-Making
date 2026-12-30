import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import screen_staged_research as guard


class StagedResearch(unittest.TestCase):
    def test_restricted_paths_and_archives(self):
        for name in ("ETHICS-private-v1/note.md", "case/V0089.md", "consent-signed.txt",
                     "review.zip", "domain-return.csv", "staged-evidence-R2-scores.csv"):
            self.assertTrue(guard.classify(name, b""))
        self.assertFalse(guard.classify("analysis.py", b"print('example')"))

    def test_renamed_table_and_json(self):
        for data in (b"\xef\xbb\xbfRATER_ID, response_id\n", b"r1\tR2\tcondition",
                     b"packet_id;rule", b'[{"text":"x","sha256":"y"}]',
                     b'{"a":{"consent_ref":"sensitive"}}', b"\x00"):
            self.assertTrue(guard.classify("notes.txt", data))

    def test_index_not_working_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            def run(*args):
                return subprocess.check_output(["git", *args], cwd=folder)
            run("init", "-q")
            p = Path(folder)/"innocent.txt"
            p.write_text("review_id,packet_sha256\nprivate,example\n")
            run("add", "innocent.txt")
            p.write_text("clean")
            with patch.object(guard, "git", run):
                report = guard.screen()
                self.assertEqual(report["review_required"], {"review table": 1})
                self.assertNotIn("private", json.dumps(report))
                self.assertNotIn("innocent", json.dumps(report))
                run("add", "innocent.txt")
                self.assertEqual(guard.screen()["review_required"], {})
