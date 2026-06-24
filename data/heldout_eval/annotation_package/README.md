# GuardFlow Human Annotation Package

This generated package contains 16 blank held-out annotation cases. It is annotation-readiness material only: no human labels, adjudication results, IAA statistics, detector outputs, draft labels, GuardFlow predictions, runtime outputs, real PII, real credentials, live endpoints, or local absolute paths are included.

## Files

- `human_annotation_package.md`: package guide and handoff requirements.
- `human_annotation_package.zh.md`: Chinese package guide for Chinese-speaking annotators.
- `annotation_protocol.md`: label taxonomy and annotation workflow.
- `annotation_protocol.zh.md`: Chinese label taxonomy and annotation workflow.
- `annotation_cases.jsonl`: annotator-facing cases with draft labels removed.
- `annotation_cases_zh.jsonl`: Chinese annotator-facing case view with the same sample IDs and evidence structure.
- `annotation_template.jsonl`: blank export template with null label fields.
- `manifest.json`: checksums, source references, excluded fields, and evidence boundary.

## Validation

From the repository root:

```bash
python scripts/prepare_human_annotation_package.py --check-only
python scripts/validate_annotation_exports.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --template-only
python scripts/compute_annotation_agreement.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --json
```

Agreement must report unavailable on this blank template. Completed human exports are required before any IAA or adjudication claim exists.
