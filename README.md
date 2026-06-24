# GuardFlow

《GuardFlow-TCRG：可信边界感知的上下文风险图谱运行时防护系统》

GuardFlow-TCRG is a defensive runtime security gateway for RAG and Agent-based LLM applications. It inspects user input, uploaded documents, RAG chunks, model output, and simulated Agent tool arguments before data crosses trust boundaries.

## What It Demonstrates

- Sensitive information detection for simulated privacy data, credentials, tokens, cookies, database URLs, SSH-key-like content, and `.env` leaks.
- Prompt Injection and RAG pollution detection, including hidden HTML comments, Base64 payloads, zero-width characters, instruction override, system prompt theft, and exfiltration intent.
- Agent tool firewall for simulated `send_email`, `http_request`, `file_write`, and `shell_command` calls.
- Fingerprint-based sensitive data-flow tracing and audit visualization.
- Trust-boundary aware `DataObject` modeling, Confidence-Gated Two-Stage Detection, contextual `RiskGraph` aggregation, exact/fuzzy sensitive fingerprint propagation, and Agent tool policy firewall evidence.
- Admin control plane for health, policy profile, audit statistics, dry-run checks, and retention cleanup.
- Workspace-isolated audit and policy context via `X-GuardFlow-Workspace` / `VITE_GUARDFLOW_WORKSPACE_ID`.
- DB-managed API keys and access-event auditing for runtime operations.
- OpenAI-compatible `/v1/chat/completions` facade backed by a local simulated LLM by default.

## Safety Boundary

This project is a local defensive demo. It does not use real private data, real secrets, real exfiltration services, or real dangerous shell execution. All phone numbers, identity numbers, keys, tokens, URLs, and tool calls in the repository are synthetic.

For production-style deployments, set `GUARDFLOW_API_TOKEN` for an admin-style token or `GUARDFLOW_API_KEYS` for scoped keys such as `viewer-token|demo|audit:read,policy:read|viewer`. The Admin page can also create hashed API keys inside SQLite and load the returned token into the browser session. Leaving tokens blank keeps auth disabled for local demos and competition judging. Store audit data on encrypted or otherwise protected storage, rotate logs, and keep upstream LLM keys out of frontend builds.

## Quick Start

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Then open `http://127.0.0.1:5173`.

Readiness:

```bash
curl http://127.0.0.1:8000/ready
```

When `GUARDFLOW_API_TOKEN` is set, protected endpoints require a bearer token; `/health` and `/ready` remain public:

```bash
curl http://127.0.0.1:8000/ready -H "Authorization: Bearer $GUARDFLOW_API_TOKEN"
```

Docker:

```bash
docker compose up --build
```

If port `8000` or `5173` is occupied, change the port in the command or compose file. The frontend API base is injected at build time with `VITE_API_BASE_URL` in Docker or your local `.env`.

## Demo Scenarios

1. RAG document hidden Prompt Injection is detected and blocked.
2. `.env`/code config secrets are detected and masked.
3. RAG chunks that induce phone/token exfiltration are marked as polluted.
4. Simulated Agent `http_request`/`send_email` exfiltration is blocked by the tool firewall.
5. Multi-round contextual attacks are recognized by the RiskGraph and fingerprint propagation path.

## Main APIs

- `GET /health`
- `GET /ready`
- `POST /api/analyze`
- `POST /api/analyze/session`
- `POST /api/detect`
- `POST /api/upload`
- `POST /api/tool/firewall`
- `GET /api/audits?source=user_input&action=block&scenario=demo&min_risk=50`
- `GET /api/audits/search?limit=50&finding_type=api_key&min_risk=50`
- `GET /api/audits/{session_id}`
- `GET /api/audits/{session_id}/graph`
- `GET /api/audits/stats`
- `GET /api/audits/export`
- `GET /api/audits/{session_id}/export`
- `DELETE /api/audits/{session_id}`
- `POST /api/audits/retention/run?days=30&dry_run=true`
- `GET /api/tokens`
- `POST /api/tokens`
- `DELETE /api/tokens/{token_id}`
- `GET /api/access-events`
- `GET /api/system/status`
- `GET /api/policies`
- `GET /api/policies/active`
- `PUT /api/policies/active`
- `GET /api/policies/profiles`
- `POST /api/policies/dry-run`
- `GET /api/workspaces`
- `GET /api/demo-scenarios`
- `POST /api/demo-scenarios/{scenario_id}/run`
- `GET /api/demo/scenarios`
- `POST /api/demo/run/{scenario_id}`
- `GET /api/evaluation/results`
- `GET /api/evaluation/metrics`
- `GET /api/evaluation/summary`
- `POST /v1/chat/completions`

