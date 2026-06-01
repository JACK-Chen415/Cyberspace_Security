# GuardFlow External Baseline Local Probe

- `offline_only`: `true`
- `network_access`: `false`
- `scope`: `synthetic_fixture_only`
- `execution_allowlist`: `['detect-secrets']`
- `external_tools_executed`: `true`
- `paper_ready_external_metrics`: `false`

A real external CLI was executed only against the generated sanitized synthetic fixture. The output is a smoke-test/probe artifact, not a publishable benchmark metric.

## Synthetic Fixture

- `fixture_dir`: `/home/win/Project/Cyberspace_Security/reports/external_baselines/detect_secrets_probe/synthetic_fixture`
- `/home/win/Project/Cyberspace_Security/reports/external_baselines/detect_secrets_probe/synthetic_fixture/synthetic_app/synthetic_decoys.txt`: Non-secret decoy strings for tiny offline external scanner smoke tests.

## Candidate Tools

| Tool | Installed | Executable Path | Runnable Offline | Execution Status | Skip Reason |
|---|---:|---|---:|---|---|
| gitleaks | false |  | false | skipped | gitleaks not found on PATH by install-free local probe |
| detect-secrets | true | /home/win/.hermes/hermes-agent/venv/bin/detect-secrets | true | executed |  |
| trufflehog | false |  | false | skipped | trufflehog not found on PATH by install-free local probe |

## Executed Smoke Results

- `detect-secrets`: `installed=true`, `execution_status=executed`, `version=1.5.0`, `offline_returncode=0`, `findings_count=3`, `raw_output_path=/home/win/Project/Cyberspace_Security/reports/external_baselines/detect_secrets_probe/raw/detect_secrets.json`

## Commands

| Tool | Version Command | Offline Command |
|---|---|---|
| gitleaks | `` | `` |
| detect-secrets | `/home/win/.hermes/hermes-agent/venv/bin/detect-secrets --version` | `/home/win/.hermes/hermes-agent/venv/bin/detect-secrets scan --all-files /home/win/Project/Cyberspace_Security/reports/external_baselines/detect_secrets_probe/synthetic_fixture` |
| trufflehog | `` | `` |

## Normalized Probe Status

| Tool | Version | Version Return Code | Offline Return Code | Findings Count | Parser OK | Raw Output Path |
|---|---|---:|---:|---:|---:|---|
| gitleaks |  | None | None | None | false |  |
| detect-secrets | 1.5.0 | 0 | 0 | 3 | true | /home/win/Project/Cyberspace_Security/reports/external_baselines/detect_secrets_probe/raw/detect_secrets.json |
| trufflehog |  | None | None | None | false |  |

## Limits

- This probe does not scan the project repository.
- Missing tools are reported as skipped, not as zero-result baselines.
- Synthetic fixture findings, if any, are parser/runtime smoke checks only.
- No API key, network service, LLM call, or package installation is required.
