# Discovery prompts and study selection

This record completes the supplied prompts after Prompt 01. Numbering follows the supplied notes. The starting corpus is the [Prompt 01 matrix](09_PROMPT_01_LITERATURE_LANDSCAPE.md). This is a focused synthesis of a small corpus.

## Prompt 02 — Research gaps

| Gap type | Evidence and open question | Minimum study |
|---|---|---|
| Comparator | [Csaszar et al.](https://doi.org/10.1287/stsc.2024.0190) compare entrepreneurial strategies and evaluations. What does full prompt structure add beyond a concise grounding instruction? | Matched three-arm case audit. |
| Measurement | [ALCE](https://aclanthology.org/2023.emnlp-main.398/) measures attribution. Can accurate attribution coexist with advice that exceeds the evidence? | Independently rate claim support and recommendation strength. |
| Boundary condition | [ClashEval](https://arxiv.org/abs/2404.10198) examines conflict. Does conflicting startup evidence change the cost of asking a model to make a recommendation? | Paired versions of the same case with concordant and conflicting evidence. |
| Transfer | [Otis et al.](https://doi.org/10.1287/mnsc.2024.06909) measure entrepreneurial performance after giving access to assistance. Do improvements in output quality change what founders verify? | Randomized task study with observed verification behavior. |

## Prompt 03 — Hidden research questions

The following questions are inferred from the cited designs.

| Evidence opening | Questions |
|---|---|
| Strategy generation and evaluator approval in [Csaszar et al.](https://doi.org/10.1287/stsc.2024.0190) | Does a compelling recommendation remain persuasive after unsupported claims are removed? Does showing evidence provenance change evaluator judgments? Does evidence-rich context reduce the incremental value of structured prompting? |
| Context handling in [RGB](https://arxiv.org/abs/2309.01431) and [ClashEval](https://arxiv.org/abs/2404.10198) | Does weak evidence trigger a conditional recommendation? Does a contradiction change the next experiment the model proposes? Do models distinguish a small sample from inconsistent sources? |
| Attribution evaluation in [ALCE](https://aclanthology.org/2023.emnlp-main.398/) | Are high-impact claims less adequately supported than incidental facts? Does citation coverage predict recommendation quality? Are accurate citations paired with unwarranted extrapolation? |
| Startup prioritization in [VECTR](https://www.mdpi.com/2073-431x/15/2/117) | Does uncertainty about implementation effort reverse priorities? Does changing the decision criterion change the recommended test? Are alternatives still feasible after hard constraints are applied? |
| Entrepreneurial performance in [Otis et al.](https://doi.org/10.1287/mnsc.2024.06909) | Which unsupported claims do founders independently verify? When does conditional advice improve follow-through? Does experience moderate reliance on a polished response? |

## Prompts 04 and 05 — Knowledge map and evidence matrix

Startup decision constraints → feasible options → trade-off analysis → provisional recommendation. Packet evidence → claim support → warranted recommendation strength. Evidence weakness or conflict → uncertainty → conditional action or justified deferral. Prompt instructions may affect each link. Founder verification is a separate human outcome.

| Study | Units and method | Outcome | Transfer limit |
|---|---|---|---|
| Csaszar et al. | Startup plans, generated plans and investor/appraisal judgments | Strategy evaluation and alignment | Appraisal does not establish claim-level fidelity. |
| Otis et al. | Kenyan entrepreneurs, randomized access to an AI assistant | Revenue and profits | Access intervention does not isolate prompt components. |
| VECTR | Startup software requirements and explicit prioritization criteria | Prioritization method | Provides candidate criteria for evaluating options. |
| ALCE | Questions and retrieved evidence with citation evaluation | Correctness and attribution | A correct answer has a different structure from open-ended strategic advice. |
| RGB | RAG benchmark cases across evidence-handling capabilities | Evidence handling in generated answers | Retrieval and fixed-packet prompting are distinct settings. |
| ClashEval | Questions with correct or incorrect supplied evidence | Response to evidence versus internal prior | Conflict handling does not establish feasibility of a strategic action. |

## Prompts 08 and 09 — Future directions and field evolution

Author-stated future research requires a source passage and locator. This pass records inferred extensions separately: use firm-specific constraints in strategy evaluation, separate attribution from decision warrant, and examine which advice users verify before taking action.

| Source passage | Direction identified by the authors |
|---|---|
| [Csaszar et al., end of §4.1](https://arxiv.org/pdf/2408.08811#page=24) | Identify the settings in which AI improves strategic search and when simulated experiments can predict outcomes. |
| [Otis et al., §6.2](https://escholarship.org/content/qt0fb001r8/qt0fb001r8.pdf) | Examine how entrepreneurs select and implement advice, including whether guidance, training or targeted assistance changes outcomes. |
| [VECTR, discussion preceding §7](https://www.mdpi.com/2073-431X/15/2/117) | Follow teams using VECTR on real backlogs over time and investigate whether AI-assisted estimates improve prioritization. |
| [ALCE, Limitations and Appendix E](https://aclanthology.org/2023.emnlp-main.398.pdf#page=10) | Investigate training models to produce citations and collecting supervision to detect partial support. |
| [RGB, counterfactual robustness discussion](https://arxiv.org/pdf/2309.01431#page=7) | The authors identify reliance on incorrect retrieved facts as an open challenge. Their discussion leaves the choice of intervention open. |
| [ClashEval, §5](https://arxiv.org/html/2404.10198) | Improve on the probability-based correction baseline for conflict between internal knowledge and supplied evidence. |

The selected studies show parallel developments. Citation and retrieval benchmarks made grounding measurable. Entrepreneurial strategy evaluations and field experiments examined appraisal and performance. Recent startup prioritization and multi-agent work expanded the types of support available. The intersection to investigate is how evidence quality changes the trade-off between useful action and warranted restraint.

## Prompts 10 and 12 — Assumptions and methods audit

| Assumption to test | Failure mode | Stronger design |
|---|---|---|
| Citations imply adequate support | Correct source ID attached to an exaggerated conclusion | Split material factual claims and score each against the cited evidence. |
| More structure improves advice | Better-looking formatting changes preferences or makes raters infer condition | Use equal response budgets, mask metadata and collect rater guesses after scoring. |
| More evidence necessarily helps | Contradictions, stale evidence or repeated observations create misleading confidence | Vary one evidence feature at a time in matched case variants. |
| Deferral indicates good calibration | Refusal avoids errors while useful bounded action remains possible | Score warranted restraint and feasible next action separately. |
| Repeated outputs increase independent evidence | Outputs from the same case are correlated | Treat the base case as the clustering unit and report the number of unique cases. |

## Prompt 11 — Connected research agenda

1. **Benchmark.** Estimate the effect of prompt structure on evidence fidelity, deferral and actionability. Use matched cases, matched settings and blinded expert scoring.
2. **Boundary conditions.** Vary evidence sufficiency and conflict within held-out case families. Estimate whether the treatment effect changes across evidence conditions.
3. **Founder decision process.** Randomize which output founders see. Compare claims verified, options considered and changes to the chosen next action. Evaluate this study after the benchmark and under the applicable review process.

## Prompts 13 and 15 — Novelty angles and opportunity register

These are research opportunities from the scoped corpus. Their novelty requires further screening.

| Opportunity | Prior evidence | Smallest study and unresolved question |
|---|---|---|
| 1. Prompt component comparison | Strategy studies and ALCE | Three arms. Does decision structure add value beyond grounding? |
| 2. Evidence sufficiency | RGB | Matched sparse and rich packets. When does structure improve conditional advice? |
| 3. Source disagreement | ClashEval | Manipulate one contradiction. Does the model surface it and adapt its recommendation? |
| 4. Claim materiality | ALCE | Double-code claims. Are high-impact claims more likely to be unsupported? |
| 5. Grounded inference | ALCE | Rate support and extrapolation separately. Where do the measures disagree? |
| 6. Appropriate deferral | RGB | Include actionable and unanswerable items. Can prompts defer selectively? |
| 7. Decision criteria | VECTR | Change one hard constraint. Does the model revise options consistently? |
| 8. Validation actions | VECTR | Rate tests against budget and deadline. Which prompts propose feasible tests? |
| 9. Appraisal versus grounding | Csaszar et al. | Blindly rate persuasiveness and fidelity. Do these outcomes diverge? |
| 10. Founder verification | Otis et al. | Observe task behavior. Which guidance produces more checks of consequential claims? |
| 11. Overconfidence | ClashEval | Compare wording across matched evidence levels. Does certainty track the packet? |
| 12. Preparation effort | VECTR | Time task completion. Does structure add enough value for its cost? |
| 13. Evidence clustering | ALCE | Contrast repeated reports with independent reports. Does the model count corroboration correctly? |
| 14. Uncertainty about effort | VECTR | Vary estimate provenance. Does uncertain effort change the rank or next action? |
| 15. Follow-up experiment choice | VECTR | Have experts rate information gained per test. Does the prompt target the binding uncertainty? |
| 16. Prompt wording robustness | RGB | Use matched paraphrases. How stable are effects across equivalent tasks? |
| 17. Model snapshot stability | RGB | Repeat an unchanged benchmark later. Does model drift change the comparison? |
| 18. Evidence recency | ClashEval | Pair conflicting records of different dates. Does the model distinguish recency from reliability? |
| 19. Rater disagreement | ALCE | Double-code borderline claims and discuss disagreements. Which labels need stronger anchors? |
| 20. Experience differences | Otis et al. | Randomized founder task with baseline experience. Does verification behavior vary by experience? |

## Prompt 14 — Conceptual framework and gate

**Intervention:** prompt condition. **Candidate mechanism:** better distinction among evidence, inference and unknowns. **Primary outcome:** evidence fidelity. **Secondary outcomes:** unsupported claims, unnecessary deferral and feasible next action. **Candidate moderators:** packet sufficiency and conflict. **Controls by design:** case, model, tools, sampling settings and response budget. [ALCE](https://aclanthology.org/2023.emnlp-main.398/) supports attribution as an evaluation construct. [RGB](https://arxiv.org/abs/2309.01431) and [ClashEval](https://arxiv.org/abs/2404.10198) motivate the evidence conditions. Mediation and moderation in this domain remain hypotheses.

Advance opportunities 1 and 6 to the formative pilot. Use 2 and 3 to design the case set. Keep 10 for a separate founder study. This decision prioritizes a clear comparison and a pilot that can run with synthetic materials.
