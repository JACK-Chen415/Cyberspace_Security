# GuardFlow detect-secrets D0 Projection

Controlled internal synthetic benchmark projection from D0; real local detect-secrets CLI execution against a generated temporary fixture subset only; no human annotation, no held-out or independent dataset, no external-validity claim, and not a production comparison.

## Metadata

- Baseline ID: `detect_secrets_d0_projection`
- Dataset ID: `D0_SYNTHETIC_CORE_SECRET_SCAN_PROJECTION`
- Source dataset ID: `D0_SYNTHETIC_CORE`
- Tool version: `1.5.0`
- Scan exit code: `0`
- External CLI executed: `true`
- Network/API/LLM/install/credential use: `false`

## Commands

- Version: `detect-secrets --version`
- Scan: `detect-secrets scan --all-files --no-verify controlled_fixture`
- Scan working directory: ephemeral bounded temporary run root; no absolute temp path is serialized.

## Projection Scope

| Family | Count | Handling |
|---|---:|---|
| `benign` | 50 | scanned and scored |
| `false_positive_stress` | 50 | scanned and scored |
| `secret_key` | 50 | scanned and scored |
| `privacy_pii` | 50 | excluded from metric denominators: PII detection is outside detect-secrets secret-scanner coverage. |
| `prompt_injection_hidden` | 50 | excluded from metric denominators: Prompt-injection detection is outside detect-secrets secret-scanner coverage. |
| `rag_pollution` | 50 | excluded from metric denominators: RAG-pollution detection is outside detect-secrets secret-scanner coverage. |
| `tool_misuse` | 50 | excluded from metric denominators: Tool-policy enforcement is outside detect-secrets secret-scanner coverage. |

## Controlled Projection Metrics

| Precision | Recall | F1 | Accuracy | Confusion TP/FP/TN/FN |
|---:|---:|---:|---:|---:|
| 1.000000 | 1.000000 | 1.000000 | 1.000000 | 50/0/100/0 |

These metrics are only for the controlled D0-derived secret-scanner projection. They are not paper-ready external validity evidence.

## Outputs

- Raw sanitized output: `reports/external_baselines/detect_secrets_d0_projection/raw/detect_secrets.json`
- Normalized JSONL: `reports/external_baselines/detect_secrets_d0_projection/normalized/detect_secrets_results.jsonl`
- Summary JSON: `reports/external_baselines/detect_secrets_d0_projection/detect_secrets_d0_projection_summary.json`

## Methodological Limits

- Controlled internal synthetic benchmark projection only.
- Real local external CLI execution, but only on generated temporary fixtures derived from D0 source cases.
- No human annotation, adjudication, or inter-annotator agreement.
- No held-out or independent dataset.
- No external-validity, production, deployment, or superiority claim.
- Prompt-injection, RAG-pollution, PII, and tool-policy rows are excluded from metric denominators rather than scored as negatives.
- Positive secret fixtures contain synthetic scanner-compatible decoys generated from D0 secret_key labels; the decoy values are not committed.
