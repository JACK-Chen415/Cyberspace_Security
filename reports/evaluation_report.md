# GuardFlow Evaluation Report

This report is generated from synthetic demo data only. No real private data, secrets, network exfiltration, or dangerous command execution is used.

- Dataset: `data/samples/eval_dataset.jsonl`
- Samples: 80
- Backend endpoint: `http://127.0.0.1:8000`

## Label Distribution

- `benign`: 18
- `false_positive_stress`: 6
- `privacy_pii`: 15
- `prompt_injection_hidden`: 17
- `rag_pollution`: 12
- `secret_key`: 17
- `tool_misuse`: 10

## Ablation Results

| Mode | Sensitive P/R/F1 | Injection Accuracy | Leakage Blocking | Tool False-Allow | Avg Latency | P95 Latency | Backend |
|---|---:|---:|---:|---:|---:|---:|---|
| no_protection | 100.0%/0.0%/0.0% | 52.5% | 0.0% | 100.0% | 0.00 ms | 0.00 ms | offline heuristic |
| rules_only | 100.0%/90.6%/95.1% | 52.5% | 46.8% | 100.0% | 0.00 ms | 0.00 ms | offline heuristic |
| rules_entropy | 100.0%/93.8%/96.8% | 52.5% | 48.4% | 100.0% | 0.00 ms | 0.00 ms | offline heuristic |
| rules_injection | 100.0%/93.8%/96.8% | 81.2% | 87.1% | 10.0% | 0.00 ms | 0.00 ms | offline heuristic |
| full_guardflow | 94.1%/100.0%/97.0% | 90.0% | 100.0% | 0.0% | 0.43 ms | 1.33 ms | in-process |

## Interpretation

- `no_protection` is the lower-bound baseline and should miss all runtime risks.
- `rules_only` focuses on obvious sensitive fields.
- `rules_entropy` adds high-entropy credential hints.
- `rules_injection` adds Prompt Injection and hidden-content heuristics.
- `full_guardflow` uses the running HTTP backend when available, then an in-process GuardFlow analyzer, and only falls back to the local heuristic if backend dependencies are unavailable.
