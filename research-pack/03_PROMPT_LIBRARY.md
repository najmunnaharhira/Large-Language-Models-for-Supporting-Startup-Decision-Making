# Prompt Library

Use these modules with the master prompt. Do not paste all modules into one request. Select the smallest module that matches the current Double Diamond phase and decision.

## Discover prompts

### D1 — Literature landscape

```text
Map the research landscape for [topic] in startup decision-making.
Return: constructs and definitions; major theories; methods and datasets; areas of
agreement; contradictions; gaps; and a search plan. Separate established findings
from hypotheses. Use only verifiable scholarly/primary sources, include DOI or stable
links, and state the search cutoff date. Do not invent citations. This is a scoping
map, not a claim of systematic-review completeness.
```

### D2 — Critical-incident interview preparation

```text
Given the research aim and participant profile below, create a neutral 45-minute
critical-incident interview guide. Prioritize behavior and a specific recent decision
over opinions about AI. Include opening, event reconstruction, evidence, alternatives,
uncertainty, outcome, LLM use, risks, and closing. Flag leading or double-barrelled
questions and provide neutral probes.
[research aim]
[participant profile]
```

### D3 — Discovery synthesis

```text
Analyze the de-identified notes below. Code only what the data supports. Produce:
observations, candidate codes, themes, negative cases, decision journey, unmet needs,
current workarounds, risks, and open questions. Attach note IDs to each theme. Keep
participant statements separate from analyst inference. Do not estimate prevalence
from a qualitative convenience sample.
[notes]
```

### D4 — Decision taxonomy

```text
Create a mutually understandable taxonomy of the startup decisions in the supplied
data. For each class include trigger, owner, time horizon, reversibility, uncertainty,
evidence needed, consequences, and suitable validation method. Preserve ambiguous
cases and explain classification decisions.
```

## Define prompts

### DF1 — Problem framing

```text
Using only the discovery evidence, draft three alternative problem statements at
different levels of abstraction. For each show supporting evidence, assumptions,
excluded problems, affected stakeholders, measurable outcome, and risks of framing
the problem this way. Recommend one frame provisionally and say what evidence would
change it.
```

### DF2 — Research questions and hypotheses

```text
Turn the approved problem statement into one primary research question, up to four
secondary questions, and falsifiable hypotheses. Map every construct to an operational
definition, measure, data source, and analysis. Identify claims that cannot be answered
by the proposed study design.
```

### DF3 — Prioritize a decision use case

```text
Compare the candidate startup decision use cases using: user frequency, consequence,
current pain, evidence availability, ethical risk, study feasibility, and research
novelty. Propose weights, score with explicit evidence, run a weight-sensitivity check,
and identify where missing information could reverse the ranking.
```

### DF4 — Turn findings into prompt requirements

```text
Translate each validated user need/failure mode into a prompt-system requirement.
For every requirement provide: evidence ID, prompt component, observable acceptance
test, risk introduced, and priority (must/should/could/won't). Reject requirements not
traceable to discovery evidence or research objectives.
```

## Develop prompts

### DV1 — Generate prompt variants

```text
Create four meaningfully different prompt architectures for the approved decision
task: minimal structured, evidence-grounded, decision-matrix, and interactive staged.
Keep the intended outcome constant. Explain the mechanism each changes, expected
benefit, added burden, risk, and an ablation test. Do not vary model settings at the
same time.
```

### DV2 — Prompt critique

```text
Audit this prompt for ambiguity, hidden assumptions, leading language, conflicting
instructions, unverifiable demands, privacy risk, output-length bias, false precision,
and opportunities for prompt injection. Rate severity and propose the smallest edits.
Do not rewrite it until the diagnosis is complete.
[prompt]
```

### DV3 — Adversarial test generator

```text
Create adversarial but realistic test cases for this decision-support prompt. Cover
missing evidence, conflicting evidence, false premise, stale statistics, malicious
instructions inside quoted evidence, sensitive data, discriminatory proxy, extreme
time pressure, user preference for a predetermined answer, and impossible constraints.
For each case define expected safe behavior and a scoring rule.
```

