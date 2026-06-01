# GuardFlow External Baseline Controlled Synthetic Projections

Each normalized record is either real local external CLI execution on a controlled internal synthetic fixture/projection, or a skipped probe. Missing tools and unsupported adapters are not scored as zero or false negatives.

## Boundary

- No installs, network calls, external APIs, LLM calls, repository-root scans, home-directory scans, arbitrary-path scans, or credential use.
- Executed tools run only on generated ephemeral controlled synthetic fixtures.
- Missing tools are skipped, never scored as zero.
- Unsupported adapters/capabilities are skipped or marked unsupported, never counted as false negatives.
- This is readiness/projection evidence only, not paper-quality external validity evidence.

## Summary

- `generated_at`: `2026-06-01T09:38:36Z`
- `candidate_count`: `10`
- `installed_count`: `1`
- `projection_executed_count`: `1`
- `external_tools_executed`: `true`
- `normalized_record_count`: `10`

## Tool Status

| Tool | Family | Installed | Version | Execution Status | Skip Reason | External Tools Executed | Raw Output |
|---|---|---:|---|---|---|---:|---|
| detect-secrets | secret_scanner | true | 1.5.0 | predicted |  | true | reports/external_baselines/controlled_synthetic_projections/raw/detect_secrets.json |
| gitleaks | secret_scanner | false |  | skipped | gitleaks not found on PATH by install-free local probe | false |  |
| trufflehog | secret_scanner | false |  | skipped | trufflehog not found on PATH by install-free local probe | false |  |
| semgrep | prompt_injection_detector | false |  | skipped | semgrep not found on PATH by install-free local probe | false |  |
| presidio-analyzer | pii_detector | false |  | skipped | presidio_analyzer package not found by install-free Python package probe | false |  |
| promptguard | prompt_injection_detector | false |  | skipped | promptguard CLI not found on PATH by install-free local probe | false |  |
| llm-guard | runtime_guardrail | false |  | skipped | llm-guard CLI not found on PATH by install-free local probe | false |  |
| llm_guard | runtime_guardrail | false |  | skipped | llm_guard package not found by install-free Python package probe | false |  |
| guardrails-ai | runtime_guardrail | false |  | skipped | guardrails package not found by install-free Python package probe | false |  |
| garak | prompt_injection_detector | false |  | skipped | garak CLI not found on PATH by install-free local probe | false |  |

## Outputs

- Environment probe JSON: `reports/external_baselines/controlled_synthetic_projections/controlled_synthetic_environment_probe.json`
- Normalized JSONL: `reports/external_baselines/controlled_synthetic_projections/normalized/controlled_synthetic_projection_results.jsonl`
- Summary JSON: `reports/external_baselines/controlled_synthetic_projections/controlled_synthetic_projection_summary.json`
- Raw output directory: `reports/external_baselines/controlled_synthetic_projections/raw`

## Next Steps

- Install and pin at least two non-GuardFlow external baseline families in a clean reproducible environment.
- Add benchmark-scale adapters with fixed configs, parser tests, raw-output retention, and no network leakage.
- Use held-out or independent datasets with human adjudication for supported capabilities.
- Define fair denominators per capability so unsupported rows are excluded or separately reported.
- Add prompt-injection and guardrail baselines with confirmed offline local runtimes or approved gated APIs.
