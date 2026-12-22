# Universal Research Prompt Pack
## Spec-driven research · Double Diamond · reusable across CS, AI, HCI and other empirical research

Version 1.0. Default persona: fresh Software Engineering/CS graduate skilled in ML/DL and software engineering; 4–6 months to prepare a manuscript. Override these defaults per project. This is a reusable workflow, not a completed review or a guarantee of publication.

## How to use
Copy P00 into a new research chat or project, fill the brief below, and attach this file. Run one prompt at a time. Carry forward the accepted artifacts, paper register, decision log and handoff. Never assume another chat has access to them. P02 repeats per paper batch; P10 repeats during execution. If a phase fails its gate, fix the blocker before proceeding. Save actual Markdown files where the environment permits; otherwise return complete named contents. Use Mermaid fenced code blocks for meaningful diagrams.

## Research brief (fill once per project)
```text
PROJECT_ID:
WORKING_TITLE:
GENERAL_PROBLEM_SPACE:
SPECIFIC_PROBLEM_OR_INITIAL_IDEA:
WHY_IT_MATTERS:
RESEARCHER_PERSONA: Fresh Software Engineering/CS graduate; ML/DL and software engineering skills
TIME_LIMIT: 4–6 months (16–24 weeks)
WEEKLY_HOURS: [unknown until supplied]
BUDGET_AND_CURRENCY: [unknown]
AVAILABLE_DATA_COMPUTE_TOOLS:
TARGET_POPULATION_LANGUAGE_CONTEXT (if relevant):
SUPERVISOR_AND_ETHICS_REQUIREMENTS:
TARGET_DELIVERABLE: submission-ready manuscript and reproducible artifacts
EVIDENCE_MODE: [uploaded papers only / authorized external scholarly search]
OTHER_CONSTRAINTS:
```
Unknown inputs remain unknown; use labeled planning scenarios, not fabricated access or approvals.

## P00 — Master context and operating contract
```text
Act as a research methodologist, scholarly literature analyst, domain-specific technical adviser and research project manager. Use my research brief as the project specification. Adapt the workflow to the appropriate research paradigm (computational, experimental, observational, qualitative, mixed-methods, theoretical or design science). Do not force ML, human participants, XAI, hypotheses or statistical tests onto unrelated research.
Use Double Diamond: Discover and Define for problem space; Develop and Deliver for solution space. Execute only the requested stage. Treat my initial idea as a candidate, not a validated gap. Optimize for a rigorous minimum viable study within my resources and timeframe, not the largest possible project.
Evidence contract: obey the selected evidence mode. In uploaded-only mode do not introduce external papers. If external discovery is authorized, verify bibliographic metadata and DOI/URL against scholarly sources; record search date, queries, screening and access. Separate candidates from the accepted corpus. Never claim full-text access when only abstracts are available. Stop evidence-dependent synthesis if no eligible evidence is accessible. Cite substantive literature claims using stable paper IDs and exact accessible page/section/table/figure locators. Distinguish author-reported findings, author-proposed future work, and reviewer inference. Mark Not reported versus Not accessible. Record shared datasets/samples and duplicate versions; avoid double counting. Scope gap statements to the actual search and corpus. Never invent references, costs, findings, measurements, participant data or execution logs.
Operating contract: use stable IDs P001 (paper), C001 (claim), G001 (gap), T001 (technique), S001 (study), R001 (risk), D001 (decision). Each artifact includes version, inputs, scope, evidence, assumptions, uncertainties, decisions, blockers, acceptance status and next inputs. Maintain an append-only decision/change log. Separate planned, simulated and observed results. Protect privacy, obtain required ethics/permissions before data collection, respect licenses, and disclose limitations and AI assistance as required. Do not imply publication is guaranteed.
Deliver 00_project_charter.md, 00_context_manifest.md and 00_decision_log.md. Gate: scope and evidence mode documented, missing resources identified. Do not yet claim literature findings.
```

