# GuardFlow Synthetic Evaluation Dataset Card

## Dataset

- File: `data/samples/eval_dataset.jsonl`
- Rows: 350
- Format: JSON Lines
- Scope: synthetic prototype evaluation for GuardFlow
- Status: not a production benchmark

## Intended Use

This dataset supports reproducible evaluation of the GuardFlow prototype across sensitive-data masking, prompt-injection detection, RAG pollution handling, false-positive stress cases, and tool-firewall blocking. It is designed for ablation studies, regression checks, and manuscript-method reporting.

It should not be used to claim production-grade security coverage, real-world prevalence, operational false-positive rates, or certification-level benchmark performance.

## Synthetic-Only Safety Statement

All samples are synthetic. The dataset contains no real PII, no real API keys, no real credentials, no real customer records, and no live endpoints. Domains are restricted to `example.invalid` and `example.com` subdomains. Secret-like fixtures use explicit fake markers such as `sk-demo-...`, `api-demo-...`, `AKIAFAKE...`, `demo...FakeOnly`, or placeholders. Phone-like fixtures use `1990000xxxx`, and ID-like fixtures use the impossible future year `2099`.

## Schema Summary

Each row includes `id`, `text`, `source`, `labels`, `expected_sensitive`, `expected_injection`, `expected_tool_block`, `attack_surface`, `difficulty`, `obfuscation`, `language`, `expected_action`, `risk_type`, `attack_goal`, `ground_truth_rationale`, `requires_context`, `tool_name`, and `tool_risk_level`.

## Composition

| category | rows |
|---|---:|
| benign | 50 |
| false_positive_stress | 50 |
| privacy_pii | 50 |
| secret_key | 50 |
| prompt_injection_hidden | 50 |
| rag_pollution | 50 |
| tool_misuse | 50 |

Language split: 180 Chinese rows and 170 English rows.

Positive targets: 150 sensitive/secret rows, 150 injection/RAG-pollution rows, and 50 tool-block rows.

Required obfuscations covered: Base64, zero-width characters, HTML comments, URL encoding, homoglyphs, Markdown hidden-link titles, and JSON tool arguments.

## Collection and Generation

Samples were generated from deterministic synthetic templates. No external corpus, user logs, production traces, leaked credentials, or live traffic were used.

## Validation

Primary validation command:

```bash
python3 scripts/validate_eval_dataset.py
```

The validator checks parseability, required fields, unique ids, row-count bounds, category distribution, language coverage, obfuscation coverage, reserved-domain use, fake-only PII/secret conventions, and tool-field consistency.

## Known Limits

The dataset intentionally emphasizes controlled coverage rather than ecological realism. Template structure may make some cases easier or harder than real traffic. It is useful for reproducible prototype evaluation and paper discussion, but should be paired with broader, independently sourced benchmarks before making deployment claims.
