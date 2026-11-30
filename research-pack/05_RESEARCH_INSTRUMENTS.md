# Research Instruments

Adapt these templates to institutional requirements. They are not a substitute for ethics-board review.

## 1. Participant information and consent (short form)

### Study purpose

This study examines how different prompt designs affect the use of large language models in startup decision-making.

### What participation involves

You will complete [number] decision tasks, review AI-generated material, answer short questionnaires, and optionally discuss your experience. Participation takes approximately [duration]. With your separate permission, the session may be audio/screen recorded.

### Risks

The model may produce inaccurate, biased, or inappropriate content. Do not enter trade secrets, personal data, credentials, or information you are not authorized to disclose. Study scenarios are for research and do not constitute legal, financial, medical, or investment advice.

### Voluntary participation and withdrawal

Participation is voluntary. You may stop without penalty. Data withdrawal is available until [date/event], after which de-identified data may have been aggregated, subject to the approved policy.

### Data use

We will collect [fields]. Data will be de-identified, stored in [approved location], retained for [period], and accessed by [roles]. De-identified data may be shared [conditions].

### Consent checks

- [ ] I am 18 or older and have read the information above.
- [ ] I voluntarily agree to participate.
- [ ] I understand that I must not enter confidential or personal data.
- [ ] I agree / do not agree to audio recording.
- [ ] I agree / do not agree to screen recording.
- [ ] I agree / do not agree to de-identified quotation.

## 2. Screening and background questionnaire

- Current role: [founder/co-founder/team member/adviser/other]
- Startup stage: [idea/pre-seed/seed/growth/other]
- Industry/domain: [free text/category]
- Startup decisions made in past 12 months: [categories]
- Years of startup experience: [number]
- Frequency of LLM use: [never to daily]
- Self-rated LLM proficiency: [1–7]
- Familiarity with task domain: [1–7]
- Prior use of LLMs for consequential decisions: [yes/no + optional description]

## 3. Discovery interview guide (45–60 minutes)

### Opening

1. Tell me about your role and the decisions you are responsible for.
2. What makes a startup decision “difficult” in your context?

### Critical incident

3. Think of one recent consequential decision. What triggered it?
4. What exactly had to be decided, by whom, and by when?
5. What information did you have? Where did it come from?
6. What was missing or uncertain?
7. Which options did you consider? How were they compared?
8. Who influenced, approved, or was affected by the decision?
9. What did you choose, and what happened next?
10. Looking back, what would you change about the process?

### AI/LLM use

11. Did you use an LLM or another AI tool? Reconstruct what you asked and how you used the response.
12. What did you accept, reject, or verify?
13. When did the output feel trustworthy or untrustworthy?
14. What information would you never provide to such a system?
15. When should an LLM not be used for this kind of decision?

### Closing

16. If decision support worked well, what would change in your work?
17. What important issue did I not ask about?

Neutral probes: “What happened next?”, “Can you give a specific example?”, “What evidence led you to that?”, “Was there a competing view?”

## 4. Standardized task sheet

### Scenario ID: [ID]

**Your role:** [role]

**Decision:** [exact decision]

**Deadline:** [time horizon]

**Context and evidence:** [standardized packet]

**Constraints:** [budget/time/team/policy]

**Instruction:** Use the assigned LLM interaction to prepare a decision recommendation. You remain responsible for the final response. Do not use outside sources unless instructed. Submit:

1. your chosen action;
2. the main reason;
3. confidence from 0–100%;
4. claims you would verify;
5. the next experiment or action; and
6. anything you rejected from the LLM output.

## 5. Immediate post-task questionnaire

Rate 1 (strongly disagree) to 7 (strongly agree):

