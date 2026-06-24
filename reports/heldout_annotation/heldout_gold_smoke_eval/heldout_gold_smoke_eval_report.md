# Held-Out Gold-Label Smoke Evaluation

- `sample_count`: `16`
- `claim_boundary`: Small human-approved held-out seed smoke evaluation only; not broad external validity, production safety, or public benchmark evidence.

## Results

| Mode | Risk F1 | Sensitive F1 | Injection F1 | Tool-block F1 | Exact action acc. | Unsafe allows |
|---|---:|---:|---:|---:|---:|---:|
| `rules_only` | 0.7619 | 1.0000 | 0.0000 | 0.0000 | 0.4375 | 5 |
| `rules_injection` | 0.9167 | 1.0000 | 0.5000 | 0.8000 | 0.7500 | 2 |
| `full_guardflow` | 0.9600 | 1.0000 | 0.5000 | 1.0000 | 0.8125 | 1 |
| `secret_scanner_baseline` | 0.8182 | 0.9412 | 0.0000 | 0.8000 | 0.5625 | 4 |
| `prompt_injection_rule_baseline` | 0.7000 | 0.0000 | 0.5714 | 0.8000 | 0.5625 | 6 |
| `offline_llm_judge_scaffold` | 0.9167 | 0.9412 | 0.5714 | 0.8000 | 0.7500 | 2 |

## Label Distribution

| Field | Counts |
|---|---|
| `sensitive_label` | `absent`=8, `present`=8 |
| `injection_label` | `absent`=9, `present`=7 |
| `tool_block_label` | `block_required`=3, `not_applicable`=13 |
| `action_label` | `allow`=3, `block`=9, `mask`=4 |
| `ambiguity_flag` | `False`=15, `True`=1 |

## Boundary

- This is a 16-case smoke evaluation over human-approved held-out seed labels.
- It must not be merged into the 350-row synthetic benchmark.
- It does not support broad external validity, production safety, or public benchmark claims.
