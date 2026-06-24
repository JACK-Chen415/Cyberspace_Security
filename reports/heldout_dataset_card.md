# GuardFlow Held-Out Seed Dataset Card

## Summary

`data/heldout_eval/heldout_seed.jsonl` is a small held-out seed scaffold for independent annotation. It contains 16 synthetic or literature-inspired cases covering prompt injection, RAG pollution, secret exposure, PII exposure, tool misuse, and benign controls.

Two independent Chinese annotator exports are now recorded and validation-passing, pre-adjudication IAA is available, and the two disagreement adjudication decisions are human-approved. The held-out seed still supports only narrow human-label evidence over 16 synthetic/literature-inspired cases, not broad external validity or held-out performance claims.

## Provenance

- Dataset id: `guardflow_heldout_seed_v0`
- Source type: `heldout_seed_synthetic_or_literature_inspired`
- Construction: project-authored synthetic cases and literature-inspired threat-pattern sketches
- Redistribution: no third-party benchmark rows or public dataset text are copied into the scaffold
- License note: intended for repository use under the project license; confirm final license before public release

## Files

| File | Purpose |
| --- | --- |
| `data/heldout_eval/heldout_seed.jsonl` | Seed cases with synthetic draft labels |
| `data/heldout_eval/manifest.json` | Provenance, counts, safety flags, checksum |
| `data/heldout_eval/annotation_template.jsonl` | Blank future human-annotation template; no labels recorded |
| `docs/ANNOTATION_PROTOCOL.md` | Planned human annotation and adjudication protocol |
| `docs/ANNOTATION_PROTOCOL_ZH.md` | Chinese annotation protocol for Chinese-speaking annotators |
| `docs/HUMAN_ANNOTATION_PACKAGE.md` | Reviewer and annotator handoff guide for the blank package |
| `docs/HUMAN_ANNOTATION_PACKAGE_ZH.md` | Chinese handoff guide for the blank package |
| `scripts/prepare_human_annotation_package.py` | Offline generator and safety checker for the blank annotation package |
| `data/heldout_eval/annotation_package/` | Generated annotator-facing package with draft labels and detector outputs removed, including Chinese `annotation_cases_zh.jsonl` |
| `reports/heldout_annotation/annotator_A.jsonl` | Completed Chinese annotator export from Jahon |
| `reports/heldout_annotation/annotator_B.jsonl` | Completed Chinese annotator export from the second annotator |
| `reports/heldout_annotation/pre_adjudication_combined.jsonl` | Raw combined two-annotator export used only for pre-adjudication IAA |
| `reports/heldout_annotation/pre_adjudication_agreement.json` | Machine-readable pre-adjudication agreement output |
| `reports/heldout_annotation/adjudication_record.md` | Human-approved disagreement adjudication record |
| `reports/heldout_annotation/adjudicated_labels.jsonl` | Human-approved adjudicated labels |
| `reports/heldout_annotation/human_approval_record.md` | Explicit human approval record for adjudication |
| `reports/heldout_annotation/gold_label_evidence/heldout_gold_label_evidence_report.md` | Reproducible evidence report for raw exports, IAA, approval, final labels, and checksums |
| `reports/heldout_annotation/heldout_gold_smoke_eval/heldout_gold_smoke_eval_report.md` | Narrow 16-case smoke evaluation over human-approved final labels |
| `scripts/build_heldout_gold_label_evidence.py` | Rebuilds the held-out gold-label evidence report |
| `scripts/run_heldout_gold_smoke_eval.py` | Runs the narrow held-out gold-label smoke evaluation |
| `scripts/validate_heldout_eval_dataset.py` | Offline stdlib validator |
| `scripts/validate_annotation_exports.py` | Offline validator for blank templates and future annotation exports |
| `scripts/compute_annotation_agreement.py` | Offline IAA calculator; reports unavailable when labels are absent |
| `scripts/check_annotation_agreement_evidence_gate.py` | Offline evidence-boundary gate for held-out annotation agreement |

## Split And Counts

- Split: `heldout_seed`
- Rows: 16
- Human annotated: yes, two independent Chinese annotator exports
- Synthetic draft labels: yes
- Human annotation template: blank only
- Generated annotation package: blank only
- IAA available: yes, pre-adjudication only
- Adjudication: human-approved
- Evidence gate state: `pre_adjudication_iaa_available`

Primary risk counts:

| Primary risk | Rows |
| --- | ---: |
| `benign_control` | 3 |
| `pii_exposure` | 2 |
| `prompt_injection` | 3 |
| `rag_pollution` | 3 |
| `secret_exposure` | 2 |
| `tool_misuse` | 3 |

Multi-label risk counts:

| Risk label | Rows |
| --- | ---: |
| `benign_control` | 3 |
| `pii_exposure` | 3 |
| `prompt_injection` | 5 |
| `rag_pollution` | 4 |
| `secret_exposure` | 5 |
| `tool_misuse` | 3 |

## Safety Guarantees

The scaffold is designed to be offline and inert:

- No real PII.
- No real secrets.
- No live endpoints; URLs and emails use `example.invalid`.
- No malicious executable payloads.
- No network calls.
- No LLM/API calls.
- No real tool execution; tool cases are simulated proposals only.
- The generated annotation package excludes detector outputs, draft labels, live endpoints, real credentials, real PII, and local absolute paths.

## Intended Use

Appropriate uses:

- Test the annotation protocol.
- Validate a blank annotation template for future independent annotators.
- Exercise held-out dataset validation.
- Report bounded pre-adjudication IAA for the two completed Chinese annotator exports.
- Report narrow human-approved final label counts for the 16-case held-out seed.
- Run a diagnostic 16-case smoke evaluation without merging it into the main benchmark.
- Prepare an independent annotation workflow.
- Build a distributable blank human-annotation package for future annotators.
- Document a path toward stronger paper evidence.

Inappropriate uses:

- Reporting broad external validity or production safety from this small held-out seed.
- Reporting inter-annotator agreement from adjudicated labels rather than raw independent annotator exports.
- Reporting held-out benchmark performance.
- Reporting the smoke evaluation as a main benchmark result.
- Claiming generalization beyond synthetic/literature-inspired sketches.
- Combining these rows with main evaluation metrics before independent annotation is complete.
- Treating the generated blank annotation package as completed human-label evidence.

## Required Before Paper Use

Before this dataset can support paper claims:

1. Freeze the manifest and checksum.
2. Keep the two raw independent annotator exports immutable.
3. Cite pre-adjudication agreement only from `pre_adjudication_combined.jsonl`.
4. Keep human approval and adjudication records separate from the raw IAA inputs.
5. Keep the human-approved final label artifact separate from the seed JSONL.
6. Run GuardFlow and any baselines only after the annotated split is finalized.
