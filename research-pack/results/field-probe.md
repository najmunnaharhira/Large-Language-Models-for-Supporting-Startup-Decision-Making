# Same-unit field selection

Development diagnostic only. Four synthetic cases cover returns, storage, payouts and dispatch. Each includes two equally authoritative records, each with one target and one competing metric in the same unit. Records either agree, differ without changing the action, or cross the decision boundary. Both records put the target first or both put it last. Two prompts share each packet. The 48 observations reuse four cases and cannot establish a population effect.

| Measurement | Direct | Explicit label instructions |
|---|---:|---:|
| Valid integer pairs | 24/24 | 24/24 |
| Both values exact | 8/24 | 9/24 |
| Exact with target first | 5/12 | 5/12 |
| Exact with target last | 3/12 | 4/12 |
| Exact in both orders for the same case and variant | 0/12 | 3/12 |
| Correct rule outcome | 20/24 | 20/24 |
| Wrong inputs among correct outcomes | 12/20 | 11/20 |
| Wrong pairs among those passing a literal number check | 9/17 | 7/16 |
| Wrong pairs among those passing label and unit checks | 0/8 | 0/9 |

The model only extracted values. Python applied the policy, including reconciliation on conflicting actions. Both prompts succeeded on four identical packets, direct alone on four, explicit alone on five and neither on eleven. A first-number shortcut would get 12/24 on this balanced design and zero pairs correct across both orders. The one additional exact result with explicit instructions gives little reason to prefer that prompt.

For structured inputs, parse the named field directly and flag missing or ambiguous matches. The retrospective check reads the same integer syntax used to construct these cases, so its perfect separation here is expected. It rejected 31/48 responses. It supplies no evidence of reliable validation on free text. Retain errors in all denominators and evaluate any future change on fresh cases. The overlap screen includes both orders of all four templates.

## Reproduction

Use the pinned qwen2.5:0.5b snapshot and the Ollama version recorded in [the summary](field-probe.json). The script reuses conflict_probe.OPTIONS and extraction_probe.SCHEMA. The queue uses shuffle seed 514. Run from the repository root with a fresh folder outside the checkout.

```sh
python field_probe.py ../private-field-run
python field_probe.py ../private-field-run --summary
python -m unittest -q test_field_probe test_research_quality test_held_out_workflow
```

The summary command checks the plan and all trial identities and includes private file hashes. The published summary omits individual file hashes and includes parsed integer pairs in jobs() order. The published-counts test recomputes the main totals offline. Byte hashes depend on file formatting. No held-out packets or reviewer ratings were used.
