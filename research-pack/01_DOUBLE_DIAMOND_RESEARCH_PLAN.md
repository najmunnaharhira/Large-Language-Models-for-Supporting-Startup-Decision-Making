# Double Diamond Research Plan

## 1. Study overview

### Working title

**Designing and Evaluating Large-Language-Model Prompt Systems for Supporting Startup Decision-Making**

### Aim

Design and evaluate a structured prompt system that helps startup decision-makers produce better-supported decisions while preserving human judgment, traceability, and appropriate uncertainty.

### Primary research question

**RQ1.** To what extent does a structured Double-Diamond prompt system improve startup decision quality compared with an unstructured prompt?

### Secondary research questions

- **RQ2:** Which prompt components most improve evidence use, assumption visibility, and actionability?
- **RQ3:** How do founders perceive usefulness, trust, workload, and control when using the system?
- **RQ4:** Under which decision types and uncertainty conditions does the system help, fail, or create risk?
- **RQ5:** How consistent and robust are outputs across repeated runs, model variants, and small prompt perturbations?

### Testable hypotheses

- **H1:** Structured prompts will receive higher blinded expert decision-quality scores than baseline prompts.
- **H2:** Structured prompts will identify more material assumptions and attach more falsifiable tests to them.
- **H3:** Structured prompts will reduce unsupported factual claims and overconfident recommendations.
- **H4:** Structured prompts may take longer to use, but will improve perceived usefulness and decision confidence calibration.
- **H5:** Benefits will be larger for ambiguous, multi-criteria decisions than for simple fact-retrieval tasks.

### Unit of analysis

The primary unit is a **participant × decision scenario × prompt condition** response. The secondary unit is an individual claim, assumption, option, risk, or recommended experiment within a response.

## 2. Conceptual model

```text
Decision context + evidence + prompt design
                    |
                    v
       LLM-supported reasoning process
                    |
        +-----------+-----------+
        |                       |
        v                       v
 decision quality       human experience
 (evidence, options,     (usefulness, workload,
 trade-offs, action)      trust, control)
        |
        v
 actual follow-up tests and learning
```

The prompt is an intervention. Model choice, participant experience, decision complexity, evidence quality, and domain familiarity are covariates or blocking variables.

## 3. Scope and operational definitions

### In scope

- Early-stage startup decisions with incomplete information.
- Market selection, customer discovery, value proposition, business model, pricing, feature prioritization, go-to-market, hiring, runway, and pivot/persevere decisions.
- Text-based decision support using commercially available or locally hosted LLMs.
- Prompting, optional retrieval, structured outputs, and human review.

### Out of scope

- Autonomous financial, legal, medical, employment, or investment decisions.
- Claims that the LLM “predicts startup success.”
- Fine-tuning unless added as a separately approved study arm.
- Use of confidential data without an approved environment and consent.

### Decision quality

Decision quality is not whether the decision later succeeds. It is the extent to which the process and output:

1. frame the decision correctly;
2. use relevant evidence;
3. distinguish facts from assumptions;
4. generate viable alternatives;
5. compare trade-offs consistently;
6. represent uncertainty appropriately;
7. identify risks and disconfirming evidence;
8. recommend feasible next actions; and
9. preserve human accountability.

## 4. Double Diamond protocol

## Diamond 1 — Understand the right problem

### Phase A: Discover (diverge)

**Objective:** Understand real startup decisions, users, contexts, workarounds, evidence practices, and failure modes without assuming the solution.

#### Activities

1. **Focused literature review**
   - Startup decision-making under uncertainty.
   - Entrepreneurial cognition, effectuation, lean experimentation, and evidence-based entrepreneurship.
   - LLM decision support, prompt engineering, hallucination, calibration, automation bias, and human–AI collaboration.
   - Search at least Scopus/Web of Science, ACM Digital Library, IEEE Xplore, Google Scholar, and relevant primary standards.
   - Record database, exact query, date, filters, deduplication, inclusion decision, and extraction fields.

