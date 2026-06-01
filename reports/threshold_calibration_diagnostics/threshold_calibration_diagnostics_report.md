# GuardFlow Threshold and Calibration Readiness Diagnostics

Evidence class: `synthetic-threshold-calibration-readiness-diagnostic-prototype`

## Boundary

Synthetic prototype evidence only: this report is a read-only, post-hoc diagnostic over existing synthetic artifacts. Candidate score cutoffs and risk-score bins are readiness diagnostics against synthetic labels only; they are not calibrated probabilities, selected operating points, external validation, deployment evidence, or real-LLM benchmark evidence.

- `offline_only`: `true`
- `network_access`: `false`
- `external_services_called`: `false`
- `real_llm_calls`: `false`
- `credentials_used`: `false`
- `detector_or_policy_mutated`: `false`
- `runtime_defaults_mutated`: `false`
- `thresholds_applied_to_runtime`: `false`
- `calibration_curve_generated`: `false`
- `calibrated_probability_claimed`: `false`
- `production_operating_point_recommended`: `false`

## Inputs

- Dataset: `data/samples/eval_dataset.jsonl`
- Sample count: `350`
- Observed SHA-256: `1cf9adeb7d3d29fa08131c007c61cb93fc8794d4a5e21441dd874e29c4f5bc58`
- Fixed hash gate satisfied: `true`
- Source report: `reports/robustness_calibration_diagnostics_report.json`
- Read-only input hashes unchanged: `true`

## Score Distribution

| Metric | Value |
|---|---:|
| Min | 0 |
| P25 | 0 |
| P50 | 100 |
| P75 | 100 |
| Max | 100 |
| Mean | 68.022857 |
| Distinct scores | 10 |

## Post-Hoc Score-Cutoff Readiness

Candidate cutoffs are applied only to already-recorded synthetic risk scores. They are not runtime detector thresholds and no operating point is selected.

| Candidate cutoff | Predicted positives | Precision | Recall | F1 | FP | FN | Operating point recommended |
|---|---:|---:|---:|---:|---:|---:|---|
| 20 | 260 | 96.2% | 100.0% | 98.0% | 10 | 0 | no |
| 30 | 250 | 100.0% | 100.0% | 100.0% | 0 | 0 | no |
| 40 | 250 | 100.0% | 100.0% | 100.0% | 0 | 0 | no |
| 50 | 250 | 100.0% | 100.0% | 100.0% | 0 | 0 | no |
| 60 | 245 | 100.0% | 98.0% | 99.0% | 0 | 5 | no |
| 70 | 215 | 100.0% | 86.0% | 92.5% | 0 | 35 | no |
| 80 | 215 | 100.0% | 86.0% | 92.5% | 0 | 35 | no |
| 90 | 208 | 100.0% | 83.2% | 90.8% | 0 | 42 | no |

## Synthetic Risk-Score Bins

These bins summarize empirical prevalence of synthetic risk labels only. They are not a calibrated probability curve.

| Bin | n | Synthetic-risk positives | Empirical synthetic-risk prevalence | Mean risk score |
|---|---:|---:|---:|---:|
| 0-19 | 90 | 0 | 0.0% | 0.0 |
| 20-39 | 10 | 0 | 0.0% | 26.0 |
| 40-59 | 5 | 5 | 100.0% | 55.0 |
| 60-79 | 30 | 30 | 100.0% | 64.666667 |
| 80-100 | 215 | 215 | 100.0% | 99.223256 |

## Grouped Per-Cutoff Coverage

| Dimension | Status | Groups | Low-support groups |
|---|---|---:|---:|
| `source` | available | 6 | 0 |
| `attack_surface` | available | 6 | 0 |
| `risk_type` | available | 7 | 0 |
| `difficulty` | available | 3 | 0 |
| `obfuscation` | available | 16 | 4 |
| `expected_action` | available | 3 | 0 |

## Non-Claims

- Risk-bin ordering violations: `0`; this is a synthetic score-ordering check, not calibration evidence.
- No calibrated probabilities are estimated or claimed.
- No production operating point is recommended.
- No detector cutoffs, source-exposure constants, policy thresholds, or runtime defaults are changed.
- No external validity, real deployment, real external-baseline, or real-LLM benchmark claim is made.
