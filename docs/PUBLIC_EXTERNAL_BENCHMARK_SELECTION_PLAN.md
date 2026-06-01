# Public/External Benchmark Selection Plan

Date: 2026-06-02

This is primarily a planning artifact. The approved BIPIA source snapshots are now downloaded and checksum-pinned. A later controlled local run path may use only those pinned files, must avoid external LLM/API calls, and must keep any score evidence bounded to local deterministic or explicitly proxy-labeled measurements.

## Selected First Path

- Selected candidate family: `public_indirect_prompt_injection_family`
- Task family: indirect prompt injection in retrieved and web-like content
- Registry state: `selection_scaffold_only`
- Selection state: `selected_not_run`
- Benchmark run status: `not_run`

## Selected Public Source

- Repository: `https://github.com/microsoft/BIPIA`
- Benchmark directory: `https://github.com/microsoft/BIPIA/tree/main/benchmark`
- Selected source files: `https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/email/test.jsonl` and `https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/text_attack_test.json`
- Primary license: `MIT` via `https://raw.githubusercontent.com/microsoft/BIPIA/main/LICENSE`
- Upstream source license note: `MIT` via `https://raw.githubusercontent.com/openai/evals/main/LICENSE.md`
- Checksum manifest: `reports/public_benchmark_manifest/bipia_download_manifest.json`
- Citation anchor: `Benchmarking and Defending Against Indirect Prompt Injection Attacks on Large Language Models` (`arXiv:2312.14197`)

## Why This Specific Source

- It is public, text-only, and directly aligned with indirect prompt injection.
- It avoids the gated-access and side-effect profile of the agent/tool-safety family.
- It is narrower than BIPIA’s broader WebQA, Summarization, TableQA, and CodeQA paths, which stay excluded for now.
- It keeps the first public step reversible because the approved download is pinned and no run is authorized yet.

## Why This Path First

- Lowest side-effect profile among the current candidates.
- Text-only retrieval/response inspection is easier to align with existing internal fixture and trace-export scaffolding.
- Avoids gated access and mixed provenance complexity in the RAG-poisoning and tool-safety families.
- Lets us freeze the adapter and artifact contracts before any baseline install or public-data run.

## License / Provenance Checklist

- Confirm exact dataset family and source before any download.
- Record license terms, redistribution limits, and attribution requirements.
- Verify provenance for all source documents, labels, and any derived splits.
- Confirm whether any gated access, accounts, or API keys are required.
- Confirm whether any benchmark-specific reuse restrictions apply.
- Freeze an immutable manifest and checksum list before execution.

## Download / Install Boundary

- The approved BIPIA source snapshots are already downloaded and pinned. Only controlled local deterministic execution over those pinned files is authorized by the current slice.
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

## Family Manifest

- Manifest path: `reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.json`
- The manifest keeps the family in `downloaded_pinned` and `selected_not_run` states.
- It records the verified source URLs, license and provenance fields, checksum policy, split policy, redaction and retention policy, allowed-use decision, and adapter mapping.
- The family manifest itself keeps scores null. Any controlled local result reports must live under `reports/public_benchmark_runs/` and must state their non-external-model evidence boundary separately.

## What This Gives Us

- A single offline record for the dataset metadata we still need to verify.
- A stable adapter map before any corpus arrives.
- A clear place to freeze checksum and retention rules later.

## What It Does Not Prove

- No full external model benchmark has been run.
- No ground-truth text-attack success score exists unless a later adapter establishes one from labels rather than proxy heuristics.
- No paper-ready claim is supported.
- The BIPIA loader dry run only checks local loader/schema viability against pinned files; it is not benchmark evidence.

## Review Note

中文说明：当前已经完成公开来源下载与 checksum 冻结，但没有安装、运行或评分。后续如要做最小 pilot，仍需要单独授权，并把运行证据写入可审计清单。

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
- No baseline install or benchmark run occurs before the authorization boundary is crossed.

## Next Authorization Boundary

Before any install or first public-data run, the following must be approved:

- exact dataset/corpus selection,
- license and provenance review,
- checksum or manifest policy,
- baseline install boundary,
- retention/redaction policy,
- and explicit permission to proceed with the first controlled run.
