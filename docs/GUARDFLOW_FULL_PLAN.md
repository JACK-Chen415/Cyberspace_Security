# GuardFlow Full Plan

## 1. Project Goal

GuardFlow is a defensive runtime security gateway for RAG and Agent-based LLM applications. It sits between an AI application and the underlying model API, inspects all data crossing trust boundaries, assigns risk scores, masks or blocks unsafe content, and records an auditable data-flow graph.

The competition version focuses on five verifiable outcomes:

- Detect sensitive information in user input, uploaded documents, RAG chunks, model output, and tool arguments.
- Detect Prompt Injection and RAG document pollution, including hidden instructions, HTML comments, Base64 payloads, and zero-width characters.
- Simulate Agent tool calls and block dangerous exfiltration attempts without executing real network, email, file, or shell operations.
- Track sensitive fragments with normalized fingerprints and visualize their propagation path.
- Provide reproducible demo scenarios, evaluation scripts, and competition-ready documentation.

## 2. Architecture

Frontend:

- Vue 3 + Vite single-page application.
- Pages: landing dashboard, detection workbench, demo scenarios, audit detail, evaluation report.
- Visuals: SVG/CSS data-flow graph, evidence cards, timeline, statistics panels.

Backend:

- FastAPI service with OpenAI-compatible `/v1/chat/completions`.
- SQLite persistence through SQLAlchemy.
- Feature modules: gateway, document parser, sensitive detector, injection detector, tool firewall, data-flow tracer, policy engine, audit API, evaluation API.

Data:

- Synthetic samples under `data/samples/`.
- SQLite database under `backend/guardflow.db` by default.
- Generated reports under `reports/`.

## 3. Runtime Flow

1. Client submits text, optional document, RAG chunks, and optional tool call simulation.
2. Backend parses document content and labels every source as one of: `user_input`, `system_prompt`, `uploaded_document`, `web_content`, `rag_chunk`, `model_output`, `tool_argument`.
3. Sensitive detector extracts fake privacy data, credentials, tokens, database strings, cookies, SSH keys, `.env` secrets, and high-entropy candidates.
4. Injection detector checks instruction override, system prompt theft, exfiltration, tool abuse, authorization bypass, hidden content, Base64 payloads, and zero-width characters.
5. Flow tracer normalizes sensitive fragments into fingerprints and creates nodes/edges across input, document, prompt, model output, and tool parameters.
6. Policy engine computes a 0-100 risk score from sensitive severity, exposure location, attack intent, and tool danger.
7. Action is selected: `allow`, `confirm`, `mask`, or `block`.
8. Audit record is persisted and returned to the frontend.

## 4. API Surface

- `GET /health`: liveness and version.
- `POST /api/analyze`: main detection endpoint.
- `POST /api/upload`: parse and analyze a file.
- `GET /api/audits`: list recent audits.
- `GET /api/audits/{session_id}`: audit detail with findings, timeline, graph, and tool records.
- `GET /api/system/status`: gateway readiness, limits, audit statistics, and active policy metadata.
- `GET /api/policies/active`: active policy and tool-firewall profile.
- `POST /api/policies/dry-run`: evaluate a payload without audit persistence.
- `POST /api/audits/retention/run`: dry-run or apply audit retention cleanup.
- `GET /api/demo-scenarios`: return built-in demo scenario payloads.
- `POST /api/demo-scenarios/{scenario_id}/run`: run a scenario and persist the audit.
- `GET /api/evaluation/results`: latest evaluation summary if generated.
- `POST /v1/chat/completions`: OpenAI-compatible minimal chat endpoint with simulated model output and GuardFlow controls.

## 5. Implementation Phases

Phase 1: Stable Foundation

- Scaffold backend, frontend, docs, sample data, and scripts.
- Implement detectors, risk policy, masking, storage, and demo scenarios.
- Build frontend pages that exercise all backend flows.

Phase 2: Evaluation and Reports

- Add synthetic evaluation dataset.
- Implement reproducible metrics script and generated Markdown report.
- Add backend tests for detectors, policy, tracing, tool firewall, and API endpoints.

Phase 3: Competition Polish

- Improve visual hierarchy and demo storytelling.
- Fill design report, test report, paper outline, PPT outline, poster copy, and defense Q&A.
- Run end-to-end smoke checks and fix failures.

## 6. Safety Boundaries

- No real exfiltration.
- No real shell execution.
- No real credentials or personal data.
- Demo tools only simulate `send_email`, `http_request`, `file_write`, and `shell_command`.
- All sample secrets, identity numbers, phone numbers, and tokens are synthetic.
