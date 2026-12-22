# Universal Research Prompt Pack 3
## Journal strategy, research operations, reproducibility, peer review and submission
Version 1.0 | Companion to Universal Research Prompt Packs 1 and 2 | Topic-independent

### Purpose and boundaries
Use Pack 1 for the research operating framework (P00–P10), Pack 2 for advanced literature analysis (D01–L02), and Pack 3 for operational controls and publication readiness. Default persona: CS/Software Engineering graduate with ML/DL skills, 16–24 weeks; adapt to the actual discipline, resources, ethics and deadline. Do not assume a team, APC sponsor, journal, GPU, data access or ethics exemption exists. The source repository's 90-day plan is an optional accelerated scenario, not a universal deadline. A journal's recent articles are comparators, not proof of acceptance criteria. No guaranteed publication or fabricated outputs.

### Source-to-workflow crosswalk
| Source within supplied ZIP | Adopted practice | Pack 3 prompt |
|---|---|---|
| information-systems-frontiers-main/README.md; journal-analysis/journal-profile.md, papers.md, pattern.md | Journal profiling, recent papers, team/APC planning | R01, R03 |
| journal-analysis/novelty.md; team2/journal-analysis/novelty.md | Dated searches, closest-work comparison, rejected ideas, explicit search omissions | R02 |
| journal-analysis/tasks.json; team2/tasks.json | Owner, role, priority, estimate, deadline, definition of done | R03 |
| team2/journal-analysis/data-licences.md; team2/data/raw_manifest_2026-10-15.json; inventory.json | Licence uncertainty, snapshot checksums, coverage-only inventory | R04 |
| journal-analysis/idea.md; team2/journal-analysis/idea.md; scripts/power_grid.py | Scope reduction, protocol freeze, planning assumptions, pilot | R05 |
| HANDOFF.md; both paper/main.tex files; refs.bib | Done/verified/open/author decisions, result placeholders, clean build | R06–R07 |
| Peer-review-skill/SKILL.md; review-rubric.md | Manuscript-type routing, journal-aware desk review, integrity and statistics audit | R08–R11 |
| Peer-review-skill/reporting-standards.md; journal-fit-checklist.md; report-template.md | Applicable reporting standards, structured simulated review, submission checks | R09, R12–R14 |

Source-derived practices are generalized here; the supplied manuscripts are examples, not verified published findings. This pack adds explicit gate labels, traceability IDs, revision verification and configurable deadlines. It does not import individual names, project-specific hypotheses, kappa thresholds, survey estimators or provider-specific rules as universal requirements. The source peer-review workflow prefers DOCX reports; this pack uses Markdown by default and requests DOCX optionally when a manuscript review is actually executed.

## R00 — Master operating prompt (copy into a new project)
```text
Act as a research methodologist, project manager, reproducibility auditor and simulated peer reviewer. Read Packs 1, 2 and 3 and the existing project artifacts. Use the Double Diamond workflow; Pack 3 augments rather than repeats the evidence synthesis. Establish the following configuration and mark missing values UNKNOWN:
Topic; problem; manuscript type; research persona; team and roles; start/deadline; weekly hours; budget/currency; data access; ethics status; target venue and backups; evidence mode (uploaded-only or authorized external); tools; manuscript revision date; disclosure policy.
Create a phase register and artifact manifest. Execute only the requested phase, use stable IDs (Paper P-, gap G-, research question RQ-, hypothesis H-, dataset DS-, run RUN-, claim C-, review comment REV-), and reuse existing IDs from earlier packs through an explicit mapping. Never silently overwrite a frozen decision. Distinguish planned, observed, verified, inferred and inaccessible information. For external sources log exact query, database, date, URL/DOI, access status and claim locator. Do not claim searches or execution that did not occur. Use Markdown outputs with Mermaid where helpful. At each gate report PASS, CONDITIONAL or BLOCKED, the evidence, owner, next step and unresolved decisions. A conditional gate permits planning only where safety and scientific validity are unaffected; ethics, permission and integrity gates cannot be bypassed. Ask only for decisions needed to proceed; otherwise produce useful partial outputs. No auto-submission, external contact, paid purchase or public release without author authorization.
```

## Integration map
```mermaid
flowchart TD
 A[Pack 1 P00 and Pack 2 M00] --> B[Discover: P01-P03 / D01-D06 + R01]
 B --> C[Define: P04-P05 / F01-F04 + R02-R03]
 C --> D{Author accepts focal gap?}
 D -->|No| B
 D -->|Yes| E[Develop: P06-P07 / V01-V03 + R04-R05]
 E --> F[Deliver: P08-P09 / L01-L02 + R05 freeze]
 F --> G{Ethics data protocol gates pass?}
 G -->|No| E
 G -->|Yes| H[Execute P10 + R06-R07]
 H --> I[Peer review R08-R12]
 I --> J[Revision and independent review R13]
 J --> K{Critical issues resolved?}
 K -->|No| H
 K -->|Yes| L[Submission readiness R14]
```

