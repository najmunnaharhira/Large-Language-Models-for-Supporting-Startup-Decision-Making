# Candidate bank v2 and cluster-aware planning sensitivity
21 December 2026 | Draft only; not frozen or approved.

The private replacement candidate has 78 AI-authored fictional families across 26 decision archetypes (three per archetype), 39 paired and 39 single families, 117 unique packet texts, 351 planned model requests and 702 potential individual ratings for one model/repeat. It excludes the previously published Stage 1 packets. Archetypes include deadline dependencies, denominator integrity, cash-flow timing, measurement validity, causal uncertainty, expected value and budget optimization. Some paired archetypes still share threshold reasoning; labels alone do not establish independence.

Repeatable structural validation passed: distinct packet and family identifiers, all three arms per packet, exact content hashes, E1–E4 completeness, E3-only changes between paired variants, and balanced archetype counts. Independent domain review remains outstanding. Proposed keys, exact packets, private mappings and blank review forms stay outside this public repository. A separate reviewer archive omits keys, run list and archetype mapping. The prior candidate Ollama collector was retained and passed Python syntax compilation; no live runtime or provider test was performed.

## Design sensitivity (simulation, not observations)
20,000 trials per cell; 12 cells. Assumed continuous normal family difference mean 0.50 and total SD 1.50, random archetype intercept, three families per archetype, independent 90% retention. Interval is a two-sided 95% t interval over equally weighted retained archetype means. Rate of positive lower limits is a planning proxy for power; it is not directly equivalent to the earlier family-bootstrap simulation, nor a bounded-rubric power calculation.

| Assumed ICC | 78 families / 26 archetypes | 117 / 39 | 141 / 47 |
|---|---:|---:|---:|
| 0 | 74.80% | 89.66% | 94.60% |
| 0.10 | 68.66% | 85.74% | 91.31% |
| 0.25 | 60.01% | 78.34% | 85.78% |
| 0.50 | 50.28% | 68.52% | 76.64% |

At ICC 0.25, 141 families is a candidate planning alternative only if additional substantively distinct archetypes can be authored and reviewed. No empirical variance, ICC or retention estimates exist. Additional clustering or informative missingness can weaken inference. Decide prospectively whether inference is conditional on fixed archetypes or generalizes across archetypes; for the latter consider archetype-level resampling and specify weights, missingness and secondary contrast precision. The existing analysis plan is unchanged pending approval.

No outreach to Ariba was sent. Independent domain review, reconciliation sign-off, ethics determination, final enrollment/protocol approval, freeze, actual model generation, independent ratings and confirmatory analysis all remain pending. Local runtime/API configuration was not available. No empirical results were fabricated.
