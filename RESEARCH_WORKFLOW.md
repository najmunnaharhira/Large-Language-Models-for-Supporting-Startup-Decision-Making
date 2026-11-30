# Reusable research workflow

Start every project with a research question, a decision about what evidence could answer it, and a record of how you will judge that evidence. Use the Double Diamond to explore the problem, narrow the question, develop the method, and evaluate the results. If a gate fails, record the reason and return to the phase that can resolve it.

For projects targeting a first-quartile journal, apply the [Q1 publication-readiness workflow](Q1_RESEARCH_WORKFLOW.md) alongside the six phases below.

## 1. Follow the six phases

| Phase | Work | Artifact and completion gate |
|---|---|---|
| 0. Foundation | Record the intended contribution, audience, roles, resources, milestones and data access. Identify any review, consent or licensing requirements that apply. | **Project brief and decision log.** A feasible evidence source and an owner are identified. |
| 1. Discovery · Discover | Run and log searches, screen sources, extract evidence, compare methods and scan for unresolved questions. Consult practitioners when the question depends on their experience. | **Search log, evidence matrix and opportunity register.** Each shortlisted opportunity has traceable evidence and a credible explanation of why it remains open. |
| 2. Definition · Define | Specify the research question, scope, intended claim and study design. Define constructs, estimands or interpretive aims as appropriate. Check feasibility and decide what evidence would challenge the proposed contribution. | **Draft protocol and design rationale.** Every question maps to a data source and an analysis. |
| 3. Development · Develop | Pilot recruitment, screening, instruments, coding, data collection or code. Inspect missingness, burden, measurement and recoverability. Revise the design and record why. Freeze the protocol before confirmatory collection or analysis as applicable. | **Pilot report and versioned protocol.** Critical failures have a resolution and the final design fits available resources. |
| 4. Delivery · Deliver | Collect or assemble evidence under the approved protocol. Preserve provenance, quality checks, exclusions and deviations. Execute the analysis and distinguish planned from exploratory work. | **Analysis snapshot and evidence-backed results.** Every result traces to a source, transformation and analysis record. |
| 5. Validation · Deliver | Challenge findings with the checks suited to the design. Verify manuscript claims, citations, tables and figures. Review sharing permissions and package the research artifacts. | **Manuscript and release record.** Another researcher can understand what was done and reproduce or audit what the available materials permit. |

## 2. Choose the study path

| Study type | Design and analysis choices | Validation |
|---|---|---|
| Experiment or quasi-experiment | Define intervention, comparator, outcome, unit and estimand. Plan assignment or identification, sample size and missing data. | Check assignment or identification assumptions, attrition, effect uncertainty and sensitivity. |
| Survey or observational study | Define the sampling frame, measures, target population and model. Record confounders and the limits of the design. | Check measurement quality, selection, missingness, model assumptions and alternative specifications. |
| Qualitative research or case study | Define case selection, sampling rationale, interview or observation guides, analytical approach and researcher role. | Maintain an audit trail. Examine discrepant cases and substantiate interpretations with contextualized evidence. |
| Systematic or scoping review | Define databases, queries, eligibility, screening and extraction. Plan appraisal and synthesis when warranted by the review question. | Record selection flow, exclusions, agreement or reconciliation, evidence limitations and search coverage. |
| Benchmark, dataset or computational study | Document provenance, licenses, comparison conditions, splits, settings, evaluation criteria and raw output. Keep pilot and test material distinct. | Check leakage, measurement or annotation reliability, robustness, uncertainty and rerun instructions. |
| Design science or prototype evaluation | Derive requirements from evidence, build alternatives and test the artifact against defined criteria in realistic tasks. | Document iterations, failures, comparison criteria and the scope of demonstrated utility. |
| Mixed methods | Define why both strands are needed, their sequence and where they connect. | Use a joint display or integrated narrative. Explain what converges, diverges or remains unresolved. |
| Conceptual or theoretical research | Define terms, assumptions, existing theories, proposed relationships and boundary conditions. | Test logical consistency against counterexamples and derive claims or propositions future studies can examine. |

## 3. Turn a paper corpus into a study

Start with a corpus inventory and log the search dates, queries, filters and eligibility decisions. Record whether each source was available in full, as an abstract, or through metadata. Use the following sequence for 40+ papers or a smaller corpus. Work in batches if needed and reconcile paper IDs before synthesis.

1. **Extract.** Build a paper-by-paper evidence matrix covering questions, theories, contexts, methods, measures, findings and limitations.
2. **Synthesize.** Build a knowledge map and group studies into themes. Trace how the field changed when theories, datasets or methods changed. Compare contradictions in context and preserve conflicting evidence.
3. **Audit.** Look for recurring design and measurement weaknesses, repeated assumptions, unexpected findings and boundary conditions. Distinguish author-stated future work from questions inferred by the researcher.
4. **Scan.** Record opportunities involving contradictions, missing populations or contexts, missing variables, untested mechanisms, weak methods, outdated evidence, theory conflicts, replication and unanswered author questions.
5. **Verify novelty.** For each shortlisted opportunity, compare the closest studies and run a targeted follow-up search. Record the proposed contribution, what would invalidate it, and the smallest defensible study.
6. **Frame the contribution.** Use a conceptual model with evidence for each relationship when the question calls for one. Use sensitizing concepts, competing explanations or design requirements when those better fit the method. For a multi-study agenda, show how each study informs the next and which follow-ups depend on earlier findings.

### Copyable records

```text
Evidence matrix
Paper ID | DOI/link | access level | page/section | question | theory |
population/context | dataset/sample | design and measures | finding/effect |
uncertainty | limitation | author-stated future work

Opportunity register
Opportunity ID | gap type | paper IDs and locators | author-stated or inferred |
why unresolved | closest work | what would change the claim |
research question | minimum defensible study | feasibility | decision

Protocol card
Question | expected contribution | study path | scope and units |
data source and access | sampling or eligibility | outcomes or coding |
analysis and validation | pilot acceptance criteria | review requirements |
freeze date/version where applicable | owner

Decision and deviation log
Date | phase | decision or deviation | rationale and evidence |
impact on interpretation | owner | protocol or artifact version
```

### Copyable assistant prompt

```text
Help me complete [phase] for [topic] using [study path].
Inputs: [paper IDs, notes, protocol, or data dictionary].
Produce: [specific artifact from the six-phase workflow].
Use the supplied sources. For material claims, cite the paper ID and page,
section, or table when available. Mark missing access and unreported details.
Keep author findings, your synthesis, and proposed hypotheses distinguishable.
For each gap give its type, evidence, why it remains open, a precise question,
and the minimum defensible study. Flag conflicting evidence and novelty claims
that need an updated search. End with the phase gate, unresolved decisions,
and the next action. Leave final inclusion, interpretation, and approval to me.
```

## 4. Close the project

- Verify citations against source texts and match each substantive claim to evidence.
- Document departures from the protocol and distinguish confirmatory results from exploratory findings when applicable.
- Check the analysis from the frozen input snapshot or audit the qualitative chain from evidence to interpretation.
- Package the protocol, instruments, code, metadata, and shareable data or access instructions. Record the version and any access restrictions.
- Update the opportunity register with questions that remain open or emerged from the study.

For the worked startup decision-support application, follow [START_HERE.md](START_HERE.md).
