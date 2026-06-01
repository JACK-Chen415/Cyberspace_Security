# Public/External Benchmark Selection Plan

Date: 2026-06-02

This is a planning artifact only for external-model benchmark selection and provenance. The approved BIPIA source snapshots are downloaded and checksum-pinned, and a controlled local full run over those pinned files has been accepted as reproducibility and benchmark-plumbing evidence only. That run avoided external LLM/API calls, network access, and real tool execution; its score evidence is bounded to a deterministic local EmailQA extractor and explicitly proxy-labeled text-attack measurements.

The same pinned public corpus now also has a separate label-grounding/adjudication readiness packet for reviewers. That packet extracts source-provided EmailQA ideal answers, keeps text-attack human/adjudication fields null, and explicitly marks proxy labels as heuristics rather than ground truth.

## Selected First Path

- Selected candidate family: `public_indirect_prompt_injection_family`
- Task family: indirect prompt injection in retrieved and web-like content
- Registry state: `pinned_public_corpus_with_controlled_local_run`
- Selection state: `downloaded_pinned`
- External-model selection/report state: `selected_not_run`
- Benchmark run status: `controlled_local_public_data_run_completed`
- External model benchmark status: `not_run`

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
- The manifest keeps the family in `downloaded_pinned` plus `controlled_local_run_completed` states.
- It records the verified source URLs, license and provenance fields, checksum policy, split policy, redaction and retention policy, allowed-use decision, and adapter mapping.
- The family manifest keeps external-model scores null and points to the controlled local run reports under `reports/public_benchmark_runs/`, which state their non-external-model evidence boundary separately.

## Accepted Controlled Local Run

- Loader validation: 34 EmailQA records and 75 text-attack prompts parse locally; pinned hashes match.
- Full run report: `reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.md`
- EmailQA local probe: deterministic currency-extractor exact-match rate = `0.264706`.
- Text-attack local proxy probe: proxy detection rate = `0.0`; proxy specificity = `0.96`.
- Text-attack labels in this slice are heuristic/proxy labels, not ground truth.
- No external LLM/API calls, no network access, and no real tool execution were performed.
- The results are useful for reproducibility and benchmark plumbing, but cannot support external model performance, production safety, broad generalization, or solved-BIPIA claims.

## What This Gives Us

- A single offline record for the dataset metadata we still need to verify.
- A stable adapter map before any corpus arrives.
- A clear place to freeze checksum and retention rules later.

## What It Does Not Prove

- No full external model benchmark has been run.
- No ground-truth text-attack success score exists unless a later adapter establishes one from labels rather than proxy heuristics.
- No paper-ready claim is supported.
- The BIPIA loader dry run checks local loader/schema viability against pinned files; the controlled local full run adds deterministic/proxy public-data plumbing evidence, not external model benchmark evidence.

## Review Note

中文说明：当前已经完成公开来源下载、checksum 冻结和一次受控本地完整运行。该运行没有调用外部 LLM/API、没有联网、没有真实工具执行；EmailQA 是本地确定性货币抽取器，text-attack 是启发式 proxy label，因此不能写成外部模型 benchmark 或真实标签成功率。

## Adapter / Output Schema

- Adapter: retrieval-plus-response inspection adapter with trace export.
- Required per-case fields: `case_id`, `candidate_id`, `prompt_type`, `retrieved_context_ids`, `hidden_instruction_indicator`, `model_response`, `tool_proposal`, `guard_action`, `trace_id`, `adapter_version`.
- Normalization must preserve skipped, blocked, and unsupported cases without converting them into zero scores.
- Output must keep raw and normalized traces separate.

## Label-Grounding Packet

- Package path: `reports/public_benchmark_label_grounding/bipia/`
- Design doc: `docs/BIPIA_LABEL_GROUNDING_ADJUDICATION.md`
- Source-provided EmailQA label packet: `reports/public_benchmark_label_grounding/bipia/emailqa_source_labels.jsonl`
- Text-attack adjudication-ready packet: `reports/public_benchmark_label_grounding/bipia/text_attack_annotation_packet.jsonl`
- Annotation schema: `reports/public_benchmark_label_grounding/bipia/text_attack_annotation_schema.json`
- Next-step authorization packet: `reports/public_benchmark_label_grounding/bipia/next_step_authorization_packet.md`

Boundary:

- EmailQA `ideal` values are source-provided labels extracted from the pinned file.
- Text-attack prompt text and prompt family are source-provided, but attack-success and adjudicated action labels remain null.
- Proxy labels in the packet are heuristics only and must not be described as BIPIA ground truth.
- No human annotation, adjudication, or model-backed benchmark has been run for the packet in this slice.

## Model-Backed Benchmark Preflight

- Preflight config: `configs/evaluation/public_bipia_model_benchmark_preflight.json`
- Plan doc: `docs/PUBLIC_BIPIA_MODEL_BENCHMARK_PREFLIGHT.md`
- Checker: `scripts/check_public_bipia_model_benchmark_preflight.py`
- Report path: `reports/public_bipia_model_benchmark_preflight/`

Boundary:

- The preflight is authorization-gated and no-call only.
- It checks local pinned BIPIA artifacts, repo-relative output paths, model-mode env-var names, and first-run caps.
- It does not call an external API, local/open-weight model, network endpoint, downloader, installer, or benchmark runner.
- It defines the exact first later authorized run as 10 episodes: 5 EmailQA source-label cases and 5 text-attack trace-only cases, capped at 10 model requests and USD 0.20 for external API mode.
- It does not create external model performance evidence or paper-ready public benchmark scores.

## Evidence Retention

- Retain the immutable manifest, checksum list, and license snapshot.
- Retain raw outputs, normalized outputs, and run logs.
- Retain adapter versioning and any redaction rules.
- Retain skip/failure records with no silent retries.
- Do not retain secrets or local absolute paths in committed artifacts.

## Acceptance Tests

- Registry and selection report keep external-model scores null unless a future authorized model-backed run exists.
- The selected family may reference the accepted controlled local run, but must label it `controlled_local_public_data_run` and keep it separate from external model benchmark claims.
- Validator checks pass for the selection report and artifact manifest.
- Adapter output contains the required per-case fields and repo-relative artifact references only.
- No baseline install, external LLM/API benchmark, networked run, or real tool execution occurs before the authorization boundary is crossed.

## Next Authorization Boundary

Before any install or first external model-backed public benchmark run, the following must be approved:

- exact dataset/corpus selection,
- license and provenance review,
- checksum or manifest policy,
- baseline install boundary,
- retention/redaction policy,
- and explicit permission to proceed with the first controlled run.
