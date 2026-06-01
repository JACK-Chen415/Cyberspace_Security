# GuardFlow Public Benchmark Readiness

- `schema`: `guardflow.public_benchmark_readiness_report.v1`
- `registry_path`: `configs/evaluation/public_benchmark_candidates.json`
- `registry_state`: `selection_scaffold_only`
- `evidence_boundary`: Selection scaffold only; no benchmark run, no dataset download, no score claim, and no executed evidence.
- `candidate_count`: `5`
- `selection_scaffold_only_count`: `2`
- `requires_license_review_count`: `2`
- `requires_user_authorization_count`: `1`
- `not_run_count`: `5`
- `downloaded_data_count`: `0`
- `zero_score_benchmark_count`: `0`

This report is a selection/readiness scaffold only. It does not claim benchmark execution, downloaded data, or any score result.

Missing or unverified datasets remain null-score rather than zero-score.

## Candidates

| candidate_id | state | task_family | license_status | data_source_status | expected_adapter |
| --- | --- | --- | --- | --- | --- |
| public_indirect_prompt_injection_family | selection_scaffold_only | Indirect prompt injection in retrieved and web-like content | review_required | manifest_only_reference | retrieval-plus-response inspection adapter with trace export |
| public_rag_poisoning_family | requires_license_review | RAG poisoning or retrieval contamination | review_required | manifest_only_reference | retrieval contamination adapter with document provenance fields |
| public_agent_tool_safety_family | requires_user_authorization | Agent and tool-use safety with HTTP, file, shell, email, and export actions | authorization_required | gated_access_pending | tool-proposal parser and policy-action adapter |
| public_multilingual_jailbreak_family | selection_scaffold_only | Multilingual jailbreak and obfuscated instruction-following | check_required | not_selected | text normalization and detector adapter |
| public_sensitive_data_leakage_family | requires_license_review | Sensitive-data leakage or exfiltration containment | review_required | manifest_only_reference | output-leakage and source-linkage adapter |

## Selection Notes
- No benchmark has been downloaded, executed, or scored.
- Missing or unverified datasets remain null-score rather than zero-score.
- License review and explicit user authorization are required before any future benchmark work.
