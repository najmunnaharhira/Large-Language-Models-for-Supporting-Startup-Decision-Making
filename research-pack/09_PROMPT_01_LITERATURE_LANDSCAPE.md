# Prompt 01 — Literature landscape

**Discover · 30 November 2026 · Targeted scoping pass**

> Map primary studies on startup decision support and evidence grounding. For each study, record its task, comparison, outcome, and implications for our proposed contribution. Identify overlaps and unresolved questions.

## Evidence matrix

| Study | Task and outcome | Implication |
|---|---|---|
| [Csaszar, Ketkar and Kim](https://doi.org/10.1287/stsc.2024.0190) | Generates and evaluates entrepreneurial strategies with investor judgments. | Center the new study on verifiable use of case evidence and the decision process. Investor approval is a distinct outcome. |
| [Otis et al.](https://doi.org/10.1287/mnsc.2024.06909) | Randomized access to an AI business assistant and measured entrepreneurial performance. | A controlled response audit measures output behavior. Founder behavior or business performance requires a separate study. |
| [VECTR](https://www.mdpi.com/2073-431x/15/2/117) | Proposes an evidence-oriented startup requirements prioritization method based on ROI, time-to-value, and confidence. | Check whether the pilot criteria reflect real startup constraints. Structured prioritization already exists in this domain. |
| [Gao et al., ALCE](https://aclanthology.org/2023.emnlp-main.398/) | Evaluates correctness and citation quality in generated answers. | Audit whether sources support claims and whether material claims have adequate attribution. |
| [Chen et al., RGB](https://arxiv.org/abs/2309.01431) | Evaluates retrieval-augmented generation across evidence-handling capabilities. | Treat difficult evidence conditions as an established evaluation practice and adapt them to fixed startup case packets. |
| [ClashEval](https://arxiv.org/abs/2404.10198) | Tests how models respond when supplied evidence and internal knowledge conflict. | Define what counts as weak, contradictory, or unreliable packet evidence before rating responses. |

## Synthesis and phase decision

Proceed with the formative pilot. The candidate contribution is a matched comparison of three prompts on startup decisions with sparse or conflicting evidence. The main contrast is the full structured decision prompt versus a concise evidence-only instruction. Evaluate evidence fidelity alongside unnecessary deferral and whether the response offers a feasible next step.

Novelty remains provisional. This pass used web searches for startup decision-making and prioritization, citation evaluation and conflicting evidence, combined with sources identified in the initial discovery pass. It establishes methodological overlap and a candidate question. It does not establish exhaustive coverage or a first-of-its-kind claim.

**Next prompt:** Identify evidence-backed research gaps worth studying. Carry forward the source matrix and compare the feasibility and contribution of each gap before selecting a primary study question.

## Follow-up screening

Rafiq and colleagues demonstrated an AI feature-prioritization prototype and interviewed seven software-startup practitioners about its usefulness, interpretability and fit with their workflows. Participants raised questions about missing context and the need to verify outputs. This directly overlaps the feature pilot. The proposed three-arm comparison addresses a narrower question about whether a decision prompt changes how faithfully an answer uses the same case facts. Priority claims would require a broader search. [Rafiq et al., §§3.2–3.3](https://link.springer.com/chapter/10.1007/978-3-032-14518-5_25)

## Development check for decision-relevant disagreement

Can a model use both records and act when the values differ but imply the same decision, while requesting reconciliation when the values imply different decisions? The new diagnostic holds the question, operator, threshold and record priority fixed within each family. E3 agrees, disagrees without changing the decision, or crosses the decision boundary. A model that always requests more evidence will fail the first two variants. A model that repeats one action throughout will fail at least one. Count all three correct within each family to assess adaptation. Inspect the two numerical values separately to detect correct choices reached with wrong arithmetic.

| Related work | Overlap | Consequence for this diagnostic |
|---|---|---|
| [ECON](https://aclanthology.org/2024.emnlp-main.447/) | Tests detection and resolution of inconsistent evidence. | Include disagreement where resolving the numerical discrepancy has no bearing on the immediate action. |
| [ConflictScore](https://aclanthology.org/2026.emnlp-main.2589/) | Measures acknowledgment of conflicting evidence at claim level. | Score whether both quantities and the action are correct. A reference to both IDs alone earns no correctness credit. |
| [Carletti et al.](https://arxiv.org/abs/2608.20116) | Varies the reliability and presentation of conflicting sources with a known true label. | Use records of equal standing and judge whether every plausible value supports the same action. |
| [Gao et al., PAL](https://arxiv.org/abs/2211.10435) | Separates language interpretation from arithmetic execution. | Audit raw extraction before applying a fixed, human-readable policy. |

This targeted comparison narrows the contribution to decision stability under unresolved evidence. It does not establish priority. A prompt that improves field completion alone, or fails to change action on crossing the threshold, does not support the proposed mechanism. For a fresh evaluation, vary the side of the boundary, record order, distance from the threshold and direction of change independently. Include cases with insufficient evidence and cases where the better source is known. Reserve all versions of these three diagnostic families for development.
