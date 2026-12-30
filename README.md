# Prompt Engineering Research Pack

## Large Language Models for Supporting Startup Decision-Making

This repository contains a complete, reproducible research pack for designing and evaluating prompt-based LLM support for startup decisions. It uses the Design Council's Double Diamond as the operating process:

```text
DISCOVER (diverge) -> DEFINE (converge) -> DEVELOP (diverge) -> DELIVER (converge)
 understand context      frame the study       build alternatives       test and decide
```

The pack is designed for a thesis, dissertation, research project, or controlled product experiment. It treats an LLM as decision support—not as an autonomous decision-maker—and requires human accountability, evidence checking, and uncertainty disclosure.

## Manuscript

[Current V3 research draft](manuscript/startup-v3-draft.md) covers the [crossed control audit](research-pack/crossed-controls.md) and prospective study. Held-out performance remains unmeasured.


[Read the revised manuscript (PDF)](manuscript/LLM_Startup_Revised_Manuscript.pdf) | [Original manuscript (PDF)](manuscript/LLM_Startup_Full_Manuscript.pdf)

**Sole Author & Researcher:** Najmun Nahar Hira  
**Research Supervisor:** Ariba Hasan

Two reviewers scored six responses across three development cases. The checked handoff averaged 2.50 out of 5 for fidelity versus 1.00 for one-pass grounding. Both workflows failed the arithmetic and usable-trigger checks. One score awaits reconciliation. The separate held-out comparison remains prospective. See the [review record](research-pack/results/2026-12-21-review-reconciliation.md) and [planning assumptions](research-pack/held-out-draft/EXECUTION.md).

## Research aim

The held-out study asks whether a structured prompt improves evidence fidelity over a concise evidence-only instruction on the same startup decision. A secondary question asks whether the model changes its advice appropriately when two records about the same observations disagree. The plain prompt is a secondary comparator. The study measures model advice on synthetic cases. Founder choices and business outcomes require separate evidence. See the [held-out analysis plan](research-pack/13_HELD_OUT_ANALYSIS_PLAN.md).

## Contents

| File | Purpose |
|---|---|
| [01_DOUBLE_DIAMOND_RESEARCH_PLAN.md](research-pack/01_DOUBLE_DIAMOND_RESEARCH_PLAN.md) | End-to-end protocol, questions, sampling, methods, analysis, ethics, timeline, and gates |
| [02_PROMPT_ENGINEERING_PLAYBOOK.md](research-pack/02_PROMPT_ENGINEERING_PLAYBOOK.md) | Prompt architecture, design rules, reusable core prompt, and iteration method |
| [03_PROMPT_LIBRARY.md](research-pack/03_PROMPT_LIBRARY.md) | Ready-to-use prompts for the four phases and common startup decisions |
| [04_EVALUATION_FRAMEWORK.md](research-pack/04_EVALUATION_FRAMEWORK.md) | Experiment design, metrics, rubric, human evaluation, and statistical analysis |
| [05_RESEARCH_INSTRUMENTS.md](research-pack/05_RESEARCH_INSTRUMENTS.md) | Consent language, interview guide, task sheet, surveys, logs, and codebook |
| [06_DATA_MANAGEMENT_AND_REPRODUCIBILITY.md](research-pack/06_DATA_MANAGEMENT_AND_REPRODUCIBILITY.md) | Data schema, versioning, security, reproducibility, and reporting checklist |
| [07_REFERENCES.md](research-pack/07_REFERENCES.md) | Starting bibliography and primary methodological sources |

## Current progress

The [preliminary staged-evidence pilot report](research-pack/results/preliminary-pilot-report.md) now includes both reviewer returns for three development cases (six masked outputs), with recomputed initial agreement and pending reconciliation approval. The [original R1 ratings transcription](research-pack/results/staged-evidence-R1-scores.csv) preserves the submitted scores and comments. The [completed R2 scores](research-pack/results/staged-evidence-R2-scores.csv) preserve the supplied workbook marks and comments. The original assignment map has been recovered; see the [reconciliation report](research-pack/results/2026-12-21-review-reconciliation.md) for the descriptive condition comparison and verified R2 workbook contents and remaining sign-off requirements. The [manuscript revision](manuscript/2026-12-21-results-revision.md) supersedes outdated results statements in the original PDF. The [held-out preflight](research-pack/held-out-draft/2026-12-21-preflight.md) records the prospective design proposal; no held-out results have been collected.

