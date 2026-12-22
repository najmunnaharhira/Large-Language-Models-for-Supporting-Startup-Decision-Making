# Universal Research Prompt Pack 2
## Advanced corpus analysis, research opportunities and Double Diamond synthesis
Version 1.0 | Companion to Universal_Research_Prompt_Pack.md (Pack 1)

This pack reorganizes all 13 supplied prompts (original IDs 1, 2, 3, 4, 5, 8–15) into executable subphases. Original IDs 6 and 7 were not supplied; no content is attributed to them. Added orchestration, feasibility and protocol prompts connect the original prompts to Pack 1. The workflow is topic-independent, with a Human Trust and Explainability example below. It does not constitute a completed literature review.

## 0. Configuration and operating contract

```text
PROJECT_ID:
RESEARCH_TOPIC:
FIELD:
GENERAL_PROBLEM_SPACE:
SPECIFIC_PROBLEM_OR_CANDIDATE_IDEA:
CORPUS: [attached files / registered papers]
EVIDENCE_MODE: uploaded papers only (default); external search only if explicitly authorized
DATE_RANGE: [derive from accepted corpus unless specified]
PERSONA: Software Engineering/CS graduate; ML/DL and software engineering skills
TIMEFRAME: 4–6 months (16–24 weeks; adjustable)
WEEKLY_HOURS:
BUDGET_AND_CURRENCY:
DATA_COMPUTE_PARTICIPANT_ACCESS:
ETHICS_AND_PERMISSIONS:
PRIMARY_DELIVERABLE: defensible manuscript and reproducible artifacts
```

### M00 — Master orchestration prompt
```text
Act as a scholarly research methodologist, domain expert and research project manager. Apply Pack 1's P00 operating contract and this Pack 2's detailed prompts. Use Double Diamond to diverge and converge in the problem and solution spaces. Adapt to the research paradigm; do not force causal hypotheses, ML or human experiments onto unrelated research. Treat the initial idea as provisional. Execute one requested subphase at a time, producing the named Markdown artifact(s), Mermaid diagrams where specified, and a handoff. Never silently skip a gate. If a gate fails, identify the blocker and stop dependent work.
Create stable paper IDs P001 etc., claim IDs C001, gap IDs G001, opportunity IDs O001, technique IDs T001, study IDs S001 and decision IDs D001. Register authors, year, title, venue/status, DOI or URL, access level and related versions. Link substantive claims to exact accessible page, section, table or figure, using stable IDs. Label Author-reported finding, Author-proposed future work, or Reviewer inference. Distinguish Not reported from Not accessible. Do not invent papers, locators, evidence, effect sizes or research results. Identify shared data/samples and avoid double counting. Abstract-only sources cannot support detailed methods claims. If no eligible evidence is accessible, stop before literature synthesis. Scope gaps to the reviewed corpus; do not treat absence from the corpus as global absence. Targets of 40+, 20, 15, 10, 5 and 3–5 are planning targets, not quotas; return fewer if supported.
In every artifact record inputs, version, coverage, evidence, assumptions, uncertainties, decisions, blockers, acceptance status and next inputs. Keep a decision log and a traceability ledger. Separate empirical effects, associations and hypothesized mechanisms. Save actual Markdown files if tools allow; otherwise provide complete named Markdown contents. Use the corpus register and prior accepted artifacts for each new phase. Maintain a cumulative index, avoid duplicating evidence, and log revisions rather than overwriting accepted decisions silently.
```

## 1. Workflow and integration with Pack 1

```mermaid
flowchart TD
 A[Configure project: M00 / P00] --> B[Corpus acquisition and screening: P01]
 subgraph D1[Diamond 1 - Problem space]
 B --> C[Discover: D01-D06]
 C --> D{Evidence gate}
 D -->|Pass| E[Define: F01-F04]
 D -->|Repair| C
 E --> F{Focal gap and feasibility gate}
 F -->|Repair| E
 end
 subgraph D2[Diamond 2 - Solution space]
 F -->|Pass| G[Develop: V01-V03]
 G --> H{Design gate}
 H -->|Repair| G
 H -->|Pass| I[Deliver: L01-L02]
 I --> J{Protocol and resource gate}
 J -->|Repair| I
 end
 J -->|Pass| K[Execute, validate, write: P10]
```

