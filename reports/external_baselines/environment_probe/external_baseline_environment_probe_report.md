# GuardFlow External Baseline Environment Readiness Probe

- `generated_at`: `2026-06-01T14:22:56.559066Z`
- `candidate_count`: `5`
- `installed_count`: `1`
- `executed_count` (version checks only): `1`
- `readiness_only_count`: `1`
- `skipped_missing_tool_count`: `4`
- `score_policy`: `null_for_all_candidates`
- `external_tools_executed`: `false`
- `no_installs`: `true`
- `no_network`: `true`
- `repository_scan_executed`: `false`
- `dataset_scan_executed`: `false`
- `benchmark_comparison_executed`: `false`
- `evidence_boundary`: Install-free environment readiness probe only; no external baseline metric, no benchmark comparison, no repository scan, no dataset scan.

This report is readiness-only. It does not claim external-baseline scores, comparative performance, benchmark evidence, or any scan of repository, user, dataset, or secret-bearing files.
The score policy is null for every candidate so missing tools cannot collapse into a zero-score baseline.

## Candidate Table

| Tool | Family | Command | Installed | Executable Path | State | Status | Score | Version | Version Probe Executed | Skip Reason | External Tools Executed |
|---|---|---|---:|---|---|---|---|---|---:|---|---:|
| detect-secrets | local_secret_scanner | detect-secrets --version | true | detect-secrets | readiness_only | version_checked | null | 1.5.0 | true |  | false |
| gitleaks | local_secret_scanner | gitleaks version | false |  | skipped_missing_tool | skipped_missing_tool | null |  | false | not found on PATH by install-free local probe | false |
| trufflehog | local_secret_scanner | trufflehog --version | false |  | skipped_missing_tool | skipped_missing_tool | null |  | false | not found on PATH by install-free local probe | false |
| semgrep | local_static_analysis | semgrep --version | false |  | skipped_missing_tool | skipped_missing_tool | null |  | false | not found on PATH by install-free local probe | false |
| ggshield | local_secret_scanner | ggshield --version | false |  | skipped_missing_tool | skipped_missing_tool | null |  | false | not found on PATH by install-free local probe | false |

## Notes

- Missing tools are reported as skipped, not as zero-result baselines.
- Readiness-only rows and skipped-missing-tool rows always carry a null score.
- `executed_count` counts version-check commands only; no benchmark scan or comparison run is performed here.
- Executable paths are redacted to the binary name so the committed report does not expose local machine paths.
- Version output and error text are sanitized for local user paths before being written.
