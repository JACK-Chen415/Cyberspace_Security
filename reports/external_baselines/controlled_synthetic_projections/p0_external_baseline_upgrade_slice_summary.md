# P0 External Baseline Readiness Slice Summary

## Changed Files

- `scripts/probe_external_baseline_environment.py`
- `scripts/run_external_baseline_controlled_projections.py`
- `backend/tests/test_external_baseline_controlled_projections.py`
- `reports/external_baseline_environment_probe_report.md`
- `reports/external_baselines/controlled_synthetic_projections/controlled_synthetic_environment_probe.json`
- `reports/external_baselines/controlled_synthetic_projections/controlled_synthetic_projection_summary.json`
- `reports/external_baselines/controlled_synthetic_projections/controlled_synthetic_projection_report.md`
- `reports/external_baselines/controlled_synthetic_projections/normalized/controlled_synthetic_projection_results.jsonl`
- `reports/external_baselines/controlled_synthetic_projections/raw/detect_secrets.json`
- `reports/external_baselines/controlled_synthetic_projections/p0_external_baseline_upgrade_slice_summary.md`

## Commands Run And Outcomes

- `python -m pytest backend/tests/test_external_baseline_controlled_projections.py backend/tests/test_external_baseline_environment_probe.py backend/tests/test_external_baseline_registry.py backend/tests/test_external_baseline_result_schema.py backend/tests/test_detect_secrets_d0_projection.py`: passed, 32 tests.
- `python scripts/probe_external_baseline_environment.py`: passed; refreshed the install-free readiness Markdown report with `trufflehog` included as skipped.
- `python scripts/run_external_baseline_controlled_projections.py --pretty`: passed; wrote controlled synthetic projection artifacts under `reports/external_baselines/controlled_synthetic_projections/`.
- `python -m json.tool` on the new or refreshed JSON artifacts: passed for the environment probe JSON, projection summary JSON, and raw `detect-secrets` JSON.
- `python scripts/validate_external_baseline_results.py --results reports/external_baselines/controlled_synthetic_projections/normalized/controlled_synthetic_projection_results.jsonl`: passed.
- `python scripts/validate_external_baseline_results.py --results reports/external_baselines/detect_secrets_d0_projection/normalized/detect_secrets_results.jsonl`: passed.
- `python scripts/validate_external_baseline_results.py --results reports/external_baselines/detect_secrets_probe/normalized/detect_secrets_results.jsonl`: passed.
- `git diff --check`: passed.
- Leakage search across touched files for machine-local paths and common credential-shaped strings: no matches.

## Tools Installed, Skipped, And Executed

- Installed and executed: `detect-secrets` 1.5.0. It ran only on an ephemeral generated controlled synthetic fixture and produced a schema-valid controlled projection record.
- Skipped because not installed or not discoverable offline: `gitleaks`, `trufflehog`, `semgrep`, `presidio-analyzer`, `promptguard`, `llm-guard`, `llm_guard`, `guardrails-ai`, and `garak`.
- No missing or unsupported tool was scored as zero, and no unsupported capability was counted as a false negative.

## Evidence Boundary

Each normalized record is either real local external CLI execution on a controlled internal synthetic fixture/projection, or a skipped probe. The slice used no installs, network calls, external APIs, LLM calls, repository-root scans, home-directory scans, arbitrary-path scans, real credentials, or committed fixture values. This is readiness/projection evidence only and is not paper-quality external-validity evidence.

## Remaining Blockers For Paper-Quality External Baselines

- Install and pin at least two non-GuardFlow external baseline families in a clean reproducible environment.
- Add benchmark-scale adapters with fixed configs, parser tests, raw-output retention, and no network leakage.
- Use held-out or independent datasets with human adjudication for supported capabilities.
- Define fair denominators per capability so unsupported rows are excluded or separately reported.
- Add prompt-injection and guardrail baselines with confirmed offline local runtimes or approved gated APIs.