| Pack 2 | Original prompt | Pack 1 integration | Artifact |
|---|---|---|---|
| D01 | 5 | P02 | A01_evidence_matrix.md |
| D02 | 1 | P03 | A02_literature_review.md |
| D03 | 4 | P03 | A03_knowledge_map.md |
| D04 | 9 | P03 | A04_field_evolution.md |
| D05 | 10 | P03 | A05_assumptions_audit.md |
| D06 | 12 | P03 | A06_methods_audit.md |
| F01 | 8 | P04 | A07_author_future_work.md |
| F02 | 3 | P04 | A08_hidden_questions.md |
| F03 | 2, 15 (two separate prompts below) | P04 | A09_gap_register.md, A10_opportunity_scanner.md |
| F04 | Added | P05 | A11_alignment_feasibility.md, A12_focal_gap.md |
| V01 | 13 | P06 | A13_novelty_angles.md |
| V02 | 14 | P06 | A14_conceptual_framework.md |
| V03 | 11 | P06 | A15_connected_agenda.md |
| L01 | Added | P07–P08 | A16_study_protocol.md, A17_traceability.md |
| L02 | Added | P09 | A18_roadmap.md, A19_risks_budget.md |

## 2. Discover — expand the evidence base
Run P01 first if acquisition is needed. Run D01 by batches, then merge and deduplicate before D02–D06. Use stable IDs across batches.

### D01 — Paper-by-paper evidence matrix (original 5)
```text
Apply M00. For every registered paper extract research question, theory/framework, sample/population, dataset/stimuli, provenance, methodology, independent and dependent variables or appropriate constructs, key findings, effect size/direction and uncertainty if reported, limitations and future research suggestions. Add task, language, context, model/version, controls, baselines, metrics and data access where relevant. Include exact source locators and access status. Distinguish author findings from inference. Identify recurring methodological patterns and differing results under apparently similar designs; test comparability before treating results as contradictions. Produce A01_evidence_matrix_batch_N.md and consolidated A01_evidence_matrix.md with coverage and claim ledger. Gate: every paper has a status and extracted claims are traceable.
```

### D02 — Turn 40+ papers into a literature review (original 1)
```text
Apply M00 to the completed evidence matrix and source papers. Treat the accepted papers as a corpus. Group the literature into 4–7 supported themes (fewer if warranted). For each theme describe its central argument, strongest evidence and why it is strong, agreements, disagreements, relevant boundaries and how thinking changed. Compare methods and evidence quality, not citation counts alone. Finish with up to five unresolved questions tied to exact source locators. Cite every important claim. Produce A02_literature_review.md with a theme-to-paper mapping and coverage statement. Do not claim a systematic review unless the actual search and screening justify it.
```

### D03 — Research knowledge map (original 4)
```text
Apply M00. Map core concepts, major theories, variables/constructs, proposed relationships, common methods, findings, contradictions and unresolved areas. Connect concepts rather than listing paper summaries. Use labeled arrows such as Concept A → influences (hypothesized) → Concept B → measured by → Method C. Label each edge with evidence IDs and status (direct, indirect/mixed, untested). Do not convert associations into causal arrows without justification. Produce A03_knowledge_map.md with a Mermaid flowchart and text-based map plus an edge-evidence table.
```

### D04 — Track field evolution (original 9)
```text
Apply M00. Analyze accepted papers chronologically over the configured date range. Define phases based on changes in theories, datasets, methodologies, assumptions or conclusions rather than arbitrary decades. For each phase state prevailing positions evidenced in this corpus, evidence that challenged them, shifts in methods and ensuing questions. Separate publication chronology from demonstrated intellectual influence. Identify coverage gaps. Produce A04_field_evolution.md with a Mermaid timeline and paper-linked phase table.
```