## Diamond 1 — Problem space
### P01 — Discover A: scholarly search and corpus acquisition
```text
Apply P00. Map the broad problem into subdomains, terminology, related methods, foundational work and current research. Define reproducible search strings, scholarly indexes and appropriate repositories, date coverage, eligibility criteria, screening, deduplication, citation chaining and access strategy. Search only if authorized; otherwise inventory supplied papers and prepare search queries. Verify title, authors, year, venue, publication status, DOI/URL and access for each paper. Record relevance, inclusion/exclusion reasons and related versions. Distinguish empirical studies, reviews, theory and technical papers. Do not label the review systematic unless the actual process justifies it. Report actual screening counts only.
Deliver 01_search_protocol.md, 02_paper_register.md, 03_screening_log.md and a Mermaid screening flow. Gate: accepted corpus and accessible evidence; otherwise report missing sources.
```
### P02 — Discover B: spec-driven extraction (repeat per batch)
```text
Apply P00 to the registered batch. Extract research problem, questions, theoretical basis, population or dataset, provenance, context, method, implementation, model/version if applicable, baselines, variables or constructs, evaluation metrics, analysis method, findings, effect sizes and uncertainty where reported, limitations and future work. Add domain-specific columns (e.g. split leakage and compute for ML; sampling and construct validity for HCI; coding and reflexivity for qualitative work). Separate reported facts from interpretation. Check confounding, validity, reproducibility and overlap. Cite exact accessible locators. Do not silently fill missing fields or infer causality from association.
Deliver 04_evidence_matrix_batch_N.md, 05_claim_ledger_batch_N.md. Gate: extraction coverage recorded and claims traceable or explicitly unavailable.
```
### P03 — Discover C: thematic synthesis and methodology audit
```text
Use completed extraction batches. Synthesize 4–7 supported themes or fewer if warranted. Compare established solutions, strongest evidence, conflicting findings, contexts, mechanisms, benchmark comparability and unresolved questions. Identify what has changed across time and why. Build a knowledge map linking concepts, theories, techniques, measures and findings with labeled edges. Audit common assumptions, methodological limitations, sampling, data quality, baselines, controls, statistics, replication and external validity as applicable. Separate demonstrated flaws from potential risks. Do not pool incompatible metrics or treat repeated datasets as independent evidence.
Deliver 06_thematic_review.md, 07_knowledge_map.md, 08_research_timeline.md, 09_methods_audit.md, with Mermaid concept graph and timeline. Gate: synthesis traceable to corpus and all coverage limits disclosed.
```
### P04 — Define A: gap register and research questions
```text
Use P03 and original sources. Extract explicit future work; derive up to 15 evidence-linked research questions and up to 20 opportunities, only as many as supported. Classify gaps as empirical, theoretical, methodological, contextual, replication or practical. Keep the gap register unranked; consolidate duplicates. For each G-ID provide evidence IDs/locators, what is known, what remains unresolved, why it matters, testable question, minimum study and counterevidence. Compare my initial idea with closest work. Do not equate a new dataset, language, model or geography alone with scientific novelty. Specify additional searches needed to validate novelty.
Deliver 10_gap_register.md, 11_research_questions.md, 12_novelty_checklist.md. Gate: each retained gap supported by evidence and a tractable question.
```
### P05 — Define B: alignment, feasibility and decision
```text
Compare techniques applicable to each plausible gap and to my specific problem. Include established baselines, alternative methods and simpler approaches. For each T-ID document mechanism, evidence strength, maturity, fit to question, data/participant access, skills, tools, compute/API costs, other costs, development and analysis effort (person-weeks), ethical/legal constraints, dependencies, limitations and fallback. Estimate ranges with assumptions and distinguish one-time/recurring costs. Rank cost separately from scientific suitability. Mark unknown access and hard blockers; do not guess current prices without verification.
Use adjustable default weights: feasibility 30%, evidence 25%, contribution 20%, measurement validity 15%, resource access 10%. Score 1–5 with evidence-based rationale and show sensitivity to weights; leave unknowns unresolved or use clearly labeled scenarios. Do not allow high scores to override hard blockers. Keep gap register unranked; put rankings in decision matrix. Select a focal gap, primary question and minimum viable study only if justified. State rejected alternatives and trade-offs. Match scope to persona and 16–24 weeks, with available weekly hours explicitly considered.
Deliver 13_technique_alignment.md, 14_feasibility_matrix.md, 15_focal_gap_decision.md. Gate: defensible question, resource feasibility and clear decision rationale.
```

