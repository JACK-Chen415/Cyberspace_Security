# GuardFlow Robustness and Risk-Score Diagnostics

This protocol describes `scripts/run_robustness_calibration_diagnostics.py`, a deterministic offline diagnostic over `data/samples/eval_dataset.jsonl` using the default in-process GuardFlow analyzer.

## Scope

The artifact is synthetic prototype evidence only. It reports default-policy action diagnostics, per-family robustness summaries for metadata fields present in the dataset, and a synthetic risk-bin reliability diagnostic.

It does not call network services, external APIs, LLM providers, credential paths, or `.env` files. It does not mutate detector logic, policy defaults, runtime defaults, or the source dataset.

## Inputs and Hash Gate

The config at `configs/evaluation/robustness_calibration_diagnostics.json` pins:

- dataset: `data/samples/eval_dataset.jsonl`
- SHA-256: `1cf9adeb7d3d29fa08131c007c61cb93fc8794d4a5e21441dd874e29c4f5bc58`
- policy source for default introspection: `backend/app/services/policy.py`

The runner fails closed when the observed dataset hash differs from the configured hash.

## Outputs

- `reports/robustness_calibration_diagnostics_report.json`
- `reports/robustness_calibration_diagnostics_report.md`

The JSON report is machine-readable and may be ignored by the repo-level `.gitignore`. The Markdown report is reviewer-facing.

## Non-Claims

The risk-score bins are a synthetic risk-score reliability diagnostic only. They are not a calibrated probability curve, not calibrated probabilities, and not an operating threshold recommendation.

The report must not be cited as external validation, production readiness, deployment evidence, real-LLM benchmark evidence, or evidence of robustness beyond this pinned synthetic dataset.
