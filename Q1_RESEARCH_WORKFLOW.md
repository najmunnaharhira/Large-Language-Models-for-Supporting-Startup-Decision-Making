# Research workflow for targeting a Q1 journal

Use this workflow to decide whether a study is worth pursuing, build evidence that can withstand peer review, and select a journal whose readers need the contribution. Q1 describes a journal's rank in a particular index, category, and reporting year. Verify each of those fields in the ranking source your institution recognizes. [Clarivate Journal Citation Reports quartiles](https://supportcenter.clarivate.com/s/article/Journal-Citation-Reports-Quartile-rankings-and-other-metrics?language=en_US)

| Phase | What to do | Evidence required to proceed |
|---|---|---|
| 0. Foundation | Identify the intended readers, research resources, data access, timeline and review requirements. Shortlist three plausible journals and record their scope, accepted article types and relevant recent articles. | A feasible data route and at least one journal with a clear audience fit. |
| 1. Discover | Build the literature matrix. Compare the closest studies on question, data, design and findings. Search specifically for evidence that your proposed contribution already exists. | A dated nearest-work table and a one-paragraph explanation of what remains unresolved, who cares and why. |
| 2. Define | Choose one central claim and specify what result or observation could weaken it. Match the design to the intended inference and draft the analysis and reporting plan. | A claim-to-evidence map, a defensible sampling or evidence-selection rationale and a credible alternative explanation to examine. |
| 3. Develop | Pilot the hardest part first. Test recruitment, measurement, annotation, benchmark construction, data extraction or analysis. Fix weaknesses, then version the protocol before the confirmatory stage where applicable. | A pilot report with acceptance criteria, changes and remaining risks. Critical weaknesses must be resolved or the claim narrowed. |
| 4. Deliver | Run the study. Log deviations, exclusions and failed runs. Analyze competing explanations, test sensitivity where relevant and report uncertainty and adverse or null findings. | A results package with traceable evidence for each main claim and reproducible analysis or an auditable interpretive trail. |
| 5. Validate | Ask a colleague to review the contribution, method and claim strength independently. Address major findings, check journal requirements and prepare the manuscript and supplements. | A resolved reviewer-objection log, verified references, completed reporting checklist where applicable, and a submission-ready package. |

## Decide whether the study is worth doing

Complete these fields before committing to full collection.

```text
Research question:
Who needs the answer and what would it change?
Closest studies and the best result each already establishes:
Contribution type (theory, mechanism, replication, method, benchmark, or practice):
Contribution in one sentence:
Evidence that could refute or narrow it:
Smallest study that can credibly answer the question:
Most serious validity threat and how the design addresses it:
What a null or contradictory result would teach:
Decision (proceed, revise, or stop) and reason:
```

Revise if the novelty rests mainly on a new dataset, location or tool without a reason that difference matters. A replication can justify publication when the disputed result, meaningful boundary condition or need for independent verification is explicit. Stop or redesign if the available evidence cannot support a useful claim.

## Match the evidence to the claim

| Claim | Show reviewers |
|---|---|
| An intervention caused a change | A credible assignment or identification strategy, checks on assumptions, and effect estimates with uncertainty. |
| A relationship or pattern exists | Clear population and measures, treatment of selection and missingness, and limits on inference. |
| A qualitative interpretation explains a process | Evidence-linked interpretation, sampling rationale, reflexivity and consideration of conflicting cases. |
| A literature review resolves a question | Transparent search and eligibility, fit-for-purpose evidence appraisal and synthesis that reflects disagreement and uncertainty. |
| A model, dataset or artifact improves a task | Strong comparators, a fair and independent evaluation, error analysis, and reproducible settings or materials. |
| A theory or framework adds an explanation | Explicit assumptions and boundary conditions, comparison with competing accounts, and propositions or implications readers can examine. |

Select the reporting standard for the study design and discipline during protocol development. For health research, the EQUATOR library indexes guidelines by study type. [EQUATOR reporting guideline library](https://equator-network.org/reporting-guidelines/index.html)

## Run a pre-submission review

1. **Contribution.** Can a reviewer distinguish the advance from the closest work using the introduction and one evidence table?
2. **Methods.** Can a reviewer trace the sample or corpus, decisions, exclusions, measurements, deviations and analysis?
3. **Results.** Does each headline claim have a specific supporting table, figure, source passage or analysis? Are important contradictory findings and uncertainty visible?
4. **Robustness.** Which reasonable alternative explanation could change the conclusion? Test it where feasible and explain any remaining threat.
5. **Journal fit.** Verify the journal's official scope, article type, fees and availability policies. Record the rankings source, category, year and verification date. Check the fit against recent papers.
6. **Submission package.** Prepare the manuscript, cover letter, declarations, supplements, data and code availability statements, and any applicable reporting checklist. Record who owns revisions and how reviewer responses will be tracked.

## Worked application to startup decision support

Use the literature review to establish whether existing studies already test **evidence fidelity when LLMs support startup decisions under uncertainty**. If the gap holds, test the structured prompt against a plain baseline and a concise evidence-only instruction. The third arm helps establish whether any improvement comes from the broader decision structure beyond the evidence instruction. Use held-out cases, identical evidence packets, blinded raters, and paired case-level estimates. Report both unsupported claims and unnecessary deferral. Qualify the central claim to performance on the tested cases and settings. A separate founder study would support claims about human decision behavior.

The [revised pilot](research-pack/12_REVISED_PILOT_REVIEW.md) already collected all three conditions on three development cases. The [held-out plan](research-pack/13_HELD_OUT_ANALYSIS_PLAN.md) specifies the main comparison, case weighting and a secondary test of whether the advice responds to conflicting records.
