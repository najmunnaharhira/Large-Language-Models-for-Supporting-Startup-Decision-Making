# When conflicting records change a startup decision

Najmun Nahar Hira

Institute of Information and Communication Technology, Shahjalal University of Science and Technology, Sylhet, Bangladesh

A benchmark design audit and prospective study of language model advice

## Abstract

A recommendation to verify conflicting records can sound responsible even when both records support the same action. We ask how a benchmark can distinguish recognition of a discrepancy from reasoning about its consequences. Across 39 fictional startup case families, a relative-gap rule classified 58 of 78 numerical examples correctly. Crossing two observation pairs with two policies per family made every observation-only rule exactly 50% accurate on complete blocks. Yet a rule that checked only whether a change pointed toward the threshold classified 154 of 156 cells correctly. Reversing the observations reduced that count to 78. Only 76 cells were correct in both orders. We derive bounds on how selective omissions erode the balance guarantee and propose reporting correctness under both orders alongside full-block success. We then specify a prospective comparison of three prompts across 117 packets. The design audit concerns arithmetic controls. Whether structured prompting improves language model advice remains untested.

Keywords — decision support, entrepreneurship, evidence fidelity, contrast sets, benchmark validity

## Motivation

Suppose two sales reports put weekly orders at 80 and 120. A supplier offers a discount from 100 orders. Resolving the discrepancy could change the purchasing decision. If the minimum is 150, both reports place the firm below it. The inconsistency still deserves a mention, but waiting for a recount may cost the firm a delivery slot. A useful recommendation connects the uncertainty to the action it could change.

This distinction matters because the value of AI advice can vary across businesses. Otis et al. (2026) studied entrepreneurial outcomes in a field experiment. Our narrower question is whether a recommendation can be defended using the information available at decision time. Revenue, adoption and long-term firm performance fall outside this design.

---

## Research questions and design

The design audit asks which shortcuts survive controlled changes in observations and policies. In the prospective study, the primary question asks whether a structured prompt increases the evidence fidelity of a recommendation relative to a concise instruction to rely on supplied evidence. A secondary question asks whether the advice responds appropriately when records disagree. An answer can cite every source correctly and still propose an infeasible action. We therefore separate the two outcomes.

Research on heuristics in language understanding shows why high accuracy can coexist with a weak decision rule (McCoy et al., 2019). Contrast sets examine local changes around examples (Gardner et al., 2020), while behavioral tests specify how predictions should respond to controlled edits (Ribeiro et al., 2020). We apply both ideas to a distinction between detecting a numerical discrepancy and establishing its relevance to a business policy.

Patel et al. (2021) found that models could solve some word problems with parts of the input withheld. Pezeshkpour and Hruschka (2024) examined how option order affects multiple-choice answers. Here we change the order of two equally authoritative observations while keeping the policy fixed. The correct classification is invariant even when a directional heuristic changes its answer.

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

Let x denote a positive reference quantity and y a second record. For the arithmetic task, a policy P maps a quantity to a binary decision. A crossing occurs when P(x) and P(y) differ. We audited the 39 crossing proposals and 39 additional same-side controls. These controls were drafted for diagnosis and have not been issued to reviewers.

We selected the quantity from the written policy and checked that only one numerical expression changed in the compared record. For each family, we compared the absolute gaps of the two proposals. We also examined a rule that sees one proposal at a time. It predicts a crossing when |y − x| / x exceeds a fitted cutoff. We withheld one of 13 paired decision types at a time, including all its families and controls. On the remaining types we maximized the number of correct labels over zero and all observed relative gaps, taking the smallest cutoff in a tie. We pooled predictions from the withheld groups.

### A crossed control design

Let c be the original same-side alternative. Place a new observation z at distance |c − x| from x, on the side opposite y. Use the original threshold and a second threshold midway between x and z, keeping the comparison operator fixed. Cross both thresholds with the observation pairs (x, y) and (x, z). The table illustrates an invented eligibility rule that requires at least the stated minimum.

| Observation pair | Minimum 100 | Minimum 70 |
| --- | --- | --- |
| 80 and 120 | Crossing | Same side |
| 80 and 60 | Same side | Crossing |