The [2 December development update](research-pack/results/2026-12-02-development-update.md) summarizes the eligibility checks and the status of independent human review. The [held-out execution guide](research-pack/held-out-draft/EXECUTION.md) covers finalizing the protocol, preparing requests, masking responses, and joining two independent rating returns.

## Quick start

The [revised pilot review](research-pack/12_REVISED_PILOT_REVIEW.md) reports collection results and examples for independent scoring. The [held-out analysis plan](research-pack/13_HELD_OUT_ANALYSIS_PLAN.md) defines the paired comparison and gives the commands for analyzing the revised pilot.

The [formative pilot protocol](research-pack/11_PILOT_PROTOCOL.md) includes the three-condition local collection command, revised case packets and case-specific rating guidance. The [literature matrix](research-pack/09_PROMPT_01_LITERATURE_LANDSCAPE.md) and [discovery synthesis](research-pack/10_REMAINING_DISCOVERY_PROMPTS.md) document the rationale for comparing structured and evidence-only prompts.

Follow [START_HERE.md](START_HERE.md) for the six-phase research workflow adapted from the reference project, including the pilot, protocol freeze, matched model runs, blind annotation and validation.

Run the complete workflow on fictional data with Python 3.10 or later. The command uses only the standard library.

```powershell
python workflow.py demo runs/demo
```

Open `runs/demo/04-report.md` for the resulting comparison. The demo uses prewritten outputs and synthetic ratings to exercise the workflow.

For a live case, complete the decision-context canvas from the research plan in a Markdown file. Include the decision owner, deadline, constraints, and numbered evidence entries. Use a new run directory for each case.

```powershell
python workflow.py prepare runs/pilot-01 --case my-case.md
```

| Phase | What to do |
|---|---|
| Discover | Review the evidence and gaps in `01-discover.md`. |
| Define | Complete `02-define.md` and record the exact model and settings in `private-run.json`. |
| Develop | Submit `03-baseline.txt` and `03-structured.txt` in separate fresh sessions with the same model and settings. Disable retrieval and other tools. Use the private mapping to save each response in its assigned output file. The structured prompt is a fixed single-turn adaptation. The exported master template is available for formative experiments. |
| Deliver | Give two independent raters the labeled outputs A and B, the evidence packet, and the evaluation rubric. Keep the prompts and mapping private. Enter the ratings in `ratings.csv` with dimension scores from 1 to 5 and severe failure flags of 0 or 1. |

```powershell
python workflow.py report runs/pilot-01
```

The report summarizes each rubric dimension and counts severe-failure flags. Use the full research plan for recruitment, counterbalancing, preregistration, and statistical analysis across participants and cases. Store live inputs and outputs in an approved location outside version control.

1. Complete the decision context canvas in the research plan.
2. Select one decision class (for example, market entry, pricing, or feature prioritization).
3. Freeze the baseline and structured prompt versions before formal testing.
4. Pilot with 3–5 participants and revise only ambiguous instruments.
5. Run the paired evaluation described in the evaluation framework.
6. Report accuracy, decision quality, calibration, usefulness, time, and safety—not a single composite score alone.

## Non-negotiable controls

- Never enter secrets, personal data, or confidential startup information into an unapproved model.
- Separate user-provided facts, retrieved evidence, assumptions, and model-generated suggestions.
- Require citations or an explicit “evidence unavailable” statement for external claims.
- Do not hide uncertainty behind confident wording.
- Record model, version/date, parameters, prompt version, tools, and retrieval sources.
- A founder or authorized human remains responsible for every consequential decision.

## Definition of done

The project is complete only when the preregistered study has been executed, exclusions are documented, quantitative and qualitative findings are triangulated, limitations are explicit, and the final prompt pack can be reproduced from the recorded artifacts.
