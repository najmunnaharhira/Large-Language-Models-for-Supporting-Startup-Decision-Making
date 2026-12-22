"""Illustrative 95% half-widths for the paired decision-response contrast."""

from math import ceil, sqrt
from statistics import NormalDist


def half_width(families, discordance, retention, design_effect):
    # For one rater, D is -1, 0 or 1. E[D^2] equals the discordance rate.
    # Averaging raters cannot increase the bound under equal marginal rates.
    return NormalDist().inv_cdf(0.975) * sqrt(discordance * design_effect / (families * retention))


if __name__ == "__main__":
    for discordance in (0.10, 0.25, 0.50):
        for design_effect in (1.0, 1.5):
            width = half_width(39, discordance, 0.90, design_effect)
            needed = ceil((half_width(1, discordance, 0.90, design_effect) / 0.10) ** 2)
            print(f"{discordance:.0%}  {design_effect:.1f}  {width:.1%}  {needed}")