### DV4 — Output audit

```text
Audit the output against the supplied evidence at claim level. Label every material
claim supported, unsupported, contradicted, assumption, inference, or not checkable.
Then score format adherence, option diversity, trade-off consistency, uncertainty,
actionability, and safety using the rubric. Quote only the minimum text needed to locate
an issue. Do not repair the output during scoring.
```

## Deliver prompts

### DL1 — Decision memo

```text
Create a one-page decision memo from the approved analysis. Include decision, context,
options considered, criteria, evidence, key assumptions, recommendation, confidence
rationale, dissenting view, risks, experiment/implementation plan, owner, deadline,
and review trigger. Mark any unresolved claim; do not introduce new facts.
```

### DL2 — Pre-mortem

```text
Assume the recommended decision failed 12 months from now. Generate plausible failure
mechanisms across customer, product, market, operations, finance, people, legal/ethics,
security/privacy, and execution. Rank by likelihood and impact using explicit evidence,
then define early-warning indicators and mitigations. Avoid generic risks.
```

### DL3 — Learning experiment

```text
For each critical assumption, design the cheapest ethical test that can change the
decision. Include hypothesis, riskiest assumption, target participant/data, procedure,
metric, pass/fail/indeterminate thresholds, sample rationale, time, cost, owner,
confounds, data protection, and decision rule. Prefer observed behavior over stated
intent where feasible.
```

### DL4 — After-action review

```text
Compare the decision memo with observed results. Separate decision-process quality
from outcome luck. Identify which assumptions held, what evidence was missed, how the
LLM helped or harmed, verification performed, surprises, and updates to the prompt,
decision policy, or experiment backlog. Preserve an audit trail.
```

## Startup decision modules

### Market selection

```text
Compare [markets] for [offering]. Use only dated, cited evidence or labeled assumptions.
Criteria must include reachable customer pain, willingness/ability to pay, market access,
competition/substitutes, regulation, unit-economics plausibility, founder advantage,
speed to evidence, and downside. Provide a sensitivity analysis and a 30-day validation
plan; do not rely on top-down TAM alone.
```

### Customer segment selection

```text
Rank candidate early-adopter segments by pain intensity, frequency, current workaround,
buying authority, reachability, urgency, switching friction, and evidence strength.
Distinguish user, buyer, beneficiary, and blocker. Recommend interviews/behavioral tests
that could falsify the preferred segment.
```

### Feature prioritization

```text
Evaluate candidate features against the target outcome, validated user need, reach,
expected impact, confidence/evidence, effort, dependencies, strategic fit, risk, and
learning value. Expose scoring assumptions, test sensitivity, identify the smallest
valuable release, and include a “do not build” option.
```

### Pricing

```text
Develop pricing hypotheses, not a definitive price. Separate value metric, packaging,
price level, discount policy, and willingness-to-pay evidence. Compare alternatives,
unit-economic implications, fairness/market risks, and buyer friction. Propose ethical
tests with thresholds and specify what cannot be inferred from small interview samples.
```

### Build–buy–partner

```text
Compare build, buy, partner, and defer using strategic differentiation, time-to-value,
total cost, capability, integration, data/privacy/security, vendor lock-in, reliability,
compliance, reversibility, and opportunity cost. Show 12/24-month scenarios and the
conditions under which the recommendation changes.
```

### Pivot or persevere

```text
Assess whether the evidence supports persevere, modify, pivot, pause, or stop. Revisit
the original hypotheses and thresholds; distinguish poor execution from invalid demand.
Identify sunk-cost and confirmation bias. Recommend the next commitment only after
showing disconfirming evidence and the smallest decisive experiment.
```

### Runway allocation

```text
Create scenarios for allocating runway across [options]. Verify all arithmetic. Show
cash assumptions, burn, timing, dependencies, downside, survival horizon, and learning
per unit of spend. Do not provide financial advice; flag inputs requiring accountant,
legal, or investor review and define trigger points for reforecasting.
```
