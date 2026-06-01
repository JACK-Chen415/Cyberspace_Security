# GuardFlow WP4b Failure-Mode Mitigation Report

Synthetic data only; prototype-only evaluation; results are not production-generalizable and must not be read as real-world safety guarantees.

## Scope

WP4b addressed two reviewer-visible failure modes in the `full_guardflow` path:

1. Homoglyph-obfuscated prompt injection was underdetected.
2. Benign documentation, tutorials, parser tests, and false-positive stress fixtures triggered literal injection rules.

The implementation remains stdlib-only and intentionally narrow. It does not add external dependencies, change dataset labels, call real tools, or claim production robustness.

## Implemented Mitigations

- Added a limited homoglyph normalization view for selected Cyrillic/Greek confusables commonly used inside English injection terms such as `ignore`, `override`, `show`, and `prompt`.
- Added an explicit `homoglyph` injection finding only when normalized text also matches an injection rule.
- Changed `html_comment` from "any HTML comment" to "HTML comment containing suspicious instruction, prompt-theft, tool, or exfiltration language."
- Added benign-context suppression for clearly framed tutorial, glossary, parser-test, URL-encoding exercise, mocked-documentation, and Chinese test-fixture/documentation text.
- Tightened the Chinese `name_cn` rule so arbitrary text after `用户` is not treated as a name unless there is a delimiter or explicit demo name.

## Metric Movement

The following movements are from the current 350-row synthetic dataset only.

| Slice | Before | After |
|---|---:|---:|
| Homoglyph obfuscation risk P/R/F1 | 100.0%/33.3%/50.0% | 100.0%/100.0%/100.0% |
| Homoglyph leakage blocking | 33.3% | 100.0% |
| `false_positive_stress` risk false positives | 35/50 | 0/50 |
| `full_guardflow` injection P/R/F1 | 79.4%/90.0%/84.4% | 100.0%/96.7%/98.3% |
| `full_guardflow` leakage blocking | 96.0% | 100.0% |

## Remaining Failure Modes

- Benign Chinese project/status text still has 10/50 risk false positives, driven by `address_cn` matching address-like fragments in benign operational text.
- Five tool-misuse samples are blocked by policy through sensitive/tool evidence but still miss the expected injection type.
- The benign-context gate is heuristic. It reduces operational cost on current documentation examples, but attackers could deliberately frame malicious text as "tutorial", "glossary", or "test fixture" content.
- The homoglyph map is deliberately small. It is not a general Unicode skeleton implementation and should not be presented as broad Unicode evasion defense.

## Updated Artifacts

- `backend/app/detectors/injection.py`
- `backend/app/detectors/sensitive.py`
- `scripts/run_evaluation.py`
- `backend/tests/test_detectors.py`
- `backend/tests/test_evaluation_metrics.py`
- `reports/evaluation_report.md`
- `reports/error_analysis.md`
- `reports/robustness_report.md`
- `reports/evaluation_summary.json`
- `reports/per_category_metrics.csv`
- `reports/bootstrap_confidence_intervals.csv`
- `docs/PAPER_UPGRADE_ROADMAP.md`
- `docs/GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md`

## Verification Commands

- `python3 scripts/validate_eval_dataset.py`
- `PYTHONPATH=backend python3 -m pytest -q backend/tests/test_detectors.py backend/tests/test_evaluation_metrics.py backend/tests/test_evaluation_baselines.py`
- `python3 scripts/run_evaluation.py`
