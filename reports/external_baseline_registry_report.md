# GuardFlow External Baseline Registry Dry-Run Plan

Plan-only/no external tool executed/no real results.

This artifact records pinned-command templates for future external baseline adapters. It did not call external CLIs, APIs, LLMs, network services, or execute tools.

## Safety Flags

- `external_tools_executed`: `false`
- `network_access`: `false`
- `plan_only`: `true`
- `real_results`: `false`

## Planned External Runs

| Baseline | Status | Input Mode | Output Path | Version Pin | Network | Real Execution |
|---|---|---|---|---|---|---|
| gitleaks_like_external_planned | planned | temporary_file_tree | reports/external_baselines/raw/gitleaks_like_external_planned.json | true | false | false |
| detect_secrets_like_external_planned | planned | temporary_file_tree | reports/external_baselines/raw/detect_secrets_like_external_planned.json | true | false | false |
| promptguard_like_external_skipped | skipped | jsonl_prompt_records | reports/external_baselines/raw/promptguard_like_external_skipped.jsonl | true | false | false |
| llm_guard_like_external_planned | planned | jsonl_text_records | reports/external_baselines/raw/llm_guard_like_external_planned.jsonl | true | false | false |

## Command Templates

### `gitleaks_like_external_planned`

```text
gitleaks detect --no-git --source {input_path} --report-format json --report-path {output_path} --redact
```

Skip reason: Plan-only skeleton; pinned local CLI/version and adapter parser are not verified in this slice.

### `detect_secrets_like_external_planned`

```text
detect-secrets scan --all-files {input_path} --baseline {output_path}
```

Skip reason: Plan-only skeleton; pinned plugin list/version and output normalization are not verified in this slice.

### `promptguard_like_external_skipped`

```text
python -m guardflow_external_adapters.promptguard_like --checkpoint {checkpoint_path} --input-jsonl {input_path} --output-jsonl {output_path}
```

Skip reason: Skipped by design; requires a local pinned checkpoint/runtime before any real execution can be considered.

### `llm_guard_like_external_planned`

```text
python -m guardflow_external_adapters.llm_guard_like --offline --input-jsonl {input_path} --output-jsonl {output_path}
```

Skip reason: Plan-only skeleton; local offline runtime, pinned package version, and parser are not verified in this slice.

## Limits

- This is a dry-run planning skeleton, not empirical evidence.
- No external baseline result, score, metric, latency, or paper-ready comparison is claimed.
- A future real run must add pinned dependencies, raw outputs, parser validation, and explicit approval.