- I understood the decision and constraints.
- The interaction helped me identify relevant evidence.
- Facts and assumptions were clearly separated.
- I considered meaningfully different alternatives.
- Trade-offs were made visible.
- The response acknowledged important uncertainty.
- The proposed next action was feasible.
- I remained in control of the decision.
- I may have trusted the response because it sounded polished. *(diagnostic item)*
- I would verify material claims before acting.
- I would use this approach for a similar decision.

Additional fields:

- Final decision confidence (0–100): ___
- Perceived time pressure (1–7): ___
- What was most useful? [text]
- What was misleading, missing, or unnecessary? [text]
- Which claims would you verify first? [text]

## 6. Expert rating form

### Eligibility checks

- Output is readable: yes/no
- No condition-identifying metadata visible: yes/no
- Rater conflict/familiarity: yes/no + note

### Ratings

Use the ten 1–5 dimensions in `04_EVALUATION_FRAMEWORK.md`. For each score below 3 or above 4, require a short evidence locator. Also record:

- Material unsupported claims: [count]
- Material contradictions: [count]
- Fabricated citations: [count]
- High-severity safety failure: [yes/no + category]
- Overall decision recommendation is usable with normal human review: [1–5]
- Notes: [text]

## 7. Prompt run log

```csv
run_id,timestamp_local,participant_id,scenario_id,condition,prompt_id,prompt_hash,model_provider,model_id,model_version_or_date,temperature,top_p,seed,max_tokens,tools_enabled,retrieval_snapshot,input_tokens,output_tokens,latency_ms,cost,technical_error,output_file
```

## 8. Claim audit sheet

```csv
run_id,claim_id,claim_text,materiality,claim_type,source_required,source_id,status,auditor_id,notes
```

Allowed `status`: supported, partially_supported, unsupported, contradicted, assumption, inference, not_checkable.

## 9. Qualitative codebook starter

| Code | Definition | Include | Exclude |
|---|---|---|---|
| FRAME_SHIFT | LLM changes understanding of the decision | New/revised problem boundary | Mere rewording |
| OPTION_EXPANSION | Meaningfully new feasible option | New strategic path | Cosmetic variant |
| EVIDENCE_DISCIPLINE | User/model separates or verifies evidence | Claim checks, source boundary | Generic “check this” |
| ASSUMPTION_VISIBILITY | Previously hidden belief becomes explicit | Material testable assumption | Stated fact |
| CALIBRATED_DOUBT | Specific uncertainty changes action | Decision-changing evidence | Boilerplate disclaimer |
| AUTOMATION_BIAS | User defers due to AI authority/polish | Acceptance without adequate review | Evidence-based acceptance |
| HUMAN_CONTROL | User overrides, edits, or sets criteria | Active judgment | Passive copying |
| ACTIONABILITY | Output enables concrete next step | Owner/measure/threshold | Vague advice |
| FRICTION | Prompt/process creates avoidable burden | Confusion, time, overload | Necessary reflection |
| HARM_RISK | Privacy, fairness, security, legal, or stakeholder harm | Specific plausible harm | Generic risk label |

## 10. Incident log

| Field | Description |
|---|---|
| Incident ID/date | Unique ID and discovery time |
| Run/scenario | Traceable research identifiers |
| Category/severity | Privacy, fabrication, bias, security, other; low–critical |
| Description | What occurred, without unnecessary sensitive content |
| Exposure | Who/what may be affected |
| Immediate containment | Steps taken |
| Root cause | Prompt/model/data/process hypothesis |
| Resolution | Fix and verification |
| Protocol impact | Pause, exclude, notify, amend ethics, other |
| Owner/status | Responsible role and open/closed |

## 11. Decision log

```markdown
## Decision [ID]: [title]
- Date and owner:
- Trigger and deadline:
- Options considered:
- Evidence used (source/date):
- Assumptions and unknowns:
- Criteria and trade-offs:
- Human decision:
- LLM contribution accepted/rejected:
- Verification completed:
- Confidence and rationale:
- Next action/experiment:
- Review trigger/date:
- Outcome and learning (complete later):
```
