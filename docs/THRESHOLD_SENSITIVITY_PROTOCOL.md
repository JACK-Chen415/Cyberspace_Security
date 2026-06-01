# GuardFlow Threshold-Sensitivity Protocol

Date: 2026-06-01

Status: dry-run scaffold plus first bounded synthetic policy-action-threshold triplet sweep.

## Purpose

This protocol defines the evidence path for threshold-sensitivity analysis without changing detector behavior or runtime defaults. The original artifact class is `synthetic-threshold-sensitivity-plan` or, after running the checker, `synthetic-threshold-sensitivity-dry-run-scaffold`. The first completed sweep artifact class is `synthetic-threshold-sensitivity-policy-triplet-sweep-prototype`.

The scaffold is allowed to validate the plan, inspect existing synthetic evaluation outputs, and write a dry-run report. The bounded sweep is allowed to vary only policy action threshold triplets through an isolated local policy profile. Neither path may call external services, run LLMs, mutate runtime policy defaults, or turn prior smoke/minieval artifacts into benchmark evidence.

## Candidate Sensitivity Dimensions

The example plan in `configs/evaluation/threshold_sensitivity.example.json` enumerates the dimensions that a later isolated sweep should cover:

| Dimension | Future sweep intent | Current scaffold status |
|---|---|---|
| Policy action thresholds | Vary `confirm`, `mask`, and `block` risk-score boundaries while preserving `0 <= confirm <= mask <= block <= 100`. | First bounded four-triplet sweep implemented for synthetic prototype evidence. |
| Detector score cutoffs | Vary sensitive and injection confidence floors if future detector outputs expose calibrated scores. | Configured as candidate score floors only; unsupported scores must be reported as unavailable. |
| Tool risk cutoff | Vary the tool-risk floor for blocking or escalation in an isolated evaluation profile. | Configured as candidate values only. |
| Policy severity weights | Vary relative weights for sensitive, injection, and tool evidence to expose precision/recall tradeoffs. | Configured as candidate multipliers only. |
| Source exposure weights | Vary source-aware exposure weights for system prompt, RAG chunks, model output, tool arguments, and user input. | Configured as candidate multipliers only. |

## Bounded Policy Triplet Sweep

`configs/evaluation/threshold_sensitivity_policy_triplets.json` pins the dataset SHA-256 for `data/samples/eval_dataset.jsonl` and lists exactly four policy action threshold triplets. `scripts/run_threshold_sensitivity_policy_sweep.py` runs those triplets in-process by passing `policy_profile["action_thresholds"]` to the analyzer. The runtime defaults in `backend/app/services/policy.py` remain unchanged.

The generated artifacts are:

- `reports/threshold_sensitivity_policy_sweep_report.json`
- `reports/threshold_sensitivity_policy_sweep_report.md`

This first sweep is limited to policy action thresholds. It does not vary detector score cutoffs, severity weights, source-exposure weights, tool-risk cutoffs, model behavior, or external baselines. It reports per-triplet action metrics and tradeoffs against the current-default marker, but it does not choose or recommend a production operating point.

## Dry-Run Checker

`scripts/run_threshold_sensitivity_dry_run.py` is read-only with respect to source data and detector/runtime settings. It should:

1. Parse and validate the threshold-sensitivity config.
2. Confirm all runtime flags keep the artifact offline and dry-run only.
3. Inspect `reports/evaluation_summary.json` and `reports/bootstrap_confidence_intervals.csv`.
4. Compute and report the current dataset SHA-256 if the dataset exists.
5. Parse current default policy constants from `backend/app/services/policy.py` without importing or mutating backend code.
6. Write `reports/threshold_sensitivity_dry_run_report.json` and `reports/threshold_sensitivity_dry_run_report.md`.

The checker must not apply threshold candidates, recompute detector outputs, regenerate benchmark metrics, call a provider, or read credentials.

## Future Stronger-Evidence Acceptance Gates

A threshold-sensitivity result can support broader manuscript claims only after all gates below are satisfied:

1. Fixed dataset hash: the sweep config records the exact SHA-256 of the evaluation dataset before execution, and generated reports repeat the same hash.
2. Enumerated threshold grid: every threshold, score cutoff, severity multiplier, and source-exposure multiplier is listed in the committed config before the run.
3. Isolated execution profile: sweeps are applied only inside an evaluation harness and do not alter detector/runtime defaults.
4. Regenerated outputs: per-case outputs, aggregate reports, summary JSON, and any figure source data are regenerated from the same raw sweep outputs.
5. Uncertainty: bootstrap intervals or another justified uncertainty estimate are reported where meaningful.
6. Failure modes: the report discusses false positives, false negatives, tool false-allows, and operating-point tradeoffs.
7. Boundary separation: synthetic benchmark results, dry-run scaffolds, real-LLM smoke/minieval artifacts, and external-baseline plans remain separate evidence classes.
8. No claim inflation: plan-only, skipped, smoke, or dry-run artifacts are never described as completed threshold sweeps, calibration curves, external validation, or deployment evidence.

## Manuscript Boundary

Current manuscript language may say that GuardFlow includes a threshold-sensitivity protocol, a dry-run checker, and a bounded synthetic policy-action-threshold triplet sweep over the pinned 350-row synthetic dataset. It should not claim calibrated thresholds, operating-point optimality, deployment readiness, external validation, real-LLM behavior, or robustness under every planned threshold dimension.