2. **Stakeholder mapping**
   - Founders and co-founders.
   - Startup team members.
   - Mentors, incubator staff, investors, domain experts, and researchers.
   - Data subjects indirectly represented in startup data.

3. **Semi-structured interviews**
   - Target: 12–20 founders/team decision-makers or until meaning saturation.
   - Sample for stage, industry, prior startup experience, geography, and LLM experience.
   - Collect critical incidents: one difficult recent decision, evidence used, uncertainty, outcome, and existing AI use.

4. **Contextual task observation or think-aloud**
   - Observe 6–10 participants solve a realistic decision task with their normal tools.
   - Note information gaps, shortcuts, verification, stopping rules, and handoffs.

5. **Artifact review**
   - With permission: decision memos, pitch assumptions, experiment plans, prioritization sheets, and market analyses.
   - Remove identifiers before analysis.

6. **Exploratory baseline trials**
   - Ask representative startup questions using a minimal prompt.
   - Catalogue failure modes rather than optimizing yet.

#### Outputs

- Stakeholder map.
- Decision taxonomy.
- Jobs-to-be-done statements.
- Evidence and data inventory.
- Initial risk register.
- Baseline prompt/output corpus.
- Thematic map of needs and failure modes.

#### Gate A: evidence sufficient to define

Proceed when the team can name the principal user, recurrent decision, current process, material harms, and observable success criteria. If not, sample missing perspectives.

### Phase B: Define (converge)

**Objective:** Synthesize discovery evidence into a precise, researchable problem and freeze the evaluation protocol.

#### Synthesis methods

- Reflexive thematic analysis of interview and observation data.
- Affinity mapping across needs, pains, risks, and desired outcomes.
- Decision journey mapping: trigger → information → alternatives → choice → action → learning.
- Root-cause analysis for high-frequency/high-severity failure modes.
- Prioritization using prevalence × severity × research value × feasibility.

#### Required definitions

**Problem statement template**

> Early-stage [user group] need support when making [decision class] under [constraints] because [observed evidence]. Existing practices fail through [mechanisms], causing [consequences]. A useful system must [measurable outcomes] while avoiding [harms].

**How-might-we question**

> How might we help early-stage startup decision-makers turn incomplete evidence into transparent options and low-cost learning actions without encouraging automation bias or fabricated certainty?

#### Freeze before confirmatory testing

- Primary and secondary outcomes.
- Baseline condition and structured condition.
- Scenario set and answer key/evidence packet.
- Eligibility and exclusion rules.
- Sample-size rationale.
- Randomization and counterbalancing.
- Statistical analysis plan.
- Prompt versions and allowed model parameters.
- Data-handling and adverse-event process.

#### Gate B: design brief approval

Approve only when each requirement maps to a discovery finding and at least one evaluation measure. Keep “nice-to-have” features outside the confirmatory study.

## Diamond 2 — Develop and validate the right support

### Phase C: Develop (diverge)

**Objective:** Generate, prototype, and iteratively test several prompt architectures.

#### Candidate prompt conditions

1. **B0 — Baseline:** user question only or a short generic instruction.
2. **P1 — Structured context:** role, decision, context, evidence, constraints, output schema.
3. **P2 — Evidence-aware:** P1 plus source boundaries, claim labeling, missing-data behavior, and citation checks.
4. **P3 — Decision protocol:** P2 plus alternatives, criteria, trade-off matrix, uncertainty, red-team pass, and experiments.
5. **P4 — Interactive:** P3 plus clarification questions and staged user confirmation.

Do not test every variant in the main study. Use formative testing to select the smallest defensible intervention.

#### Iteration loop

```text
Specify failure -> edit one component -> run fixed cases -> score blindly
       ^                                                   |
       +------------- retain/revert with reason -----------+
```

