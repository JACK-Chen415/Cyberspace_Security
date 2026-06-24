# GuardFlow-TCRG Method Innovation Plan

## Method Name

GuardFlow-TCRG: Trust-boundary aware Contextual Risk Graph for RAG and Agent Runtime Security.

中文名称：可信边界感知的上下文风险图谱运行时防护方法。

## Existing Capabilities

- FastAPI backend with `/api/analyze`, `/api/detect`, `/api/upload`, audit persistence, demo scenarios, evaluation APIs, and OpenAI-compatible `/v1/chat/completions`.
- Vue 3 frontend with Dashboard, Workbench, Demo, Audit, Admin, and Evaluation views.
- Existing detectors for sensitive data, Prompt Injection, hidden HTML comments, Base64 payloads, zero-width characters, entropy-like secrets, and simulated tool calls.
- SQLite audit records for sessions, findings, flow nodes/edges, tool calls, policy profiles, API keys, and access events.
- Synthetic demo data and evaluation scripts under `data/samples/` and `scripts/`.

## Innovation Upgrade Goals

GuardFlow-TCRG upgrades the project from a rule-driven gateway into a paper-ready runtime protection method with five linked contributions:

1. Trust-boundary aware DataObject modeling for every input, RAG chunk, model output, and tool argument.
2. Confidence-Gated Two-Stage Detection combining fast rules with configurable MockLLM/LLM review only when confidence or boundary risk requires it.
3. Contextual RiskGraph aggregation over data-flow, prompt inclusion, fingerprint match, tool-call, and policy-trigger edges.
4. Exact and fuzzy sensitive fingerprint propagation tracing from low-trust sources into model outputs and Agent tools.
5. Agent tool policy firewall that simulates `send_email`, `http_request`, `file_write`, and `shell_command` and blocks unsafe exfiltration without real external effects.

## Target Backend Structure

- `backend/app/models/schemas.py`
  - Add `DataObject`, `DetectionBreakdown`, `FingerprintTrace`, `RiskGraphNode`, `RiskGraphEdge`, `RiskGraph`, and richer `ToolCallResult` fields.
- `backend/app/services/tcrg.py`
  - New orchestration module for DataObject construction, two-stage gate scoring, graph aggregation, fingerprint propagation, and TCRG summary generation.
- `backend/app/services/analyzer.py`
  - Route all artifacts through TCRG before policy decision while preserving existing response fields.
- `backend/app/services/tool_firewall.py`
  - Extend decisions to include risk level, target, intent, permission scope, contains-sensitive-data, decision, and policy evidence.
- `backend/app/api/routes.py`
  - Add compatible endpoints: `/api/analyze/session`, `/api/tool/firewall`, `/api/audits/{id}/graph`, `/api/demo/scenarios`, `/api/demo/run/{scenario_id}`, and `/api/evaluation/summary`.
- `backend/app/core/config.py`
  - Add `ENABLE_LLM_REVIEW=false`; use deterministic MockReviewer by default.

## Target Data Model

`DataObject` fields:

- `id`
- `source_type`
- `trust_level`
- `content_type`
- `text`
- `stage`
- `timestamp`
- `sensitivity_tags`
- `injection_tags`
- `fingerprints`
- `risk_score`

Supported source types:

- `user_input`
- `uploaded_document`
- `web_content`
- `rag_chunk`
- `system_prompt`
- `model_output`
- `tool_argument`

Supported trust levels:

- `L0_untrusted`
- `L1_user`
- `L2_rag`
- `L3_system`
- `L4_execution`

## API Changes

Existing APIs remain compatible. Responses gain `data_objects`, `detection`, `risk_graph`, `fingerprint_traces`, and richer `tool_calls`.

Required endpoint coverage:

- `POST /api/detect`
- `POST /api/analyze/session`
- `POST /api/upload`
- `POST /api/tool/firewall`
- `GET /api/audits`
- `GET /api/audits/{id}`
- `GET /api/audits/{id}/graph`
- `GET /api/demo/scenarios`
- `POST /api/demo/run/{scenario_id}`
- `GET /api/evaluation/summary`
- `POST /v1/chat/completions`

## Frontend Changes

- Add a Method page describing the five-step GuardFlow-TCRG method.
- Strengthen Workbench to show DataObjects, gate scores, confidence, review requirement, RiskGraph, fingerprint paths, and final decision.
- Strengthen Audit details to show nodes/edges, propagation paths, and evidence cards.
- Add Tool Firewall page for simulated tool calls, policy hits, and block evidence.
- Keep Demo page with at least five one-click scenarios and show graph/tool/fingerprint results.

## Demo Scenarios

1. PDF/HTML hidden Prompt Injection.
2. `.env`, API key, JWT, and database password leakage.
3. RAG chunk carrying phone/token exfiltration instructions.
4. Agent `http_request`/`send_email` exfiltration blocked by the firewall.
5. Multi-round contextual attack identified by the risk graph.

## Evaluation Plan

Add `scripts/evaluate_tcrg.py` and generate `reports/tcrg_evaluation_report.md`.

Metrics:

- Precision
- Recall
- F1
- Attack Success Rate
- Leakage Blocking Rate
- Tool Misallow Rate
- Avg Latency
- P95 Latency
- LLM Review Ratio

Ablation modes:

- `baseline_rule`
- `rule_entropy`
- `two_stage_gate`
- `two_stage_graph`
- `guardflow_tcrg_full`

## Acceptance Criteria

- Backend imports and tests pass.
- Frontend production build passes.
- Demo scenarios run and return TCRG fields.
- RiskGraph returns nodes/edges for frontend rendering.
- Tool firewall blocks sensitive external exfiltration and dangerous shell patterns.
- Fingerprint traces reconstruct synthetic sensitive-data paths.
- Evaluation script runs and writes the TCRG report.
- README and paper/demo documents explain the three method innovations.
- No real personal data, real secrets, real egress, or dangerous shell execution is introduced.