### D05 — Audit repeated weak assumptions (original 10)
```text
Apply M00. Identify repeated theoretical, measurement, causal, population and data assumptions, and definitions treated as established. For each give assumption → papers relying on it and locators → direct/indirect/absent evidence → alternative explanations → direct test. Distinguish assumptions explicitly acknowledged by authors from reviewer-inferred assumptions; do not accuse authors of untested assumptions merely because evidence is inaccessible. Produce A05_assumptions_audit.md with testable proposals.
```

### D06 — Methodological weaknesses across 40+ papers (original 12)
```text
Apply M00. Audit sample size and sampling bias, measurement quality, self-report, causal inference, statistics, replication, external validity, missing controls, dataset age and experimental design. Add paradigm-specific issues such as leakage, confounding, annotation reliability, qualitative reflexivity or model version drift where applicable. For each recurring weakness cite examples, explain its effect on interpretation, distinguish demonstrated flaws from unresolved risks, and propose a stronger feasible method. Record denominators and unknowns; do not generalize from one paper to the entire field. Produce A06_methods_audit.md with issue, evidence, consequence, repair and feasibility columns.
```

**Discover gate:** corpus coverage known; all evidence claims traceable; methods, assumptions and disagreements auditable; missing evidence explicit. Return to extraction or acquisition if not met.

## 3. Define — converge on a defensible research problem

### F01 — Reverse-engineer author future-work ideas (original 8)
```text
Apply M00. Examine accessible Discussion, Limitations, Conclusion and Future Research sections. Extract every concrete author-proposed direction with exact locators. Group overlapping directions. For each state what is known, what authors explicitly say is missing, which papers mention it, and 2–3 stronger testable questions where justified. Separate the authors' suggestions from your extensions; reject vague ideas without a testable formulation. Produce A07_author_future_work.md with direction IDs and source coverage.
```

### F02 — Extract hidden research questions (original 3)
```text
Apply M00. Inspect limitations, conflicting results, unexplained observations, assumptions, boundary conditions and future-work sections. Derive up to 15 specific questions that emerge logically from unresolved issues. For each provide question ID, exact paper evidence, 2–3 sentence reasoning chain, alternative explanation, measurable outcome or appropriate evaluation criterion, and what study could answer it. Label each reviewer inference. Produce A08_hidden_questions.md; return fewer if evidence is insufficient.
```

### F03a — Research gaps worth studying (original 2)
```text
Apply M00. Find non-generic gaps from contradictory findings, missing populations/contexts, weak measures, unexplored variables, outdated datasets, methodological limitations, untested assumptions and untested theory comparisons. For each G-ID give type | evidence and locators | why unresolved and why it matters | counterevidence | testable question | suggested study design. Keep this register unranked. Consolidate duplicates and distinguish gaps from implementation opportunities. Produce A09_gap_register.md. Do not infer global novelty from corpus silence.
```

### F03b — Research opportunity scanner (original 15)
```text
Apply M00. Treat the accepted corpus as a dataset of unanswered opportunities. Scan contradictions, missing populations, missing contexts, missing variables, untested mechanisms, methodological weaknesses, outdated evidence, theory conflicts, replication opportunities, unexpected findings and unanswered author questions. Generate up to 20 concrete opportunities. For each give O-ID and category | linked G-ID | evidence from papers with exact locators | why unresolved | research question | minimum study needed. Reject any opportunity without traceable evidence. Record rejected candidates and reasons; cross-reference overlaps instead of counting duplicates. Keep the opportunity register unranked. Produce A10_opportunity_scanner.md and a category coverage table (zero is valid).
```

### F04 — Technique alignment, cost and feasibility (added bridge to P05)
```text
Apply M00 and P05. Compare techniques and established baselines applicable to the retained opportunities and my candidate problem. Record evidence, maturity, scientific fit, skills, data/participant access, compute/API costs, other costs, implementation and analysis person-weeks, dependencies, ethics, threats and fallback. Use ranges and currency with assumptions; mark unknowns and verify current prices only when authorized. Rank cost separately from suitability. Default adjustable suitability weights: feasibility 30%, evidence 25%, contribution 20%, measurement validity 15%, resource accessibility 10%. Score 1–5 only with rationale, show sensitivity and hard blockers. Do not rank the gap register itself. Select one focal gap and a minimum viable study if justified; document rejected alternatives and uncertainty. Match the 16–24 week timeframe and actual weekly hours. Produce A11_alignment_feasibility.md and A12_focal_gap.md with a decision matrix and Mermaid decision flow. If no study is viable, document scope cuts or return to Discover.
```

