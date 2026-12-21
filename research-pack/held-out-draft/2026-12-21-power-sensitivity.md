# Alternate bounded-distribution planning sensitivity
21 December 2026 — design simulation only, not experimental observations.

Assumed family difference support and probability:
- low: [-1,0,1,2], [.10,.40,.40,.10], SD 0.8062
- middle: [-2,-1,0,1,2,3], [.12,.15,.23,.23,.15,.12], SD 1.5133
- high: [-3,-2,-1,0,1,2,3,4], [.06,.10,.14,.20,.20,.14,.10,.06], SD 1.8574
All have mean 0.50 and lie within the possible [-4,4] range. These are design assumptions, not fitted distributions. At each combination of 3 scenarios, 3 sizes and 2 missingness mechanisms, simulate 1500 trials, each with 2000 multinomial bootstrap draws on retained family scores. Seed 42. Success: lower 2.5th percentile > 0. Production analysis remains 10,000 draws per registered plan.

| Variability | 33 families | 78 families | 141 families |
|---|---:|---:|---:|
| Low | 91.60% | 99.80% | 100.00% |
| Middle | 43.20% | 80.27% | 95.93% |
| High | 32.47% | 59.87% | 85.00% |

Independent 90% retention scenario; 1500 trials per cell. Monte Carlo SE at middle/78 is 0.0103 (approximately one percentage point). Rounded 100% does not establish certainty.

Selective stress: retention is 80% below the true mean and 100% above, still 90% overall by symmetry. Middle/78 yields a 93.80% positive-interval rate, but mean complete-case effect 0.6384 versus true 0.50; this is informative-missingness bias, not trustworthy extra power. Report bounds and missingness by arm.

The 78-family candidate is supported in the middle assumption only. Under higher variability, 141 is a safer planning option; no final choice is authorized. This simulation does not size the secondary conflict contrast, establish real retention, or replace independent domain review.
