# GuardFlow External Baseline Environment Readiness Probe

- `generated_at`: `2026-06-01T09:38:36.431435Z`
- `candidate_count`: `6`
- `installed_count`: `1`
- `executed_count` (version checks only): `1`
- `external_tools_executed`: `false`
- `evidence_boundary`: Install-free environment and protocol readiness only; this snapshot records PATH/version discovery for candidate external baselines and does not report scores, comparisons, or benchmark evidence.

This report is readiness-only. It does not claim external-baseline scores, comparative performance, or benchmark evidence.

## Candidate Table

| Tool | Family | Command | Installed | Executable Path | Version | Runnable Offline | Execution Status | Skip Reason | External Tools Executed |
|---|---|---|---:|---|---|---:|---|---|---:|
| detect-secrets | local_secret_scanner | detect-secrets --version | true | detect-secrets | 1.5.0 | true | version_checked |  | false |
| gitleaks | local_secret_scanner | gitleaks version | false |  |  | true | skipped | not found on PATH by install-free local probe | false |
| semgrep | local_static_analysis | semgrep --version | false |  |  | true | skipped | not found on PATH by install-free local probe | false |
| trufflehog | local_secret_scanner | trufflehog --version | false |  |  | true | skipped | not found on PATH by install-free local probe | false |
| promptguard | optional_prompt_guardrail | promptguard --version | false |  |  | false | skipped | not found on PATH; no known local CLI/runtime is confirmed for this optional family | false |
| llm-guard | optional_prompt_guardrail | llm-guard --version | false |  |  | false | skipped | not found on PATH; no known local CLI/runtime is confirmed for this optional family | false |

## Notes

- Missing tools are reported as skipped, not as zero-result baselines.
- `executed_count` counts version-check commands only; no benchmark scan or comparison run is performed here.
- Executable paths are redacted to the binary name so the committed report does not expose local machine paths.
