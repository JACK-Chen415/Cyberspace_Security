# GuardFlow Progress Log

## Round 14 - GuardFlow-TCRG Method Upgrade Planning

- Inspected the existing FastAPI backend, Vue frontend, detectors, policy engine, graph tracing, audit persistence, demo scenarios, and evaluation harness.
- Added `docs/METHOD_INNOVATION_PLAN.md` and `docs/TCRG_IMPLEMENTATION_PLAN.md`.
- Recorded the compatibility-first TCRG architecture decisions in `docs/DECISIONS.md`.
- Planned the additive implementation path for DataObject modeling, confidence-gated two-stage detection, contextual RiskGraph aggregation, sensitive fingerprint propagation, Agent tool firewall evidence, frontend pages, demo aliases, evaluation, and paper materials.

## Round 15 - GuardFlow-TCRG Implementation and Verification

- Implemented TCRG schemas, DataObject construction, confidence-gated detection, MockReviewer review, contextual RiskGraph aggregation, exact/fuzzy fingerprint propagation, and Agent tool-firewall evidence.
- Added API aliases for `/api/analyze/session`, `/api/tool/firewall`, `/api/audits/{session_id}/graph`, `/api/demo/scenarios`, `/api/demo/run/{scenario_id}`, and `/api/evaluation/summary`.
- Added Method and Tool Firewall frontend pages, and expanded Workbench, Demo, Audit, and Evaluation views with TCRG outputs.
- Added `data/samples/tcrg_eval_dataset.jsonl`, `scripts/evaluate_tcrg.py`, `reports/tcrg_evaluation_report.md`, and `reports/tcrg_evaluation_summary.json`.
- Added or updated method, paper, presentation, poster, defense, README, and test-report documentation.
- Verification: backend full test suite `216 passed`, backend compile passed, TCRG evaluation regenerated, frontend `npm run build` passed, backend and frontend dev servers started on `127.0.0.1:8000` and `127.0.0.1:5173`, and HTTP smoke verified readiness, demo RiskGraph/fingerprint traces, tool firewall blocking, and evaluation summary.

## Round 0 - Baseline

- Repository inspected: empty Git repository with no application files.
- Runtime checked: Node.js and npm available; Python available; FastAPI/pytest not installed yet.
- Started from a clean scaffold suitable for a full-stack competition project.

## Round 1 - Planning Scaffold

- Added full implementation plan and task breakdown.
- Created initial directory structure for backend, frontend, docs, data, reports, and scripts.

## Round 2 - Competition Materials and Synthetic Data

- Added README, environment template, design/test/paper/PPT/poster/defense documents.
- Added synthetic sample dataset and demo payload files for RAG injection, `.env` leakage, RAG pollution, and tool exfiltration.
- Added QA and dataset review notes from parallel review tasks.

## Round 3 - Evaluation Harness

- Added stdlib-only evaluation script with offline baselines and optional backend integration.
- Generated initial `reports/evaluation_report.md` from synthetic samples.
- Added local start and smoke-test scripts.

## Round 4 - Backend and Frontend Foundation

- Implemented FastAPI backend modules for detection, Prompt Injection scanning, document parsing, policy scoring, data-flow tracing, tool firewall, SQLite audit persistence, demo scenarios, evaluation APIs, and OpenAI-compatible chat completions.
- Integrated Vue frontend with real GuardFlow backend response shapes while preserving deterministic fallback demo data.
- Updated the frontend Demo page to use the five competition scenarios exposed by the backend demo API.
- Added Dockerfiles, docker-compose, backend tests, and frontend production build.

## Round 5 - Verification

- Backend unit/route tests: `8 passed` using an existing local FastAPI-capable Python environment because dependency download was blocked by sandbox DNS restrictions.
- Backend compile check passed.
- Frontend `npm run build` passed.
- Evaluation script generated `reports/evaluation_report.md` and `reports/evaluation_summary.json`.
- Real socket smoke test could not run in this sandbox because local port binding is denied with `Operation not permitted`, and escalation for starting the dev server was rejected by the environment.

## Round 6 - Productization Contracts

- Added QA contract tests for optional API-token configuration, token-enforcement hook availability, `/ready`, audit list filters, audit stats/export, and privacy-preserving audit persistence.
- Updated operator docs and `.env.example` with `GUARDFLOW_API_TOKEN`, readiness checks, audit export/filter expectations, and production safety notes.
- Updated `scripts/smoke_test.sh` to include optional bearer-token headers and a readiness probe for hardened deployments.

## Round 7 - Productization Implementation

- Implemented optional bearer/API-token authorization, request IDs, security headers, `/ready`, payload size limits, and Trusted Host configuration.
- Added privacy-minimized audit persistence with payload hashes, masked stored summaries, redacted tool arguments, audit filtering, stats, batch export, and per-session export.
- Updated the frontend to send request IDs, support optional `VITE_GUARDFLOW_API_TOKEN`, display readiness/health, show trace metadata, filter audits, and export audit JSON.
- Verification: backend `14 passed`, frontend `npm run build` passed, evaluation script regenerated the report.

## Round 8 - Operational Smoke Coverage

- Expanded `scripts/smoke_test.sh` to cover readiness, analysis, audit stats, and audit export with optional bearer token headers.
- Connected the frontend audit center filters to backend query parameters while preserving local fallback filtering.
- Re-ran backend tests, frontend build, and evaluation generation after the productization pass.

## Round 9 - Control Plane Productization

