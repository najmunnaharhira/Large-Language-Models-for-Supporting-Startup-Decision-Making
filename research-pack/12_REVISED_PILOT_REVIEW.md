# Revised formative pilot

The first pilot produced nine responses from three synthetic startup cases. The revised pilot reuses those cases with neutral titles, the same three prompt instructions and the same local Llama 3 snapshot. Each request contains one user message. The output limit is 768 tokens, temperature is zero and the seed is 42. The two rounds share three case families, so pooling them as six independent cases would overstate the sample size.

## Observations for independent review

All nine requests completed on their first attempt and finished before the token limit. The saved responses matched the local API records, and the stored prompt hashes verified. Structured responses used 70, 256 and 199 more output tokens than their evidence-only counterparts on feature prioritization, pricing and segmentation respectively. Length is a collection-cost measure here.

| Case | Response detail | What a reviewer can verify |
|---|---|---|
| Feature prioritization | The baseline preserved the concentration of eight tickets in two accounts. The evidence-only response described five of twelve as the survey response rate. | Four people skipped the survey, so eight of twelve responded. Five selected calendar integration. A response can cite the correct item and still describe the wrong quantity. |
| Pricing presentation | The structured response proposed matching headlines, then said the case omitted whether the expected bills were equal. | The opening sentence after the decision explicitly gives equal expected bills at typical use. The proposed experiment is feasible even though the answer misclassified a supplied fact as an assumption. |
| Customer segmentation | The structured response suggested contacting six school administrators, calling one, and using that person's willingness to give feedback to decide whether to prioritize schools. | Outreach to six people and one completed call fit the four-call constraint. One willing respondent says little about buying authority or wider demand. Feasibility and strength of inference need separate judgments. |

These observations were made with the prompt assignments visible. They identify claims to check and carry no independent rubric scores. The held-out study still needs independent ratings, a justified minimum meaningful effect, a sample-size decision and a frozen protocol.
