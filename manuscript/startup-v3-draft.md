# Testing whether conflicting records change startup decisions

Najmun Nahar Hira

Institute of Information and Communication Technology, Shahjalal University of Science and Technology, Sylhet, Bangladesh

A benchmark design audit and prospective study of language model advice

## Abstract

Two records can disagree without changing what a startup should do. We examine whether an evaluation of language model advice can distinguish this situation from a conflict that warrants verification. Across 39 fictional case families, a rule using only relative discrepancy classified 58 of 78 examples correctly. Balancing observations across policies removed the advantage of this rule. A second rule, based on the direction of the change, still classified 154 of 156 cells correctly in their original order but only 78 in reverse. We then held the numbers fixed while changing which policy applied. In a balanced panel of 4,992 presentations, a rule ignoring that choice could correctly classify whether the records implied different decisions 75% of the time. It could also recover both individual decisions 62.5% of the time. These are sharp upper bounds for a fixed answer to each matched pair. We isolate 1,872 pairs where policy choice changes at least one decision. No fixed answer can solve both members of any such pair. These results describe the evaluation design. A prospective study of 117 packets will test how prompting affects language model advice.

Keywords — decision support, entrepreneurship, evidence fidelity, contrast sets, benchmark validity

## Motivation

Suppose two sales reports put weekly orders at 80 and 120. A supplier offers a discount from 100 orders. Resolving the discrepancy could change the purchasing decision. If the minimum is 150, both reports place the firm below it. The inconsistency still deserves a mention, but waiting for a recount may cost the firm a delivery slot. A useful recommendation connects the uncertainty to the action it could change.

This distinction matters because the value of AI advice can vary across businesses. Otis et al. (2026) studied entrepreneurial outcomes in a field experiment. Our narrower question is whether a recommendation can be defended using the information available at decision time. Revenue, adoption and long-term firm performance fall outside this design.

---

## Research questions and design

How well can a rule score while ignoring the applicable policy? The proposed study compares structured prompting with a brief instruction to use only supplied evidence. We assess evidence fidelity and the response to disagreement separately because accurate citations can accompany infeasible advice.

Research on heuristics in language understanding shows why high accuracy can coexist with a weak decision rule (McCoy et al., 2019). Contrast sets examine local changes around examples (Gardner et al., 2020), while behavioral tests specify how predictions should respond to controlled edits (Ribeiro et al., 2020). EQUATE tests quantitative reasoning in language inference (Ravichander et al., 2019). We extend this line of inquiry to the action implied by each record.

Patel et al. (2021) found that models could solve some word problems with parts of the input withheld. Pezeshkpour and Hruschka (2024) examined how option order affects multiple-choice answers. We reverse equally authoritative records. Agreement should remain unchanged.

### Proposed benchmark

The candidate bank contains 26 decision types with three fictional case families each. Thirty-nine families have two packets. The other 39 have one. Paired packets hold the task, options and constraints fixed while varying a record in the third evidence statement. These 117 packets yield 351 planned responses for one model snapshot and one repeat.

| Prompt condition | Instruction emphasized | Planned responses |
| --- | --- | --- |
| Plain baseline | Recommend an action for the case | 117 |
| Evidence only | Cite case records and flag missing or conflicting information | 117 |
| Structured | Separate assumptions from facts, compare options and specify a test | 117 |

The structured prompt also requests a counterargument and leaves the final decision to the owner. The contrast measures the whole prompt package because length and reasoning instructions vary together.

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

## When equality changes the decision

An order of 100 units qualifies for a discount that requires at least 100 units. It fails a rule requiring more than 100. If the second record says 120, the two records agree about eligibility under the first rule and disagree under the second. The quantities, their order and their distances to the threshold are identical. The only change is whether the policy includes equality.

### Matched comparisons at the boundary

