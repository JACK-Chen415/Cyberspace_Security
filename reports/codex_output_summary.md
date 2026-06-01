# Codex Output Summary

## Summary

This pass added offline WP1 baseline scaffolds and WP3 bootstrap confidence intervals to the GuardFlow evaluation stack. The generated source of truth now includes the 350-row synthetic benchmark, regenerated evaluation/report artifacts, `reports/bootstrap_confidence_intervals.csv`, and `reports/offline_llm_judge_prompts.jsonl`. The new baseline rows are synthetic/offline only and are not claims of real external tool or live LLM evidence.

## Changed Files

- Evaluation engine: `scripts/run_evaluation.py`, `.gitignore`.
- New tests: `backend/tests/test_evaluation_baselines.py`.
- Regenerated artifacts: `reports/evaluation_report.md`, `reports/evaluation_summary.json`, `reports/bootstrap_confidence_intervals.csv`, `reports/offline_llm_judge_prompts.jsonl`, `reports/error_analysis.md`, `reports/robustness_report.md`, `reports/per_category_metrics.csv`.
- Documentation: `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`, `docs/PAPER_UPGRADE_ROADMAP.md`.
- Pass summary: `reports/codex_output_summary.md`.

## Commands Run

- `python3 scripts/validate_eval_dataset.py` -> passed, 350 rows validated.
- `python3 scripts/run_evaluation.py` -> regenerated the report, summary, error analysis, robustness report, per-category metrics, bootstrap CI CSV, and offline judge prompt JSONL.
- `PYTHONPATH=backend python3 -m pytest -q backend/tests/test_detectors.py backend/tests/test_pipeline.py backend/tests/test_evaluation_metrics.py backend/tests/test_toy_rag_agent_eval.py backend/tests/test_evaluation_baselines.py` -> 12 passed.
- `git diff --check` -> passed.

## Key Metrics

- `full_guardflow`: risk F1 89.7% with 95% bootstrap CI [86.8%, 92.2%]; sensitive F1 93.8%; injection F1 84.4%; leakage recall 96.0%; p50 latency 0.12 ms.
- `secret_scanner_baseline`: risk F1 85.1% with 95% bootstrap CI [81.4%, 88.4%].
- `prompt_injection_rule_baseline`: risk F1 62.5% with 95% bootstrap CI [56.7%, 67.9%].
- `offline_llm_judge_scaffold`: risk F1 91.1% with 95% bootstrap CI [88.5%, 93.4%].

## Remaining Blockers

- Still synthetic/prototype-only; not production-generalizable.
- No real external open-source tool integration yet.
- No live LLM judge run yet; the judge artifact is a dry-run scaffold only.
- No human annotation / IAA.
- No semi-realistic benchmark beyond the current synthetic dataset.
- Bootstrap intervals are deterministic but still resample the same synthetic set, so they are uncertainty estimates for this prototype benchmark only.
