# GuardFlow Deliverables

This directory stores competition-facing artifacts generated from the repository.

## Expected Artifacts

- `artifacts/GuardFlow_Competition_Deck.pptx`: defense presentation deck.
- `artifacts/GuardFlow_Course_Report.pdf`: course paper / work report.
- `artifacts/GuardFlow_Course_Report.docx`: editable course paper / work report.
- `artifacts/GuardFlow_Poster.pdf`: one-page project poster.
- `assets/guardflow_gateway_hero.png`: project visual used by the poster, report, and deck.

`artifacts/` is reserved for final generated competition binaries. Source generators, HTML sources, figure exports, source data, and QA records stay in their purpose-specific sibling directories.

## Regeneration

- Visual asset: `python scripts/generate_visual_assets.py` with Pillow available.
- Poster: `python deliverables/poster/generate_poster.py` with WeasyPrint available.
- Course report: `python deliverables/report/generate_report.py` with WeasyPrint available.
- Defense deck: `cd deliverables/presentation && npm run deck`.
- Evaluation report: `python3 scripts/run_evaluation.py`
- Package archive: `bash scripts/package_deliverables.sh`

All materials use synthetic data only and must not contain real secrets, real PII, or real external exfiltration endpoints.
