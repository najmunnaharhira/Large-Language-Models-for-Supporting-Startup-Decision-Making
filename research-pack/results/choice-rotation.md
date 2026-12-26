# Does the action follow the evidence or the answer format?

This development diagnostic uses three previously published fictional cases. It contains 108 calls but only three case families. No private V3 case, reviewer score or manuscript entered the exercise.

## Result

**Changing the evidence never changed the selected action in the 27 fixed letter layouts.** In contrast, 21 of 27 matched groups changed the selected action when only the letters assigned to options changed. This is a failure of evidence sensitivity on these particular short-answer tasks. The diagnostic cannot tell us how a long answer will perform or which prompt arm is better.

| Intervention, one factor at a time | Matched triples | Triples with a different action |
|---|---:|---:|
| Change E3 while holding letter and position fixed | 27 | 0 |
| Change letters, keep action positions fixed | 27 | 21 |
| Move intact letter-action pairs | 27 | 12 |
| Change E3, action words only, post-hoc | 9 | 1 |

Each row counts groups of three answers. A change means at least two different decoded actions appeared. A change in the E3 row need not be a correct change. The same responses contribute to multiple comparisons. The additional fixed-letter-order result in the JSON changes both position and letter assignment together.

### Letter experiment

In each family the first two records either agree, disagree while leaving the decision unchanged, or disagree across the boundary requiring reconciliation. Each of these nine packets received three cyclic action orders crossed with three cyclic letter orders. Every correct letter and position combination occurred once per packet. Only cyclic permutations were used. Order was shuffled with seed 913. Scoring strips outer whitespace and requires exactly one uppercase letter. Decode using the displayed mapping for each trial.

All 81 replies were valid. The model chose B 57 times, C 18 times and A six times. It was correct on 25/81, compared with 27/81 for any fixed letter or fixed position. When A, B and C were respectively correct, accuracy was 2/27, 18/27 and 5/27. No packet was correct across all nine layouts. No layout within a family answered all three evidence variants correctly. There were 15 reconciliation requests in each variant, including the two variants where reconciliation was unnecessary.

### Follow-up after inspecting letter results

We removed arbitrary labels, shortened the reconciliation option to a single word and requested a single action word. Each packet appeared in three cyclic action orders. Matching ignores capitalization and surrounding whitespace. This follow-up changes wording and the response vocabulary together. It does not isolate a causal effect of letter removal.

All 27 responses were valid and 7/27 were correct. The model asked for reconciliation in 9/9 freight trials, including all six cases where both records favored the same action. The remaining cases yielded 2/9 correct for renewal and 2/9 for battery allocation. Neither experiment hit the token cap. Counts are descriptive. No significance or generalization claim follows from these reused families.

## Implications before freeze

Keep the existing free-response comparison separate. Retain the paired decision measure alongside evidence fidelity. Review unnecessary deferral and unsupported decisions separately. If a future study uses forced choice, counterbalance the correct letter and option position and compare decoded actions within each evidence variant. Keep these cases excluded from confirmatory use.

## Reproduce and verify

The [letter records](choice-rotation.json) and [word records](choice-words.json) contain outputs and finish reasons in deterministic job order. From the project root run `python -m unittest -v test_choice_rotation`. The tests independently recompute the percentage, freight charge and remaining battery time, verify the balance and recompute both summaries.

For a new local run, copy [the worker](../choice_worker.mjs) into an external folder named runtime. Put candidate.gguf one level above runtime. Use Qwen2.5-1.5B-Instruct Q4_K_M revision 91cad51170dc346986eccefdc2dd33a9da36ead9. The worker verifies the SHA-256 recorded in the results. The reference setup used Node 24.11.1, node-llama-cpp and @node-llama-cpp/win-x64 3.22.4, llama.cpp v1.0.0 on CPU with the Qwen template. Each call starts a new 4096-token context with temperature 0, seed 42 and an eight-token generation cap. This short cap applies only to this diagnostic. It differs from the proposed full-response configuration.

```sh
python choice_rotation.py ../choice-run ../runtime/choice_worker.mjs
python choice_rotation.py ../choice-run ../runtime/choice_worker.mjs --summary
python choice_words.py ../word-run ../runtime/choice_worker.mjs
python choice_words.py ../word-run ../runtime/choice_worker.mjs --summary
```

Use new output directories for independent runs. A restart reuses completed records. Summary validation checks the plan, worker digest, job hashes, IDs and trial count. Raw local logs include times and token counts. Only response text and finish reasons are needed for scoring.
