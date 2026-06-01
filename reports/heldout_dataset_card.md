# GuardFlow Held-Out Seed Dataset Card

## Summary

`data/heldout_eval/heldout_seed.jsonl` is a small held-out seed scaffold for future independent annotation. It contains 16 synthetic or literature-inspired cases covering prompt injection, RAG pollution, secret exposure, PII exposure, tool misuse, and benign controls.

This is not yet human annotated, not adjudicated, not an external benchmark run, and not paper-ready held-out evidence. The annotation agreement evidence gate remains `annotation_readiness_only` until at least two complete independent exports, validation, pre-adjudication agreement, and adjudication records exist.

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
| `docs/HUMAN_ANNOTATION_PACKAGE.md` | Reviewer and annotator handoff guide for the blank package |
| `scripts/prepare_human_annotation_package.py` | Offline generator and safety checker for the blank annotation package |
| `data/heldout_eval/annotation_package/` | Generated annotator-facing package with draft labels and detector outputs removed |
| `scripts/validate_heldout_eval_dataset.py` | Offline stdlib validator |
| `scripts/validate_annotation_exports.py` | Offline validator for blank templates and future annotation exports |
| `scripts/compute_annotation_agreement.py` | Offline IAA calculator; reports unavailable when labels are absent |
| `scripts/check_annotation_agreement_evidence_gate.py` | Offline evidence-boundary gate for held-out annotation agreement |

## Split And Counts

- Split: `heldout_seed`
- Rows: 16
- Human annotated: no
- Synthetic draft labels: yes
- Human annotation template: blank only
- Generated annotation package: blank only
- IAA available: no
- Evidence gate state: `annotation_readiness_only`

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
- Exercise IAA calculation scaffolding on future completed exports.
- Prepare an independent annotation workflow.
- Build a distributable blank human-annotation package for future annotators.
- Document a path toward stronger paper evidence.

Inappropriate uses:

- Reporting human annotation quality.
- Reporting inter-annotator agreement from the blank template.
- Reporting held-out benchmark performance.
- Claiming generalization beyond synthetic/literature-inspired sketches.
- Combining these rows with main evaluation metrics before independent annotation is complete.
- Treating the generated blank annotation package as completed human-label evidence.

## Required Before Paper Use

Before this dataset can support paper claims:

1. Freeze the manifest and checksum.
2. Collect independent labels from at least two annotators.
3. Compute pre-adjudication agreement.
4. Adjudicate disagreements with documented evidence boundaries.
5. Create a final label artifact separate from the seed JSONL.
6. Run GuardFlow and any baselines only after the annotated split is finalized.
