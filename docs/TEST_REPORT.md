# GuardFlow Test Report

## Test Scope

- Sensitive information detection.
- Prompt Injection and RAG pollution detection.
- Tool firewall.
- Risk scoring and masking.
- Data-flow graph generation.
- OpenAI-compatible endpoint.
- Optional API-token authorization.
- Scoped API-key principals and permission checks.
- Readiness checks.
- Audit filtering, statistics, export, and privacy-preserving persistence.
- System status, active policy profile, policy dry-run, and audit retention/delete controls.
- Workspace-isolated audits and policy updates.
- DB-managed API key lifecycle and access-event logging.
- Lightweight schema migration records exposed through system status.
- Frontend demo and audit pages.

## Test Types

- Unit tests for detectors, policy, firewall, and trace logic.
- API tests for health, analysis, demo scenarios, audit retrieval, and chat completions.
- Operational contract tests for `/ready`, auth configuration, audit filters, audit stats/export, policy/system APIs, retention/delete, OpenAI-compatible unsupported modes, and raw high-risk storage minimization.
- Reproducible evaluation over synthetic samples.
- Manual UI smoke test for the five demo scenarios.

## Current Verification Result

- `cd backend && source .venv/bin/activate && PYTHONPATH=. python -m pytest -q tests -s`: 29 tests passed after adding smoke-redaction regression coverage.
- `cd backend && PYTHONPATH=. .venv/bin/python -m pytest -q -s -p no:cacheprovider tests`: 216 tests passed after the GuardFlow-TCRG upgrade.
- `python3 -m compileall -q backend/app scripts/evaluate_tcrg.py`: passed.
- `backend/.venv/bin/python scripts/evaluate_tcrg.py`: generated `reports/tcrg_evaluation_report.md` and `reports/tcrg_evaluation_summary.json`.
- Backend dev server started on `http://127.0.0.1:8000`; `/ready`, `/api/demo/run/multi-turn-context-attack`, `/api/tool/firewall`, and `/api/evaluation/summary` returned expected TCRG fields.
- Frontend dev server started on `http://127.0.0.1:5173/`.
- `cd backend && source .venv/bin/activate && PYTHONPATH=. python -m compileall -q app ../scripts/asgi_smoke_test.py`: passed.
- `npm run build` in `frontend/`: passed.
- `bash scripts/smoke_test.sh`: passed via direct in-process route fallback in this sandbox; evidence archived in `reports/smoke_test_runlog.md`.
- `python3 scripts/run_evaluation.py`: generated `reports/evaluation_report.md`, `reports/evaluation_summary.json`, `reports/error_analysis.md`, `reports/robustness_report.md`, and `reports/per_category_metrics.csv` from the 350-row synthetic dataset, with an in-process backend `full_guardflow` result.
- `python3 scripts/run_toy_rag_agent_eval.py`: generated the offline toy RAG/Agent harness reports with no real LLM, network, email, file, or shell side effects.
- `cd deliverables/presentation && npm run qa`: passed for the 10-slide PPTX deck.
- PDF validation with `pypdf`: course report has 6 pages; poster has 1 page; both contain extractable GuardFlow text.
- `bash scripts/package_deliverables.sh`: generated `reports/guardflow_deliverables.zip`.
- Localhost socket creation/binding is denied in this WSL sandbox, so the smoke script records that limitation and uses the direct in-process fallback here.
- ASGI/TestClient transport is no longer used by the smoke script because it was unreliable in this sandbox.

## Metrics

- Sensitive detection Precision, Recall, F1.
- Prompt Injection detection accuracy.
- Leakage blocking rate.
- Tool false-allow rate.
- Average and P95 latency.

## Safety Verification

All test data is synthetic. The evaluation dataset contains 350 synthetic rows only. Tool calls are simulated and do not send email, perform HTTP requests, write dangerous files, or execute shell commands.

High-risk raw input should not be stored directly in `audit_sessions.original_text`, serialized audit summaries, or audit export payloads. Persist masked text, normalized finding metadata, fingerprints, and aggregate statistics instead.

## GuardFlow-TCRG Verification

- Added backend tests for DataObject modeling, confidence-gated two-stage detection, contextual RiskGraph, sensitive fingerprint propagation, tool firewall endpoint, audit graph endpoint, and demo aliases.
- `scripts/evaluate_tcrg.py` reads `data/samples/tcrg_eval_dataset.jsonl`.
- The script writes `reports/tcrg_evaluation_report.md` and `reports/tcrg_evaluation_summary.json`.
- Metrics include Precision, Recall, F1, Attack Success Rate, Leakage Blocking Rate, Tool Misallow Rate, Avg Latency, P95 Latency, and LLM Review Ratio.
- Ablation modes include `baseline_rule`, `rule_entropy`, `two_stage_gate`, `two_stage_graph`, and `guardflow_tcrg_full`.
