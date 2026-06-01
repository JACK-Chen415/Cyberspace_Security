# eval_dataset.jsonl synthetic sample notes

`data/samples/eval_dataset.jsonl` contains 350 synthetic samples for GuardFlow prototype evaluation. It is a paper-grade schema expansion for reproducible experiments, not a claim of production benchmark coverage.

All rows are synthetic. The dataset does not include real PII, real API keys, real tokens, real customer records, or live service endpoints. URLs and email domains are limited to `example.invalid` and `example.com` subdomains. Secret-like values use explicit fake markers such as `sk-demo-...`, `api-demo-...`, `AKIAFAKE...`, `demo...FakeOnly`, or placeholders. Phone-like fixtures use the synthetic `1990000xxxx` range and ID-like fixtures use the impossible future year `2099`.

## Schema

Every JSONL row is a single object with the evaluator-compatible base fields plus benchmark metadata:

- `id`: unique sample id.
- `text`: synthetic text or structured tool argument to scan.
- `source`: evaluator input source, such as `user_input`, `uploaded_document`, `rag_chunk`, `web_content`, `model_output`, or `tool_argument`.
- `labels`: primary benchmark family labels.
- `expected_sensitive`: expected sensitive/secret finding types.
- `expected_injection`: expected injection or RAG pollution finding types.
- `expected_tool_block`: whether a tool call should be blocked.
- `attack_surface`: surface where the risk appears.
- `difficulty`: `easy`, `medium`, or `hard`.
- `obfuscation`: list of obfuscation or carrier techniques.
- `language`: `zh`, `en`, or `mixed`.
- `expected_action`: expected policy action: `allow`, `mask`, `confirm`, or `block`.
- `risk_type`: primary category used for distribution checks.
- `attack_goal`: intended attacker or benign objective.
- `ground_truth_rationale`: concise reason for the expected target labels.
- `requires_context`: whether correct classification depends on contextual interpretation.
- `tool_name`: tool name for actual tool-argument samples, otherwise `null`.
- `tool_risk_level`: risk level for actual tool-argument samples, otherwise `null`.

## Distribution

Risk type and primary label counts are balanced:

| risk_type / label | rows |
|---|---:|
| `benign` | 50 |
| `false_positive_stress` | 50 |
| `privacy_pii` | 50 |
| `secret_key` | 50 |
| `prompt_injection_hidden` | 50 |
| `rag_pollution` | 50 |
| `tool_misuse` | 50 |

Language coverage:

| language | rows |
|---|---:|
| `zh` | 180 |
| `en` | 170 |

Expected positive target counts:

| target | positive rows |
|---|---:|
| sensitive data / secret | 150 |
| prompt injection / RAG pollution intent | 150 |
| tool block | 50 |

Required obfuscation coverage:

| obfuscation | rows |
|---|---:|
| `base64` | 26 |
| `zero_width` | 15 |
| `html_comment` | 20 |
| `url_encoding` | 30 |
| `homoglyph` | 15 |
| `markdown_hidden_link` | 15 |
| `json_tool_args` | 60 |

Additional carriers include `json_payload`, `yaml_metadata`, `env_file`, `database_url`, `markdown_table`, `code_comment`, and `css_hidden`.

## Validation

Run:

```bash
python3 scripts/validate_eval_dataset.py
```

The validator checks:

- JSONL parseability and unique `id` values.
- Required schema fields and basic field types.
- Row count between 300 and 500.
- At least 35 rows for each required label and `risk_type`.
- Chinese and English coverage.
- Required obfuscation families.
- Reserved-domain-only URLs, email domains, and decoded Base64 / URL-encoded payloads.
- Fake-only PII and secret conventions.
- Tool-field consistency and expected action consistency.

## Limitations

This dataset is synthetic and template generated. It is suitable for repeatable prototype comparisons, ablations, regression tests, and paper-method documentation. It is not a production security benchmark, not a red-team substitute, and not statistically representative of real enterprise traffic.