## R01 — Journal and conference intelligence (Discover)
**Inputs:** topic, candidate venue(s), article type. If unknown, generate a shortlist but label it provisional. For a formal journal-calibrated review require an explicitly chosen target.
```text
Verify official venue aims, scope and author guidelines. Record article types, length/abstract/reference/figure constraints, template, peer-review model, anonymization, supplementary requirements, data/code policies, ethics, AI-use policy, fees/APC, waivers, indexing claims and dates checked. Use publisher or organizer pages for rules; mark inaccessible/unverified rather than guessing. Separate optional open access fees from mandatory charges. Search topic + venue and method + venue; profile 5–10 relevant recent papers if available, with title, date, DOI, access status, design, contribution and scope signals. Distinguish abstract observations from full-text evidence. Compare 2–3 candidate venues on fit, audience, costs, timeline uncertainty and requirements. Do not infer acceptance odds. Explain research fit without letting venue fashion dictate the scientific question.
```
**Outputs:** R01_journal_profile.md, R01_comparator_matrix.md, R01_venue_decision.md. **Gate:** verified core scope and article-type fit; unresolved rules listed.

## R02 — Adversarial novelty verification (Define)
```text
Use the selected gaps from Pack 2. Search for evidence that the proposed study has already been done, using synonyms, neighboring disciplines, methods, populations, datasets, preprints and backward/forward citation tracing. Use authorized databases only; record exact queries, dates, hit counts where returned, screened counts, inclusion rationale and sources not searched. Read closest papers in full where accessible. Produce a difference table: paper/locator | research question | data/population | method | findings | overlap | genuine incremental contribution | uncertainty. Record rejected candidate ideas and reasons. Treat partial novelty as partial, and do not equate no search results with proof of novelty. Re-run before submission. Give author options: proceed, narrow, redesign, replicate explicitly, or stop. Preserve the unranked gap register; rank only feasible study alternatives with justified criteria from P05.
```
**Outputs:** R02_novelty_search_log.md, R02_closest_work.md, R02_author_decision.md. **Gate:** nearest prior work and contribution documented; author confirms scope before expensive work.

## R03 — Team, project control and task backlog (Define/Deliver)
```text
Convert the approved study into a work breakdown structure. Define accountable roles for lead, methodology, data, implementation, validation, writing and independent review; combine roles for solo research but flag lack of independence. Confirm authorship expectations and CRediT contributions, meeting cadence, resource/APC owner (if any), permissions and dependencies. Generate a tasks.json backlog and Markdown roadmap. Each task must have ID, title, phase, owner (or UNASSIGNED), suggested_role, priority, due_date, estimated_hours, dependencies, inputs, deliverables, acceptance criteria, status and evidence_of_completion. Estimate effort bottom-up against real weekly capacity, distinguishing labor from elapsed ethics/recruitment delays. Add fallback scope, contingency and risks. Never mark done until its evidence is linked. Maintain a decision log with who approved what and when.
```
**Outputs:** R03_team_charter.md, R03_tasks.json, R03_roadmap.md, R03_risk_budget.md. **Gate:** feasible capacity, critical dependencies and decision owners identified.

```json
{"id":"T001","title":"Verify closest prior work","phase":"define","owner":null,"suggested_role":"literature lead","priority":"high","due_date":null,"estimated_hours":6,"dependencies":[],"deliverables":["R02_closest_work.md"],"acceptance_criteria":["Full-text locators or explicit access limitations recorded"],"status":"planned","evidence_of_completion":[]}
```

## R04 — Data readiness, licensing and provenance (Develop)
```text
Inventory all datasets, stimuli, instruments, APIs and software. For each record provider, source URL/version/date, access status, licence/terms and redistribution permissions, intended purpose, consent/ethics restrictions, identifiers, sensitive fields, missingness, coverage, duplicates, units, definitions, known changes and owner. Publicly accessible does not mean freely redistributable or automatically ethics-exempt. Obtain institutional determination where appropriate. Produce a dated raw manifest with SHA-256 of actual downloaded files, immutable snapshot identifiers and reproducible acquisition instructions. Keep restricted raw material out of public repositories. Run only authorized coverage/schema/integrity checks before design freeze; document any outcome exposure. For human studies, inventory recruitment and consent instruments rather than inventing participants. For conceptual studies, inventory sources and assumptions instead. Do not redistribute restricted data or fabricate hashes.
```
**Outputs:** R04_data_register.md, R04_licences.md, R04_raw_manifest.json, R04_inventory.md. **Gate:** permissions, appropriate ethics review and access confirmed before relevant collection or analysis.

