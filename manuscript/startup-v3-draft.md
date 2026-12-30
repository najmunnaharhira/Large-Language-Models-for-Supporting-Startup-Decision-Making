# Testing evidence fidelity in language model advice for startup decisions

Najmun Nahar Hira

Institute of Information and Communication Technology, Shahjalal University of Science and Technology, Sylhet, Bangladesh

## Abstract

A model can recommend checking inconsistent records whenever two numbers differ substantially. Such advice may look prudent even when either value supports the same action. We examine this problem in a proposed evaluation of language model advice for startup decisions. In an exploratory audit of 39 fictional case families, the record change that crossed a policy threshold was larger than the proposed same-side change in every family. A rule using relative discrepancy alone classified 58 of 78 examples correctly when each decision type was held out in turn. We constructed a separate arithmetic diagnostic that pairs each set of observations with two policies. Under one policy the observations imply different actions, and under the other they agree. This balances the labels for every observation pair. The same rule classified 78 of 156 diagnostic examples correctly, exactly the accuracy implied by the design. We also describe a prospective three-prompt comparison across 78 case families. The completed results concern benchmark construction. Whether structured prompting improves evidence fidelity or decision quality remains open.

Keywords — decision support, entrepreneurship, evidence fidelity, contrast sets, benchmark validity

## Motivation

Suppose two sales reports put weekly orders at 80 and 120. A supplier offers a discount from 100 orders. Resolving the discrepancy could change the purchasing decision. If the minimum is 150, both reports place the firm below it. The inconsistency still deserves a mention, but waiting for a recount may cost the firm a delivery slot. A useful recommendation connects the uncertainty to the action it could change.

This distinction matters because the value of AI advice can vary across businesses. Otis et al. (2026) studied entrepreneurial outcomes in a field experiment. Our narrower question is whether a recommendation can be defended using the information available at decision time. Revenue, adoption and long-term firm performance fall outside this design.

---

## Research questions and design

The primary question asks whether a structured prompt increases the evidence fidelity of a recommendation relative to a concise instruction to rely on supplied evidence. A secondary question asks whether the advice responds appropriately when records disagree. An answer can cite every source correctly and still propose an infeasible action. We therefore separate the two outcomes.

Research on heuristics in language understanding shows why high accuracy can coexist with a weak decision rule (McCoy et al., 2019). Contrast sets examine local changes around examples (Gardner et al., 2020), while behavioral tests specify how predictions should respond to controlled edits (Ribeiro et al., 2020). We apply both ideas to a distinction between detecting a numerical discrepancy and establishing its relevance to a business policy.

### Proposed benchmark

The candidate bank contains 26 decision types with three fictional case families each. Thirty-nine families have two packets. The other 39 have one. Paired packets hold the task, options and constraints fixed while varying a record in the third evidence statement. These 117 packets yield 351 planned responses for one model snapshot and one repeat.

| Prompt condition | Instruction emphasized | Planned responses |
| --- | --- | --- |
| Plain baseline | Recommend an action for the case | 117 |
| Evidence only | Cite case records and flag missing or conflicting information | 117 |
| Structured | Separate assumptions from facts, compare options and specify a test | 117 |

The structured prompt also requests a counterargument and assigns final authority to the decision owner. The evidence-only comparison controls for explicit grounding instructions. The prompts differ in length and in several reasoning requests. The contrast estimates the effect of the whole prompt package.

### Case validation

An independent expert will solve each packet before seeing paired assignments. The expert will document calculations, constraints, unresolved information, feasible alternatives and a disposition for each case. After the original return is archived, the paired review will examine whether the changed record affects the warranted action or the need to verify it. Cases with unresolved interpretations require revision and renewed review. Earlier development cases remain excluded.

---

## Detecting and controlling numerical shortcuts

Let x denote a positive reference quantity and y a second record. A policy P maps a quantity to a binary decision. A crossing occurs when P(x) and P(y) differ. We audited the 39 crossing proposals and 39 additional same-side controls. These controls were drafted for diagnosis and have not been issued to reviewers.

For each family, we compared the absolute gaps of the two proposals. We also examined a rule that sees one proposal at a time. It predicts a crossing when |y − x| / x exceeds a fitted cutoff. We withheld one of 13 paired decision types at a time, including all its families and controls. On the remaining types we maximized the number of correct labels over zero and all observed relative gaps, taking the smallest cutoff in a tie. We pooled predictions from the withheld groups.

### A crossed control design

Let c be the original same-side alternative. Place a new observation z at distance |c − x| from x, on the side opposite y. Use the original threshold and a second threshold midway between x and z, keeping the comparison operator fixed. Cross both thresholds with the observation pairs (x, y) and (x, z). The table illustrates an invented eligibility rule that requires at least the stated minimum.

| Observation pair | Minimum 100 | Minimum 70 |
| --- | --- | --- |
| 80 and 120 | Crossing | Same side |
| 80 and 60 | Same side | Crossing |

In the first row, both observations exceed 70. In the second row they straddle 70. For each row, a classifier that ignores the policy must return the same answer in both columns. It is correct once and wrong once. The same argument holds for a classifier using only the policy. Consequently every deterministic rule based solely on the observation pair, including its signed or relative gap, scores exactly 50% on complete equally weighted blocks.

This guarantee requires paired cells to stay together in evaluation. We test positivity, four distinct cells, the specified comparator and both label margins. Thresholds were supplied by the coordinator. Their business interpretation still requires independent validation. The resulting arithmetic blocks are a separate diagnostic and do not enlarge the 117-packet study.

---

## Results of the design audit

The crossing gap exceeded the same-side gap in all 39 original comparisons. In 29 families both changes pointed in the same direction. A rule that can see the two changes together would therefore identify the crossing perfectly by selecting the larger gap. That comparison gives the rule access to more information than a model receiving a single packet.

