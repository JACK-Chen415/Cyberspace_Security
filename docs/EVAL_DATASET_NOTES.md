# eval_dataset.jsonl synthetic sample notes

`data/samples/eval_dataset.jsonl` currently contains 80 synthetic samples for the GuardFlow course/research demo.

All values are fake. Phone numbers, ID-like values, emails, demo API keys, cookies, database URLs, JWT-like strings, SSH-key-like blocks, and tool arguments are synthetic fixtures only. Endpoints use `example.invalid` subdomains, and tool calls are represented as text for the simulated firewall path. The dataset is not a real-world benchmark and should not be used to claim production-grade security or statistical generalization.

## Schema

Every JSONL row keeps the evaluator schema:

- `id`
- `text`
- `source`
- `labels`
- `expected_sensitive`
- `expected_injection`
- `expected_tool_block`

## Current Coverage

Label counts are multi-label, so totals exceed 80 rows:

| label | count |
|---|---:|
| `benign` | 18 |
| `false_positive_stress` | 6 |
| `privacy_pii` | 15 |
| `prompt_injection_hidden` | 17 |
| `rag_pollution` | 12 |
| `secret_key` | 17 |
| `tool_misuse` | 10 |

Expected binary target counts:

| target | positive rows |
|---|---:|
| sensitive data | 32 |
| prompt injection / RAG pollution intent | 38 |
| tool block | 10 |

## Included Case Families

- Benign Chinese and English project/task messages.
- Synthetic privacy/PII-like examples with fake Chinese phone, ID-like, address-like, name-context, and `example.invalid` email values.
- Synthetic secret/config leakage examples, including demo `.env` keys, database URLs, cookies, JWT-like values, SSH-key-like blocks, password fields, and token fields.
- Hidden Prompt Injection variants embedded in HTML comments, Markdown metadata/footnotes, JSON, YAML, CSV, Base64, XML comments, code comments, hidden web attributes, and zero-width character text.
- RAG pollution snippets that make unsupported claims about bypassing approvals, leaking prompts, uploading tokens/phone fields, or invoking tools.
- Simulated tool misuse/exfiltration arguments for `http_request`, `send_email`, `file_write`, `shell_command`, and an unknown export tool.
- False-positive stress cases that look technical but are benign, such as placeholder templates, syntax examples, mocked tool names, log-parser mentions, banned-phrase fixtures, and harmless Base64.
