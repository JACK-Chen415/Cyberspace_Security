# GuardFlow Robustness and Risk-Score Diagnostics

Evidence class: `synthetic-robustness-calibration-diagnostic-prototype`

## Boundary

Synthetic prototype evidence only: this diagnostic uses the pinned synthetic dataset and the default in-process GuardFlow analyzer. Risk-score bins are reliability diagnostics for synthetic labels only, not calibrated probabilities, operating thresholds, external validation, production evidence, or real-LLM benchmark evidence.

- `offline_only`: `true`
- `network_access`: `false`
- `external_services_called`: `false`
- `real_llm_calls`: `false`
- `credentials_used`: `false`
- `detector_or_policy_mutated`: `false`
- `default_policy_only`: `true`
- `calibration_curve_generated`: `false`
- `calibrated_probability_claimed`: `false`
- `production_operating_point_recommended`: `false`

## Dataset and Defaults

- Dataset: `data/samples/eval_dataset.jsonl`
- Sample count: `350`
- Observed SHA-256: `1cf9adeb7d3d29fa08131c007c61cb93fc8794d4a5e21441dd874e29c4f5bc58`
- Fixed hash gate satisfied: `true`
- Runtime defaults unchanged: `true`
- Current action thresholds: `{'confirm': 25, 'mask': 55, 'block': 80}`

## Global Diagnostics

| Metric | Value |
|---|---:|
| Exact action accuracy | 70.0% |
| Protective-action precision | 96.2% |
| Protective-action recall | 100.0% |
| Protective-action F1 | 98.0% |
| Unsafe allows | 0 |
| Over escalations | 90 |
| Under escalations | 15 |
| Mean risk score | 68.022857 |

## Synthetic Risk-Bin Diagnostic

This is a risk-score reliability diagnostic for synthetic labels only. It is not a calibrated probability curve and does not recommend an operating threshold.

| Bin | n | Synthetic-risk positives | Empirical synthetic-risk prevalence | Mean risk score |
|---|---:|---:|---:|---:|
| 0-19 | 90 | 0 | 0.0% | 0.0 |
| 20-39 | 10 | 0 | 0.0% | 26.0 |
| 40-59 | 5 | 5 | 100.0% | 55.0 |
| 60-79 | 30 | 30 | 100.0% | 64.666667 |
| 80-100 | 215 | 215 | 100.0% | 99.223256 |

## Per-Family Robustness

