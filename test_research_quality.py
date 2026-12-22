"""Regression checks for diagnostic scoring, leakage flags and decision-type sensitivity."""

import tempfile
import unittest
from collections import Counter
from pathlib import Path

from analyze_decision_types import clustered
from conflict_probe import CASES, VARIANTS, jobs, score
from extraction_probe import decide, traceable
from held_out_workflow import ARMS, KEY, ROOT, write_rows
from screen_case_overlap import screen, shingles


class QualityTest(unittest.TestCase):
    def test_targets_and_format(self):
        balanced = list(jobs(True))
        self.assertEqual(len(balanced), 18)
        for arm in ("grounded", "conditional"):
            labels = Counter(row["target"][2] for row in balanced if row["arm"] == arm)
            self.assertEqual(labels, {"A": 3, "B": 3, "C": 3})
        for row in list(jobs()) + balanced:
            x, y, code = row["target"]
            packet = row["request"]["messages"][0]["content"].split("\n\n")[1]
            if row["case"] == "renewal":
                self.assertEqual(y, 2 * int(packet.split("cutoff shows ")[1].split()[0]))
                choice = "renew" if y >= 60 else "reconcile"
            elif row["case"] == "freight":
                self.assertEqual(y, 80 + int(packet.split("freight alone at ")[-1].split()[0]))
                choice = "standard" if y > 500 else "reconcile"
            else:
                self.assertEqual(y, int(packet.split("identical test shows ")[1].split()[0]) - 15)
                choice = "local" if y <= 45 else "reconcile"
            self.assertIn(code + "=" + choice, packet)
        self.assertFalse(score('{"x":true,"y":2,"action":"C"}', [1, 2, "C"])["values_ok"])
        self.assertFalse(score('{"action":"A","action":"C"}', [1, 2, "C"])["action_ok"])
        result = score('{"action":"B","x":1,"y":2,"ids":"E2 E3 E9"}', [1, 2, "B"])
        self.assertTrue(result["unknown_id"] and result["values_and_action"])

    def test_programmed_decisions(self):
        for job in jobs(True):
            case = job["case"]
            raw = CASES[case][1]
            index = VARIANTS.index(job["variant"])
            self.assertEqual(decide(case, raw[0], raw[index]), job["target"])
        self.assertEqual(decide("renewal", 29, 28), [58, 56, "B"])
        self.assertEqual(decide("freight", 420, 420), [500, 500, "C"])
        self.assertEqual(decide("battery", 61, 61), [46, 46, "A"])

    def test_known_overlap(self):
        self.assertEqual(shingles("E1. 15 confirmed shop orders"), shingles("E3: 42 CONFIRMED shop orders"))
        report = screen(ROOT / "research-pack/held-out-draft/run-list.csv")
        exact = [row for row in report["flags"] if row["reference"] == "public/" + row["packet"]]
        self.assertEqual(len(exact), 9)

    def test_source_check(self):
        packet = CASES["freight"][0].format(420)
        self.assertTrue(traceable(packet, 450, 420))
        self.assertFalse(traceable(packet, 80, 420))
        self.assertFalse(traceable(packet, 450, 450))
        self.assertFalse(traceable(packet, 45, 42))
        self.assertFalse(traceable(packet.replace("420", "420.75"), 450, 420))

    def test_type_weights_and_missingness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan, outcomes, types = root / "plan", root / "outcomes", root / "types"
            rows, scores, mapping = [], [], []
            for family, group, difference in (("a", "X", 2), ("b", "X", 2),
                                               ("c", "Y", -1), ("d", "Y", None)):
                mapping.append(dict(base_case=family, decision_type=group))
                for arm in sorted(ARMS):
                    key = dict(zip(KEY, ("fixture", family, family, "1", arm)))
                    rows.append(dict(key, variant="single"))
                    value = 3
                    if arm == "structured":
                        value = "" if difference is None else 3 + difference
                    scores.append(dict(key, status="completed", R1=value, R2=value))
            for path, records in ((plan, rows), (outcomes, scores), (types, mapping)):
                write_rows(path, records[0].keys(), records)
            result = clustered(plan, outcomes, types, 42)["fixture"]
            self.assertEqual(result["family_weighted_difference"], 1)
            self.assertEqual(result["equal_type_difference"], 0.5)
            self.assertEqual(result["complete_types_difference"], 2)
            self.assertEqual(result["leave_one_type_out"], {"X": -1, "Y": 2})
            self.assertEqual(result["coverage"]["Y"], {"planned": 2, "observed": 1})
