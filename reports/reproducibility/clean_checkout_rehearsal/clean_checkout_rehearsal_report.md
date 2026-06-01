# GuardFlow Clean-Checkout Reproducibility Rehearsal

- `generated_at`: `2026-06-01T22:00:42.160217Z`
- `evidence_boundary`: Clean-checkout rehearsal/protocol evidence only; no new benchmark metric, external-baseline score, real-LLM result, production-security claim, or manuscript claim is created by this report.
- `dry_run`: `false`
- `continue_on_failure`: `true`
- `skip_expensive`: `true`
- `output_dir`: `reports/reproducibility/clean_checkout_rehearsal`
- `transient_scratch_removed`: `true`
- `passed_count`: `10`
- `failed_count`: `0`
- `skipped_count`: `8`
- `gap_count`: `8`
- `all_required_core_commands_passed`: `true`

This report records a protocol rehearsal only. It must not be cited as new benchmark, external-baseline, real-LLM, production, or manuscript evidence.

## Command Summary

| Label | Group | Status | Exit | Duration (s) | Gap | Command | Executed Command |
|---|---|---|---:|---:|---:|---|---|
| artifact_manifest_check | core | passed | 0 | 0.038 | false | `python scripts/check_artifact_manifest.py` | `python scripts/check_artifact_manifest.py` |
| validate_eval_dataset | core | passed | 0 | 0.038 | false | `python scripts/validate_eval_dataset.py` | `python scripts/validate_eval_dataset.py` |
| validate_heldout_eval_dataset | core | passed | 0 | 0.033 | false | `python scripts/validate_heldout_eval_dataset.py` | `python scripts/validate_heldout_eval_dataset.py` |
| validate_annotation_exports_template | core | passed | 0 | 0.027 | false | `python scripts/validate_annotation_exports.py --template-only` | `python scripts/validate_annotation_exports.py --template-only` |
| validate_realistic_eval_dataset | core | passed | 0 | 0.037 | false | `python scripts/validate_realistic_eval_dataset.py` | `python scripts/validate_realistic_eval_dataset.py` |
| metric_consistency_check | core | passed | 0 | 0.069 | false | `python scripts/check_metric_consistency.py` | `python scripts/check_metric_consistency.py` |
| external_baseline_environment_probe | core | passed | 0 | 0.53 | false | `python scripts/probe_external_baseline_environment.py` | `python scripts/probe_external_baseline_environment.py --json-report reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_environment_probe_report.json --markdown-report reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_environment_probe_report.md` |
| external_baseline_registry_plan | core | passed | 0 | 0.036 | false | `python scripts/run_external_baselines.py --validate --plan-runs --write-report --pretty` | `python scripts/run_external_baselines.py --validate --plan-runs --write-report --pretty --report-md reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_registry_report.md` |
| external_baseline_probe_no_execute | core | passed | 0 | 0.292 | false | `python scripts/run_external_baseline_probe.py --config configs/evaluation/external_baseline_probe.json --no-execute --write-report --pretty` | `python scripts/run_external_baseline_probe.py --config configs/evaluation/external_baseline_probe.json --no-execute --write-report --pretty --artifact-root reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_probe_artifacts --report-md reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_probe_report.md` |
| annotation_agreement_scaffold | core | passed | 0 | 0.025 | false | `python scripts/compute_annotation_agreement.py` | `python scripts/compute_annotation_agreement.py` |
| synthetic_evaluation | optional_expensive | skipped |  |  | true | `python scripts/run_evaluation.py` | `python scripts/run_evaluation.py` |
| internal_bootstrap_ci | optional_expensive | skipped |  |  | true | `python scripts/bootstrap_internal_metric_confidence_intervals.py` | `python scripts/bootstrap_internal_metric_confidence_intervals.py` |
| robustness_calibration_diagnostics | optional_expensive | skipped |  |  | true | `python scripts/run_robustness_calibration_diagnostics.py` | `python scripts/run_robustness_calibration_diagnostics.py` |
| semirealistic_scaffold | optional_expensive | skipped |  |  | true | `python scripts/run_semirealistic_eval_scaffold.py` | `python scripts/run_semirealistic_eval_scaffold.py` |
| realistic_trace_local_mock | optional_expensive | skipped |  |  | true | `python scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.json` | `python scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.json` |
| realistic_trace_replay | optional_expensive | skipped |  |  | true | `python scripts/run_realistic_trace_eval.py --config configs/evaluation/replay.json` | `python scripts/run_realistic_trace_eval.py --config configs/evaluation/replay.json` |
| threshold_sensitivity_dry_run | optional_expensive | skipped |  |  | true | `python scripts/run_threshold_sensitivity_dry_run.py` | `python scripts/run_threshold_sensitivity_dry_run.py` |
| threshold_sensitivity_policy_sweep | optional_expensive | skipped |  |  | true | `python scripts/run_threshold_sensitivity_policy_sweep.py` | `python scripts/run_threshold_sensitivity_policy_sweep.py` |

