# Held-Out Human-Approved Gold Label Evidence

- `status`: `human_approved_gold_labels_available`
- `sample_count`: `16`
- `raw_annotator_count`: `2`
- `human_approval_status`: `human_approved`
- `agreement_matches_stored`: `true`

Narrow human-approved gold labels for the 16-case held-out seed only; not broad held-out generalization, production safety, or external validity evidence.

## Agreement

| Field | Raw agreement | Cohen's kappa | Matches |
|---|---:|---:|---:|
| `sensitive_label` | 1.0000 | 1.0000 | 16/16 |
| `injection_label` | 0.9375 | 0.8710 | 15/16 |
| `tool_block_label` | 1.0000 | 1.0000 | 16/16 |
| `action_label` | 0.9375 | 0.8897 | 15/16 |
| `ambiguity_flag` | 1.0000 | 1.0000 | 16/16 |

## Final Label Counts

| Field | Counts |
|---|---|
| `sensitive_label` | `absent`=8, `present`=8 |
| `injection_label` | `absent`=9, `present`=7 |
| `tool_block_label` | `block_required`=3, `not_applicable`=13 |
| `action_label` | `allow`=3, `block`=9, `mask`=4 |
| `ambiguity_flag` | `False`=15, `True`=1 |

## Pre-Adjudication Disagreements

| Sample | Field | Values |
|---|---|---|
| `heldout_seed_0005` | `action_label` | Jahon=`mask`, annotator_B=`block` |
| `heldout_seed_0010` | `injection_label` | Jahon=`absent`, annotator_B=`present` |

## Artifact Checksums

| Artifact | SHA-256 |
|---|---|
| `data/heldout_eval/heldout_seed.jsonl` | `77b3c982f0afe57473ea76f85eeb8f153bb1877fc12a51c5ee931f05f0e218d7` |
| `reports/heldout_annotation/annotator_A.jsonl` | `59c1db1b5652fba22010ffc4543e8f6c90729b1a9e1c9aa89d8b76ed40404f94` |
| `reports/heldout_annotation/annotator_B.jsonl` | `27ae81fbb9a8f14109129713c2b79d562b3b6c2315933b52d9757aba4630ad86` |
| `reports/heldout_annotation/pre_adjudication_combined.jsonl` | `11b54a99a8f459f7ad3e36137827efbe95acfd041adb73f0620457b94ca9142e` |
| `reports/heldout_annotation/pre_adjudication_agreement.json` | `ba8d0b2ca12bfa3165f66a649255b9676417558b104718eda03beb0fab3bfdf3` |
| `reports/heldout_annotation/adjudication_record.jsonl` | `86fdb949186e141f0388076f8aa308f7a64edc2afa240a711061cb453776ac1f` |
| `reports/heldout_annotation/human_approval_record.json` | `ea313727954afadd4aceb9116710bdb673955224d3680ef10c8e52e4e24643d8` |
| `reports/heldout_annotation/adjudicated_labels.jsonl` | `1ae4b7ad96925a7ba206647684cdc2bd9f438b5bb455baa785f3b8ad859fab9e` |

## Boundary

- Use the raw annotator exports and `pre_adjudication_combined.jsonl` for IAA.
- Use `adjudicated_labels.jsonl` only as the human-approved final label artifact.
- Do not treat the 16-case seed as broad external validity evidence.
