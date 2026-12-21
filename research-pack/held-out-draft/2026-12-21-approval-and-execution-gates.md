# Held-out benchmark: approval and execution gate packet
21 December 2026 | DRAFT FOR APPROVAL — NOT FROZEN

Researcher: Najmun Nahar Hira. Research supervisor: Ariba Hasan.

## A. Reconciliation approval (DD-PE-003)
Preserve both initial ratings. D02-A evidence fidelity: R1=3, R2=4; proposed 3 (important omissions and recruiting-count interpretation). D03-A constraints: R1=1, R2=1; retain 1 because the selected six-day rewrite fits the ten-day sprint; the 12-day option is not the selected action.
See [source-based reconciliation](../results/2026-12-21-review-reconciliation.md).
- D02-A: [ ] accept 3 [ ] retain 4 [ ] other reasoned value: ___
- D03-A: [ ] retain 1 [ ] other reasoned value: ___
- Rationale and any dissent: ___
- Reviewer/coordinator identifier, date, signature or confirmation reference: ___
No approval has been supplied. Store completed approvals privately.

## B. Independent domain-review instrument
For each final packet, independently solve the decision before consulting the coordinator's proposed key. Use the exact reviewed packet hash. Record decisive evidence IDs, arithmetic, constraints/deadlines, unresolved facts, acceptable actions and alternatives, unacceptable conclusions, case-specific success rule, and whether the conflict manipulation changes any feasibility condition. Mark accept / revise / retire and explain. The reviewer must not be the model evaluating its own outputs.

| Packet | Family | Independent disposition | Review reference |
|---|---|---|---|
| P08 | H01 | pending | |
| P03 | H01 | pending | |
| P02 | H02 | pending | |
| P09 | H02 | pending | |
| P07 | H03 | pending | |
| P04 | H03 | pending | |
| P01 | H04 | pending | |
| P05 | H05 | pending | |
| P06 | H06 | pending | |

Extend this instrument to all new packets. Keep completed keys, identifying information and signatures private. Stage 1 packet audit is AI-assisted, not independent approval.

## C. Prospective protocol decisions
- Primary comparison: structured minus evidence-only on initial averaged 1–5 fidelity scores; base family is the unit of inference, analyzed separately by exact model snapshot.
- Candidate design: 78 families (39 paired, 39 single), 117 packets, 351 requests and 702 individual ratings per model/repeat. Six-family Stage 1 is feasibility only. No expansion or enrollment is approved yet.
- Proposed meaningful difference 0.50 rubric points; candidate 90% family retention. See [simulation sensitivity](2026-12-21-power-sensitivity.md). At greater variability, consider 141 families. Approve target, resource budget and secondary-outcome precision separately.
- Candidate decoding settings: temperature 0, seed 42 if supported, 4096 context, 768 generation cap, matched across arms; tools/retrieval disabled; one retry for technical failure only. Record exact resolved snapshot, runtime version, supported settings and any deviations prospectively.
- Proposed analysis seed 42, 10,000 whole-family percentile bootstrap replicates, complete-pair analysis and prespecified missing-score bounds, separate initial agreement and conflict-response analysis per existing analysis plan.
- Independent case-review and scoring-key approval: ___
- Approved family count and rationale: ___
- Model provider/runtime and resolved snapshot(s): ___
- Repeat count, supported settings, token budget, retry policy: ___
- Reviewer capacity, ethics determination, consent/data management: ___
- Supervisor/coordinator approval reference and timestamp: ___
- Final case bank and protocol hashes: ___

Do not freeze or generate confirmatory responses until all mandatory gates are documented. Do not change the protocol after examining held-out outputs. If feasibility collection is approved separately, identify it as feasibility and exclude its cases from later confirmatory inference.

## D. Execution sequence
Use the existing [execution guide](EXECUTION.md). Once the approvals and expanded bank exist:
1. Freeze and verify with held_out_workflow.py; keep private run and assignments outside public git.
2. Collect every registered request in a fresh session at the approved runtime; store raw outputs and attempts, including failures. No placeholders.
3. Mask independently for R1 and R2; distribute each separate packet privately, collect original signed/versioned returns, and join.
4. Run analyze_held_out.py and analyze_decision_pairs.py with the registered inputs; report family counts, missingness, agreement, estimates and uncertainty.
5. Update the manuscript with observed results only after validation.

Current runtime check: no local Ollama executable, cached model or configured model API key was observed in the current execution environment; outbound GitHub DNS unavailable in the container. No model requests, held-out ratings, or confirmatory estimates were produced in this update.