For each family, we retained the two numerical observation pairs from the crossed design. We presented each pair in both orders and set the threshold to each observed value in turn. At each threshold we evaluated four policies. The table illustrates one ordered pair at its lower endpoint. Yes indicates that a record meets the stated criterion.

| Criterion | 100 units and 120 units | Eligibility differs |
| --- | --- | --- |
| More than 100 | No  /  Yes | Yes |
| At least 100 | Yes  /  Yes | No |
| Fewer than 100 | No  /  No | No |
| At most 100 | Yes  /  No | Yes |

We matched strict and inclusive versions of each inequality. Exactly one record equals the threshold, so its eligibility reverses between versions. The other record retains its status. Each family therefore contributes 16 matched pairs, or 32 presentations. The 39 families yield 624 pairs and 1,248 presentations. These are repeated transformations of the same source quantities. They do not increase the number of independent families.

### What the design guarantees

Any fixed predictor that ignores the inclusion of equality makes the same prediction twice within a matched pair. Because the two correct labels are opposite, it gets exactly one right. If the predictor ignores the entire comparator, its predicted pair of eligibility decisions is also constant across the four policies. All four possible eligibility combinations occur once, so it gets exactly one of four combinations right. Both guarantees require complete, equally weighted comparisons.

---

## Testing the action behind the classification

We scored the two original shortcuts and a third rule that predicts a crossing whenever the policy includes equality. This last rule changes its answer on every matched pair. It tests whether simply reacting to the wording is sufficient. The exact policy implementation supplies a positive software control.

| Rule | Correct out of 1248 | Both correct out of 624 |
| --- | --- | --- |
| Direction | 624 | 0 |
| Distance | 624 | 0 |
| Inclusive wording alone | 624 | 312 |
| Exact policy comparison | 1248 | 624 |

All three shortcuts achieved 50% accuracy on individual presentations. The wording rule got both members correct on half of the pairs and both wrong on the remainder. Neither numerical shortcut changed its answer within a pair. No shortcut answered all 32 presentations correctly for any family. These counts are deterministic consequences of the construction. They do not warrant a significance test against chance.

### A failure that crossing accuracy misses

Consider a system that assigns the opposite of the correct eligibility status to each record. Whenever the records originally agreed they still agree after both statuses are inverted. Whenever they differed they still differ. This system classifies every crossing correctly while giving the wrong decision for each record. An automated test reproduces that counterexample.

For a future evaluation, we propose recording two eligibility judgments in record order, then deriving disagreement from whether those judgments differ. Report exact accuracy on the ordered pair of judgments, crossing accuracy, both members correct and all presentations correct within a family. Keep unanswered items in planned denominators and report their count separately. An abstention supplies no evidence of a correct answer.

### Scope of the test

A solver can exploit the fact that every threshold equals one of the records. Retain ordinary cases away from equality and assess the justification for any action. The boundary test is a separate arithmetic diagnostic. It does not establish that the model can extract a business rule from prose or decide when waiting is worthwhile.

---

## Choosing between two policies

Two suppliers quote different volume discounts. One offers a discount above 90 units and the other above 130. The order records show 80 and 120 units. A buyer negotiating with the first supplier needs to resolve the discrepancy to establish eligibility. For the second supplier, neither quantity qualifies. Switching the supplier changes the answer even though every number stays in place.

### Holding the numerical evidence fixed

For each ordered observation pair, let L and H be the lower and higher values. Define d as one quarter of the smaller of L and H − L. We set the two thresholds to L − d and L + d, then repeat at H − d and H + d. This keeps thresholds positive, places exactly one inside the interval and avoids equality. Exact rational arithmetic preserves these properties even for small gaps.

| Thresholds in listed order | First policy applies | Second applies |
| --- | --- | --- |
| 90 and 130 | Different | Same |
| 130 and 90 | Same | Different |

The table illustrates the logic using the supplier example. We cross the order of thresholds with the identity of the applicable policy. Within each row a deterministic classifier that sees only the ordered numerical inputs must give the same answer twice. It therefore gets one answer right, even if it uses every numerical relationship. Within each column a rule based only on the selected position faces the same constraint.