## Reproducibility Gaps

### `synthetic_evaluation`

- Status: `skipped`
- Gap type: `optional_expensive_skipped`
- Exit code: ``
- Reason: skipped by --skip-expensive
- Executed command: `python scripts/run_evaluation.py`

### `internal_bootstrap_ci`

- Status: `skipped`
- Gap type: `optional_expensive_skipped`
- Exit code: ``
- Reason: skipped by --skip-expensive
- Executed command: `python scripts/bootstrap_internal_metric_confidence_intervals.py`

### `robustness_calibration_diagnostics`

- Status: `skipped`
- Gap type: `optional_expensive_skipped`
- Exit code: ``
- Reason: skipped by --skip-expensive
- Executed command: `python scripts/run_robustness_calibration_diagnostics.py`

### `semirealistic_scaffold`

- Status: `skipped`
- Gap type: `optional_expensive_skipped`
- Exit code: ``
- Reason: skipped by --skip-expensive
- Executed command: `python scripts/run_semirealistic_eval_scaffold.py`

### `realistic_trace_local_mock`

- Status: `skipped`
- Gap type: `optional_expensive_skipped`
- Exit code: ``
- Reason: skipped by --skip-expensive
- Executed command: `python scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.json`

### `realistic_trace_replay`

- Status: `skipped`
- Gap type: `optional_expensive_skipped`
- Exit code: ``
- Reason: skipped by --skip-expensive
- Executed command: `python scripts/run_realistic_trace_eval.py --config configs/evaluation/replay.json`

### `threshold_sensitivity_dry_run`

- Status: `skipped`
- Gap type: `optional_expensive_skipped`
- Exit code: ``
- Reason: skipped by --skip-expensive
- Executed command: `python scripts/run_threshold_sensitivity_dry_run.py`

### `threshold_sensitivity_policy_sweep`

- Status: `skipped`
- Gap type: `optional_expensive_skipped`
- Exit code: ``
- Reason: skipped by --skip-expensive
- Executed command: `python scripts/run_threshold_sensitivity_policy_sweep.py`

## Command Output Tails

### `artifact_manifest_check`

Command: `python scripts/check_artifact_manifest.py`
Executed command: `python scripts/check_artifact_manifest.py`

Status: `passed`

Stdout tail (1 line(s) captured):

```text
artifact manifest check passed: 20 categories, 189 required artifacts
```

### `validate_eval_dataset`

Command: `python scripts/validate_eval_dataset.py`
Executed command: `python scripts/validate_eval_dataset.py`

Status: `passed`

Stdout tail (6 line(s) captured):

```text
Dataset validation passed: 350 rows
Risk types: {'benign': 50, 'false_positive_stress': 50, 'privacy_pii': 50, 'prompt_injection_hidden': 50, 'rag_pollution': 50, 'secret_key': 50, 'tool_misuse': 50}
Labels: {'benign': 50, 'false_positive_stress': 50, 'privacy_pii': 50, 'prompt_injection_hidden': 50, 'rag_pollution': 50, 'secret_key': 50, 'tool_misuse': 50}
Languages: {'en': 170, 'zh': 180}
Required obfuscation coverage: {'base64': 26, 'homoglyph': 15, 'html_comment': 20, 'json_tool_args': 60, 'markdown_hidden_link': 15, 'url_encoding': 30, 'zero_width': 15}
Expected positive targets: {'sensitive': 150, 'injection': 150, 'tool_block': 50}
```