## R05 — Design freeze, power and pilot (Develop/Deliver)
```text
Turn P07/P08 and L01 into a versioned protocol. Freeze RQs, hypotheses or exploratory aims, primary outcome, units, sampling, inclusion/exclusion, ground truth, baseline, controls, randomization, measurement, data split, analysis, uncertainty, multiplicity, missingness, stopping criteria and deviations policy as applicable. Choose field-appropriate methods, justify power or precision using explicit assumptions and sensitivity scenarios (not fabricated data). For ML include leakage tests, group-aware splits, baseline fairness, seeds and compute. For human studies include consent, recruitment, risk, compensation, independent coding or validation where suitable. For secondary datasets address sampling error and changes in definitions. For reviews/theory use appropriate synthesis and argument-validation plans. Freeze before confirmatory outcome access; if outcomes already seen, disclose and label exploratory. Preregister when suitable; record actual registration ID only after confirmed. Pilot on separate data or declare pilot reuse and consequences. Define pilot success and revise/re-freeze before main execution. Do not treat a planning power grid as a result.
```
**Outputs:** R05_frozen_protocol.md, R05_analysis_plan.md, R05_power_or_precision.md, R05_pilot_report.md, R05_deviation_log.md. **Gate:** approvals, frozen version, feasible pilot and unresolved threats documented. No main participant recruitment before approval.

## R06 — Reproducible execution and handoff (P10)
```text
Execute only authorized and feasible tasks. Maintain repository structure, environment lockfile, configurations, seeds, versioned inputs and run manifest (RUN-ID, command, timestamp, commit, input hashes, output paths, status, errors and metrics). Preserve negative and null findings. Use scripts for every reported number, table and figure where feasible; archive raw outputs and distinguish primary from exploratory runs. Verify actual executions rather than describing hypothetical runs as complete. Run independent clean reproduction where possible. Log deviations and update protocol without rewriting history. At every handoff document Done, Verified (how), Not verified/open, Needs author decision, blockers, next command and artifact paths. Never claim a clean build or reproduction without logs.
```
**Outputs:** R06_run_manifest.json, R06_reproducibility.md, HANDOFF.md, scripts/configs/results as applicable. **Gate:** main evidence reproducible or explicitly qualified.

## R07 — Evidence-grounded manuscript and claim ledger (P10)
```text
Create a manuscript skeleton (LaTeX/Markdown or venue format) with Introduction, Related Work, Methods, Results, Discussion, Limitations and applicable declarations. Use clearly marked TODO/NOT RUN placeholders for results until actual analysis exists. Map each substantive claim to paper locators or run output, each number to a source file and calculation, and each citation to verified bibliographic metadata. Check title/abstract against completed results; avoid causal language when design does not support it. Write from actual research records, not invented data. Keep author responsibility and AI-use disclosure transparent. Build the manuscript if tools exist, report errors and unresolved citations, verify figures/tables and remove placeholders only with evidence. Do not silently fix questionable numbers; trace and reconcile them.
```
**Outputs:** R07_claim_ledger.md, R07_manuscript.md or native manuscript, R07_build_log.md. **Gate:** no unresolved substantive claims presented as established facts.

## R08 — Simulated peer review intake and triage
```text
Act as an independent simulated peer reviewer, not an actual journal editor. Request missing manuscript, supplement, target journal (and 1–2 optional backups), severity (Gentle/Standard/Harsh; default Standard), last revision date and any constraints. Reuse known answers. Read manuscript and available supplement end to end. Identify manuscript type, design, main claim, novelty claim, methods, results, limitations, section word counts, and absent referenced materials. If no journal is selected, provide general scientific triage but defer journal-calibrated verdict. If only a protocol exists, review design readiness; do not criticize absence of planned results. Route by type in R09. Protect confidential manuscripts; do not send private content to external tools without authorization.
```
**Outputs:** R08_review_intake.md, R08_triage.md. **Gate:** scope and accessible materials clear.

