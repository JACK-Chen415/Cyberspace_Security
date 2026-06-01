# GuardFlow Internal Synthetic Bootstrap Confidence Intervals

These confidence intervals quantify bootstrap sampling uncertainty on the current internal synthetic benchmark only. They do not address dataset construction bias, synthetic circularity, missing human annotation, missing external baselines, or external validity.

## Metadata

- Dataset ID: `D0_SYNTHETIC_CORE`
- Mode: `full_guardflow`
- Samples: 350
- Bootstrap iterations: 1000
- Bootstrap seed: 1337
- Synthetic/internal only: `true`
- External validity: `false`
- External baseline evidence: `false`
- Human annotation evidence: `false`

## Primary Metrics

| Metric family | Precision | Recall | F1 | Confusion (TP/FP/TN/FN) |
|---|---:|---:|---:|---:|
| sensitive | 93.8% [89.7%, 97.1%] | 100.0% [100.0%, 100.0%] | 96.8% [94.6%, 98.6%] | 150/10/190/0 |
| injection | 100.0% [100.0%, 100.0%] | 96.7% [93.2%, 99.3%] | 98.3% [96.5%, 99.7%] | 145/0/200/5 |
| risk | 96.2% [93.6%, 98.4%] | 100.0% [100.0%, 100.0%] | 98.0% [96.7%, 99.2%] | 250/10/90/0 |

## Inputs

- `data/samples/eval_dataset.jsonl`
- `scripts/run_evaluation.py`
- `reports/evaluation_summary.json`

## Limitations

- Internal synthetic/prototype benchmark only.
- No independent human annotation or adjudication.
- No real external baseline execution.
- No claim that bootstrap intervals correct dataset construction bias or circularity.
- No production, deployment, or external-validity claim.

The intervals above quantify sampling uncertainty on the current internal synthetic benchmark only. They do not address dataset construction bias/circularity or external validity.
