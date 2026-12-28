import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_pair_review as pair
import domain_review as domain
import held_out_workflow as w
import reconcile_review as rr
from workflow import render_prompt


class ReviewBinding(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = self.root = Path(temp.name)
        self.study = root/"study"
        self.archive = root/"archive"
        self.archive.mkdir()
        public = w.ROOT/"research-pack/held-out-draft"
        shutil.copytree(public/"packets", root/"packets")
        bank = self.bank = root/"run-list.csv"
        shutil.copyfile(public/bank.name, bank)
        issued = root/"issued"
        domain.prepare(bank, issued)
        packets = w.read_bank(bank)
        families = sorted({case for case, _, _ in packets.values()})
        w.write_rows(root/"decision-types.csv", ("base_case", "decision_type"),
                     [dict(base_case=c, decision_type=str(i//3)) for i,c in enumerate(families)])
        rows = list(pair.sources(bank, issued).values())
        w.write_rows(root/"coordinator-pair-check.csv", pair.FIELDS, rows)
        for row in rows:
            row.update(same_observation="yes", constraints_fixed="yes", action_changes="yes",
                       disposition="accept", rationale="Synthetic rationale", confirmation_ref="fixture")
        w.write_rows(self.archive/"pair-review.csv", pair.FIELDS, rows)
        self.blank = issued/"reviewer/review.csv"
        forms = list(w.read_rows(self.blank, domain.FIELDS))
        for form in forms:
            form.update({k: "fixture" for k in domain.FIELDS[2:]})
            form["disposition"] = "accept"
        w.write_rows(self.archive/"domain-return.csv", domain.FIELDS, forms)
        self.protocol = root/"draft.md"
        self.protocol.write_text("Software fixture", encoding="utf8")
        self.rules = root/"rules.csv"
        w.write_rows(self.rules, ("packet_id","rule"),
                     [dict(packet_id=k, rule="Fixture rule") for k in packets])
        self.freeze(self.study)
        for name in ("protocol.md", "severity.md", "rubric.md", "decision-rules.csv"):
            shutil.copyfile(self.study/name, self.archive/name)
        hashes = sorted(hashlib.sha256(render_prompt(arm, body).encode()).hexdigest()
                        for _, _, body in packets.values() for arm in w.ARMS)
        token = hashlib.sha256("\n".join(hashes).encode()).hexdigest()
        for name in ("original", "corrected"):
            (self.archive/(name+".bound.probe.json")).write_text(
                '{"promptSet":"' + token + '"}', encoding="ascii")
        # The real report comparison has its own model-specific tests.
        compare = patch.object(rr, "check_probes")
        compare.start()
        self.addCleanup(compare.stop)

    def freeze(self, dest):
        w.freeze(self.bank, self.protocol, dest, [rr.CANDIDATE], 1, self.rules)

    def run_check(self, study=None):
        return rr.reconcile(self.root, study or self.study, self.archive, (9, 3))

    def test_digest_catches_edited_review(self):
        reference = self.run_check()
        rr.verify(self.root, self.study, self.archive, reference, (9, 3))
        form = self.archive/"domain-return.csv"
        form.write_bytes(form.read_bytes().replace(b"fixture", b"amended", 1))
        with self.assertRaisesRegex(ValueError, "version changed"):
            rr.verify(self.root, self.study, self.archive, reference, (9, 3))

    def test_valid_freeze_with_unreviewed_content(self):
        packet = next((self.root/"packets").glob("*.md"))
        old = packet.read_bytes()
        packet.write_bytes(old + b"\nAdditional constraint.\n")
        other = self.root/"different"
        self.freeze(other)
        packet.write_bytes(old)
        with self.assertRaisesRegex(ValueError, "Reviewed packet"):
            self.run_check(other)

    def test_other_rules(self):
        path = self.archive/"decision-rules.csv"
        path.write_bytes(path.read_bytes().replace(b"Fixture", b"Changed"))
        with self.assertRaisesRegex(ValueError, "archive differs"):
            self.run_check()

    def test_stale_probe(self):
        (self.archive/"corrected.bound.probe.json").write_text('{"promptSet":"old"}')
        with self.assertRaisesRegex(ValueError, "preview differs"):
            self.run_check()

    def test_prefilled_review(self):
        forms = list(w.read_rows(self.blank, domain.FIELDS))
        forms[0]["reason"] = "Suggested answer"
        w.write_rows(self.blank, domain.FIELDS, forms)
        with self.assertRaisesRegex(ValueError, "proposed answers"):
            self.run_check()

    def test_coordinator_notes_in_review_directory(self):
        (self.blank.parent/"notes.md").write_text("Private notes")
        with self.assertRaisesRegex(ValueError, "Unexpected files"):
            self.run_check()

    def test_placeholder_in_return(self):
        path = self.archive/"domain-return.csv"
        path.write_bytes(path.read_bytes().replace(b"fixture", b"pending", 1))
        with self.assertRaisesRegex(ValueError, "placeholders"):
            self.run_check()

    def test_scoring_key_discloses_case_id(self):
        self.rules.write_bytes(self.rules.read_bytes().replace(b"Fixture", b"V0001"))
        other = self.root/"unmasked"
        self.freeze(other)
        shutil.copyfile(other/"decision-rules.csv", self.archive/"decision-rules.csv")
        with self.assertRaisesRegex(ValueError, "identifying"):
            self.run_check(other)
