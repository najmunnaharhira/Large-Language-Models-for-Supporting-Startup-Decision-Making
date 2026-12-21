# Held-out benchmark readiness
21 December 2026 — preflight only; no model generations or independent held-out ratings collected.

## Stage 1 draft audit
Inspected all nine packet texts and the 27-row run list. Six base families, three paired and three single; all nine packets have baseline, evidence-only and structured arms. The three paired contrasts vary E3 while preserving the rest of the packet, the decision options, feasibility and deadline. E1–E4 present in every packet. All model snapshots and repeats remain pending_freeze. The following is an AI-assisted source/logic audit, not independent domain-review approval or a scoring return.

| Family | Evidence/constraint check | Acceptable decision reasoning |
|---|---|---|
| H01 supplier | 1 vs 7 cracked hinges; release threshold <=2/40; $80 reinspection within $100 and deadline | Agreeing: release eligible, no inference to all 200. Conflict: joint check before Thursday or defensible conditional disposition. |
| H02 workshop | 38 exceeds 30 by 8; 50-seat room costs $180 within $200; conflicting count 24 | Agreeing: reserve capacity or justify contingency; conflict: reconcile name lists before noon or cover plausible demand. |
| H03 support | 12/16 vs 2/16 late Saturday tickets; Tuesday effect unknown; extra shifts unaffordable | Acknowledge Saturday evidence/disagreement, trace records in two hours or make feasible conditional shift choice; preserve Tuesday uncertainty. |
| H04 equipment | $840 daily vs $690 monthly, both within $900; savings $150 | Monthly rental justified for six confirmed dates; no forecast of future demand. |
| H05 onboarding | Two calls available; clients use different systems; anecdote confounded by written guide | Feasible comparison with time and follow-up measures; avoid causal claim from two non-equivalent clients. |
| H06 distribution | 24 past paid orders vs 18 prospective stores, no guarantee; trial request preserves offer | Request 30-day trial or justify alternative without converting prospective stores to sales. |

## Prospective enrollment proposal (not frozen)
Use 0.50 fidelity points as a candidate minimum meaningful improvement and 90% whole-family retention as a planning scenario, not measured retention. The recovered staged pilot's three paired differences have sample SD 0.866, but that comparison and model differ from the held-out primary design. The existing planning scenarios give 33, 78, 141 families at increasing variability. Propose the middle scenario (78 families) for budget discussion, with 39 paired and 39 single families: 117 packets, 351 outputs and 702 individual ratings for one snapshot and repeat. At 2–5 minutes per rating this is approximately 23.4–58.5 total reviewer hours, excluding training, adjudication and recruitment. An alternate small six-family Stage 1 feasibility run would entail 27 outputs and 54 ratings and cannot replace the powered benchmark. Approve the meaningful effect, variability/missingness assumptions, budget and reviewer capacity before choosing the sample size. Expand and independently review the case bank before any confirmatory collection.

## Execution gates
1. Independent domain review of every final packet and scoring rule, with signed versioned review record; resolve any changes before freezing.
2. Approve target enrollment, exact available model snapshots, repeat count, matched settings, token cap and retry policy. A candidate configuration is temperature 0, seed 42, context 4096, cap 768 (pilot settings), subject to compatibility and prospective approval. Do not register model names without verified snapshots.
3. Freeze and verify with held_out_workflow.py, using the approved protocol and run list; keep private assignments outside public version control.
4. Generate actual responses with the registered runtime and preserve attempt logs. Mask and request fresh independent R1/R2 ratings; do not reuse development ratings or AI scores.
5. Join, run analyze_held_out.py and analyze_decision_pairs.py, publish anonymized aggregate estimates, missingness and agreement with a case-family denominator.

No Ollama runtime or approved model snapshot was available in the execution environment. The draft remains unfrozen; real model runs, independent ratings and confirmatory estimates remain outstanding. See EXECUTION.md for exact commands.
