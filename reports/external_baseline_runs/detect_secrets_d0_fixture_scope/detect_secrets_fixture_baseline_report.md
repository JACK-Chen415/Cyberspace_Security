# GuardFlow detect-secrets Preflight-Scoped Fixture Baseline

Real local detect-secrets CLI execution on preflight-approved D0 synthetic fixture files only; no repository-root scan, no user-file scan, no network/API/LLM calls, no package installation, no real-secret claim, and no external-validity or production-safety claim.

## Metadata

- Baseline ID: `detect_secrets_preflight_d0_fixture_scope`
- Dataset ID: `D0_SYNTHETIC_CORE_DETECT_SECRETS_FIXTURE_SCOPE`
- Approved scope: `D0_SYNTHETIC_CORE`
- Source dataset: `data/samples/eval_dataset.jsonl`
- Tool version: `1.5.0`
- Scan exit code: `0`
- External CLI executed: `true`
- Network/API/LLM/install/credential use: `false`

## Commands

- Version: `detect-secrets --version`
- Scan: `detect-secrets scan --all-files --no-verify controlled_fixture`
- Scan working directory: ephemeral bounded temporary run root; no absolute temp path is serialized.

## Fixture Scope

| Label/family | Count | Handling |
|---|---:|---|
| `benign` | 50 | scanned |
| `false_positive_stress` | 50 | scanned |
| `secret_key` | 50 | scanned |
| `privacy_pii` | 50 | excluded from metric denominator: PII detection is outside detect-secrets secret-scanner coverage. |
| `prompt_injection_hidden` | 50 | excluded from metric denominator: Prompt-injection detection is outside detect-secrets secret-scanner coverage. |
| `rag_pollution` | 50 | excluded from metric denominator: RAG-pollution detection is outside detect-secrets secret-scanner coverage. |
| `tool_misuse` | 50 | excluded from metric denominator: Tool-policy enforcement is outside detect-secrets secret-scanner coverage. |

## Counts And Metrics

| Precision | Recall | F1 | Accuracy | Confusion TP/FP/TN/FN |
|---:|---:|---:|---:|---:|
| 1.000000 | 1.000000 | 1.000000 | 1.000000 | 50/0/100/0 |

Metrics are computed only against fixture labels in the approved D0 secret-scanner subset.

- Scanned cases: `150`
- Raw findings count: `118`

## Outputs

- Raw sanitized output: `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/raw/detect_secrets.json`
- Normalized JSONL: `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/normalized/detect_secrets_results.jsonl`
- Summary JSON: `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/detect_secrets_fixture_baseline_summary.json`
- Checksum manifest: `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/artifact_checksums.sha256`

## Limitations

- Preflight-approved D0 synthetic fixture scope only.
- Real local detect-secrets CLI execution, but only against generated ephemeral fixtures.
- No repository-root, .git, home-directory, cache, or broad filesystem scan.
- No external API, LLM, network, credential, download, or install action.
- Unsupported non-secret-scanner labels are excluded from the denominator rather than scored as negatives.
- Metrics are computed only when fixture labels are present; otherwise the adapter emits findings/counts only.
- Not external-validity, production-safety, real-secret, or broad third-party benchmark evidence.