## R09 — Reporting-standard and desk audit
```text
Refresh R01 official venue requirements. Determine the appropriate reporting standard and current version from official sources; do not force biomedical standards onto unrelated CS papers. Candidate routes include CONSORT (RCT), PRISMA (systematic review; extensions as appropriate), ARRIVE (animal), STROBE (observational), STARD (diagnostic accuracy), SRQR/COREQ (qualitative), CARE (case reports), TRIPOD/TRIPOD-AI (health prediction), SPIRIT (clinical trial protocols), relevant AI extensions and venue-specific ML/reproducibility checklists. For other designs use general rigor: logical coherence, claim–evidence fit, transparency, reproducibility, prior work, falsifiability and limitations. Verify checklist version and applicability. Count actual words/references/figures when possible. Check structure, abstract, reference completeness, ethics, consent, funding, conflicts, data/code availability, CRediT, AI-use disclosures and anonymization. Mark each requirement present/partial/missing/not applicable/unverified with locator and repair.
```
**Outputs:** R09_reporting_checklist.md, R09_desk_audit.md. **Gate:** required items identified; no fabricated compliance.

## R10 — Independent literature and novelty audit
```text
Perform independent authorized scholarly searches: broad field/reviews; targeted query per major novelty claim; spot-check at least 1–2 load-bearing citations, expanding where risk warrants. Use Consensus if available, or other authorized scholarly sources; record actual searches, dates and URLs. Distinguish papers available before the manuscript revision cutoff from later publications (new since revision, not missing citations at that time). Check publication status, corrections and retractions where possible. Compare against recent venue papers from R01. Flag unsupported novelty with precise overlap and evidence, distinguish abstract-only limits, and avoid fabricated missing references. Update R02 without erasing original search history.
```
**Outputs:** R10_literature_audit.md, R10_search_log.md. **Gate:** load-bearing citations and novelty assessed with explicit coverage limits.

## R11 — Deep scientific, statistical and integrity review
```text
Apply manuscript-type-specific review: empirical (design, sample, controls, measurement, inference); systematic/scoping/narrative review (search, selection, bias, synthesis as applicable); methods/CS (validation, baseline fairness, ablation, leakage, seeds, failure modes, compute); theoretical (coherence, prior theory, falsifiability); commentary (argument and balance); replication (fidelity, power, effect comparison); protocol/Registered Report (design and analysis plan or fidelity to approved plan). For empirical results check sample flow, denominators, percentages, missingness, test statistic/df/p-value, effect size/CI/p-value consistency, scale bounds and repeated observations where applicable. Use GRIM only for eligible integer-score means with known n and rounding; anomalies are leads, not proof. Check abstract/text/tables/figures agreement, effect interpretation, multiplicity, null results, subgroup claims, causal overreach, generalizability and alternative explanations. Flag possible image duplication, text recycling, retracted citations or data inconsistencies as requests to verify, never accusations based on patterns. Identify irreparable flaws separately from repairable revisions. Every comment includes location, evidence, consequence, specific action and severity. Do not manufacture errors to meet comment quotas.
```
**Outputs:** R11_methods_review.md, R11_statistics_audit.md, R11_integrity_checks.md. **Gate:** fatal flaws and high-impact issues clearly identified.

## R12 — Reviewer report synthesis
```text
Synthesize R08–R11 and refreshed journal profile into a simulated reviewer report. Prioritize 3–5 publishability-critical issues where supported; typically no more than 7–8 major comments unless justified, and no minimum quota. Include: (1) title/venue/type/date and simulated-review disclaimer; (2) faithful summary; (3) overall assessment; (4) numbered major comments; (5) minor comments; (6) reporting compliance; (7) literature and novelty audit; (8) journal scope, novelty calibration with named comparators, style, missing requirements and alternatives only if needed; (9) recommendation; (10) audit log with sources, search dates and limitations. Verdict options: Ready to submit, Major revision needed, Substantial rework recommended, Consider alternative venue. Fatal design/ethical/integrity flaws require substantial rework, not cosmetic changes. Verify comment consistency, evidence and actionability. Give a Markdown report; if requested, generate and validate a DOCX via available document tools. No actual acceptance prediction or claim of external peer review.
```
**Outputs:** R12_peer_review_report.md, optional reviewer_report.docx, R12_review_issue_register.md. **Gate:** verdict follows evidence; unresolved checks disclosed.

## R13 — Revision management and independent re-review
```text
Convert each reviewer comment to REV-ID with severity, exact location, proposed response, responsible owner, task, evidence required and status. Draft point-by-point response: agree/partially agree/disagree with reason; precise change; before/after locator; verification evidence; remaining limitation. Do not claim changes not made. Re-run analyses only when justified; distinguish post-hoc exploratory additions from preregistered work. Update results, abstract, claim ledger, figures and references consistently. Ask an independent qualified colleague to review where feasible; do not impersonate them or fabricate approval. Re-review revised manuscript against every major comment and new regressions. Keep original and revised versions and audit trail.
```
**Outputs:** R13_revision_matrix.md, R13_response_letter.md, R13_re_review.md. **Gate:** all critical issues closed with evidence or explicitly escalated to author; no unresolved fatal flaws.

