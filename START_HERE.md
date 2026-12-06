# Startup decision-support research workflow

For a workflow you can use across research projects, see [Reusable research workflow](RESEARCH_WORKFLOW.md).

This project studies how prompt design affects the quality and evidence fidelity of LLM support for startup decisions. The [reference repository at commit d5f1494](https://github.com/najmunnaharhira/Hallucinations-in-Generative-AI-Identifying-and-Mitigating-the-Islamic-Knowledge-Gap-in-LLMs/tree/d5f1494a09b33490c6ef25da6baf1ce3a78916a9) provides the execution sequence: pilot, protocol freeze, matched collection, blinded annotation, analysis, and release.

| Phase | Double Diamond | Work and required artifact |
|---|---|---|
| 0. Foundation | Before Discover | Set roles, budget and data access. Start a literature matrix, run manifest and decision log. Exercise the runner with synthetic data. |
| 1. Discovery | Discover | Interview founders about recent decisions where feasible. Build a decision taxonomy and a small pilot set spanning evidence-rich, sparse and contradictory cases. Give evidence items stable IDs. |
| 2. Definition | Define | Fix the research questions, inclusion rules, annotation codebook and primary endpoint. Pilot the rubric and estimate sample size from case-level variability. Record the frozen protocol and hash the benchmark and prompts before main collection. |
| 3. Development | Develop | Run a provider shakedown and pilot in both conditions. Review errors, rater disagreement and budget. Develop alternative prompts on pilot cases, then select one structured treatment for the locked benchmark. |
| 4. Delivery | Deliver | Collect paired responses for each case, model and repeat. Preserve raw outputs and errors. Shuffle and mask condition and model labels, then collect independent ratings before adjudicating disagreements. |
| 5. Validation | Deliver | Estimate paired effects with uncertainty, audit error categories and appropriate deferral, and test sensitivity to paraphrasing and repeated sampling. Prepare the manuscript and publish shareable artifacts with their provenance. |

The definition phase produces a draft protocol. The freeze happens after the development pilot and before any main-study collection.

## Benchmark protocol

- **Research question.** Does a structured prompt improve evidence fidelity relative to a concise evidence-only prompt on identical startup cases? The plain baseline provides secondary comparisons.
- **Comparison.** Use the plain baseline, evidence-only, and fixed single-turn structured prompts from the runner. Match case, model snapshot, tools, decoding settings and token budget. Record model, run date, condition, repeat, raw output and any failure. Keep pilot and held-out cases disjoint.
- **Reference material.** For each case, an expert checks packet provenance, feasible options, constraints, verifiable facts and deliberately unresolved questions. Evaluate factual claims against the packet. Experts can credit multiple defensible strategic recommendations.
- **Outcomes.** Use the 1–5 evidence-fidelity item as the proposed primary endpoint for the benchmark. Report the other rubric dimensions, unsupported and contradicted claims, severe failures, useful next actions, and appropriate versus unnecessary deferral as secondary outcomes. The founder study in the full plan measures a separate human outcome.
- **Annotation.** Two raters score independently using the case packet and rubric. Record the initial judgments and weighted agreement before adjudication. Keep rater notes linked to output and evidence IDs. Report when output formatting makes the intervention recognizable.
- **Analysis.** Average repeats within each case and model, compute matched structured-minus-evidence-only differences, and report model-specific estimates and case-clustered intervals. Keep the case as the resampling unit. Summarize technical failures separately with denominators.

For the registered comparison, follow the [held-out execution guide](research-pack/held-out-draft/EXECUTION.md) and [analysis plan](research-pack/13_HELD_OUT_ANALYSIS_PLAN.md).

## Execute the first pass

```powershell
python workflow.py demo runs/reference-method-demo
python workflow.py prepare runs/pricing-pilot --case runs/reference-method-demo/01-discover.md
```

Use the [live collection and rating instructions](README.md#quick-start) for the pilot. Model calls and human ratings are manual in this runner. Each run covers one case, one model and one repeat. A multi-case study requires multiple runs and pooled analysis under the frozen protocol.

Use the [full research plan](research-pack/01_DOUBLE_DIAMOND_RESEARCH_PLAN.md), [prompt library](research-pack/03_PROMPT_LIBRARY.md), [evaluation rubric](research-pack/04_EVALUATION_FRAMEWORK.md) and [research instruments](research-pack/05_RESEARCH_INSTRUMENTS.md) for phase-specific work.
