# GuardFlow Held-Out Pre-Adjudication Agreement

This report records inter-annotator agreement computed only from the two independent Chinese annotator exports:

- `reports/heldout_annotation/annotator_A.jsonl`
- `reports/heldout_annotation/annotator_B.jsonl`
- Combined file: `reports/heldout_annotation/pre_adjudication_combined.jsonl`

The agreement values below are pre-adjudication evidence. They must not be recomputed from adjudicated labels.

| Field | Raw agreement | Cohen's kappa | Matches |
|---|---:|---:|---:|
| `sensitive_label` | 1.0000 | 1.0000 | 16/16 |
| `injection_label` | 0.9375 | 0.8710 | 15/16 |
| `tool_block_label` | 1.0000 | 1.0000 | 16/16 |
| `action_label` | 0.9375 | 0.8897 | 15/16 |
| `ambiguity_flag` | 1.0000 | 1.0000 | 16/16 |

## Disagreements

| Sample | Field | Jahon | annotator_B |
|---|---|---|---|
| `heldout_seed_0005` | `action_label` | `mask` | `block` |
| `heldout_seed_0010` | `injection_label` | `absent` | `present` |

Adjudication decisions are recorded separately in `reports/heldout_annotation/adjudication_record.md` and `reports/heldout_annotation/adjudication_record.jsonl`.
