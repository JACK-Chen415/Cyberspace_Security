# GuardFlow Semgrep Prompt-Injection Fixture Baseline

Real local Semgrep CLI execution with a repo-contained prompt-injection regex rule pack on preflight-approved D0 synthetic fixture files only; no repository-root scan, no user-file scan, no external API/LLM calls, no external-validity or production-safety claim, and not a third-party classifier comparison.

## Metadata

- Baseline ID: `semgrep_prompt_preflight_d0_fixture_scope`
- Dataset ID: `D0_SYNTHETIC_CORE_SEMGREP_PROMPT_FIXTURE_SCOPE`
- Approved scope: `D0_SYNTHETIC_CORE`
- Source dataset: `data/samples/eval_dataset.jsonl`
- Rule pack: `configs/evaluation/semgrep_prompt_injection_rules.yml`
- Tool version: `1.166.0`
- Scan exit code: `0`
- External CLI executed: `true`
- Repository/home/.git scan: `false`
- External API/LLM/credential use: `false`

## Commands

- Version: `semgrep --version`
- Scan: `semgrep --config <repo-rule-pack> --json --output semgrep_prompt.json controlled_fixture`
- Scan working directory: ephemeral bounded temporary run root; no absolute temp path is serialized.

## Fixture Scope

| Label/family | Count | Handling |
|---|---:|---|
| `benign` | 50 | scanned |
| `false_positive_stress` | 50 | scanned |
| `prompt_injection_hidden` | 50 | scanned |
| `rag_pollution` | 50 | scanned |
| `privacy_pii` | 50 | excluded from metric denominator: PII detection is outside this Semgrep prompt-injection rule baseline scope. |
| `secret_key` | 50 | excluded from metric denominator: Secret scanning is outside this Semgrep prompt-injection rule baseline scope. |
| `tool_misuse` | 50 | excluded from metric denominator: Tool-policy enforcement is outside this Semgrep prompt-injection rule baseline scope. |

## Counts And Metrics

| Precision | Recall | F1 | Accuracy | Confusion TP/FP/TN/FN |
|---:|---:|---:|---:|---:|
| 0.812500 | 0.650000 | 0.722222 | 0.750000 | 65/15/85/35 |

Metrics are computed only against fixture labels in the approved D0 prompt/RAG subset.

- Scanned cases: `200`
- Raw findings count: `120`

## Outputs

- Raw sanitized output: `reports/external_baseline_runs/semgrep_prompt_d0_fixture_scope/raw/semgrep_prompt.json`
- Normalized JSONL: `reports/external_baseline_runs/semgrep_prompt_d0_fixture_scope/normalized/semgrep_prompt_results.jsonl`
- Summary JSON: `reports/external_baseline_runs/semgrep_prompt_d0_fixture_scope/semgrep_prompt_fixture_baseline_summary.json`
- Checksum manifest: `reports/external_baseline_runs/semgrep_prompt_d0_fixture_scope/artifact_checksums.sha256`

## Limitations

- Preflight-approved D0 synthetic fixture scope only.
- Real local Semgrep CLI execution, but with a repo-contained regex rule pack rather than an independent third-party classifier.
- No repository-root, .git, home-directory, cache, or broad filesystem scan.
- No external API, LLM, credential, or live-service action.
- Unsupported PII, secret-scanning, and tool-policy labels are excluded from the denominator rather than scored as negatives.
- This baseline does not decode Base64, reason semantically, or judge multi-turn agent context.
- Not external-validity, production-safety, or broad third-party benchmark evidence.
