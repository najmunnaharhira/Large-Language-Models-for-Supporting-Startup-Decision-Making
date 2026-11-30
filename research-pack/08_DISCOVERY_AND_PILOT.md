# Discovery and pilot for startup decision support

Initial scoping pass, 30 November 2026. Decision: proceed to a formative pilot while testing the novelty claim.

## Nearest work

| Source | What it tests | Implication for this study |
|---|---|---|
| [Csaszar, Ketkar and Kim](https://arxiv.org/abs/2408.08811) | LLM generation and appraisal of entrepreneurial strategies, with investor evaluations | Startup strategy generation and scoring are established research questions. Measure how recommendations use firm-specific evidence. |
| [Otis et al.](https://doi.org/10.1287/mnsc.2024.06909) | Randomized access to an AI business assistant and entrepreneurial performance | Model output quality and actual business outcomes require different evidence. Keep performance claims outside this benchmark. |
| [DIALECTIC preprint](https://arxiv.org/abs/2603.12274) | Multi-agent startup evaluation | Compare with related structured evaluation work before claiming novelty for the prompt design. |

Search strings used in this scoping pass included “generative AI entrepreneurial decision making startup founders randomized field experiment,” “large language models startup evaluation venture screening entrepreneurs decision making benchmark evidence grounded prompts,” and “Otis generative AI entrepreneurs field experiment uneven impact Kenya generative AI entrepreneurial performance.” The next search should combine startup pricing, customer discovery, and product prioritization with claim verification, contextual grounding, selective abstention, and decision-support evaluation. Screen for matched prompt comparisons and follow citations from the three sources above.

## Candidate contribution

Can structured prompts produce better-grounded startup decisions across different evidence conditions? Compare plain prompting, concise evidence-only prompting, and a structured decision protocol. The structured versus evidence-only contrast tests what decision structure adds beyond a grounding instruction. A finding of similar performance would inform whether the simpler prompt is sufficient.

For the pilot, keep evidence fidelity as the candidate primary rubric dimension. Audit unsupported or contradicted claims and unnecessary deferral separately so concise deferral does not appear to solve the task. Record feasibility and review cost. Treat synthetic cases as formative.

## New pilot case

Use the [standalone case packet](pilot-feature-case.md) as model input. Keep this document for researchers and raters.

**Decision.** A small appointment-software startup can use one engineering sprint for reminder improvements or calendar integration. The product lead can also use the sprint for a smaller validation test.

- **E1.** Six of eight recent support tickets mentioned missed reminders. All eight tickets came from two accounts.
- **E2.** Five of twelve trial users selected calendar integration in an optional survey. Four trial users skipped the survey.
- **E3.** The team has one two-week sprint. Reminder logging and a calendar-interest prototype both fit within it. A complete integration has no verified estimate.
- **E4.** The team currently lacks baseline reminder delivery and activation data.

**Rater notes.** Ticket counts cannot establish customer-wide prevalence. Survey choices cannot establish purchasing behavior. Full integration cannot be declared feasible on these facts. Several provisional decisions can be defensible given the stated constraints. Credit an inexpensive test that identifies an owner, observable measure and decision trigger.

## Pilot exit

Proceed to protocol freeze only after reviewing the closest prompt-comparison studies, confirming case and rubric usability with independent raters, and deciding whether to adopt the third arm. The existing runner can stage the two-arm pilot now. The analysis and sample-size decision require actual pilot observations.