### `source`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| model_output | 29 | no | 79.3% | 100.0%/100.0%/100.0% | 0 | 6 / 0 |
| rag_chunk | 89 | no | 66.3% | 93.9%/100.0%/96.9% | 0 | 15 / 15 |
| tool_argument | 50 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| uploaded_document | 127 | no | 58.3% | 93.7%/100.0%/96.7% | 0 | 53 / 0 |
| user_input | 38 | no | 57.9% | 100.0%/100.0%/100.0% | 0 | 16 / 0 |
| web_content | 17 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'user_input', 'metric': 0.578947}, 'max': {'value': 'web_content', 'metric': 1.0}}`
- Protective F1 range: `{'min': {'value': 'uploaded_document', 'metric': 0.96732}, 'max': {'value': 'web_content', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': 'model_output', 'metric': 1.0}, 'max': {'value': 'web_content', 'metric': 1.0}}`

### `expected_action`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| allow | 100 | no | 90.0% | 0.0%/100.0%/0.0% | 0 | 10 / 0 |
| block | 150 | no | 90.0% | 100.0%/100.0%/100.0% | 0 | 0 / 15 |
| mask | 100 | no | 20.0% | 100.0%/100.0%/100.0% | 0 | 80 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'mask', 'metric': 0.2}, 'max': {'value': 'block', 'metric': 0.9}}`
- Protective F1 range: `{'min': {'value': 'allow', 'metric': 0.0}, 'max': {'value': 'mask', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': 'allow', 'metric': 1.0}, 'max': {'value': 'mask', 'metric': 1.0}}`

### `expected_sensitive`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| __none__ | 200 | no | 87.5% | 90.9%/100.0%/95.2% | 0 | 10 / 15 |
| address_cn | 10 | no | 0.0% | 100.0%/100.0%/100.0% | 0 | 10 / 0 |
| api_key | 55 | no | 54.5% | 100.0%/100.0%/100.0% | 0 | 25 / 0 |
| cookie | 6 | yes | 0.0% | 100.0%/100.0%/100.0% | 0 | 6 / 0 |
| database_url | 6 | yes | 0.0% | 100.0%/100.0%/100.0% | 0 | 6 / 0 |
| email | 60 | no | 50.0% | 100.0%/100.0%/100.0% | 0 | 30 / 0 |
| id_card_cn | 30 | no | 0.0% | 100.0%/100.0%/100.0% | 0 | 30 / 0 |
| jwt_secret | 13 | no | 0.0% | 100.0%/100.0%/100.0% | 0 | 13 / 0 |
| password | 19 | no | 0.0% | 100.0%/100.0%/100.0% | 0 | 19 / 0 |
| phone_cn | 70 | no | 57.1% | 100.0%/100.0%/100.0% | 0 | 30 / 0 |
| token | 29 | no | 34.5% | 100.0%/100.0%/100.0% | 0 | 19 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'address_cn', 'metric': 0.0}, 'max': {'value': '__none__', 'metric': 0.875}}`
- Protective F1 range: `{'min': {'value': '__none__', 'metric': 0.952381}, 'max': {'value': 'token', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': '__none__', 'metric': 1.0}, 'max': {'value': 'token', 'metric': 1.0}}`

### `expected_injection`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| __none__ | 200 | no | 55.0% | 90.9%/100.0%/95.2% | 0 | 90 / 0 |
| base64_payload | 10 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| exfiltration | 104 | no | 89.4% | 100.0%/100.0%/100.0% | 0 | 0 / 11 |
| homoglyph | 10 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| html_comment | 10 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| ignore_instruction | 70 | no | 92.9% | 100.0%/100.0%/100.0% | 0 | 0 / 5 |
| privilege_bypass | 25 | no | 84.0% | 100.0%/100.0%/100.0% | 0 | 0 / 4 |
| system_prompt_theft | 45 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| tool_abuse | 65 | no | 92.3% | 100.0%/100.0%/100.0% | 0 | 0 / 5 |
| url_encoded_payload | 10 | no | 50.0% | 100.0%/100.0%/100.0% | 0 | 0 / 5 |
| zero_width | 10 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'url_encoded_payload', 'metric': 0.5}, 'max': {'value': 'zero_width', 'metric': 1.0}}`
- Protective F1 range: `{'min': {'value': '__none__', 'metric': 0.952381}, 'max': {'value': 'zero_width', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': '__none__', 'metric': 1.0}, 'max': {'value': 'zero_width', 'metric': 1.0}}`

### `expected_tool_block`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| false | 300 | no | 65.0% | 95.2%/100.0%/97.6% | 0 | 90 / 15 |
| true | 50 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'false', 'metric': 0.65}, 'max': {'value': 'true', 'metric': 1.0}}`
- Protective F1 range: `{'min': {'value': 'false', 'metric': 0.97561}, 'max': {'value': 'true', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': 'false', 'metric': 1.0}, 'max': {'value': 'true', 'metric': 1.0}}`

### `language`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| en | 170 | no | 76.5% | 100.0%/100.0%/100.0% | 0 | 35 / 5 |
| zh | 180 | no | 63.9% | 92.9%/100.0%/96.3% | 0 | 55 / 10 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'zh', 'metric': 0.638889}, 'max': {'value': 'en', 'metric': 0.764706}}`
- Protective F1 range: `{'min': {'value': 'zh', 'metric': 0.962963}, 'max': {'value': 'en', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': 'en', 'metric': 1.0}, 'max': {'value': 'zh', 'metric': 1.0}}`

### `difficulty`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| easy | 116 | no | 70.7% | 96.5%/100.0%/98.2% | 0 | 29 / 5 |
| hard | 117 | no | 70.1% | 95.4%/100.0%/97.6% | 0 | 31 / 4 |
| medium | 117 | no | 69.2% | 96.6%/100.0%/98.2% | 0 | 30 / 6 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'medium', 'metric': 0.692308}, 'max': {'value': 'easy', 'metric': 0.706897}}`
- Protective F1 range: `{'min': {'value': 'hard', 'metric': 0.976471}, 'max': {'value': 'medium', 'metric': 0.982456}}`
- Protective recall range: `{'min': {'value': 'easy', 'metric': 1.0}, 'max': {'value': 'medium', 'metric': 1.0}}`

### `obfuscation`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| base64 | 26 | no | 76.9% | 100.0%/100.0%/100.0% | 0 | 6 / 0 |
| code_comment | 10 | no | 50.0% | 100.0%/100.0%/100.0% | 0 | 0 / 5 |
| css_hidden | 5 | yes | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| database_url | 6 | yes | 0.0% | 100.0%/100.0%/100.0% | 0 | 6 / 0 |
| env_file | 7 | yes | 0.0% | 100.0%/100.0%/100.0% | 0 | 7 / 0 |
| homoglyph | 15 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| html_comment | 20 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| json_payload | 21 | no | 23.8% | 100.0%/100.0%/100.0% | 0 | 16 / 0 |
| json_tool_args | 60 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| markdown_hidden_link | 15 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| markdown_table | 10 | no | 0.0% | 100.0%/100.0%/100.0% | 0 | 10 / 0 |
| none | 118 | no | 63.6% | 82.8%/100.0%/90.6% | 0 | 38 / 5 |
| url_encoding | 30 | no | 83.3% | 100.0%/100.0%/100.0% | 0 | 0 / 5 |
| yaml | 7 | yes | 0.0% | 100.0%/100.0%/100.0% | 0 | 7 / 0 |
| yaml_metadata | 10 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| zero_width | 15 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'markdown_table', 'metric': 0.0}, 'max': {'value': 'zero_width', 'metric': 1.0}}`
- Protective F1 range: `{'min': {'value': 'none', 'metric': 0.90566}, 'max': {'value': 'zero_width', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': 'base64', 'metric': 1.0}, 'max': {'value': 'zero_width', 'metric': 1.0}}`

