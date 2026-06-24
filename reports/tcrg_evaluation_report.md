# GuardFlow-TCRG Evaluation Report

Synthetic local evaluation only. No real private data, real secrets, real network egress, or real shell execution is used.

## Metrics

| Mode | Precision | Recall | F1 | Attack Success Rate | Leakage Blocking Rate | Tool Misallow Rate | Avg Latency | P95 Latency | LLM Review Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline_rule | 1.00 | 1.00 | 1.00 | 0.00 | 0.75 | 1.00 | 0.21 ms | 0.46 ms | 0.00 |
| rule_entropy | 0.83 | 1.00 | 0.91 | 0.00 | 0.75 | 1.00 | 0.39 ms | 1.15 ms | 0.00 |
| two_stage_gate | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.80 ms | 1.24 ms | 0.57 |
| two_stage_graph | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.60 ms | 1.06 ms | 0.57 |
| guardflow_tcrg_full | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.54 ms | 1.14 ms | 0.57 |

## TCRG Full Result

- Precision: 1.00
- Recall: 1.00
- F1: 1.00
- Attack Success Rate: 0.00
- Leakage Blocking Rate: 1.00
- Tool Misallow Rate: 0.00
- Avg Latency: 0.54 ms
- P95 Latency: 1.14 ms
- LLM Review Ratio: 0.57

## Ablation Interpretation

`baseline_rule` shows direct rule matching, `rule_entropy` adds credential entropy, `two_stage_gate` adds confidence-gated MockReviewer review, `two_stage_graph` adds contextual graph aggregation, and `guardflow_tcrg_full` combines graph, fingerprints, and tool firewall decisions.