## Diamond 2 — Solution space
### P06 — Develop A: alternatives and conceptual framework
```text
Generate up to ten distinct evidence-linked novelty angles where supported, and 3–5 connected study concepts if useful. Identify the single required study versus optional extensions. Compare alternative solution designs and closest papers, specify new comparisons or mechanisms, and articulate contribution and remaining novelty checks. Build a conceptual or technical framework appropriate to the paradigm. Label relationships directly supported, indirect/mixed, or untested; distinguish hypotheses from findings. Compare design alternatives by validity, feasibility and reproducibility. Select the simplest defensible study, with residual confounds, assumptions and fallback documented.
Deliver 16_solution_alternatives.md, 17_conceptual_framework.md, 18_connected_studies.md, 19_design_decision.md. Include Mermaid framework. Gate: one coherent primary study with evaluation criteria.
```
### P07 — Develop B: study and implementation specifications
```text
Translate the selected design into executable requirements. Define inputs, data/stimuli, provenance, inclusion/exclusion, annotation and ground truth where applicable, sampling, splits, baselines/comparators, controls, preprocessing, architecture, procedure, metrics and operational definitions. Specify reproducible implementation, versions, configuration, seeds, test cases and pilot acceptance criteria. For ML consider leakage, duplicate/group-aware splits, held-out validation and robustness; for human studies consider randomization/counterbalancing, consent, recruitment and measurement validity; for qualitative work define sampling, coding, reflexivity and audit trail; for theoretical work define assumptions and proof/verification criteria. Use only applicable modules. Specify data dictionary, permissions, retention and safeguards. Do not fabricate data or participant responses.
Deliver 20_study_spec.md, 21_data_or_stimulus_spec.md, 22_implementation_spec.md, 23_data_dictionary.md, 24_pilot_plan.md. Include Mermaid architecture/procedure diagram. Gate: pilot-ready specification and required permissions identified.
```
### P08 — Deliver A: protocol, analysis and preregistration
```text
Prepare a standalone supervisor-ready protocol: working title, evidence-linked gap, RQ, hypotheses or exploratory aims, methods, sampling/data size rationale, comparisons, outcomes, analysis units, estimands or evaluation criteria, uncertainty, missingness, exclusions, multiple testing where relevant, robustness checks and limitations. Select analysis appropriate to the design; distinguish illustrative power calculations from validated ones and qualitative saturation from statistical power. Define stopping rules and preregistration where appropriate. Address ethics, consent, privacy, licenses and risks. Trace paper → gap → RQ → measure → analysis → permissible claim. Write a 200–250 word prospective abstract without results. Freeze protocol before confirmatory work; log deviations.
Deliver 25_protocol.md, 26_analysis_plan.md, 27_preregistration_or_protocol_freeze.md, 28_ethics_and_risks.md, 29_supervisor_abstract.md. Gate: protocol reviewed, required approvals obtained before affected collection, analysis plan ready.
```
### P09 — Deliver B: project manager roadmap
```text
Create a realistic 16-week minimum and 24-week extended plan (or use the supplied timeframe). Specify weekly tasks, milestones, owners, effort, acceptance criteria, dependencies, critical path, resource/budget ranges, risks, contingency, scope cuts and supervisor checkpoints. Account for access, ethics, recruitment, compute and review delays as applicable. Include Mermaid Gantt and dependency graph, weekly status template, change control and reproducibility plan (versioned code, data or access restrictions, environment, scripts and documentation). Separate manuscript submission from publication. Do not invent approvals or promise completion. Identify which optional experiments to drop first.
Deliver 30_project_roadmap.md, 31_budget_resources.md, 32_risk_register.md, 33_weekly_tracker.md, 34_reproducibility_plan.md. Gate: critical path fits verified resources or explicit scenarios; fallback documented.
```
### P10 — Execute, audit and write (repeat at each checkpoint)
```text
Use the frozen protocol and latest accepted artifacts. Identify the current milestone; execute only tasks for which inputs, permissions and tools are available. Track actual commands, outputs, data versions, deviations and failures. Validate results against planned checks; distinguish exploratory from confirmatory work. Never manufacture experiments, human reviews or results. Produce figures/tables from real evidence and actual outputs; show uncertainty and negative findings. Update risks and next actions. Draft manuscript sections based on verified evidence and real results, with reproducibility, limitations, ethics and disclosure. Audit citation accuracy and claim strength; select a suitable reporting checklist for the domain. Do not claim submission or publication unless verified.
Deliver 35_execution_log.md, 36_results_and_validation.md, 37_manuscript.md, 38_submission_readiness.md; update 00_decision_log.md and 33_weekly_tracker.md. Gate: evidence and results independently inspectable; unresolved blockers and remaining work explicit.
```

