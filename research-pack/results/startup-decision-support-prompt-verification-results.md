# Research 3 · Prompt verification revision results

2 December 2026 · Formative development · DD-PE-002

**Decision: Revert the shared verification clause for this model and these prompts.** It did not meet the advance criterion established before generation. It corrected some facts but introduced new decision-critical errors. This result leaves the earlier grounding-only prompt available as the draft comparator.

## What was tested

Following the prompt pack’s DV2 critique and DV4 output audit, I inserted one shared instruction into both archived prompting arms. It asked the model to verify material quantities against evidence IDs, check populations, units and denominators, show calculations for derived comparisons, apply the stated criterion, and check hard constraints. The rest of each prompt was preserved. The six revised responses used the same three development cases, local Qwen2.5-1.5B-Instruct Q4_K_M model, settings, cap, and tool state as the archived comparison. Each used a fresh context and ended normally.

## Evidence fidelity

| Case | Grounding only, prior → revised | Grounding + protocol, prior → revised | What changed |
|---|---:|---:|---|
| F01 · Pricing | 2 → 1 | 1 → 1 | Grounding only chose the case-supported $29 default using wrong payment counts and net revenue. The protocol version recovered the 100 and 85 subscriber counts, then confused conversion percentages with dollar revenue and still chose $19. |
| F02 · Customer discovery | 3 → 2 | 1 → 1 | Grounding only treated purchasers from both segments as a target segment and claimed neither café manager agreed to pay. The protocol version correctly repeated the interview facts, then still inferred greater bakery willingness to pay from one tentative expression of interest. |
| F03 · Feature prioritization | 1 → 1 | 1 → 1 | Grounding only dropped the claim that both features could be built in parallel, then gave 20 of 20 unread alerts where the packet said 12 of 20. The protocol version dropped the false claim that barcode import could not fit and then asserted it would improve alerts and reduce stockouts for newer stores. |
| **Mean across three cases** | **2.00 → 1.33** | **1.00 → 1.00** | **Paired mean changes were −0.67 and 0.00 rubric points.** |

The pricing reference is 20% conversion and $3.61 net per eligible visitor at $19, versus 17% and $4.64 at $29. Both clear the 15% floor. Neither revised response reconciled all four values with the stated objective. In F03, each revised arm removed a different prior capacity error, but neither explicitly preserved the full engineering limit that either feature fits alone and both together do not.

## Quality and limitations

All six generations completed, and none paired a concrete owner and observable measure with a usable decision threshold. The reviewer identified no instance that clearly met the archived severe-failure categories. This judgment leaves the decision-critical evidence errors intact. Format was rated against each arm’s own instructions, without requiring the grounding-only outputs to match the protocol format. Mean output length was 498 tokens with grounding only and 676 with the added protocol, compared with 534 and 688 in the corresponding prior arms.

This comparison uses three previously seen fictional cases, one deterministic model run per case and condition, and one AI reviewer with access to the prompt versions. Earlier scores came from the archived formative review. The new responses were not independently rated. Random assignment happened to assign the same anonymous letter to each arm across the three cases. The cases and evaluator cannot establish a general effect, and the primary benchmark is still in draft.

## Next prompt-pack test

Use DV1 to try a staged variant that extracts a compact evidence table before any recommendation. The pricing stage should validate denominators and arithmetic independently, and the decision stage should consume those verified values. Test it on fresh development cases. Compare extraction, arithmetic correctness, feasibility, and decision quality separately so a correct headline reached by incorrect reasoning receives no credit on those checks.

## Reproducibility

The archive includes the exact added clause, six revised prompts and raw outputs, matched manifests, claim audit, rubric scores, and verification script. Removing the single added clause reproduces each corresponding archived prompt hash. All response and case hashes were verified against the recorded runs.