### Unit of analysis

Each family supplies two observation pairs in two orders at two placements. For each combination we run the four cells under both strict comparison directions. That gives 39 × 2 × 2 × 2 = 312 sets of eight presentations. We count a set as correct only when the selected policy and both record decisions are correct throughout. Missing answers count against this criterion. The sets share source families and do not provide 312 independent replications.

---

## What a correct disagreement can conceal

We compared four deterministic procedures. The first always applies the first listed policy. The second reports the supplied policy position and marks the first record ineligible. It marks the second eligible only when the second policy applies. The third uses the selected threshold but always tests whether the quantity exceeds it. The fourth applies the specified comparison.

| Procedure | Correct disagreements or agreements | Jointly correct |
| --- | --- | --- |
| First policy | 1,248 | 1,248 |
| Selected position as answer | 1,248 | 624 |
| Always greater than | 2,496 | 1,248 |
| Specified comparison | 2,496 | 2,496 |

Each denominator is 2,496. Joint correctness requires the policy position and the two eligibility judgments in record order. We derive disagreement from those judgments. The first two procedures tie on classification accuracy, yet only the second gets both classifications right for any fixed list of thresholds as the active policy changes (624 of 1,248 pairs versus zero).

### Why the comparison direction matters

Away from equality, replacing less than with greater than reverses both decisions. Agreement is unchanged. The third procedure therefore detects every disagreement and correctly rules out every noncrossing, yet fails on every less-than decision. It passes 312 of 624 four-cell blocks. None of the three shortcuts passes any of the 312 sets requiring both comparison directions. The specified comparison passes all 312 by construction.

### When both policies agree

In the first design, negating the unused policy’s classification always works. We therefore varied the lower threshold between L ± d and the upper between H ± d independently, crossing the four possibilities with both list orders, policy selections, record orders and comparison directions. Negation now succeeds on 2,496 of 4,992 presentations. Always using the first policy still gets 3,120 ordered vectors right (62.5%) because policies sometimes imply identical decisions.

Moving only the active threshold flips one decision in all 2,496 matched comparisons. Moving only the unused threshold preserves both decisions in all 2,496 comparisons. These are checks of the answer key. The software receives the active position directly. Identifying it from prose remains untested.

---

## How much credit a fixed answer can earn

Suppose one supplier discounts orders above 70 units and another above 130. For records of 80 and 120 units, both orders qualify with the first supplier and neither qualifies with the second. A buyer who always uses the first supplier’s rule correctly concludes that the records agree, even when both eligibility decisions are wrong.

### Pairing the same presentations by policy choice

We regrouped the 4,992 presentations from the independent threshold design into 2,496 pairs. Within each pair we held the ordered records, thresholds and comparator fixed and switched the applicable policy. This reuses the same observations from 39 families. We classified pairs by the number of record decisions that change.

| Decisions that change | Matched pairs | Agreement changes |
| --- | --- | --- |
| Neither | 624 | No |
| Both | 624 | No |
| One | 1,248 | Yes |

A fixed rule can use every number, the threshold order and the comparator. It must return the same answer for both policy choices. If the two targets agree it can earn two correct answers. If they differ it can earn at most one. Always applying the first policy attains both bounds below.

### Two different ceilings

Agreement changes in 1,248 pairs. The maximum number of correct classifications is therefore twice 1,248 plus 1,248, or 3,744 of 4,992 (75%). The ordered decisions coincide in only 624 pairs. Their ceiling is twice 624 plus 1,872, or 3,120 of 4,992 (62.5%).

These bounds depend on the distribution of policy overlap and equal weighting. For any complete paired panel, the corresponding ceiling is one half plus half the fraction of pairs with identical targets. The relevant target must be specified before calculating that fraction.

---

## Scoring the pairs that distinguish policies