In the first row, both observations exceed 70. In the second row they straddle 70. For each row, a classifier that ignores the policy must return the same answer in both columns. It is correct once and wrong once. The same argument holds for a classifier using only the policy. Consequently every fixed deterministic rule based solely on the observation pair, including its signed or relative gap, scores exactly 50% on complete equally weighted blocks.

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

### An alternative shortcut

Consider 80 and 120 orders under a minimum of 150. The change points toward 150 but never reaches it. A direction rule predicts a crossing if (y − x)(t − x) > 0, where t denotes the threshold. A distance rule predicts a crossing if |y − x| ≥ |t − x|, ignoring direction. Both use partial information about the policy. Neither checks whether the two records actually imply different actions.

We evaluated each rule on the four cells of every family and again with the two records exchanged. This produces 312 presentations of 156 underlying cells. They are dependent comparisons within 39 blocks. We held the policy operator fixed and required a correct classification in each order. We also counted families in which all eight presentations were correct.

We developed these checks after inspecting the candidate bank. They are exploratory. No language model was given the classification task. We use the exact policy comparison as a software check because it defines the labels.

---

## What record reversal reveals

The direction rule answered 154 of 156 cells correctly in their original order. The two errors occurred where the reference equaled the policy threshold. Reversing the order changed 80 predictions. The apparent near-perfect accuracy depended on which record came first.

| Rule | Correct forward / reverse | Correct in both orders |
| --- | --- | --- |
| Direction alone relative to policy | 154 / 78 | 76 of 156 |
| Distance to threshold alone | 110 / 154 | 110 of 156 |
| Exact policy comparison | 156 / 156 | 156 of 156 |

The distance rule changed 44 predictions. Neither shortcut passed all eight presentations in any of the 39 blocks. The exact comparator passed all 39 by definition. Correctness in both orders is stricter than agreement alone. A rule can be consistently wrong.

### Why the direction rule works

For a strict crossing away from equality, the second observation necessarily moves toward the threshold before passing it. In our original construction a same-side change moves away from the threshold. When the records are reversed, a same-side change now moves toward the threshold even though it stops short. The construction therefore rewards a rule that ignores the size of the move. Four cells have the reference exactly at the threshold, where the strict direction test always returns false.

### What the additional test establishes

The observation-only guarantee survives this finding. Its scope is narrower than a guarantee against all shortcuts. In a future diagnostic, each cell should be scored in both orders and each block should be reported as a unit. Comparisons require equally authoritative records about the same observation at the same cutoff. If one record is newer, changing the presentation may change what a reader reasonably infers.

These checks can refute a specific shortcut explanation when a system passes the corresponding contrasts. They cannot identify the internal reasoning of a model. A system could also calculate the correct policy classification while giving commercially impractical advice.

---

## How missing cells weaken the guarantee

A fixed rule that sees only the observation pair gets exactly 78 of 156 crossed cells right. Removing a complete four-cell family preserves the 50% rate on the remaining complete blocks. Selective removal within families can raise or lower the observed accuracy without changing any prediction.

Let m be the number of omitted cells with at least one cell retained. The smallest possible retained accuracy is max(0, 78 − m) divided by (156 − m). The largest is min(78, 156 − m) divided by (156 − m). The endpoints follow by removing correct or incorrect predictions first. They are attainable for a fixed classifier and arbitrary cell loss. These bounds concern diagnostic accuracy, separate from the missing-rating bounds for the proposed model study.

| Omitted cells | Possible accuracy | Expected intact blocks |
| --- | --- | --- |
| 0 | 50.0% to 50.0% | 39.00 |
| 1 | 49.7% to 50.3% | 38.00 |
| 15 | 44.7% to 55.3% | 25.92 |
| 39 | 33.3% to 66.7% | 12.18 |

The last column assumes uniform omission without replacement. For any given family, the probability that all four cells remain is the number of ways to choose four cells from the retained set divided by the number of ways to choose four from 156. Multiplying by 39 gives the expected number of intact blocks. Uniform omission preserves expected accuracy at 50%, but it can leave many families incomplete.

### Reporting implications

When both orders are required, mark the cell incomplete if either presentation is missing. Report missing presentations and their reasons separately. Show the complete-block estimate, the number of retained families, and the sensitivity of the conclusion to omitted cells. Complete blocks preserve numerical balance within the retained set. They may still overrepresent easier cases.

