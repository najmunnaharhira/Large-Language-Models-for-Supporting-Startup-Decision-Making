import json
import unittest
from collections import Counter, defaultdict
from pathlib import Path

import choice_rotation as letters
import choice_words as words


def oracle(case, record):
    if case == "renewal":
        return "renew" if 100 * record >= 60 * 50 else "cancel"
    if case == "freight":
        return "express" if record + 80 <= 500 else "standard"
    if case == "battery":
        return "remote" if record - 15 > 45 else "local"
    raise ValueError(case)


class ChoiceTests(unittest.TestCase):
    def test_arithmetic_and_balance(self):
        layouts = defaultdict(Counter)
        for module in (letters, words):
            for j in module.jobs():
                records = letters.CASES[j["case"]][1]
                row = letters.VARIANTS.index(j["variant"])
                a, b = (oracle(j["case"], x) for x in (records[0], records[row]))
                self.assertEqual(j["target"].split()[0], a if a == b else "reconcile")
                if module is letters:
                    k = next(k for k, v in j["mapping"].items() if v == j["target"])
                    pos = list(j["mapping"]).index(k)
                    layouts[j["case"], j["variant"]][k, pos] += 1
        self.assertEqual(len(layouts), 9)
        for counts in layouts.values():
            self.assertEqual(counts, Counter((a,p) for a in "ABC" for p in range(3)))

    def test_fixed_letter(self):
        result = letters.score([dict(text="B", finish="eogToken") for _ in letters.jobs()])
        self.assertEqual(result["counts"]["correct"], 27)
        self.assertEqual(result["stability"]["relabeled"]["changed_action"], 27)
        self.assertEqual(result["stability"]["moved_intact"]["same_action"], 27)
        self.assertEqual(result["stability"]["evidence_change"]["same_action"], 27)

    def test_perfect_and_invalid(self):
        rows = [dict(text=next(k for k,v in j["mapping"].items() if v == j["target"]),
                     finish="eogToken") for j in letters.jobs()]
        result = letters.score(rows)
        self.assertEqual(result["all_three_variants_correct"], 27)
        self.assertEqual(result["all_nine_layouts_correct"], 9)
        self.assertEqual(result["stability"]["evidence_change"]["changed_action"], 27)
        rows[0]["text"] += "."
        self.assertEqual(letters.score(rows)["counts"]["valid"], 80)
        with self.assertRaises(ValueError):
            letters.score(rows[:-1])
        rows = [dict(text=j["target"].upper(), finish="eogToken") for j in words.jobs()]
        self.assertEqual(words.score(rows)["total"]["correct"], 27)
        rows[0]["text"] += "!"
        self.assertEqual(words.score(rows)["total"]["correct"], 26)

    def test_replay(self):
        folder = Path(__file__).parent/"research-pack/results"
        for module, name in ((letters, "choice-rotation"), (words, "choice-words")):
            data = json.loads((folder/(name+".json")).read_bytes())
            self.assertEqual(data["plan_sha256"], letters.fingerprint(module.jobs()))
            self.assertEqual(data["model_sha256"], letters.MODEL_SHA256)
            self.assertEqual(data["results"], module.score(data["responses_in_job_order"]))