#### Prototype tests

- Cognitive walkthrough with researchers.
- Think-aloud with 3–5 target users per major revision.
- Fixed benchmark scenarios with known evidence boundaries.
- Adversarial cases: missing data, contradictory sources, prompt injection in supplied text, sensitive data, false premise, and pressure for certainty.
- Repeatability: at least 3–5 runs per prompt/scenario at controlled settings.
- Ablation: remove one component to estimate its contribution.

#### Versioning rule

Change one conceptual component at a time. Record hypothesis, exact diff, expected effect, cases, scores, failures, and keep/revert decision.

#### Gate C: pilot readiness

The candidate must meet predefined minimums for safety, task completion, format adherence, and clarity, with no unresolved high-severity failure in the test set.

### Phase D: Deliver (converge)

**Objective:** Execute a preregistered comparison, assess real-world usability, and deliver a reproducible prompt pack.

#### Recommended main study

- **Design:** randomized, counterbalanced, within-subject comparison of B0 vs the selected structured prompt.
- **Participants:** 30–60 startup decision-makers for a moderate within-person effect; finalize with an a priori power analysis.
- **Tasks:** 2–4 realistic scenarios balanced for complexity and domain familiarity.
- **Blinding:** expert raters see de-identified outputs without condition labels; presentation order randomized.
- **Models:** freeze one primary model/version. A second model may be a robustness study, not silently pooled.
- **Data:** identical evidence packets and model settings by condition where technically possible.
- **Outcomes:** rubric score, unsupported-claim rate, assumption/test count and quality, calibration, time, workload, usefulness, trust, and intent to use.

#### Field validation (optional but valuable)

After the controlled study, run a 2–4 week small field pilot. Record decisions, accepted/rejected suggestions, verification behavior, experiments launched, and learning outcomes. Do not treat short-term self-reported satisfaction as business success.

#### Gate D: release decision

Release only if:

- the primary outcome meets the preregistered criterion;
- material safety metrics do not worsen;
- the benefit is not driven solely by length or formatting;
- limitations and appropriate-use boundaries are documented; and
- another researcher can reproduce the prompt, inputs, settings, and scoring process.

## 5. Sampling and recruitment

### Inclusion criteria

- Age 18 or above.
- Founder, co-founder, startup employee, incubator participant, or professional who makes/advises startup decisions.
- Has made at least one relevant decision in the prior 12 months.
- Can complete the study in its working language.

### Exclusion criteria

- Direct involvement in creating the evaluated prompts, for confirmatory participants.
- Failure to consent.
- Incomplete primary task data under the preregistered rule.
- Technical failure that prevents exposure to a condition.

### Recruitment strategy

Use purposive maximum-variation recruitment, then report the sample rather than claiming representativeness. Track stage, sector, team size, country, founder experience, AI experience, and demographic variables relevant to the setting.

### Sample-size rationale

Run an a priori power analysis using the primary paired comparison or mixed-effects model. If no defensible prior effect exists, use a smallest effect of interest and explicitly label the first study exploratory. Inflate for attrition and unusable sessions.

## 6. Analysis plan

### Quantitative

- Report distributions, means/medians, uncertainty intervals, and effect sizes.
- Primary model: mixed-effects regression with condition as fixed effect and participant/scenario as random intercepts; add preregistered covariates only.
- Use an appropriate link for bounded, ordinal, count, or binary outcomes.
- Report inter-rater reliability (ICC for continuous/averaged scores; weighted kappa for ordinal items).
- Control multiplicity for secondary outcomes or clearly label them exploratory.
- Conduct sensitivity analyses for exclusions, rater aggregation, output length, and model-run variability.
- Never interpret non-significance as equivalence without an equivalence test.

### Qualitative

- Transcribe and de-identify interviews.
- Develop an initial codebook from research questions and emergent data.
- Double-code a defensible subset; resolve differences through discussion without presenting agreement as proof of truth.
- Develop themes about usefulness, trust, control, verification, friction, and failure.
- Preserve negative cases and contradictions.

