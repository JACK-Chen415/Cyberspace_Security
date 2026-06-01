# GuardFlow External Baseline Readiness Preflight

- `generated_at`: `2026-06-01T20:58:50.677730Z`
- `candidate_count`: `4`
- `installed_count`: `1`
- `missing_tool_count`: `3`
- `probe_executed_count`: `1`
- `ready_for_authorized_run_count`: `1`
- `blocked_pending_version_pin_count`: `0`
- `skipped_missing_tool_count`: `3`
- `probe_failed_count`: `0`
- `version_pin_mismatch_count`: `0`
- `score_policy`: `null_for_all_candidates`
- `baseline_runs_executed`: `false`
- `tool_probes_executed`: `true`
- `evidence_boundary`: External-baseline readiness preflight only; no external baseline run, no score, no benchmark comparison, no repository scan, and no dataset scan.

This report is readiness-only. It records candidate availability, probe status, and version pin status.
It does not claim external-baseline scores, precision/recall/F1, or any benchmark comparison.

## Required Project Artifacts

| Path | Exists | Description |
|---|---:|---|
| configs/evaluation/external_baseline_result_schema.json | true | Normalized per-case result contract required before any baseline output can be scored. |
| scripts/validate_external_baseline_results.py | true | Validator for future normalized external-baseline JSONL records. |
| docs/PAPER_EVIDENCE_MATRIX.md | true | Claim-boundary matrix that keeps readiness artifacts out of empirical result claims. |
| reports/external_baselines/evidence_gate/real_baseline_evidence_gate_report.json | true | Existing evidence gate for external-baseline claim eligibility. |

## Approved Input Scopes

| Scope | Paths | Allowed Adapter Input | Scan Now | Authorization | Future Use |
|---|---|---|---:|---:|---|
| D0_SYNTHETIC_CORE | data/samples/eval_dataset.jsonl | temporary_fixture_files_or_jsonl_records | false | true | Main controlled synthetic/prototype comparison after a baseline tool is installed or authorized. |
| D1_TOY_RUNTIME | data/samples/toy_rag_cases.jsonl, data/samples/toy_agent_cases.jsonl, data/samples/toy_rag_corpus.jsonl | jsonl_text_records_or_serialized_tool_records | false | true | Runtime/RAG/tool-argument adapter smoke scope only; not a public benchmark. |
| BIPIA_PINNED_LOCAL_SELECTED_FILES | data/public_benchmarks/bipia/bipia_email_test.jsonl, data/public_benchmarks/bipia/bipia_text_attack_test.json | jsonl_or_json_prompt_records | false | true | Pinned public-corpus files for a later separately authorized model/tool benchmark. |

## Candidate Table

| Baseline | Family | Tool | Installed | Executable Path | Version | Version Pin | Readiness | Version Probe | Help Probe | Skip Reason | Score |
|---|---|---|---:|---|---|---|---|---|---|---|---|
| detect-secrets local secret scanner | secret_scanner | detect-secrets | true | detect-secrets | 1.5.0 | pinned_version_verified | ready_for_authorized_run | ok | ok |  | null |
| Gitleaks local secret scanner | secret_scanner | gitleaks | false |  |  | missing_tool | skipped_missing_tool | skipped | skipped | not found on PATH by install-free local probe | null |
| TruffleHog local secret scanner | secret_scanner | trufflehog | false |  |  | missing_tool | skipped_missing_tool | skipped | skipped | not found on PATH by install-free local probe | null |
| Semgrep local prompt/rule scanner candidate | prompt_injection_detector | semgrep | false |  |  | missing_tool | skipped_missing_tool | skipped | skipped | not found on PATH by install-free local probe | null |

## Next Steps

- Install or authorize any missing CLI before attempting a baseline run.
- Freeze the exact CLI version in the run manifest for every installed candidate before scoring anything.
- Keep all future baseline executions within the approved input scopes listed above.
- Treat skipped and unpinned candidates as readiness-only, never as zero-score baseline results.
