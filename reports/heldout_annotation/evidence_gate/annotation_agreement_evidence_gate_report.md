# Held-Out Annotation Agreement Evidence Gate

- `generated_at`: `2026-06-12T08:21:18Z`
- `overall_state`: `human_approved_adjudicated_heldout_seed`
- `evidence_status`: `human_approved_adjudication_available`
- `paper_ready_human_annotation_evidence`: `false`
- `manuscript_claim_allowed`: `true`

Completed independent annotator exports are validation-passing, pre-adjudication agreement is available, and the adjudication record is human-approved. This supports narrow human-label evidence for the 16-case held-out seed, but it does not support broad held-out generalization or external validity claims.

## Checks

| Check | Result |
|---|---|
| Template validation | passed |
| Annotator count | 2 |
| Sample count | 16 |
| Fields unavailable | none |
| All fields available | true |
| Report safety scan | passed |

## Field Status

| Field | Status | Reason |
|---|---|---|
| `action_label` | `available` | raw=0.937500; kappa=0.889655; matches=15/16 |
| `ambiguity_flag` | `available` | raw=1.000000; kappa=1.000000; matches=16/16 |
| `injection_label` | `available` | raw=0.937500; kappa=0.870968; matches=15/16 |
| `sensitive_label` | `available` | raw=1.000000; kappa=1.000000; matches=16/16 |
| `tool_block_label` | `available` | raw=1.000000; kappa=1.000000; matches=16/16 |

## Required Next Steps

- Keep the two independent annotator exports immutable. Pre-adjudication agreement must remain reproducible from the raw exports.
- Keep adjudicated labels separate from the raw exports and agreement file. Adjudicated labels are final labels, not IAA inputs.
- Expand the held-out set before making strong evaluation claims. The current human-approved labels cover only the 16-case held-out seed.

## Claim Boundary

- Allowed: bounded pre-adjudication IAA values when computed from the raw independent exports.
- Allowed: human-approved adjudicated labels when a human approval record is provided.
- Disallowed: paper-ready external validity, production safety, or broad held-out generalization from the 16-case seed.
- Disallowed: recomputing IAA from adjudicated labels.