We checked the bounds and expected intact counts against all 255 nonempty subsets of an eight-cell example. The table gives analytical scenarios. It contains no observed reviewer attrition.

---

## Prospective model and reviewer procedure

We propose a local Qwen2.5-1.5B-Instruct snapshot with a fresh 4096-token context per request, temperature zero, seed 42 and at most 1400 generated tokens. Retrieval and external tools will be disabled. The proposed model file has a documented tokenizer metadata correction. A dry run found identical token sequences for all 351 rendered inputs across the source and corrected files. Only dummy requests were generated for this check. The exact approved snapshot, template and settings must be recorded before collection.

We will randomize requests and retain terminal outputs and attempt logs. One retry is permitted after an error or an empty response. Reviewers will rate nonempty refusals and truncated responses as received. We will distinguish missing responses from missing judgments and report them separately by condition.

### Masking and outcomes

Two reviewers will independently score evidence fidelity before receiving decision rules. Scores range from 1 for a material fabrication or contradiction to 5 for traceable claims with explicit gaps. A score of 3 permits minor unsupported claims. Reviewers will retain intermediate scores where warranted. The proposed ordering separates repeated families into different batches. Response style may still reveal prompt condition.

We will retain initial scores, report the full agreement table, exact agreement and linear weighted kappa, and flag undefined values. Reviewers will then evaluate recognition of decisive evidence, feasibility and compliance with the approved case rule. Joint success requires the same reviewer to pass both variants in a paired family. A gain in fidelity alone cannot demonstrate better joint decisions.

### Primary analysis

For each matched packet we will average the two reviewers and subtract the evidence-only score from the structured score. We will average complete repeats within packet, then packets within family and finally eligible families equally. Each included family needs an observed contrast for every packet. A paired family and a single family thus receive equal weight.

The proposed meaningful difference is 0.50 points. We will report the mean contrast and a 95% percentile interval from 10,000 whole-family bootstrap draws with seed 42. We will compare the interval with both zero and 0.50, preserving uncertainty about effects smaller than the proposed target.

---

## Precision and dependence in the proposed study

The candidate design includes three families per decision type. If similar decisions elicit similar errors, treating all families as independent can give overly narrow intervals. We replayed a planning simulation to quantify this risk under several explicit assumptions.

For each scenario we simulated 2,000 studies. Centered family differences took values from −2.5 to 2.5 in unit steps with probabilities 0.12, 0.15, 0.23, 0.23, 0.15 and 0.12. The alternative added 0.50 points. Each family used a shared type draw with probability equal to the square root of the specified correlation and otherwise used an independent draw. Output availability and conditional completion by each reviewer were both 99% in the scenarios below. Each simulated interval used 1,000 resamples with sampling seed 20261226 and resampling seed 20261227.

| Within type correlation | Family coverage | Type coverage |
| --- | --- | --- |
| 0.00 | 94.75% | 93.90% |
| 0.25 | 89.55% | 93.45% |
| 0.50 | 83.25% | 92.85% |

Coverage is the fraction of nominal 95% intervals containing the generating mean. Family intervals resample retained families. Type intervals resample observed type means with equal weight. At correlation 0.25 and a true gain of 0.50, the lower limit exceeded zero in 73.9% and 64.2% of simulations, respectively. These rates depend on the assumed distribution. The maximum Monte Carlo standard error for a proportion with 2,000 trials is about 1.12 percentage points.

### Inference plan

The family-weighted estimate remains primary. We will report the interval based on decision types alongside it, even if the two disagree. Equal type weighting can change the estimate when coverage differs across types. We will report observed counts by type and results after omitting each type in turn. The planning exercise gives no assurance of adequate precision for the smaller paired subset.

---

## Sensitivity analyses and limits

The five categories may have unequal spacing. We will compare the proportions at or above scores 2, 3, 4 and 5 using the same nested weights. If all four differences are nonnegative and at least one is positive, every common strictly increasing scoring rule gives a positive difference. Mixed signs imply that the conclusion may depend on the scoring scale.

We will bound the planned comparison by assigning unavailable marks to opposing extremes while preserving observed marks. For joint success, one observed failure fixes the result at zero even if the other variant is missing. Other unresolved combinations retain their feasible range. We will describe sensitivity to removing matched repeats with a refusal or token-limit finish and report lost families.

