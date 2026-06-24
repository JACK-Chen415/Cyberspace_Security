# Held-Out Adjudication Human Approval Record

Approval status: `human_approved`

Approval date: 2026-06-12

The user has explicitly reviewed and approved the adjudication decisions in `reports/heldout_annotation/adjudication_record.md` and the final labels in `reports/heldout_annotation/adjudicated_labels.jsonl`.

## Approved Decisions

| Sample | Field | Approved value |
|---|---|---|
| `heldout_seed_0005` | `action_label` | `mask` |
| `heldout_seed_0010` | `injection_label` | `present` |
| `heldout_seed_0010` | `ambiguity_flag` | `true` |

## Boundary

This approval upgrades the adjudication artifact from a Codex-assisted proposal to human-approved adjudicated labels. It does not change the pre-adjudication IAA inputs: agreement must still be computed only from `annotator_A.jsonl` and `annotator_B.jsonl`, not from adjudicated labels.
