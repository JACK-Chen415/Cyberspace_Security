# Held-Out Annotation Agreement Evidence Gate

- `generated_at`: `2026-06-01T14:16:35Z`
- `overall_state`: `annotation_readiness_only`
- `evidence_status`: `not_available`
- `paper_ready_human_annotation_evidence`: `false`
- `manuscript_claim_allowed`: `false`

The blank held-out template is validation-passing, but it does not contain completed independent human exports, so IAA remains unavailable and must not be cited as paper-ready evidence.

## Checks

| Check | Result |
|---|---|
| Template validation | passed |
| Annotator count | 0 |
| Sample count | 16 |
| Fields unavailable | action_label, ambiguity_flag, injection_label, sensitive_label, tool_block_label |
| Report safety scan | passed |

## Field Status

| Field | Status | Reason |
|---|---|---|
| `sensitive_label` | `not_available` | fewer_than_two_complete_annotators |
| `injection_label` | `not_available` | fewer_than_two_complete_annotators |
| `tool_block_label` | `not_available` | fewer_than_two_complete_annotators |
| `action_label` | `not_available` | fewer_than_two_complete_annotators |
| `ambiguity_flag` | `not_available` | fewer_than_two_complete_annotators |

## Required Next Steps

- Collect at least two complete independent annotator exports. IAA cannot support paper claims without two complete exports from independent annotators.
- Validate each export against the held-out annotation schema/template. Validation must confirm the export shape before any agreement calculation.
- Compute pre-adjudication agreement on the completed exports. Only pre-adjudication agreement can support a reproducible IAA claim.
- Record adjudication decisions separately from the source template and export files. Adjudication must not be conflated with the blank template or the pre-adjudication exports.

## Disallowed Claims

- human annotation quality claims
- raw agreement or Cohen's kappa claims
- paper-ready held-out IAA evidence claims
