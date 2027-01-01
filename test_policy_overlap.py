import unittest
from itertools import product

from policy_overlap import evaluate, pairs, public_example, score, targets
from policy_selection import decisions, independent


class OverlapTests(unittest.TestCase):
    def setUp(self):
        self.rows = public_example()
        self.plan = list(pairs(self.rows))

    def test_compare_independent_panel(self):
        old = independent(self.rows)
        result = evaluate(self.rows)["first"]
        self.assertEqual(result["presentations"], old["planned"])
        self.assertEqual(result["blind_exact_bound"], old["first_policy_vectors"])
        for pair in self.plan:
            (x, y), limits, op = pair
            c = dict(x=x, y=y, limits=limits, op=op)
            self.assertEqual(targets(pair), tuple(decisions(c, i) for i in range(2)))

    def test_exhaustive_blind_bound(self):
        vectors = list(product(range(2), repeat=2))
        exact = crossing = 0
        for pair in self.plan:
            truth = targets(pair)
            exact += max(truth.count(v) for v in vectors)
            crossing += max(sum((a != b) == flag for a, b in truth) for flag in (0, 1))
        result = evaluate(self.rows)["first"]
        self.assertEqual((exact, crossing), (320, 384))
        self.assertEqual((result["blind_exact_bound"], result["blind_crossing_bound"]),
                         (exact, crossing))
        self.assertEqual(result["informative_both_exact"], 0)

    def test_wrong_policy_can_pass_crossing(self):
        result = evaluate(self.rows)["wrong"]["strata"]
        self.assertEqual(result["opposite_actions"]["both_crossings"], 64)
        self.assertEqual(result["opposite_actions"]["exact"], 0)
        self.assertEqual(result["same_actions"]["both_exact"], 64)

    def test_record_and_policy_permutations(self):
        for pair in self.plan:
            x, t, op = pair
            self.assertEqual(targets((x, t[::-1], op)), targets(pair)[::-1])
            self.assertEqual(targets((x[::-1], t, op)), tuple(v[::-1] for v in targets(pair)))

    def test_perfect_and_incomplete(self):
        perfect = score(self.rows, map(targets, self.plan))
        self.assertEqual(perfect["informative_both_exact"], 192)
        partial = score(self.rows, ((targets(p)[0], None) for p in self.plan))
        self.assertEqual(partial["informative_pairs"], 192)
        self.assertEqual(partial["informative_both_exact"], 0)
        self.assertEqual(sum(s["missing"] for s in partial["strata"].values()), 256)

    def test_independent_draws_and_shared_randomness(self):
        from fractions import Fraction
        # p and q are the masses on the two distinct correct vectors.
        products = [Fraction(p*q, 400) for p in range(21) for q in range(21-p)]
        self.assertEqual(max(products), Fraction(1, 4))
        # A fair coin can instead assign opposite guesses without replacement.
        a, b = (0, 0), (1, 0)
        draws = [(a, b), (b, a)]
        self.assertEqual(sorted(x for x, _ in draws), sorted(y for _, y in draws))
        self.assertEqual(sum(draw == (a, b) for draw in draws), 1)

    def test_invalid_answers(self):
        for bad in ([], [None], [(None, None)]*257, [((True, 0), None)], [((0, 2), None)]):
            with self.assertRaises(ValueError):
                score(self.rows, bad)