- Added backend system status, active policy catalog/profile, policy dry-run, audit retention cleanup, and audit deletion APIs.
- Added policy/rule version metadata to analysis stats and audit rows, plus bounded audit export/list limits.
- Made `/v1/chat/completions` explicitly reject unsupported streaming and OpenAI tool-calling modes instead of pretending full compatibility.
- Added a frontend Admin control plane for readiness, policy thresholds, tool firewall settings, audit analytics, retention cleanup, and policy dry-run.
- Updated audit details with policy/rule/payload metadata and deletion support.
- Verification: backend `18 passed`, backend compile passed, frontend `npm run build` passed.

## Round 10 - Workspace Isolation and Policy Persistence

- Added workspace-scoped request context via `X-GuardFlow-Workspace` and local workspace persistence in the frontend.
- Bound audit queries, retention, policy dry-runs, and policy updates to workspace context.
- Added persisted policy profiles in SQLite with workspace-specific active profiles and validation for threshold order.
- Added policy profile listing and workspace catalog endpoints.
- Expanded contract tests to cover workspace isolation, scoped policy updates, and invalid policy rejection.
- Verification: backend tests now cover 22 contracts, frontend build passes, evaluation report regenerated.

## Round 11 - Scoped API Keys and Audit Search

- Added scoped API-key parsing via `GUARDFLOW_API_KEYS` while preserving legacy `GUARDFLOW_API_TOKEN` for admin-style local deployments.
- Added runtime principal/scopes for analysis, audit, policy, system, and workspace operations.
- Added `/api/audits/search` with cursor pagination and extended filters for risk range, time window, finding type, tool, request ID, payload hash, and policy/rule versions.
- Added lightweight schema migration records exposed in `/api/system/status`.
- Moved frontend audit loading to the new search envelope while preserving normalized fallback behavior.
- Verification: backend `26 passed`, backend compile passed.

## Round 12 - DB-Managed Keys, Access Events, and Productization Polish

- Added SQLite-backed `api_keys` and `access_events` tables with runtime indexes for audit/session search and operational logs.
- Added API key lifecycle endpoints, key hashing, one-time token return, workspace-bound revocation, and access-event logging for audit/policy/runtime operations.
- Tightened HTTP auth so database keys are honored before config keys, public paths are exact matches, and invalid presented tokens no longer fall back to anonymous access.
- Restricted workspace and policy catalog views to the current workspace unless an all-workspaces scope is present.
- Bound OpenAI-compatible chat completions to the active workspace policy.
- Added a dedicated demo guide, a test run log, and updated evaluation to prefer the running backend or in-process analyzer before offline fallback.
- Updated frontend Admin to create/revoke keys, load browser-session tokens, and show access events.
- Expanded the Demo page to show session/request metadata, policy reasons, masked output, evidence cards, data-flow paths, and tool-call summaries.
- Verification: backend `28 passed`, backend compile passed, frontend `npm run build` passed, evaluation report regenerated with in-process backend `full_guardflow`.

## Round 13 - Competition Deliverables and Acceptance Evidence

- Generated the final defense PPTX deck at `deliverables/artifacts/GuardFlow_Competition_Deck.pptx` with a PptxGenJS source and QA report.
- Generated the final course/work report PDF at `deliverables/artifacts/GuardFlow_Course_Report.pdf` with Markdown and HTML source.
- Generated the final one-page poster PDF at `deliverables/artifacts/GuardFlow_Poster.pdf`.
- Added `docs/ACCEPTANCE_CHECKLIST.md` to track evidence-backed completion status.
- Added `scripts/asgi_smoke_test.py` as a socket-free smoke path for normal local/CI environments; this sandbox's ASGI/TestClient transport times out, so HTTP/ASGI smoke remains an external-environment verification item.
- Added `scripts/package_deliverables.sh` and generated `reports/guardflow_deliverables.zip` without bundling `node_modules`.
- Verification: backend `28 passed`, backend compile passed, frontend `npm run build` passed, evaluation regenerated, PPT QA passed, PDFs validated with `pypdf`, deliverables archive produced.

## Round 14 - Defense Deck Competition Polish

- Reviewed CISCN official pages and past-material style cues: formal blue/white competition style, short conclusion titles, clear technical review evidence, and KPI-first result pages.
- Beautified `deliverables/artifacts/GuardFlow_Competition_Deck.pptx` from the PptxGenJS source with a stronger cover, clearer architecture chain, demo route, KPI-focused evaluation slide, and conclusion-oriented summary page.
- Preserved the 10-slide, 16:9, Microsoft YaHei, page-badge, and short-text QA contract.
- Verification: `npm run deck` regenerated the PPTX and passed `deliverables/presentation/qa_result.json`.

## Round 15 - Visual Asset and PDF Competition Polish

- Generated `deliverables/assets/guardflow_gateway_hero.png`, a project-specific runtime security gateway hero visual used across competition materials.
- Reworked the A3 poster layout to include the hero image, KPI cards, innovation cards, runtime flow, demo scenarios, and safety boundary in a single-page PDF.
- Extended the course report renderer with figure support and embedded the same hero visual near the abstract for a more polished paper-style handoff.
- Added a small WeasyPrint compatibility shim for the local `pydyf` version used by the available PDF generation environment.
- Updated the defense deck cover to reuse the hero visual and regenerated the PPTX.
- Verification: poster PDF is 1 page with an image object; course report PDF is 10 pages with image objects; `npm run deck` passed PPT QA.
