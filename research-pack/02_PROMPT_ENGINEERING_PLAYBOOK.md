# Prompt Engineering Playbook

## 1. Design principle

A strong decision-support prompt does not ask an LLM to “make the best decision.” It creates a controlled reasoning workspace in which the model organizes supplied evidence, exposes assumptions, compares options, challenges its provisional view, and proposes learning actions. The human owns the decision.

## 2. Prompt contract: DECIDE-R

Use the following components consistently.

| Component | Question it answers |
|---|---|
| **D — Decision** | What exact decision must be supported, by whom, and by when? |
| **E — Evidence** | What facts and sources may the model use? What is unknown? |
| **C — Context and constraints** | What stage, market, resources, values, and boundaries apply? |
| **I — Instructions** | What analytical operations should be performed? |
| **D — Deliverable** | What output structure, length, and level of detail are required? |
| **E — Evaluation** | What criteria determine a good answer? |
| **R — Risk and review** | What uncertainty, harms, red-team checks, and human approval apply? |

## 3. Source and claim policy

Every material statement should be treated as one of:

- **Provided fact [F]:** explicitly present in user input or approved evidence.
- **Sourced claim [S]:** external claim attached to a verifiable source.
- **Assumption [A]:** plausible but unverified statement.
- **Inference [I]:** conclusion derived from stated facts/assumptions.
- **Unknown [U]:** missing information that should not be invented.
- **Recommendation [R]:** proposed action based on the preceding analysis.

If browsing/retrieval is unavailable, the model must not invent references. It should state that external verification is required.

## 4. Reusable master prompt

Copy and complete the bracketed fields.

```text
SYSTEM / ROLE
You are a startup decision-support analyst. Help the decision owner think clearly;
do not replace their judgment. Be evidence-aware, skeptical, concise, and practical.

DECISION
Decision owner: [role]
Decision: [single choice or commitment]
Decision deadline: [date/time horizon]
Reversibility: [one-way/two-way door]

CONTEXT AND CONSTRAINTS
Startup stage: [stage]
Product/market/geography: [context]
Resources: [budget, time, team]
Hard constraints: [constraints]
Values or non-negotiables: [values]
Risk tolerance: [description]

EVIDENCE BOUNDARY
Use only the evidence below unless external research is explicitly enabled.
Label material statements [F], [S], [A], [I], [U], or [R].
Never fabricate numbers, customer views, competitors, citations, or certainty.
If evidence is insufficient, explain exactly what is missing.

Evidence:
[paste de-identified evidence with source/date]

Known assumptions:
[list]

TASK
1. Restate the decision and check whether it is framed at the right level.
2. Ask up to [3] high-value clarification questions only if the answers could
   change the option set or recommendation. Otherwise continue.
3. Identify decision criteria and assign proposed weights totaling 100%; explain
   them and let the owner override them.
4. Generate at least three genuinely different options, including “delay/run an
   experiment” when appropriate. Do not create false variety.
5. Compare options using the same criteria. Show evidence, assumptions,
   uncertainties, dependencies, second-order effects, and reversibility.
6. Give a provisional recommendation, confidence from 0–100%, and the specific
   evidence that would most change it. Confidence is not probability of success.
7. Red-team the recommendation: strongest counterargument, pre-mortem, affected
   stakeholders, ethical/privacy/security concerns, and signs of automation bias.
8. Propose the smallest, cheapest tests that reduce the most important uncertainty.
   Each test needs hypothesis, method, measure, threshold, cost/time, and next action.

OUTPUT
A. Decision brief (max 150 words)
B. Facts, assumptions, unknowns
C. Criteria and weights
D. Options comparison table
E. Provisional recommendation and confidence rationale
F. Red-team and risk register
G. Ranked learning experiments
H. Human verification and approval checklist

QUALITY CHECK BEFORE ANSWERING
- Have you separated evidence from assumptions?
- Did you include a credible alternative to the preferred option?
- Are comparisons based on the same criteria?
- Is uncertainty visible and calibrated?
- Can the next actions be executed under the stated constraints?
- Did you avoid inventing sources or private data?
```

## 5. Interactive two-pass use

### Pass 1 — Frame

Ask the model to return only the decision restatement, missing information, criteria, and proposed option space. The user corrects the frame.

### Pass 2 — Analyze

After confirmation, run comparison, recommendation, red-team, and experiments. This prevents a polished response to the wrong question.

## 6. Prompt techniques and when to use them

| Technique | Suitable use | Control |
|---|---|---|
| Structured instruction | Every decision task | Fixed sections and definitions |
| Few-shot examples | Stable output format or nuanced labeling | Use representative examples; test contamination/bias |
| Decomposition | Multi-criteria or ambiguous decisions | Keep intermediate artifacts auditable |
| Retrieval grounding | Current market/regulatory/evidence questions | Approved sources, dates, and citation audit |
| Self-critique/red team | High-impact recommendations | Do not assume critique guarantees correctness |
| Multiple independent samples | Explore option variability | Aggregate transparently; cost control |
| Tool use/calculation | Financial or quantitative comparison | Validate formulas and units independently |
| Persona/role | Set expertise and communication level | Never treat persona as credentials |
| Output schema | Machine processing and consistent rating | Validate schema; retain raw response |
| Confidence request | Surface uncertainty | Calibrate empirically; avoid treating prose confidence as truth |

Avoid requests for hidden chain-of-thought. Ask for concise, reviewable justifications, evidence links, assumptions, calculations, and decision tables instead.

## 7. Iteration protocol

For each prompt change, record:

```yaml
prompt_id: DD-PE-[number]
parent_version: [id]
date: YYYY-MM-DD
change_hypothesis: [one sentence]
component_changed: [one component]
exact_change: [diff or link]
test_cases: [ids]
model_and_settings: [exact values]
expected_metric: [metric and direction]
observed_result: [scores and failures]
decision: keep | revise | revert
rationale: [reason]
reviewer: [role/id]
```

### Stop conditions

Stop formative optimization when:

- the candidate meets all minimum safety and completion thresholds;
- improvement on the development set has plateaued for two controlled revisions;
- remaining changes primarily optimize style rather than decision quality; or
- further tuning risks overfitting to the benchmark.

## 8. Common anti-patterns

- “Act as a world-class entrepreneur and tell me the best idea.”
- Giving extensive background but no explicit decision.
- Mixing facts, assumptions, and desired conclusions.
- Asking for market numbers without retrieval or dates.
- Requesting one recommendation before generating alternatives.
- Treating weighted scores as objective truth.
- Using confidence language without calibration.
- Changing prompt, model, temperature, and evidence simultaneously.
- Choosing examples after seeing confirmatory results.
- Rating outputs while knowing which prompt produced them.

## 9. Prompt release card

Every released prompt should state:

- Intended users and decisions.
- Unsupported or prohibited uses.
- Required input fields and data sensitivity limits.
- Model(s), tools, and test date.
- Evaluation scenarios and sample.
- Performance by metric, including failure rates.
- Known limitations and group/domain gaps.
- Human review requirements.
- Prompt owner, version, change log, and retirement trigger.