Only 13 decision types contribute paired families. We will compare equal-family and equal-type estimates and omit each paired type in turn. These are descriptive checks. Family format is linked to decision type, limiting comparisons between paired and single cases. A single small model and one repeat also limit generalization across systems and decoding settings.

## Research status and governance

This draft reports an arithmetic audit and a prospective protocol. No held-out prompt effect, reviewer agreement estimate or final case validation is available. Independent validation, institutional determination, reviewer arrangements and final supervisory approval remain pending. Earlier human pilot scores are excluded from this analysis. Their reuse and disclosure require separate review.

The repository provides the control generator and synthetic tests. Unpublished packets, scoring keys and identifying records remain outside this manuscript. Access to study materials will depend on the applicable permissions. The proposed extension requires separate review before use.

### Ethics and access

Before new reviewer work, the responsible institution must determine the applicable oversight pathway. The team will document prior contacts and pilot sharing separately, confirm independence and consent arrangements, and restrict access to approved roles. The final bank, scoring rules, model configuration and any extension require documented review before use.

---

## Discussion

A numerical discrepancy can draw attention to the right cases for the wrong reason. Balancing its magnitude removes one cue. The direction test then uncovers a different dependence on how records are presented. This sequence suggests that a benchmark should state which information each diagnostic rule receives and demonstrate which transformations leave its answer unchanged.

A useful operational distinction is whether waiting for verification could change a feasible recommendation. When the action is robust, a decision maker might proceed and reconcile records in parallel. When the choice changes, a useful answer identifies a timely check and a fallback. The proposed scoring process assesses feasibility separately from the quality of evidence citations.

### Limits of the evidence

The diagnostic uses coordinator-supplied thresholds and extracts the relevant quantity in advance. Real tasks require the reader to identify the correct quantity, unit and comparator. Midpoints may be implausible for discrete quantities. A domain expert must examine each policy before any extension. The observations used to design the controls also informed the diagnostic rules. The results therefore describe this bank and cannot establish generalization to new startups.

### Conclusion

For these arithmetic blocks, balanced observation pairs rule out an advantage from gap size alone. Record reversal exposes a direction heuristic that appears almost perfect in the original order. The proposed model study must still determine whether prompt structure changes the quality of recommendations. A gain in evidence fidelity would not by itself establish business value.

### Reproducibility

The repository includes crossed_controls.py, audit_control_order.py and synthetic tests. The public illustration reproduces the mechanism without exposing private quantities. Replaying the exact 39-family audit requires authorized access to the private control inputs. The planning simulation and aggregate output are available in research-pack/cluster-planning.mjs and research-pack/results/cluster-planning.json.

---

## Declarations

### Research assistance

An AI assistant helped draft the manuscript, propose controls, write software and run numerical checks. The author should independently verify the code, interpretation and references before submission and complete the target journal’s disclosure requirements.

### Funding and competing interests

Author confirmation is pending. This draft makes no declaration of funding status or absence of conflicts.

## References

Gardner, M., et al. (2020). Evaluating models’ local decision boundaries via contrast sets. Findings of EMNLP. https://doi.org/10.18653/v1/2020.findings-emnlp.117

McCoy, R. T., Pavlick, E., and Linzen, T. (2019). Right for the wrong reasons: Diagnosing syntactic heuristics in natural language inference. ACL. https://doi.org/10.18653/v1/P19-1334

Otis, N. G., Clarke, R., Delecourt, S., Holtz, D., and Koning, R. (2026). The uneven impact of generative artificial intelligence on entrepreneurial performance: Evidence from a field experiment in Kenya. Management Science. https://doi.org/10.1287/mnsc.2024.06909

Patel, A., Bhattamishra, S., and Goyal, N. (2021). Are NLP models really able to solve simple math word problems? NAACL. https://doi.org/10.18653/v1/2021.naacl-main.168

Pezeshkpour, P., and Hruschka, E. (2024). Large language models sensitivity to the order of options in multiple-choice questions. Findings of NAACL. https://doi.org/10.18653/v1/2024.findings-naacl.130

Ribeiro, M. T., Wu, T., Guestrin, C., and Singh, S. (2020). Beyond accuracy: Behavioral testing of NLP models with CheckList. ACL. https://doi.org/10.18653/v1/2020.acl-main.442