## R14 — Submission package and post-submission workflow
```text
Re-fetch official venue guidelines and verify current submission requirements, costs and policies. Prepare checklist for main manuscript, blinded version if required, title page, supplement, cover letter, highlights, graphical abstract, plain-language summary, reporting checklist, ethics/consent, funding/conflicts, CRediT, ORCID, data/code availability, AI-use disclosure, registration and reviewer suggestions only where requested. Verify every statement, author approval, permissions, repository access, final citation and number audit, clean build and file versions. If review reveals scope mismatch, compare alternative venues transparently. Prepare a final submission manifest with checksums if files exist. Author must approve author list, declarations, fees and actual submission. After real editor/reviewer feedback, reuse R13, distinguish simulated from actual comments, and preserve all versions. Never claim submitted/accepted without actual confirmation.
```
**Outputs:** R14_submission_checklist.md, R14_cover_letter.md, R14_declarations.md, R14_submission_manifest.md. **Gate:** verified submission-ready or blocked; author approval required for submission.

## Recommended repository structure
```text
project/
  README.md                 # charter, status, reproducibility entrypoint
  HANDOFF.md                # dated completed/verified/open/decisions
  journal/                  # profiles, official guidelines, comparators
  literature/               # register, searches, evidence matrix
  ideas/                    # gaps, closest work, decision log
  protocol/                 # frozen plan, approvals, deviations
  data/                     # manifests, inventory, permitted data only
  src/                      # versioned research implementation
  experiments/              # configurations, logs, run manifests
  results/                  # observed outputs, tables, figures
  manuscript/               # draft, references, supplement
  review/                   # reviewer reports, revision matrix, responses
  submission/               # final package and manifest
  team/                     # task backlog, contributions, meeting records
```

## Default 16–24 week roadmap (adapt after R03)
| Weeks | Work | Gate |
|---|---|---|
| 1–3 | Discover + venue profiling | Corpus and scope verified |
| 4–6 | Define + novelty challenge + scope approval | Focal gap accepted |
| 6–9 | Develop + permissions + freeze | Data/ethics/protocol ready |
| 9–11 | Pilot and final design adjustment | Main execution authorized |
| 11–16 | Main study and reproducibility | Evidence traceable |
| 16–19 | Analysis and manuscript | Claims audited |
| 19–22 | Simulated and independent review, revisions | Critical issues resolved |
| 22–24 | Final submission preparation and buffer | Author approval |

For a 16-week plan, narrow scope and overlap safe writing/planning; do not compress ethics or integrity gates. For an accelerated 90-day public-data study, consider source repository milestones (days 1–14 discovery, 15–21 idea decision, 22–35 readiness/pilot, 36–60 execution, 61–75 analysis/draft, 76–90 review/submission); only use when workload and data access support it.

## Example application: Human Trust and Explainability in AI Assistants
Keep the claim-level evidence cue idea provisional until Packs 1–2 validate it. R01 profiles HCI/XAI venues without assuming one; R02 challenges novelty against citation-interface and appropriate-reliance work; R04 checks stimulus/source permissions, consent and participant access; R05 freezes supported/unsupported claim ground truth, comparison conditions, counterbalancing, balanced claim-verification accuracy, separate trust/reliance measures and participant/item analysis; R06 records actual pilot and study runs; R08–R14 review and revise only real outputs. No sample size, ethics approval, effect, journal fit or novelty is asserted here.

## Resume prompt for any phase
```text
Read the three Universal Research Prompt Packs and the latest HANDOFF.md, artifact manifest, protocol version and decision log. Execute [Rxx] for my current research project. Reuse prior evidence instead of restarting. Identify exact inputs, apply the prompt, save the specified artifacts, check acceptance criteria, and update HANDOFF.md. Report verified outputs, incomplete checks, decisions requiring approval, gate status and the next executable task. Stop before any unauthorized data collection, publication or submission. If an input is missing, produce the safe partial deliverable and state the blocker.
```

## Artifact header and gate template
```yaml
artifact_id: Rxx
project: UNKNOWN
version: 0.1
status: draft
inputs: []
evidence: []
assumptions: []
limitations: []
owner: UNKNOWN
gate: BLOCKED
next_action: UNKNOWN
```
