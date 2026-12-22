# Decision sensitivity diagnostic

Development only. The 63 requests reuse three fictional decisions and nine packet variants. They supply three families of evidence. They provide no independent human ratings or held-out estimates.

## What to retain

Keep separate checks for the two calculated values, the selected action and their conjunction. Require the action to be correct in all three variants before crediting adaptation across a family. Keep the current prompt candidates in development. Neither direct prompt handled all three actions correctly in any family. Do not promote an instruction solely because it returns valid JSON or names two evidence IDs.

| Round and model | Instruction | Valid format | Both values correct | Action correct | Values and action correct |
|---|---|---:|---:|---:|---:|
| Original Llama 3 | Grounded | 6/9 | 2/9 | 3/9 | 1/9 |
| Original Llama 3 | Conditional | 2/9 | 3/9 | 3/9 | 2/9 |
| Original Qwen 2.5 0.5B | Grounded | 0/9 | 0/9 | 2/9 | 0/9 |
| Original Qwen 2.5 0.5B | Conditional | 0/9 | 0/9 | 0/9 | 0/9 |
| Balanced Qwen with schema | Grounded | 9/9 | 0/9 | 3/9 | 0/9 |
| Balanced Qwen with schema | Conditional | 9/9 | 0/9 | 2/9 | 0/9 |

The original label distribution is A 3, B 1 and C 5 per arm. A constant C would score 5/9 for action. Llama 3 selected the same action across all three variants within each family under both instructions. On renewal it sometimes computed 64% and 56% correctly yet chose to renew despite the 60% minimum. Score each field independently and retain every attempted response in the denominator. A missing or noninteger value fails the numeric check. The JSON summaries distinguish missing numeric fields from explicit wrong values.

The Qwen follow-up switched the freight labels B and C and constrained the JSON fields. Each letter was then correct three times per arm. Those two changes occurred together. Their separate effects cannot be inferred. All 18 follow-up responses included both record IDs and failed the paired numeric check. ID presence measures citation coverage only. Human evaluation of support remains open.

## Extraction check

For the same nine packets Qwen copied the E2 and E3 measurements. Case-specific code applied the units, denominator, threshold and action mapping. The program received a manually specified formula for each case. It used the model's extracted values to choose an action. The reference answers were used only to score the prediction. Both extracted values were correct in 3/9, action in 7/9 and both together in 3/9. Four correct actions concealed extraction errors. This assisted workflow changes the task and supplies extra knowledge through code. Keep it separate from the direct prompt comparison.

## Post-hoc numerical check

In all three freight responses the model copied the packing charge as the first freight value. In all three battery responses it copied setup time as the first battery measurement. A subsequent offline check requires the first raw integer to occur in E2 and the second in E3. It flags six of nine responses for review. All three unflagged responses came from the renewal family and passed the numeric and action checks. Coverage was 3/9 across three families and only one family contributed any accepted output. Literal matches can still select the wrong quantity when a record contains multiple numbers, such as an eligible population and a numerator. Test this rule on fresh cases before relying on it.

## Reproduction

Use the repository root, a local Ollama service and the exact digests in the scripts. Runtime 0.40.25, temperature 0, seed 42, 4,096 context tokens, 64 generated tokens, one new chat per request. The original round grouped requests by model and shuffled within model using the same seed. Each follow-up used Qwen alone. The follow-ups were designed after observing earlier outputs. The JSON results are automatic, exploratory checks.

```sh
python conflict_probe.py private/original
python conflict_probe.py private/original --summary
python conflict_probe.py private/original --review private/masked-original
python conflict_probe.py private/balanced --balanced
python conflict_probe.py private/balanced --balanced --summary
python conflict_probe.py private/balanced --balanced --review private/masked-balanced
python extraction_probe.py private/extraction
python extraction_probe.py private/extraction --offline
python -m unittest test_research_quality test_held_out_workflow
```

Use separate private folders outside the public checkout. Archive each original summary with its raw-file hashes. A masked packet contains one reviewer's cases and responses. Keep the key private. For human review, use the approved consent procedure, verify the expected calculations against the packet, and record unclear responses separately. Do not infer human agreement from automated checks.

See the [original counts](conflict-probe-v1.json), [balanced counts](conflict-probe-balanced.json), [extraction counts](extraction-probe.json) and [related evaluations](../09_PROMPT_01_LITERATURE_LANDSCAPE.md#development-check-for-decision-relevant-disagreement).
