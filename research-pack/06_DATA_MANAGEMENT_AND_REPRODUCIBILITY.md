# Data Management and Reproducibility

## 1. Data classes

| Class | Examples | Default handling |
|---|---|---|
| Public | Published papers, public market reports | Cite, snapshot metadata, respect licence |
| Internal research | Prompt versions, synthetic cases, scores | Version-controlled approved repository |
| Confidential | Participant transcripts, startup details | Restricted encrypted storage; de-identify |
| Sensitive personal | Contact/demographic/recordings | Separate identity key; least access; retention limit |
| Secrets | Passwords, API keys, credentials | Never place in prompts, logs, or repository |

## 2. Folder and naming convention

```text
research/
  protocol/             # approved protocol and preregistration
  instruments/          # consent, tasks, questionnaires, rubrics
  prompts/              # immutable released prompt versions
  scenarios/            # development/confirmatory sets kept distinct
  data_raw_restricted/  # never commit if it contains participant data
  data_processed/       # de-identified analysis data
  code/                 # cleaning, analysis, figures
  outputs/              # frozen LLM outputs by run ID
  results/              # tables, models, figures, qualitative displays
  logs/                 # run, decision, deviation, incident logs
```

Suggested ID format: `P###` participant, `S###` scenario, `R########` run, and semantic prompt versions such as `DD-PE-1.0.0`.

## 3. Minimum run record

For every generation preserve:

- exact system/developer/user prompts and prompt hash;
- model provider, exact model identifier, and reported version/date;
- execution timestamp and timezone;
- sampling parameters, seed if supported, and token limit;
- tools, retrieval query, source list, and source-access date;
- sanitized input and raw output;
- token counts, latency, cost, refusal/error state;
- scenario, condition, and anonymized participant/run IDs;
- any manual editing or retry with reason.

Screenshots alone are not reproducible records.

## 4. Data minimization and de-identification

- Prefer fictionalized cases and structured fields.
- Collect only variables connected to a research question or operational need.
- Replace names, companies, emails, precise locations, and uncommon combinations with IDs or broader categories.
- Store the re-identification key separately with stricter access.
- Review free text for indirect identifiers before sharing.
- Do not promise that LLM output is anonymous; it may repeat supplied details.

## 5. Version control

### Prompt semantic versioning

- **Major:** changes task logic, evidence policy, or output used in evaluation.
- **Minor:** adds a backward-compatible module or field.
- **Patch:** fixes wording/format without intended behavioral change.

Freeze prompt files for confirmatory analysis. If a defect requires a change, log a protocol deviation and do not pool versions without justification.

### Hashing

Calculate a cryptographic hash for prompt text, scenario packet, raw output, and released dataset. Store hashes in the manifest so silent edits are detectable.

## 6. Reproducibility manifest

```yaml
project: LLM Startup Decision Support
protocol_version: 1.0
preregistration_url: [url]
ethics_approval: [reference or not required justification]
data_cutoff: YYYY-MM-DD
primary_prompt:
  id: DD-PE-1.0.0
  sha256: [hash]
baseline_prompt:
  id: B0-1.0.0
  sha256: [hash]
models:
  - provider: [provider]
    model_id: [exact id]
    version_or_date: [value]
    settings: {temperature: 0, top_p: 1, max_tokens: 0}
scenarios:
  set_id: [id]
  sha256: [hash]
environment:
  os: [value]
  language_runtime: [value]
  package_lock: [file/hash]
analysis:
  script_entrypoint: [path]
  random_seed: [value]
  primary_outcome: [definition]
artifacts:
  raw_outputs: [location/access]
  processed_data: [location/access]
  code: [commit/doi]
known_deviations: []
```

## 7. Quality assurance

Before analysis:

- Validate unique IDs and expected row counts.
- Check randomization/counterbalancing implementation.
- Compare prompt and scenario hashes with the frozen manifest.
- Inspect missingness and technical errors by condition.
- Verify scoring ranges and double-entry for a sample.
- Freeze a read-only analysis snapshot.
- Run the analysis from a clean environment using the lockfile.

Before release:

- Re-run all tables/figures from source data.
- Remove direct and indirect identifiers.
- Confirm licences and citation requirements.
- Include data dictionary, codebook, README, and changelog.
- State which artifacts cannot be shared and why; provide synthetic substitutes where possible.

## 8. Transparent reporting checklist

- [ ] Research questions/hypotheses and confirmatory status
- [ ] Participant recruitment, eligibility, sample flow, and compensation
- [ ] Scenario construction and evidence provenance
- [ ] Full prompts and prompt-development procedure
- [ ] Model identifiers, settings, tools, dates, and retries
- [ ] Randomization, counterbalancing, and blinding
- [ ] Outcome definitions, rubric, rater training, and reliability
- [ ] Missing data, exclusions, deviations, and incidents
- [ ] Effect sizes and uncertainty, not only p-values
- [ ] Qualitative sampling, coding, reflexivity, and negative cases
- [ ] Privacy, ethics, conflicts, funding, and environmental/cost considerations
- [ ] Limitations: model drift, external validity, contamination, benchmark overfit
- [ ] Artifact availability and reproduction steps

## 9. Model and prompt retirement triggers

Re-evaluate or retire the prompt when:

- the provider changes/retire the tested model;
- tools or retrieval sources change materially;
- unsupported claims or safety incidents exceed the release threshold;
- the target decision, population, market, or policy context changes;
- field feedback shows systematic misuse or automation bias; or
- the prompt has not been revalidated within the defined review period.
