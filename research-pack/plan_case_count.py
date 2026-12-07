"""Illustrative power for a positive lower percentile-bootstrap limit on paired case differences."""
from functools import lru_cache
from math import comb, sqrt


def probability(n, k, p):
    return comb(n, k) * p**k * (1 - p)**(n-k)


@lru_cache(None)
def positive_cutoff(n):
    # With symmetric +/- d outcomes the lower percentile exceeds zero when
    # fewer than 2.5% of resamples have at most half positive differences.
    for positives in range(n // 2 + 1, n + 1):
        p = positives / n
        if sum(probability(n, k, p) for k in range(n // 2 + 1)) < .025:
            return positives
    return n + 1


@lru_cache(None)
def conditional_power(n, p):
    if n < 2:
        return 0
    return sum(probability(n, k, p) for k in range(positive_cutoff(n), n + 1))


def power(enrolled, magnitude, target, retention):
    p = (1 + target / magnitude) / 2
    return sum(probability(enrolled, n, retention) * conditional_power(n, p)
               for n in range(2, enrolled + 1))


if __name__ == "__main__":
    print("magnitude,target,paired_sd,retention,first_n_at_80pct,power,previous_n_power")
    for magnitude in (1, 1.5, 2):
        target = .5
        for enrolled in range(2, 251):
            achieved = power(enrolled, magnitude, target, .9)
            if achieved >= .8:
                print(f"{magnitude},{target},{sqrt(magnitude**2-target**2):.3f},0.90,"
                      f"{enrolled},{achieved:.4f},{power(enrolled-1,magnitude,target,.9):.4f}")
                break
