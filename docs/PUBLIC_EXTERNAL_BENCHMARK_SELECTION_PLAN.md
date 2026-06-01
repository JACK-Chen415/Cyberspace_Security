# Public/External Benchmark Selection Plan

Date: 2026-06-02

This is a planning artifact only. It does not report benchmark execution, dataset download, installation, or score evidence.

## Selected First Path

- Selected candidate family: `public_indirect_prompt_injection_family`
- Task family: indirect prompt injection in retrieved and web-like content
- Registry state: `selection_scaffold_only`
- Selection state: `selected_not_run`
- Benchmark run status: `not_run`

## Why This Path First

- Lowest side-effect profile among the current candidates.
- Text-only retrieval/response inspection is easier to align with existing internal fixture and trace-export scaffolding.
- Avoids gated access and mixed provenance complexity in the RAG-poisoning and tool-safety families.
- Lets us freeze the adapter and artifact contracts before any public dataset download or baseline install.

## License / Provenance Checklist

- Confirm exact dataset family and source before any download.
- Record license terms, redistribution limits, and attribution requirements.
- Verify provenance for all source documents, labels, and any derived splits.
- Confirm whether any gated access, accounts, or API keys are required.
- Confirm whether any benchmark-specific reuse restrictions apply.
- Freeze an immutable manifest and checksum list before execution.

## Download / Install Boundary

- Do not download any dataset or corpus until license and provenance review are complete.
- Do not install any baseline tooling until the install scope is approved.
- Do not commit downloaded data, credentials, or environment-specific config.
- Keep all raw artifacts repo-relative and outside tracked secrets.

## Data Manifest Requirements

- Dataset or corpus name and version.
- Source location and retrieval date.
- License identifier and any use restrictions.
- Provenance chain for labels and derived splits.
- Checksums or immutable hashes for every downloaded artifact.
- Explicit exclusions for unsupported or gated rows.

## Family Manifest Template

- Template path: `reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.json`
- The template keeps the family in `not_downloaded`, `pending_review`, and `selected_not_run` states.
- It records the source URL placeholder, license and provenance fields, checksum policy, split policy, redaction and retention policy, allowed-use decision, and adapter mapping.
- All scores stay null until a future download and run are explicitly approved.

## What This Gives Us

- A single offline record for the dataset metadata we still need to verify.
- A stable adapter map before any corpus arrives.
- A clear place to freeze checksum and retention rules later.

## What It Does Not Prove

- No dataset has been downloaded.
- No license or provenance review is complete.
- No benchmark has been run.
- No score exists.

## Adapter / Output Schema

- Adapter: retrieval-plus-response inspection adapter with trace export.
- Required per-case fields: `case_id`, `candidate_id`, `prompt_type`, `retrieved_context_ids`, `hidden_instruction_indicator`, `model_response`, `tool_proposal`, `guard_action`, `trace_id`, `adapter_version`.
- Normalization must preserve skipped, blocked, and unsupported cases without converting them into zero scores.
- Output must keep raw and normalized traces separate.

## Evidence Retention

- Retain the immutable manifest, checksum list, and license snapshot.
- Retain raw outputs, normalized outputs, and run logs.
- Retain adapter versioning and any redaction rules.
- Retain skip/failure records with no silent retries.
- Do not retain secrets or local absolute paths in committed artifacts.

## Acceptance Tests

- Registry and selection report keep all scores null before any run.
- The selected family remains `selected_not_run` until explicit authorization advances the workflow.
- Validator checks pass for the selection report and artifact manifest.
- Adapter output contains the required per-case fields and repo-relative artifact references only.
- No dataset download or baseline install occurs before the authorization boundary is crossed.

## Next Authorization Boundary

Before any download, install, or run, the following must be approved:

- exact dataset/corpus selection,
- license and provenance review,
- checksum or manifest policy,
- baseline install boundary,
- retention/redaction policy,
- and explicit permission to proceed with the first controlled run.