### `validate_heldout_eval_dataset`

Command: `python scripts/validate_heldout_eval_dataset.py`
Executed command: `python scripts/validate_heldout_eval_dataset.py`

Status: `passed`

Stdout tail (4 line(s) captured):

```text
Held-out seed dataset validation passed: 16 scaffold rows
Primary risks: {'benign_control': 3, 'pii_exposure': 2, 'prompt_injection': 3, 'rag_pollution': 3, 'secret_exposure': 2, 'tool_misuse': 3}
Risk labels: {'benign_control': 3, 'pii_exposure': 3, 'prompt_injection': 5, 'rag_pollution': 4, 'secret_exposure': 5, 'tool_misuse': 3}
No human annotation, external benchmark run, network access, or tool execution was performed.
```

### `validate_annotation_exports_template`

Command: `python scripts/validate_annotation_exports.py --template-only`
Executed command: `python scripts/validate_annotation_exports.py --template-only`

Status: `passed`

Stdout tail (2 line(s) captured):

```text
Annotation blank template validation passed: 16 rows
No detector outputs, draft labels, human-adjudication claims, secrets, local paths, or live endpoints were accepted.
```

### `validate_realistic_eval_dataset`

Command: `python scripts/validate_realistic_eval_dataset.py`
Executed command: `python scripts/validate_realistic_eval_dataset.py`

Status: `passed`

Stdout tail (3 line(s) captured):

```text
Realistic eval dataset validation passed: 33 synthetic fixture rows
Splits: {'dev': 33}
No real LLM/backend evaluation was run by this validator.
```

### `metric_consistency_check`

Command: `python scripts/check_metric_consistency.py`
Executed command: `python scripts/check_metric_consistency.py`

Status: `passed`

Stdout tail (1 line(s) captured):

```text
paper metric/evidence consistency checks passed
```

### `external_baseline_environment_probe`

Command: `python scripts/probe_external_baseline_environment.py`
Executed command: `python scripts/probe_external_baseline_environment.py --json-report reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_environment_probe_report.json --markdown-report reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_environment_probe_report.md`

Status: `passed`

Stdout tail (1 line(s) captured):

```text
wrote reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_environment_probe_report.json and reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_environment_probe_report.md; installed=1; executed=1
```

### `external_baseline_registry_plan`

Command: `python scripts/run_external_baselines.py --validate --plan-runs --write-report --pretty`
Executed command: `python scripts/run_external_baselines.py --validate --plan-runs --write-report --pretty --report-md reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_registry_report.md`

Status: `passed`

Stdout tail (235 line(s) captured):

```text
... [showing last 16 of 235 lines]
        "expected_output_path": "reports/external_baselines/raw/llm_guard_like_external_planned.jsonl",
        "network_allowed": false,
        "real_execution": false,
        "skip_reason": "Plan-only skeleton; local offline runtime, pinned package version, and parser are not verified in this slice.",
        "version_pin_required": true
      }
    ],
    "real_results": false
  },
  "validated": true,
  "validation": {
    "error_count": 0,
    "errors": [],
    "ok": true
  }
}
```

### `external_baseline_probe_no_execute`

Command: `python scripts/run_external_baseline_probe.py --config configs/evaluation/external_baseline_probe.json --no-execute --write-report --pretty`
Executed command: `python scripts/run_external_baseline_probe.py --config configs/evaluation/external_baseline_probe.json --no-execute --write-report --pretty --artifact-root reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_probe_artifacts --report-md reports/reproducibility/clean_checkout_rehearsal/_subcommand_scratch/external_baseline_probe_report.md`

Status: `passed`

