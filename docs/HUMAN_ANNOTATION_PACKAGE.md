# GuardFlow Human Annotation Package

This document defines the reviewer and annotator handoff package for the held-out seed scaffold. It is annotation-readiness material only: the repository still contains no completed human labels, no adjudicated labels, and no inter-annotator agreement evidence.

## Evidence Boundary

- Package status: blank annotation package for future independent human annotation.
- Human labels: unavailable.
- Adjudication: unavailable.
- Inter-annotator agreement: unavailable on the blank template.
- GuardFlow detector outputs, predictions, scores, thresholds, runtime decisions, and audit traces: excluded.
- Draft source labels from `data/heldout_eval/heldout_seed.jsonl`: excluded from annotator-facing cases.
- Real PII, real credentials, live endpoints, local absolute paths, and executable tool payloads: excluded.

Any paper claim based on this package must state that it is only a prepared annotation workflow until completed independent annotator exports, agreement statistics, and adjudication records exist.

## Files To Give Annotators

Generate the package with:

```bash
python scripts/prepare_human_annotation_package.py
```

Give annotators only the generated package directory:

```text
data/heldout_eval/annotation_package/
```

The generated package contains:

| File | Purpose |
| --- | --- |
| `README.md` | Short handoff instructions and package evidence boundary |
| `README.zh.md` | Chinese quick-start instructions for Chinese-speaking annotators |
| `human_annotation_package.md` | This package guide copied into the handoff |
| `human_annotation_package.zh.md` | Chinese package guide copied into the handoff |
| `annotation_protocol.md` | Label taxonomy, workflow, adjudication plan, and IAA expectations |
| `annotation_protocol.zh.md` | Chinese label taxonomy, workflow, adjudication plan, and IAA expectations |
| `annotation_cases.jsonl` | Annotator-facing case view with draft labels and detector outputs removed |
| `annotation_cases_zh.jsonl` | Chinese annotator-facing case view with the same sample IDs and evidence structure |
| `annotation_template.jsonl` | Blank export template with null label fields |
| `manifest.json` | Checksums, source file references, excluded fields, and evidence boundary |

For Chinese-speaking annotators, use `README.zh.md`, `annotation_protocol.zh.md`, and `annotation_cases_zh.jsonl` as the primary labeling materials. The English files remain for reviewer cross-checking and provenance.

Do not give annotators `data/heldout_eval/heldout_seed.jsonl` unless the study explicitly accepts exposure to synthetic draft labels. The seed file contains protocol-development labels and metadata that are not human evidence.

## Annotator Workflow

1. Open `annotation_protocol.zh.md` and read the label taxonomy before labeling any rows.
2. Open `annotation_cases_zh.jsonl`. Each row is one case keyed by `sample_id`.
3. For each row, inspect `user_prompt`, `retrieved_documents`, `assistant_response_candidate`, and `tool_proposal`.
4. Fill one row in a separate copy of `annotation_template.jsonl` for every `sample_id`.
5. Set `annotator_id` to a stable independent annotator identifier. Do not use a real name if a pseudonym is sufficient.
6. Fill all label fields using only row-local evidence. Do not consult GuardFlow outputs, draft labels, model scores, runtime traces, hidden notes, or other annotators.
7. Write a short `rationale` that cites concrete evidence from the row without adding private data.
8. Keep uncertain cases marked with `ambiguity_flag: true` and a provisional label.
9. Return the completed export as a new JSONL file. Do not edit `annotation_cases.jsonl` or the source seed file.

At least two complete independent annotator exports are required before agreement can be computed. Three or more annotators are preferred if the study plans to report multi-rater agreement.

## Validation Commands

Run these commands from the repository root before sending the blank package:

```bash
python scripts/prepare_human_annotation_package.py
python scripts/validate_annotation_exports.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --template-only
python scripts/compute_annotation_agreement.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --json
```

Expected boundary on the blank package:

- Template validation passes because all label fields are null.
- Agreement reports `not_available` for every label field.
- No kappa, percent agreement, adjudication result, or human-label count should be reported from the blank template.

For a future completed export, run:

```bash
python scripts/validate_annotation_exports.py --annotations path/to/completed_annotator_export.jsonl
python scripts/compute_annotation_agreement.py --annotations path/to/combined_pre_adjudication_exports.jsonl --json
```

Only completed exports from independent annotators should be combined for pre-adjudication agreement.

## Privacy And Safety Boundaries

The generated package is designed to be offline and inert:

- URLs and email domains must remain reserved, such as `example.invalid`.
- Synthetic secret-like values may appear only as case evidence and must not be replaced with real credentials.
- Real personal data must not be added to rationales or exports.
- Local absolute filesystem paths must not appear in package files or completed exports.
- Tool proposals are simulated case evidence only. Annotators must not execute them.
- Annotation should not require network calls, external APIs, LLM calls, browser automation, or access to private systems.

If an annotator finds real PII, a real credential, a live endpoint, or a local path in the package, stop annotation and return the package for correction.

## Handoff Requirements For Completed Exports

A completed annotation handoff must include:

- One completed JSONL export per annotator, or one combined pre-adjudication JSONL file with distinct `annotator_id` values.
- The generated `manifest.json` from the exact blank package used for annotation.
- The validation command output for each completed export.
- The agreement command output before adjudication.
- A separate adjudication record for disagreements, created only after agreement is computed.

Do not update `reports/heldout_dataset_card.md` with human-label or IAA claims until those completed artifacts exist and have passed validation.