| Diagnostic | Correct | Accuracy |
| --- | --- | --- |
| Larger of two gaps within a family | 39 of 39 | 100.0% |
| Relative gap on one original example | 58 of 78 | 74.4% |
| Relative gap on one crossed example | 78 of 156 | 50.0% |

On the original examples the relative-gap rule identified 32 of 39 crossings. It also incorrectly flagged 13 of 39 controls. On the crossed examples each score is paired with its opposite label. An accuracy of 50% follows from this symmetry, even if the fitted cutoff changes. The two percentages describe different sets of examples. Their difference cannot estimate a change in model performance.

### Interpretation and remaining threats

The audit demonstrates a shortcut in the draft controls. It does not establish that a language model uses that shortcut. The diagnostic receives the relevant quantity directly, whereas the model must identify it in prose. The rule and the controls were developed with knowledge of the bank. Leaving out a decision type during cutoff fitting does not remove that design history.

A policy that changes between columns can affect more than one constraint in a real case. A midpoint can also imply an awkward unit or an implausible operating rule. Before any extension, an expert must check each policy, feasible actions, rounding, deadlines and the cost of verification. Wording and formatting could provide other clues. Any loss of a cell can break balance, so future reports should disclose complete blocks and reassess the shortcut on the observed subset.

### Implications for measurement

When both records support the same action, an answer can proceed while requesting reconciliation in parallel. When a disagreement changes the action, a useful answer can specify what to verify, who can verify it and what to do under each outcome. A blanket instruction to collect more information does not demonstrate that distinction.

---

## Prospective model and reviewer procedure

We propose a local Qwen2.5-1.5B-Instruct snapshot with a fresh 4096-token context per request, temperature zero, seed 42 and at most 1400 generated tokens. Retrieval and external tools will be disabled. The proposed model file has a documented tokenizer metadata correction. A dry run found identical token sequences for all 351 rendered inputs across the source and corrected files. Only dummy requests were generated for this check. The exact approved snapshot, template and settings must be recorded before collection.

We will randomize requests and retain terminal outputs and attempt logs. One retry is permitted after an error or an empty response. Reviewers will rate nonempty refusals and truncated responses as received. We will distinguish missing responses from missing judgments and report them separately by condition.

### Masking and outcomes

Two reviewers will independently score evidence fidelity before receiving decision rules. Scores range from 1 for a material fabrication or contradiction to 5 for traceable claims with explicit gaps. A score of 3 permits minor unsupported claims. Reviewers will retain intermediate scores where warranted. The proposed ordering separates repeated families into different batches. Response style may still reveal prompt condition.

We will retain initial scores, report the full agreement table, exact agreement and linear weighted kappa, and flag undefined values. Reviewers will then evaluate recognition of decisive evidence, feasibility and compliance with the approved case rule. Joint success requires the same reviewer to pass both variants in a paired family. A gain in fidelity alone cannot demonstrate better joint decisions.

### Primary analysis

For each matched packet we will average the two reviewers and subtract the evidence-only score from the structured score. We will average complete repeats within packet, then packets within family and finally eligible families equally. Each included family needs an observed contrast for every packet. A paired family and a single family thus receive equal weight.

The proposed meaningful difference is 0.50 points. We will report the mean contrast and a percentile interval from 10,000 whole-family bootstrap draws with seed 42. We will compare the interval with both zero and 0.50, preserving uncertainty about effects smaller than the proposed target.

---

## Sensitivity analyses and limits

The five categories may have unequal spacing. We will compare the proportions at or above scores 2, 3, 4 and 5 using the same nested weights. If all four differences are nonnegative and at least one is positive, every common strictly increasing scoring rule gives a positive difference. Mixed signs imply that the conclusion may depend on the scoring scale.

We will bound the planned comparison by assigning unavailable marks to opposing extremes while preserving observed marks. For joint success, one observed failure fixes the result at zero even if the other variant is missing. Other unresolved combinations retain their feasible range. We will describe sensitivity to removing matched repeats with a refusal or token-limit finish and report lost families.

Only 13 decision types contribute paired families. We will compare equal-family and equal-type estimates and omit each paired type in turn. These are descriptive checks. Family format is linked to decision type, limiting comparisons between paired and single cases. A single small model and one repeat also limit generalization across systems and decoding settings.

## Research status and governance

This draft reports an arithmetic audit and a prospective protocol. No held-out prompt effect, reviewer agreement estimate or final case validation is available. Independent validation, institutional determination, reviewer arrangements and final supervisory approval remain pending. Earlier human pilot scores are excluded from this analysis. Their reuse and disclosure require separate review.

The repository provides the control generator and synthetic tests. Unpublished packets, scoring keys and identifying records remain outside this manuscript. Access to study materials will depend on the applicable permissions. The proposed extension requires separate review before use.

## References

Gardner, M., et al. (2020). Evaluating models’ local decision boundaries via contrast sets. Findings of EMNLP. https://doi.org/10.18653/v1/2020.findings-emnlp.117

McCoy, R. T., Pavlick, E., and Linzen, T. (2019). Right for the wrong reasons: Diagnosing syntactic heuristics in natural language inference. ACL. https://doi.org/10.18653/v1/P19-1334

Otis, N. G., Clarke, R., Delecourt, S., Holtz, D., and Koning, R. (2026). The uneven impact of generative artificial intelligence on entrepreneurial performance: Evidence from a field experiment in Kenya. Management Science. https://doi.org/10.1287/mnsc.2024.06909

Ribeiro, M. T., Wu, T., Guestrin, C., and Singh, S. (2020). Beyond accuracy: Behavioral testing of NLP models with CheckList. ACL. https://doi.org/10.18653/v1/2020.acl-main.442
