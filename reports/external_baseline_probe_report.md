# GuardFlow External Baseline Local Probe

- `offline_only`: `true`
- `network_access`: `false`
- `scope`: `synthetic_fixture_only`
- `external_tools_executed`: `false`
- `paper_ready_external_metrics`: `false`

No external baseline result exists yet because no supported local CLI was available for execution. The command/version probe is reproducible and install-free.

## Candidate Tools

| Tool | Installed | Executable Path | Runnable Offline | Execution Status | Skip Reason |
|---|---:|---|---:|---|---|
| gitleaks | false |  | false | skipped | gitleaks not found on PATH by install-free local probe |
| detect-secrets | false |  | false | skipped | detect-secrets not found on PATH by install-free local probe |
| trufflehog | false |  | false | skipped | trufflehog not found on PATH by install-free local probe |

## Normalized Probe Status

| Tool | Version Return Code | Offline Return Code | Findings Count | Parser OK | Raw Output Path |
|---|---:|---:|---:|---:|---|
| gitleaks | None | None | None | false |  |
| detect-secrets | None | None | None | false |  |
| trufflehog | None | None | None | false |  |

## Limits

- This probe does not scan the project repository.
- Missing tools are reported as skipped, not as zero-result baselines.
- Synthetic fixture findings, if any, are parser/runtime smoke checks only.
- No API key, network service, LLM call, or package installation is required.
