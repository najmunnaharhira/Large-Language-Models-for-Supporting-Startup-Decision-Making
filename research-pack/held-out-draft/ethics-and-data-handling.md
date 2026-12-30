# Ethics and data handling before V3 review

Working procedure for institutional review. No authorization, participant information or signed records are included here. Keep all completed records outside the repository.

## Determine scope before proceeding

- Ask each potentially responsible institution to determine jurisdiction, investigator eligibility, sponsorship, training, required forms and any coordination between institutions. Ask whether expert review and output rating constitute participation, professional collaboration or both. Record each answer, scope, dates, conditions and amendment requirements privately. Fictional cases alone do not settle the status of human judgments.
- For work under Westcliff oversight, its [application page](https://writingcenter.westcliff.edu/westcliff-irb/applications/) describes prior review, the human and non-human pathways, training and submission roles. Its [FAQ](https://writingcenter.westcliff.edu/westcliff-irb/faqs/) explains institutional determination. Ask the [IRB](https://writingcenter.westcliff.edu/westcliff-irb/) which process applies. Confirm the responsible office at the researcher's home institution separately.
- Document prior contacts, invitations, attachments and completed activities accurately. Seek instructions on any earlier activity and necessary reporting before proceeding. Distinguish prior pilot use, new expert contact, paired validation, model execution, masked scoring, secondary reuse and publication. A decision covering one activity cannot be presumed to cover the others.
- Do not treat an invitation, favorable feedback, a blank form or successful software checks as approval. Confirm the institution's written decision for the applicable phase and the required supervisory sign-off. Refer amendments to the responsible authority before implementation.

## Information and consent

Provide the approved role-specific information in a language the reviewer understands. Explain the purpose, selection, voluntary choice, potential pressure, risks, time, payment, breaks, right to skip items or stop, withdrawal mechanism and limits, confidentiality, intended uses, data transfers, retention, independent complaints contact and incident route. Address potential conflicts and power relationships. Record the approved consent process, including any authorized waiver and its exact scope. Keep contact and decision records separate from research files.

The domain role involves 117 independent solutions and a later review of 39 pairs. Each of two masked output reviewers may see up to 351 answers. Confirm capacity with separate estimates for training, complexity, breaks, decision checks and adjudication. Agree on manageable batches before any assignment. Preserve original judgments before discussion. Avoid sharing the scoring key during case validation or allowing reviewers to see one another's responses.

## Prior data and disclosures

Inventory past sharing, audience, terms, dates, repository history and copies. Ask specifically about immediate containment, notifications, permission for retention, secondary analysis and publication. Preserve evidence securely and document decisions. Limit further use while unresolved. Replacing names with codes does not eliminate identification risk in a small group. No signed agreement for new activity establishes permission for prior use.

## Access and publication

- Keep identity keys, contact records and signed forms in a separate restricted store. Approve the storage provider, location, transfer route, encryption, backup controls, access list, retention trigger and disposal method before use.
- Give each reviewer only their assigned material through an approved private channel. Keep case text, reviewer reasoning, raw outputs, decision keys and unpublished records out of public Git. Avoid identifiable data in third-party tools. Check quotations and small cells manually before any aggregate release.
- Log withdrawals privately. Apply the approved procedure to working copies, archives and backups. Account for missing data and document changes. Escalate possible disclosure promptly through the applicable institutional process. Document remediation and residual risks.
- Before publication, review the staged diff privately and run `python -B screen_staged_research.py` from the repository root. It checks staged blobs, including renamed tables, and returns a nonzero status for flagged items. Inspect each flag privately. Only commit reviewed files. The screen is a manual aid, not an installed hook. It does not inspect remote history, previously committed files, untracked material, embedded identities in prose or all possible data formats.
- For final version matching follow the [V3 pre-collection amendment](precollection-amendment.md). Maintain a separate private approval record linking the actual version, staff, authority, expiry and permitted uses.
