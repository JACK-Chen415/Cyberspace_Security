# GuardFlow Verification Run Log

Verified on 2026-05-30.

## Environment

- Node.js: `v22.22.3`
- Python: `Python 3.12.3`
- Backend venv Python: `Python 3.12.3`

## Commands

- `cd backend && source .venv/bin/activate && PYTHONPATH=. python -m pytest -q tests -s`
  - Result: `29 passed`
- `cd backend && source .venv/bin/activate && PYTHONPATH=. python -m compileall -q app`
  - Result: passed
- `npm run build` in `frontend/`
  - Result: passed
- `python3 scripts/run_evaluation.py`
  - Result: generated `reports/evaluation_report.md`
- `python3 deliverables/report/generate_report.py`
  - Result: generated `deliverables/artifacts/GuardFlow_Course_Report.pdf`
- `python3 deliverables/poster/generate_poster.py`
  - Result: generated `deliverables/artifacts/GuardFlow_Poster.pdf`
- `cd deliverables/presentation && npm run qa`
  - Result: passed for `deliverables/artifacts/GuardFlow_Competition_Deck.pptx`
- `bash scripts/package_deliverables.sh`
  - Result: generated `reports/guardflow_deliverables.zip`
- `bash scripts/smoke_test.sh`
  - Result: passed via direct in-process route fallback after recording `PermissionError: [Errno 1] Operation not permitted` for localhost socket creation/binding; evidence archived in `reports/smoke_test_runlog.md`
- `cd backend && source .venv/bin/activate && PYTHONPATH=. python -m pytest -q tests -s`
  - Result: `29 passed`
- `cd backend && source .venv/bin/activate && PYTHONPATH=. python -m compileall -q app ../scripts/asgi_smoke_test.py`
  - Result: passed

## 2026-05-30 Visual Polish Addendum

- `python3 scripts/generate_visual_assets.py`
  - Result: generated `deliverables/assets/guardflow_gateway_hero.png`
- `python3 deliverables/poster/generate_poster.py`
  - Result: generated one-page `deliverables/artifacts/GuardFlow_Poster.pdf` with an embedded image object
- `python3 deliverables/report/generate_report.py`
  - Result: generated 10-page `deliverables/artifacts/GuardFlow_Course_Report.pdf` with embedded image objects
- `cd deliverables/presentation && npm run deck`
  - Result: regenerated `deliverables/artifacts/GuardFlow_Competition_Deck.pptx`; PPT QA passed
- `pypdf` artifact inspection
  - Result: poster pages=1/images=1; report pages=10/images=10

## 2026-06-01 Research Package Integration Addendum

- `python3 scripts/validate_eval_dataset.py`
  - Result: validated 350 synthetic-only JSONL samples with metadata and reserved/example-domain safety checks.
- `python3 scripts/run_evaluation.py`
  - Result: generated `reports/evaluation_report.md`, `reports/evaluation_summary.json`, `reports/error_analysis.md`, `reports/robustness_report.md`, and `reports/per_category_metrics.csv` from 350 synthetic-only JSONL samples.
- `python3 scripts/run_toy_rag_agent_eval.py`
  - Result: generated `reports/rag_agent_harness_report.md` and `reports/rag_agent_harness_report.json` with no real LLM, network, email, file, or shell side effects.

## Notes

- The evaluation report prefers a running backend, then an in-process GuardFlow analyzer, and only falls back to offline heuristics if dependencies are unavailable.
- Current evaluation data uses 350 synthetic-only JSONL rows; it does not include real personal data, credentials, exfiltration endpoints, or real tool execution.
- `scripts/smoke_test.sh` now self-starts in live localhost mode when socket access is available and otherwise falls back to direct in-process route calls with the same synthetic endpoint checks.
- This WSL sandbox still denies localhost socket creation/binding, so the archived smoke evidence uses the direct route fallback rather than a live server.