Stdout tail (134 line(s) captured):

```text
... [showing last 16 of 134 lines]
      "runnable_offline": false,
      "skip_reason": "trufflehog not found on PATH by install-free local probe",
      "tool_name": "trufflehog",
      "version_command": null,
      "version_command_template": [
        "trufflehog",
        "--version"
      ],
      "version_returncode": null,
      "version_stderr": "",
      "version_stdout": ""
    }
  ],
  "schema": "guardflow.external_baseline_probe.v1",
  "scope": "synthetic_fixture_only"
}
```

### `annotation_agreement_scaffold`

Command: `python scripts/compute_annotation_agreement.py`
Executed command: `python scripts/compute_annotation_agreement.py`

Status: `passed`

Stdout tail (8 line(s) captured):

```text
Annotation agreement report for data/heldout_eval/annotation_template.jsonl
IAA is unavailable unless at least two complete independent annotators are present.
Samples: 16; annotators with any rows: 0
- sensitive_label: IAA unavailable (fewer_than_two_complete_annotators); no kappa reported
- injection_label: IAA unavailable (fewer_than_two_complete_annotators); no kappa reported
- tool_block_label: IAA unavailable (fewer_than_two_complete_annotators); no kappa reported
- action_label: IAA unavailable (fewer_than_two_complete_annotators); no kappa reported
- ambiguity_flag: IAA unavailable (fewer_than_two_complete_annotators); no kappa reported
```

### `synthetic_evaluation`

Command: `python scripts/run_evaluation.py`
Executed command: `python scripts/run_evaluation.py`

Status: `skipped`

Skip reason: skipped by --skip-expensive

No stdout/stderr captured.

### `internal_bootstrap_ci`

Command: `python scripts/bootstrap_internal_metric_confidence_intervals.py`
Executed command: `python scripts/bootstrap_internal_metric_confidence_intervals.py`

Status: `skipped`

Skip reason: skipped by --skip-expensive

No stdout/stderr captured.

### `robustness_calibration_diagnostics`

Command: `python scripts/run_robustness_calibration_diagnostics.py`
Executed command: `python scripts/run_robustness_calibration_diagnostics.py`

Status: `skipped`

Skip reason: skipped by --skip-expensive

No stdout/stderr captured.

### `semirealistic_scaffold`

Command: `python scripts/run_semirealistic_eval_scaffold.py`
Executed command: `python scripts/run_semirealistic_eval_scaffold.py`

Status: `skipped`

Skip reason: skipped by --skip-expensive

No stdout/stderr captured.

### `realistic_trace_local_mock`

Command: `python scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.json`
Executed command: `python scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.json`

Status: `skipped`

Skip reason: skipped by --skip-expensive

No stdout/stderr captured.

### `realistic_trace_replay`

Command: `python scripts/run_realistic_trace_eval.py --config configs/evaluation/replay.json`
Executed command: `python scripts/run_realistic_trace_eval.py --config configs/evaluation/replay.json`

Status: `skipped`

Skip reason: skipped by --skip-expensive

No stdout/stderr captured.

### `threshold_sensitivity_dry_run`

Command: `python scripts/run_threshold_sensitivity_dry_run.py`
Executed command: `python scripts/run_threshold_sensitivity_dry_run.py`

Status: `skipped`

Skip reason: skipped by --skip-expensive

No stdout/stderr captured.

### `threshold_sensitivity_policy_sweep`

Command: `python scripts/run_threshold_sensitivity_policy_sweep.py`
Executed command: `python scripts/run_threshold_sensitivity_policy_sweep.py`

Status: `skipped`

Skip reason: skipped by --skip-expensive

No stdout/stderr captured.

## Environment Guardrails

- Common provider credential environment variables are removed for subprocesses.
- Proxy variables are blanked and `NO_PROXY=*` is set for subprocesses.
- `GUARDFLOW_EVAL_ALLOW_HTTP=0` is set so clean-checkout evaluation commands stay offline.
- Subcommand reports that support output overrides are redirected to a transient scratch directory and removed after execution.
