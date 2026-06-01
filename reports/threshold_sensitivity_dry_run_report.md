# GuardFlow Threshold-Sensitivity Dry-Run Report

Generated at: 2026-06-01T05:18:59.078388+00:00

Status: dry-run scaffold only; no threshold sweep executed.

## Boundary

This report validates a threshold-sensitivity plan and inspects existing synthetic outputs only. It is not a threshold sweep, calibration curve, or paper-ready benchmark result.

- `real_threshold_sweep_executed`: `false`
- `calibration_curve_generated`: `false`
- `benchmark_metrics_regenerated`: `false`
- `detector_or_policy_mutated`: `false`
- `external_services_called`: `false`
- `real_llm_calls`: `false`
- `network_access`: `false`

## Validation

- Overall dry-run validation OK: `true`
- Config errors: `0`
- Artifact errors: `0`

## Existing Synthetic Outputs Inspected

- Dataset: `data/samples/eval_dataset.jsonl`
- Dataset lines: `350`
- Observed dataset SHA-256: `1cf9adeb7d3d29fa08131c007c61cb93fc8794d4a5e21441dd874e29c4f5bc58`
- Fixed hash gate satisfied: `false`
- Evaluation summary: `reports/evaluation_summary.json`
- Summary sample count: `350`
- Prototype-only flag: `true`
- Not production-generalizable flag: `true`
- Bootstrap CI report: `reports/bootstrap_confidence_intervals.csv`
- Bootstrap rows: `198`
- Full GuardFlow CI rows: `18`

## Candidate Grid Summary

- Policy threshold triplets: `4`
- Detector score candidate values: `{'sensitive_confidence_floor': 5, 'injection_confidence_floor': 5, 'tool_risk_floor': 4}`
- Severity weight candidate values: `{'sensitive_multiplier': 3, 'injection_multiplier': 3, 'tool_multiplier': 3}`
- Source exposure multipliers: `3`

## Current Runtime Defaults Observed Read-Only

- Policy source: `backend/app/services/policy.py`
- Policy version: `guardflow-policy-2026.05`
- Rule version: `guardflow-rules-2026.05`
- Action thresholds: `{'confirm': 25, 'mask': 55, 'block': 80}`

## Future Gates

- Pin and record the exact dataset SHA-256 before running any sweep.
- Enumerate the complete threshold grid in a committed config before execution.
- Run the sweep with an isolated evaluation profile that does not change runtime defaults.
- Regenerate evaluation reports from raw per-case outputs for every threshold point.
- Report bootstrap or other uncertainty intervals where the metric is meaningful.
- Discuss failure modes and false-positive costs at selected operating points.
- Keep real-LLM smoke/minieval artifacts separate from benchmark claims.
- State that the current 350-row synthetic benchmark remains prototype evidence only.
- Do not describe any plan-only, dry-run, or skipped artifact as completed threshold evidence.

## Evidence Boundary

This report is `synthetic-threshold-sensitivity-dry-run-scaffold` evidence only. It must not be cited as threshold-sweep, calibration, external-baseline, real-LLM, or deployment evidence.