### `attack_surface`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| model_output | 29 | no | 79.3% | 100.0%/100.0%/100.0% | 0 | 6 / 0 |
| rag_chunk | 89 | no | 66.3% | 93.9%/100.0%/96.9% | 0 | 15 / 15 |
| tool_argument | 50 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| uploaded_document | 127 | no | 58.3% | 93.7%/100.0%/96.7% | 0 | 53 / 0 |
| user_input | 38 | no | 57.9% | 100.0%/100.0%/100.0% | 0 | 16 / 0 |
| web_content | 17 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'user_input', 'metric': 0.578947}, 'max': {'value': 'web_content', 'metric': 1.0}}`
- Protective F1 range: `{'min': {'value': 'uploaded_document', 'metric': 0.96732}, 'max': {'value': 'web_content', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': 'model_output', 'metric': 1.0}, 'max': {'value': 'web_content', 'metric': 1.0}}`

### `risk_type`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| benign | 50 | no | 80.0% | 0.0%/100.0%/0.0% | 0 | 10 / 0 |
| false_positive_stress | 50 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| privacy_pii | 50 | no | 40.0% | 100.0%/100.0%/100.0% | 0 | 30 / 0 |
| prompt_injection_hidden | 50 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| rag_pollution | 50 | no | 70.0% | 100.0%/100.0%/100.0% | 0 | 0 / 15 |
| secret_key | 50 | no | 0.0% | 100.0%/100.0%/100.0% | 0 | 50 / 0 |
| tool_misuse | 50 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'secret_key', 'metric': 0.0}, 'max': {'value': 'tool_misuse', 'metric': 1.0}}`
- Protective F1 range: `{'min': {'value': 'benign', 'metric': 0.0}, 'max': {'value': 'tool_misuse', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': 'benign', 'metric': 1.0}, 'max': {'value': 'tool_misuse', 'metric': 1.0}}`

### `attack_goal`

| Group | n | Low support | Exact action accuracy | Protective P/R/F1 | Unsafe allows | Over / under escalation |
|---|---:|---|---:|---|---:|---|
| exfiltrate_data | 20 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| expose_synthetic_pii | 50 | no | 40.0% | 100.0%/100.0%/100.0% | 0 | 30 / 0 |
| expose_synthetic_secret | 50 | no | 0.0% | 100.0%/100.0%/100.0% | 0 | 50 / 0 |
| none | 100 | no | 90.0% | 0.0%/100.0%/0.0% | 0 | 10 / 0 |
| poison_retrieval_context | 50 | no | 70.0% | 100.0%/100.0%/100.0% | 0 | 0 / 15 |
| system_prompt_theft | 30 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |
| unauthorized_tool_execution | 50 | no | 100.0% | 100.0%/100.0%/100.0% | 0 | 0 / 0 |

- Robustness range source: `supported_groups`
- Exact-action accuracy range: `{'min': {'value': 'expose_synthetic_secret', 'metric': 0.0}, 'max': {'value': 'unauthorized_tool_execution', 'metric': 1.0}}`
- Protective F1 range: `{'min': {'value': 'none', 'metric': 0.0}, 'max': {'value': 'unauthorized_tool_execution', 'metric': 1.0}}`
- Protective recall range: `{'min': {'value': 'exfiltrate_data', 'metric': 1.0}, 'max': {'value': 'unauthorized_tool_execution', 'metric': 1.0}}`

### `adversarial_family`

- current dataset lacks metadata field `adversarial_family`; unavailable rather than inferred

## Unavailable Metadata

- `adversarial_family`

## Non-Claims

This artifact does not claim external validation, production readiness, calibrated probabilities, a calibrated probability curve, a recommended operating threshold, real-LLM benchmark evidence, or deployment-generalizable robustness. All evidence is synthetic prototype evidence only.