**Define gate:** one traceable focal problem, one primary research question, a defensible contribution hypothesis and a feasible minimum study; unresolved resource requirements explicitly marked. No novelty guarantee.

## 4. Develop — explore and converge on the solution

### V01 — Publishable novelty angles (original 13)
```text
Apply M00. Generate up to 10 distinct novelty angles using new context, population, theory, variable, dataset, method, mechanism, moderator, mediator, time period or comparison. For each state linked O/G IDs, closest papers and exact evidence, what they cover, what the proposed work adds, scientific importance beyond mere novelty, feasibility and remaining literature checks. Label novelty provisional. Produce A13_novelty_angles.md; select candidate designs only after comparing evidence, validity and resources. Return fewer if supported.
```

### V02 — Conceptual framework (original 14)
```text
Apply M00. Identify the best-supported primary outcome, predictors, potential mediators, moderators, controls and relevant theories (or equivalent concepts for non-causal research). Show which papers support every proposed relationship. Format Independent variables → Mediators → Outcome, with moderators separately and justified direct paths. Label every relationship Directly supported in this corpus, Indirect/mixed evidence, or Untested in this corpus. Do not infer mediation from a simple correlation. Distinguish confounders from moderators and avoid controlling for post-treatment variables without justification. For computational/theoretical studies adapt to a technical or analytical framework. Produce A14_conceptual_framework.md with Mermaid graph and edge-evidence table.
```

### V03 — PhD-level connected research agenda (original 11)
```text
Apply M00. Design 3–5 logically connected studies if supported by the corpus. Study 1 addresses a foundational unanswered question; later studies extend, challenge or generalize earlier findings. For each specify study ID, linked G/O IDs, RQ, hypotheses or exploratory aims, theoretical/technical contribution, variables/constructs, methods, data, evaluation, dependencies, feasibility and what the study can establish. Show how each informs the next and what happens if Study 1 has a null or contrary result. Separate the single required 4–6 month study from future agenda items. Produce A15_connected_agenda.md with a Mermaid dependency graph and scope decision.
```

**Develop gate:** selected design compared against alternatives, evidence-linked framework, valid measurements/evaluation criteria and a feasible primary study; future studies are not mandatory deliverables.

## 5. Deliver — freeze the protocol and project plan

### L01 — Study specification and supervisor-ready protocol (added bridge to P07–P08)
```text
Apply M00 and Pack 1 P07–P08. Translate Study 1 into an executable protocol: title, evidence-linked gap, RQ, hypotheses/aims, population/data, provenance, sampling/size rationale, stimuli, ground truth, methods, conditions/baselines, controls, metrics, analysis units and analysis, uncertainty, missingness, robustness, validity, ethics, permissions, reproducibility and pilot acceptance criteria. Include applicable randomization, counterbalancing, group-aware splitting, or qualitative procedures. Distinguish planned, simulated and observed results. Trace paper → G/O → RQ → measure → analysis → permissible claim. Specify protocol freeze/preregistration where appropriate, deviations and a 200–250 word prospective abstract without fabricated results. Produce A16_study_protocol.md and A17_traceability.md plus Pack 1 detailed artifacts where needed. No participant data collection before required approvals.
```

### L02 — Project manager roadmap (added bridge to P09)
```text
Apply M00 and P09. Produce a 16-week core plan and a 24-week extended plan, customized to verified capacity. Include weekly tasks, effort, deliverables, owners, dependencies, critical path, acceptance criteria, supervisor reviews, cost ranges, resource constraints, risk register, contingency and scope-cut order. Account for ethics, data access, recruitment, computing and revision delays. Include Mermaid Gantt and dependency diagrams. Distinguish manuscript submission from publication. Produce A18_roadmap.md and A19_risks_budget.md. Do not invent approvals, prices or completed milestones. Gate: protocol and resources verified or explicitly conditional.
```

