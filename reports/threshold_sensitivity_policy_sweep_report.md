# GuardFlow Threshold-Sensitivity Policy Triplet Sweep

Evidence class: `synthetic-threshold-sensitivity-policy-triplet-sweep-prototype`

## Boundary

Synthetic prototype evidence only: this bounded sweep varies only policy action threshold triplets through an isolated local policy_profile. It is not calibration, deployment validation, external validation, or real-LLM benchmark evidence.

- `offline_only`: `true`
- `network_access`: `false`
- `external_services_called`: `false`
- `real_llm_calls`: `false`
- `detector_or_policy_mutated`: `false`
- `calibration_curve_generated`: `false`
- `optimal_threshold_selected`: `false`
- `production_operating_point_recommended`: `false`

## Dataset and Defaults

- Dataset: `data/samples/eval_dataset.jsonl`
- Sample count: `350`
- Observed SHA-256: `1cf9adeb7d3d29fa08131c007c61cb93fc8794d4a5e21441dd874e29c4f5bc58`
- Fixed hash gate satisfied: `true`
- Runtime defaults unchanged: `true`
- Current defaults: `{'confirm': 25, 'mask': 55, 'block': 80}`

## Results

| Triplet | Confirm | Mask | Block | Current default | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation | Action distribution |
|---|---:|---:|---:|---|---:|---|---:|---|---|
| lower_20_50_75 | 20 | 50 | 75 | no | 70.0% | 96.2%/100.0%/98.0% | 0 | 90 / 15 | allow=90, confirm=10, mask=35, block=215 |
| current_default_25_55_80 | 25 | 55 | 80 | yes | 70.0% | 96.2%/100.0%/98.0% | 0 | 90 / 15 | allow=90, confirm=10, mask=35, block=215 |
| higher_30_60_85 | 30 | 60 | 85 | no | 74.9% | 100.0%/100.0%/100.0% | 0 | 73 / 15 | allow=100, confirm=5, mask=37, block=208 |
| strict_35_65_90 | 35 | 65 | 90 | no | 72.0% | 100.0%/100.0%/100.0% | 0 | 73 / 25 | allow=100, confirm=25, mask=17, block=208 |

## Tradeoffs Relative to Current Defaults

| Triplet | Delta exact accuracy | Delta protective precision | Delta protective recall | Delta unsafe allows | Delta over / under escalation | Action count delta |
|---|---:|---:|---:|---:|---|---|
| lower_20_50_75 | 0.0% | 0.0% | 0.0% | +0 | +0 / +0 | allow=+0, confirm=+0, mask=+0, block=+0 |
| current_default_25_55_80 | 0.0% | 0.0% | 0.0% | +0 | +0 / +0 | allow=+0, confirm=+0, mask=+0, block=+0 |
| higher_30_60_85 | 4.9% | 3.8% | 0.0% | +0 | -17 / +0 | allow=+10, confirm=-5, mask=+2, block=-7 |
| strict_35_65_90 | 2.0% | 3.8% | 0.0% | +0 | -17 / +10 | allow=+10, confirm=+15, mask=-18, block=-7 |

## Non-Claims

No production operating point is recommended. The current-default marker is descriptive only. These results are bounded synthetic prototype evidence and must not be cited as calibration, external validation, deployment validation, or real-LLM benchmark evidence.
