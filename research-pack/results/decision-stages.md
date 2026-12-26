# Does supplying the calculations change the decision?

**Development check only.** We observed frequent numerical errors and poor decisions even with correct intermediate information. This is a follow-up to [the action-word diagnostic](choice-rotation.md) on the same three published families. No private cases, human scores or confirmatory outcomes entered this check.

## Matched action results

| Information supplied | Correct actions | Agreement | Different values, same action | Different actions | All three variants correct at a fixed order |
|---|---:|---:|---:|---:|---:|
| Original word prompts, reused | 7/27 | 1/9 | 1/9 | 5/9 | 0/9 |
| Correct metric for each record added | 5/27 | 1/9 | 1/9 | 3/9 | 0/9 |
| Both metrics and the decision under each record added | 5/27 | 2/9 | 0/9 | 3/9 | 0/9 |

The model chose one action word per prompt. Each row spans the same nine packets in three cyclic option orders. All 81 action replies, including the 27 archived replies, were valid and finished naturally. Adding metrics corrected zero of the 20 previously wrong replies and lost two of seven correct ones. Adding record-specific decisions to the metrics corrected two replies and lost two. Equal totals conceal changes on individual prompts. Transition matrices in [the data](decision-stages.json) use rows for prior correctness and columns for later correctness, with incorrect first.

For the metrics condition, the model requested unnecessary reconciliation on 6/18 packets where the records implied the same decision. It missed necessary reconciliation on 6/9 packets where the action depended on which record was correct. The same counts held with the record-specific decisions supplied. The additional information came from deterministic rules and was supplied directly, independently of the model's calculation replies. These assisted prompts reveal part of the solution and change wording and length. They test remaining errors under assistance and cannot identify the model's internal reasoning or establish that extra information generally reduces performance.

## Calculation and budget check

We removed the final action choices and asked for the two integer metrics in E2, E3 order. The scorer accepts two comma-separated unsigned integers with optional whitespace. All nine replies parsed. One pair was exact. Applying the correct decision rules to these generated values also yielded one correct action out of nine.

For example, the changing freight case requires adding 80 to each of 450 and 420. Correct totals are 530 and 500. The latter qualifies for express at the inclusive ceiling, and the former does not. The model returned 430 and 420, implying express under both records. A valid pair of integers alone cannot establish a grounded calculation.

The initial eight-token ceiling was reached on all three freight calculations, including the only exact pair. We then repeated **all nine** calculations at 32 tokens with otherwise identical settings. All nine ended naturally and the returned strings were identical to their shorter-budget counterparts. The [budget sensitivity records](calculation-budget.json) document this post-hoc check. It addresses truncation of this narrow integer task only.

## Reproduction and limits

There were 72 new calls. The first batch contained nine calculations plus 54 assisted action prompts shuffled with seed 416. The remaining nine calls repeated the calculation subset in its original relative order. We reused [27 archived word replies](choice-words.json) as a historical comparator. Calls reuse only three case families. Do not treat layouts or repeat calls as independent samples. No significance test or ranking of the main study arms follows from this exercise.

Use the local CPU snapshot and runtime described in [the original setup](choice-rotation.md). Copy choice_worker.mjs and calculation_worker.mjs from research-pack into an external runtime directory with the pinned model one level above it. From the project root:

```sh
python decision_stages.py ../stage-run ../runtime/choice_worker.mjs
python decision_stages.py ../stage-run ../runtime/choice_worker.mjs --summary
python calculation_budget.py ../budget-run ../runtime/calculation_worker.mjs
python calculation_budget.py ../budget-run ../runtime/calculation_worker.mjs --summary
python -m unittest -v test_decision_stages
```

The tests replay the saved outputs offline. Scoring checks the historical plan and model snapshot. Decision rules use at least 60 percent, at most 500 dollars and strictly more than 45 minutes. Preserve those boundary distinctions in review. Keep the proposed open-ended study and scoring rules separate from this short-answer probe. Retain separate measures of evidence fidelity, feasible action and warranted deferral.