The 1,872 pairs in which at least one decision changes let us test a specific failure. A rule that repeats the same ordered decisions cannot answer both members correctly. We count a success only when all four record judgments match their keys. Missing judgments stay in the denominator. We report the 624 pairs with identical targets separately to show whether a system changes decisions unnecessarily.

| Rule | Both exact out of 1,872 | Both exact out of 624 |
| --- | --- | --- |
| Always first policy | 0 | 624 |
| Always unused policy | 0 | 624 |
| Specified policy | 1,872 | 624 |

The unused policy reproduces both decisions in one quarter of all presentations. In another quarter it reverses both decisions yet still classifies agreement correctly. Even a perfect score on the unchanged pairs cannot by itself demonstrate policy selection. These tests concern observable decisions. The separate joint score also asks which policy the system selected.

### What random guessing can achieve

The zero bound concerns identical answers. Suppose instead that a system draws twice independently from the same distribution over ordered decisions. Let p and q be the probabilities assigned to the two distinct correct answers in a pair. Success has probability pq. Since p + q cannot exceed one, pq is at most one quarter, attained by splitting probability equally between those answers.

With equal marginal distributions but dependent draws, success can reach one half. A fair coin can assign the two answers in one order or the reverse. Success cannot exceed the smaller of p and q. These are bounds on expected scores under specified assumptions, not cutoffs for statistical significance.

### Implications for administration

A future test should randomize presentation order, hide pair identifiers, reset context and retain missing responses. A predictable sequence could reveal the applicable position. The software takes that position as input. No language model or reviewer completed this diagnostic.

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

A numerical discrepancy can draw attention to the right cases for the wrong reason. Balancing its magnitude removes one cue. The direction test then uncovers a different dependence on how records are presented. At a policy boundary, agreement must remain stable under record reversal but change when the rule switches between strict and inclusive forms. These two properties separate sensitivity to a relevant instruction from sensitivity to presentation order.

A useful operational distinction is whether waiting for verification could change a feasible recommendation. When the action is robust, a decision maker might proceed and reconcile records in parallel. When the choice changes, a useful answer identifies a timely check and a fallback. The proposed scoring process assesses feasibility separately from the quality of evidence citations.

### Limits of the evidence

The diagnostic uses coordinator-supplied thresholds and extracts the relevant quantity in advance. Real tasks require the reader to identify the correct quantity, unit and comparator. Midpoints may be implausible for discrete quantities. A domain expert must examine each policy before any extension. The observations used to design the controls also informed the diagnostic rules. The results therefore describe this bank and cannot establish generalization to new startups.

### Conclusion

For these arithmetic blocks, balanced observation pairs rule out an advantage from gap size alone. Record reversal exposes a direction heuristic that appears almost perfect in the original order. Boundary tests expose whether the rule treats equality correctly. The 75% ceiling shows why disagreement accuracy alone gives weak evidence of policy selection. Scoring both decisions under each policy directly tests whether the answer changes when required. The proposed model study must still determine whether prompt structure changes the quality of recommendations. A gain in evidence fidelity would not by itself establish business value.

### Reproducibility

The repository includes crossed_controls.py, audit_control_order.py, boundary_controls.py, policy_selection.py, policy_overlap.py and synthetic tests. The public illustration reproduces the mechanism without exposing private quantities. Replaying the exact 39-family audit requires authorized access to the private control inputs. The planning simulation and aggregate output are available in research-pack/cluster-planning.mjs and research-pack/results/cluster-planning.json.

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

Ravichander, A., Naik, A., Rose, C., and Hovy, E. (2019). EQUATE: A benchmark evaluation framework for quantitative reasoning in natural language inference. CoNLL. https://doi.org/10.18653/v1/K19-1033

Ribeiro, M. T., Wu, T., Guestrin, C., and Singh, S. (2020). Beyond accuracy: Behavioral testing of NLP models with CheckList. ACL. https://doi.org/10.18653/v1/2020.acl-main.442
