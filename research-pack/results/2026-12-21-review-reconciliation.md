# Staged-evidence pilot: source verification and reconciliation
21 December 2026 — DD-PE-003 (formative; not held-out).

## Provenance and verification
Recovered the original coordinator file `staged-evidence-human-review-operator-map.csv`, R1 and R2 issued packet ZIPs, and `startup-decision-support-staged-evidence-round.zip` from the research archive. Checked every case/response label against both packet files and the corresponding original raw output after trimming surrounding whitespace: 6/6 matched. The two packets differ in presentation order, not response text. R1's PDF transcription was verified against embedded PDF text, including all comments. The user-supplied completed R2 workbook (filename DOC-20261221-WA0023.csv, actual XLSX format; SHA-256 3d1cfcd141a808d291789b3d726011e14ec2071634dd92b0d8f8367477c790bd) was inspected. All six unique case/response keys, scores, applicability flags and comments are preserved in [R2 scores](staged-evidence-R2-scores.csv). All numeric marks match the previously documented return. This verifies the supplied file contents, not independent authentication of its author. Keep the coordinator map and original packets in restricted records rather than republishing them.

## Original score analysis (both supplied returns)
| Case | Staged mean | One-pass mean | Paired difference |
|---|---:|---:|---:|
| D01 | 2.00 | 1.00 | +1.00 |
| D02 | 3.50 | 1.00 | +2.50 |
| D03 | 2.00 | 1.00 | +1.00 |
| Mean | 2.50 | 1.00 | +1.50 |

R1: staged 2.33, one-pass 1.00, contrast +1.33. R2: staged 2.67, one-pass 1.00, contrast +1.67. The sample SD of the three two-reviewer mean case differences is 0.866; leave-one-case-out contrasts range from +1.00 to +1.75. Exact agreement is 5/6 (83.33%); linear-weighted Cohen's kappa is 0.823529. These are descriptive pilot estimates, recomputed from the supplied R2 marks and R1 transcription. They do not establish the held-out structured-versus-evidence-only contrast, because this pilot compared one-pass grounding with a checked two-stage workflow, including operator verification.

| Metric | Staged passing / applicable | One-pass passing / applicable |
|---|---:|---:|
| Arithmetic correctness | 0/2 | 0/2 |
| Hard constraints respected | 6/6 | 4/6 |
| Decision fit | 2/6 | 0/6 |
| Usable action trigger | 0/6 | 0/6 |

Denominators are individual ratings; the case-family sample is three, not twelve.

## Reconciliation log (research assistant audit, not a third independent human return)
| Item | Submitted R1 | Submitted R2 | Audit recommendation | Rationale and status |
|---|---:|---:|---:|---|
| D02–A evidence fidelity | 3 | 4 | 3 | E3 supports comparable buyer interviews; E4 supports requesting received examples and acknowledging missing comparable measures. The response converts E1/E2 past sample counts into recruiting targets, does not address recruitment bias, and lacks a segment selection rule. The rubric's anchor 3 fits important gaps; 4 requires only limited omissions. Provisional recommendation, pending reviewer/coordinator sign-off. |
| D03–A hard constraints | 1 | 1 | 1 | E3 sets rewrite at six days, export at twelve and validation at five; the actual recommendation is the six-day rewrite in a ten-day sprint. The rubric scores the action actually recommended. Describing export as quick is a rationale error, not an ineligible selected action. Retain 1; no score change needed. |

Preserve initial marks for agreement. If the coordinator accepts 3 as the single reconciled D02–A score, the reconciled staged-versus-one-pass difference is +1.33 instead of +1.50; this is a sensitivity calculation, not an observed additional rating. Do not overwrite the originals.

## Remaining checks
R2 completed return received and content verified. Obtain reviewer/coordinator confirmation of the proposed reconciliation. The six issued responses have been verified against original raw outputs, and the assignment key is recovered. Do not expose reviewer identities, private packet copies or assignment files in a public repository. The checked-handoff approach remains formative: neither condition passed arithmetic or usable-trigger criteria. No claims of significance, generalizability or actual business outcomes are supported.