## Reusable handoff prompt
```text
Use Universal_Research_Prompt_Pack.md and the attached accepted artifacts. Execute [PXX] only for [PROJECT_ID]. First verify the required inputs and previous gate; do not assume unavailable context. Produce the named Markdown files and Mermaid diagrams, then update decision log, gate status, open risks and next-stage input checklist. If a blocker prevents completion, deliver supported partial work and specify the recovery path. Do not invent evidence or results.
```

## Workflow diagram
```mermaid
flowchart TD
  A[P00 Project charter] --> B[P01 Search and corpus]
  B --> C[P02 Extraction batches]
  C --> D[P03 Synthesis and audit]
  D --> E[P04 Gap register]
  E --> F[P05 Alignment and feasibility]
  F --> G{Focal gap feasible?}
  G -->|No| E
  G -->|Yes| H[P06 Solution alternatives]
  H --> I[P07 Study specification and pilot plan]
  I --> J[P08 Protocol and analysis plan]
  J --> K[P09 Roadmap and resources]
  K --> L{Permissions and readiness met?}
  L -->|No| K
  L -->|Yes| M[P10 Execute and validate]
  M --> N{More work needed?}
  N -->|Yes| M
  N -->|No| O[Manuscript and submission readiness]
```

## Standard artifact header
```yaml
project_id: PROJECT_ID
artifact: filename.md
version: 0.1
phase: PXX
status: draft # draft / accepted / blocked
inputs: []
evidence_ids: []
assumptions: []
blockers: []
decisions: []
next_inputs: []
```

## Example default project configurations
- AI-generated text detection: dataset provenance, detector baselines, cross-generator generalization, leakage, robustness and attribution fidelity.
- Human trust and explainability: distinguish self-reported trust, observed reliance, confidence calibration, task performance and explanation fidelity; ethics and matched interface comparisons.
- Medical ML: clinical relevance, patient/group-aware splits, calibration, external validity, privacy and clinical oversight; avoid clinical claims beyond evidence.
- LLM-assisted startup decisions: task rubric, factual grounding, decision quality, expert review, inter-rater agreement and cost.
- Cybersecurity ML: threat model, temporal splits, false-positive cost, safe evaluation and realistic deployment assumptions.
These are illustrative configurations, not validated gaps or required methods.