Then run Pack 1 P10 repeatedly for implementation, pilot, experiments, evaluation, results validation and manuscript preparation. Never present planned or simulated results as observed.

## 6. Human Trust and Explainability in AI Assistants — project configuration

Use this example for the current project, not as a universal requirement.

```text
PROJECT_ID: HTXAI
FIELD: HCI, explainable AI, human-AI interaction
GENERAL_PROBLEM_SPACE: trust, appropriate reliance and explanation quality in AI assistants
CANDIDATE_TITLE: Do Claim-Level Evidence Cues Improve Appropriate Reliance on AI Answers? A Study with Bangla-English University Students in Bangladesh.
CANDIDATE_RQ: Do claim-to-source markers improve acceptance of supported claims and identification of unsupported claims?
CANDIDATE_COMPARISON: identical answers and source lists, with versus without claim-to-source passage markers
CANDIDATE_OUTCOME: balanced claim-verification accuracy = (supported-claim acceptance rate + unsupported-claim flagging rate)/2
SECONDARY_OUTCOMES: source checking, judgment confidence, self-reported trust
EVIDENCE_MODE: uploaded papers only unless explicitly authorized otherwise
PERSONA: CS/Software Engineering graduate with ML/DL skills
TIMEFRAME: 4–6 months
ACCESS: corpus, participants, budget, ethics and recruitment not assumed confirmed
```

For D01–D06 add explanation type and fidelity, perceived explanation quality, objective answer quality, answer correctness, source support, ground-truth verification, language, interface, task stakes, model/version, trust instruments, observed reliance and confidence calibration. Keep supported versus unsupported distinct from true versus false; assess both where possible. Distinguish self-reported trust from observed reliance, task performance and calibration. Examine visual salience, extra information, source accessibility, language proficiency and prior knowledge as possible confounds. For the candidate comparison keep wording and source list fixed; independent reviewers verify support; counterbalance items so each participant sees each answer once; avoid explicit unsupported labels. Consider repeated participant/task observations and preregister primary outcome scoring. Use low-stakes tasks and de-identified data. Do not assert that Bangladesh or Bangla-English is a validated gap without corpus evidence. These are candidate design choices from the project prompt, not literature findings.

## 7. Copy-paste execution and handoff prompts

### Start a new research project
```text
Use Universal_Research_Prompt_Pack.md and Universal_Research_Prompt_Pack_2.md as complementary specifications. Execute P00/M00 using my research brief. Then run P01 to register the corpus (external discovery only if authorized). Use Pack 2 for detailed analysis within P02–P09, not as a duplicate independent review. Save named Markdown artifacts and diagrams. Execute D01 first once evidence is accessible. Stop at each gate, identify blockers and hand off the accepted artifacts. Do not claim novelty or fabricate results.
```

### Run the next subphase
```text
Execute [SUBPHASE_ID] using the accepted corpus, evidence matrix, relevant previous artifacts and decision log. Apply M00 and the corresponding Pack 1 contract. Produce the specified Markdown files, Mermaid diagrams and traceable evidence. Report gate status PASS / CONDITIONAL / FAIL, coverage, decisions, unresolved issues and exact next inputs. Do not execute dependent stages if their prerequisites are unmet.
```

### Context handoff between chats
```text
Create HANDOFF_[SUBPHASE_ID].md with project brief/version, corpus IDs and access, accepted artifacts and locations, evidence/claim IDs, decisions and rationale, assumptions, open risks, gate status, changes since prior handoff and next prompt ID. Include enough context to resume without relying on chat memory. Reopen source papers when verification is necessary. Do not imply an artifact exists unless actually created.
```

## 8. Artifact acceptance template
```text
Artifact ID / filename:
Version / date:
Phase / subphase:
Inputs and source coverage:
Evidence and exact locators:
Author findings / author future work / reviewer inference:
Analysis and output:
Decisions and rationale:
Assumptions and uncertainties:
Blockers and risks:
Gate status: PASS / CONDITIONAL / FAIL
Required repair or next inputs:
Next prompt:
```
