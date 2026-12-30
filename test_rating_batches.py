import random
import unittest
from collections import Counter, defaultdict

from rating_batches import ARMS, PAIR, schedule, masked_order


def fixture():
    jobs = []
    for i in range(78):
        for variant in PAIR if i < 39 else ("single",):
            for arm in ARMS:
                jobs.append(dict(request_id=str(len(jobs)), model_snapshot="fixture",
                                 repeat="1", base_case=str(i), variant=variant,
                                 packet_id=f"{i}-{variant}", condition=arm))
    return jobs


class BatchTests(unittest.TestCase):
    def test_full_design(self):
        jobs = fixture()
        index = {j["request_id"]: j for j in jobs}
        for seed in range(30):
            batches = schedule(jobs, index, random.Random(seed))
            self.assertEqual(len(batches), 13)
            positions = defaultdict(list)
            for i, batch in enumerate(batches):
                self.assertEqual(len(batch), 27)
                for k in range(0, 27, 9):
                    cells = Counter((index[x]["condition"], index[x]["variant"])
                                    for x in batch[k:k+9])
                    self.assertEqual(len(cells), 9)
                for x in batch:
                    positions[index[x]["base_case"]].append(i)
            self.assertCountEqual(sum(batches, []), list(index))
            for indices in positions.values():
                self.assertTrue(all(b-a >= 2 for a, b in zip(indices, indices[1:])))

    def test_no_backfill_or_reordering(self):
        jobs = fixture()
        ids = {j["request_id"] for j in jobs}
        full = schedule(jobs, ids, random.Random(2))
        subset = ids - set(full[1]) - set(full[0][:5])
        actual = schedule(jobs, subset, random.Random(2))
        self.assertEqual(actual[1], [])
        self.assertEqual(actual, [[x for x in batch if x in subset] for batch in full])

    def test_label_only_and_independent(self):
        jobs = fixture()
        records = {j["request_id"]: {"R1": {"output_id": f"R1-{i:06d}"}} for i,j in enumerate(jobs, 1)}
        first = masked_order(jobs, records, "R1", random.Random(3))
        self.assertEqual(len(first), 351)
        self.assertTrue(all(label.startswith("R1-") for _,label in first))
        self.assertNotEqual(first, masked_order(jobs, records, "R1", random.Random(4)))

    def test_invalid_design(self):
        for key, value in (("request_id", "1"), ("packet_id", "bad"),
                           ("model_snapshot", "unexpected"), ("repeat", "2"),
                           ("condition", "unknown"), ("variant", "wrong")):
            jobs = fixture()
            jobs[0][key] = value
            with self.assertRaises(ValueError):
                schedule(jobs, [])
