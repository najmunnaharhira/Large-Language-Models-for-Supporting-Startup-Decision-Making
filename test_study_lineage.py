"""Disposable software fixtures for local collector receipts and masked joins."""
import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import held_out_workflow as w
import verify_study_lineage as audit
import analyze_completion_sensitivity as sensitivity


def read(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


class LineageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        self.study = study = root/"fixture"
        bank = w.ROOT/"research-pack/held-out-draft/run-list.csv"
        protocol = root/"protocol.md"
        protocol.write_text("Synthetic test only.")
        rules = root/"rules.csv"
        w.write_rows(rules, ("packet_id", "rule"),
                     [dict(packet_id=k, rule="Example rule") for k in w.read_bank(bank)])
        w.freeze(bank, protocol, study, ["test-model"], 1, rules)
        self.digest = w.sha256(study/"freeze.json")
        (study/"attempts").mkdir()
        receipts = []
        for i, job in enumerate(read(study/"private-assignments.csv")):
            ident = job["request_id"]
            text = (study/job["request_path"]).read_text(encoding="utf8")
            log = dict(id=ident, prompt_sha256=hashlib.sha256(text.encode()).hexdigest(),
                       started="2026-01-01T00:00:00.000Z", duration_ms=100, attempt=1)
            if i < 2:
                self.save(ident, 1, dict(log, error="Example fault"))
                log["attempt"] = 2
            if i == 0:
                self.save(ident, 2, dict(log, text=""))
                receipts.append(dict(request_id=ident, status="missing_output", attempts=2))
                continue
            answer = f"Example reply {i}."
            end = "maxTokens" if i == 2 else "eogToken"
            self.save(ident, log["attempt"], dict(log, text=answer, finish=end,
                      tokens=dict(usedInputTokens=100, usedOutputTokens=5)))
            (study/"responses"/(ident+".txt")).write_bytes(answer.encode())
            receipts.append(dict(request_id=ident, status="completed", attempts=log["attempt"],
                                 refusal=int(i==3), finish_reason=end))
        w.write_rows(study/"collection.csv", w.COLLECTION_FIELDS, receipts)
        w.mask(study)
        self.ratings, self.decisions = [], []
        for rater in ("R1", "R2"):
            folder = study/"annotation"/rater
            marks = read(folder/"ratings.csv")
            checks = read(folder/"decisions.csv")
            for row in marks:
                row["evidence"] = "3" if rater=="R1" else "4"
            for row in checks:
                row.update(recognition=1, feasibility=1, decision_pass=1, evidence_ids="E1",
                           advised_action="example", supporting_quote="Example reply", rationale="Example")
            self.ratings.append(root/(rater+"-ratings.csv"))
            self.decisions.append(root/(rater+"-decisions.csv"))
            w.write_rows(self.ratings[-1], w.RETURN_FIELDS, reversed(marks))
            w.write_rows(self.decisions[-1], w.DECISION_FIELDS, reversed(checks))
        w.join(study,self.ratings)
        w.join(study,self.decisions,decisions=True)

    def save(self, ident, number, record):
        (self.study/"attempts"/f"{ident}-{number}.json").write_text(json.dumps(record))

    def verify(self):
        return audit.verify(self.study,self.digest,self.ratings,self.decisions)

    def test_totals_and_privacy(self):
        report = self.verify()
        groups = report["collection"]["test-model"]
        for metric, value in [("planned",27), ("completed",26), ("missing",1), ("refusals",1),
                              ("retries",2), ("at_limit",1), ("duration_ms_all_attempts",2900),
                              ("usedInputTokens",2600), ("usedOutputTokens",130)]:
            self.assertEqual(sum(x[metric] for x in groups.values()),value)
        self.assertTrue(report["decision_join_checked"])
        for private in ("Example reply","J000001","R1-", "E1"):
            self.assertNotIn(private,json.dumps(report))

    def test_changed_join_preserves_valid_scale(self):
        for filename, value in (("outcomes.csv","5"),("decision-ratings.csv","0")):
            path = self.study/filename
            original = path.read_bytes()
            rows = read(path)
            next(r for r in rows if r["R1"])["R1"] = value
            w.write_rows(path,tuple(rows[0]),rows)
            with self.assertRaisesRegex(ValueError,"Joined score"):
                self.verify()
            path.write_bytes(original)

    def test_crosscheck_primary(self):
        report = sensitivity.analyze(self.study,self.digest,self.ratings,self.decisions)
        original = report["sensitivity"]["test-model"]["scenarios"]["all_completed"]
        self.assertEqual(original["mean_difference"],0)
        self.assertGreaterEqual(original["eligible_families"],5)

    def test_filter_can_change_sample_and_mean(self):
        rows = [("x","a",1,(2,4),True,False), ("x","a",2,(3,3),False,False),
                ("x","b",1,(3,4),False,False), ("y","c",1,(4,2),False,True),
                ("z","d",1,(3,5),True,True), ("z","e",1,None,False,False)]
        report = sensitivity.summarize(rows)
        self.assertEqual(report["matched_before_family_filter"]["both_flags"],1)
        results = report["scenarios"]
        self.assertEqual(results["all_completed"]["mean_difference"],-.5)
        self.assertEqual(results["all_completed"]["used_repeats"],4)
        self.assertEqual(results["neither_at_limit"]["mean_difference"],-.75)
        self.assertEqual(results["neither_refused"]["mean_difference"],1)
        self.assertEqual(results["neither_flagged"]["mean_difference"],.5)
        self.assertEqual(results["neither_flagged"]["original_mean_on_retained_families"],1)
        self.assertEqual(results["neither_flagged"]["lost_families"],1)
        empty = sensitivity.summarize(rows[3:4])["scenarios"]["neither_flagged"]
        self.assertIsNone(empty["mean_difference"])

    def test_wrong_reference_and_edited_prompt(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            audit.verify(self.study,"0"*64)
        (self.study/"requests/J000001.txt").write_text("Different prompt")
        with self.assertRaisesRegex(ValueError,"Frozen artifact"):
            self.verify()

    def test_unexpected_retry(self):
        log = json.loads((self.study/"attempts/J000002-2.json").read_bytes())
        self.save("J000002",1,dict(log,attempt=1))
        with self.assertRaisesRegex(ValueError,"retried"):
            self.verify()

    def test_missing_decision_file_and_pending(self):
        with self.assertRaisesRegex(ValueError,"decision returns"):
            audit.verify(self.study,self.digest,self.ratings)
        (self.study/"attempts/J000009-2.pending").touch()
        with self.assertRaisesRegex(ValueError,"pending"):
            self.verify()

    def test_response_and_token_mismatch(self):
        log = json.loads((self.study/"attempts/J000002-2.json").read_bytes())
        self.save("J000002",2,dict(log,text="Another response"))
        with self.assertRaisesRegex(ValueError,"Saved response"):
            self.verify()
        log["tokens"]["usedInputTokens"] = -1
        self.save("J000002",2,log)
        with self.assertRaisesRegex(ValueError,"token count"):
            self.verify()