### Integration

Use a joint display that places quantitative effects beside qualitative explanations. Classify findings as convergence, complementarity, expansion, or contradiction.

## 7. Bias, validity, and risk controls

| Threat | Control |
|---|---|
| Learning/carryover | Counterbalance order; use parallel scenarios |
| Novelty and demand effects | Neutral study description; separate researcher from evaluator where possible |
| Rater bias | Blind condition; randomize output order; train with anchors |
| Model drift | Record provider, model ID, date, settings; freeze/export outputs |
| Prompt leakage | Separate development and confirmatory cases |
| Domain familiarity | Measure and block/covary; avoid unfair specialist knowledge |
| Output-length bias | Give raters criteria, not “more is better”; run length sensitivity analysis |
| Automation bias | Require human decision and verification notes |
| Hallucination | Closed evidence packets for primary tests; claim-level source audit |
| Privacy/confidentiality | Data minimization, approved model environment, de-identification |
| Researcher flexibility | Preregister hypotheses, outcomes, exclusions, and analysis |

## 8. Ethics and governance

- Obtain institutional ethics approval when required before recruitment.
- Use voluntary informed consent and allow withdrawal under the approved policy.
- Avoid collecting trade secrets; use fictionalized or sanitized scenarios by default.
- State that the tool is research decision support, not professional advice.
- Provide a process for reporting harmful, discriminatory, or sensitive output.
- Audit for disparate quality across relevant participant groups where sample size permits.
- Preserve an incident log and escalation owner.
- Use NIST's generative-AI risk profile as a governance reference, adapted to the study context.

## 9. Indicative 16-week plan

| Weeks | Phase | Main work | Exit artifact |
|---|---|---|---|
| 1–2 | Discover | Protocol, literature searches, stakeholder map | Review protocol and map |
| 3–5 | Discover | Interviews, observation, baseline outputs | De-identified discovery corpus |
| 6 | Define | Synthesis and prioritization | Problem statement/design brief |
| 7 | Define | Measures, scenarios, preregistration draft | Frozen evaluation protocol |
| 8–10 | Develop | Prompt variants, benchmark, adversarial and think-aloud tests | Candidate prompt v1.0 |
| 11 | Develop | Pilot and instrument repair | Pilot report and locked pack |
| 12–14 | Deliver | Main data collection | Complete dataset and audit log |
| 15 | Deliver | Quantitative/qualitative analysis | Tables, themes, joint display |
| 16 | Deliver | Reporting and reproducibility audit | Final pack and manuscript |

## 10. Decision-context canvas

Complete this before any prompt is run:

| Field | Entry |
|---|---|
| Decision owner | [role, not personal identifier] |
| Decision to make | [one decision] |
| Why now | [trigger/deadline] |
| Stage and market | [context] |
| Known facts and sources | [evidence] |
| Assumptions | [unverified beliefs] |
| Constraints | [time, budget, people, policy] |
| Options already considered | [list] |
| Success criteria | [measures and horizon] |
| Risk tolerance | [low/medium/high + reason] |
| Reversibility | [one-way/two-way door] |
| Missing information | [gaps] |
| Human approver | [role] |

## 11. Deliverables checklist

- [ ] Search log and literature matrix
- [ ] Interview transcripts/notes and codebook
- [ ] Decision taxonomy and journey map
- [ ] Problem statement and design brief
- [ ] Baseline and candidate prompt registry
- [ ] Benchmark and adversarial scenario set
- [ ] Preregistration and analysis plan
- [ ] Consent, interview, task, and survey instruments
- [ ] De-identified output corpus and scoring sheets
- [ ] Quantitative scripts/results and qualitative themes
- [ ] Risk/incident log
- [ ] Final prompt pack, model card, limitations, and reproducibility report