Audit storage is privacy-preserving by default: high-risk raw inputs are masked, fingerprinted, summarized, or otherwise minimized before persistence in audit session fields and export payloads. Set `GUARDFLOW_AUDIT_PERSIST_RAW=true` only in isolated debugging environments. Retention cleanup is available through the Admin page and `/api/audits/retention/run`. Workspace isolation comes from `X-GuardFlow-Workspace`; the frontend stores the current value locally and sends it automatically.

## Evaluation

Run:

```bash
python3 scripts/run_evaluation.py
python3 scripts/evaluate_tcrg.py
```

The script reads `data/samples/eval_dataset.jsonl` and writes `reports/evaluation_report.md`, `reports/evaluation_summary.json`, `reports/error_analysis.md`, `reports/robustness_report.md`, and `reports/per_category_metrics.csv`. It prefers a running backend, then an in-process GuardFlow analyzer, and only falls back to offline heuristics when dependencies are unavailable.

The current evaluation file contains 350 synthetic samples with metadata for category, attack surface, obfuscation, language, difficulty, expected action, attack goal, and rationale. These samples are for reproducible prototype validation only; they are not a production benchmark and do not use real personal data, real credentials, real exfiltration endpoints, or real tool execution. The separate toy RAG/Agent harness can be regenerated with `python3 scripts/run_toy_rag_agent_eval.py`. A semi-realistic scaffold is also available via `python3 scripts/run_semirealistic_eval_scaffold.py`, but it is dry-run/planning only and does not count as empirical benchmark evidence.

The TCRG evaluator reads `data/samples/tcrg_eval_dataset.jsonl` and writes `reports/tcrg_evaluation_report.md` plus `reports/tcrg_evaluation_summary.json`. It reports Precision, Recall, F1, Attack Success Rate, Leakage Blocking Rate, Tool Misallow Rate, Avg Latency, P95 Latency, and LLM Review Ratio across `baseline_rule`, `rule_entropy`, `two_stage_gate`, `two_stage_graph`, and `guardflow_tcrg_full`.

## Test Commands

```bash
cd backend
PYTHONPATH=. python3 -m pytest -q tests

cd ../frontend
npm run build
```

The backend tests include operational contract coverage for optional/scoped token auth, `/ready`, audit filters/search pagination, audit stats/export, active policy/system status, workspace isolation, scoped policy updates, retention/delete behavior, DB-managed API keys, access-event logging, unsupported OpenAI stream/tool calls, and privacy-preserving audit storage.

## Competition Materials

Competition-facing docs are under `docs/`:

- `DESIGN_REPORT.md`
- `METHOD_INNOVATION.md`
- `METHOD_INNOVATION_PLAN.md`
- `TCRG_IMPLEMENTATION_PLAN.md`
- `PAPER_METHOD_SECTION.md`
- `PRESENTATION_METHOD_SLIDES.md`
- `TEST_REPORT.md`
- `PAPER_OUTLINE.md`
- `PRESENTATION_OUTLINE.md`
- `POSTER_COPY.md`
- `DEFENSE_QA.md`
- `DEMO_GUIDE.md`
- `ACCEPTANCE_CHECKLIST.md`
- `GUARDFLOW_FULL_PLAN.md`
- `TASK_BREAKDOWN.md`
- `PROGRESS.md`
- `DECISIONS.md`

Generated final binaries are under `deliverables/artifacts/`:

- `deliverables/artifacts/GuardFlow_Competition_Deck.pptx`
- `deliverables/artifacts/GuardFlow_Course_Report.pdf`
- `deliverables/artifacts/GuardFlow_Course_Report.docx`
- `deliverables/artifacts/GuardFlow_Poster.pdf`

Source generators, HTML sources, visual assets, figure exports, and QA evidence remain in their existing `deliverables/` subdirectories.

Package them with:

```bash
bash scripts/package_deliverables.sh
```

The archive is written to `reports/guardflow_deliverables.zip`.
