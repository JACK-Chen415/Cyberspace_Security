# GuardFlow Technical Decisions

## ADR-001: Offline-first competition demo

Decision: GuardFlow defaults to a simulated LLM and simulated Agent tools.

Reason: The competition/demo environment should not depend on real API keys, payment accounts, network availability, or external exfiltration endpoints.

Consequence: The OpenAI-compatible endpoint is implemented as a minimal local proxy facade first, with configuration placeholders for compatible upstream providers.

## ADR-002: FastAPI + SQLite + Vue 3

Decision: Use FastAPI for the security gateway, SQLite for local audit persistence, and Vue 3/Vite for the frontend.

Reason: This stack is lightweight, easy to run locally, easy to Dockerize, and appropriate for a cybersecurity competition artifact.

Consequence: The first version favors a stable local demo over distributed production concerns.

## ADR-003: Evidence-driven detection

Decision: Every detection returns an evidence object with source label, type, severity, span, snippet, confidence, rule id, and remediation action.

Reason: Competition judging and defense Q&A require explainability, not just a final risk number.

Consequence: Frontend and reports can show why a request was masked or blocked.

## ADR-004: Dual verification strategy

Decision: Keep route-function tests for deterministic CI-style validation and shell smoke scripts for real HTTP validation.

Reason: The current sandbox blocks local socket binding and its FastAPI TestClient/ASGI transport hangs in the available borrowed environment, but the project still needs executable tests and a real-server path for normal machines.

Consequence: `pytest` verifies detectors, policy, persistence, and route functions; `scripts/smoke_test.sh` verifies HTTP endpoints once the backend is started in a normal environment.

## ADR-005: Optional bearer-token authorization

Decision: GuardFlow keeps API authorization disabled by default for local demos, and enforces `Authorization: Bearer <token>` when `GUARDFLOW_API_TOKEN` is configured.

Reason: Competition demos need zero-friction local execution, while productized deployments need a simple control that prevents accidental unauthenticated exposure.

Consequence: Tests and docs treat blank token as demo mode and nonblank token as production-style protected mode.

## ADR-006: Privacy-minimized audit storage

Decision: Audit persistence and export should store masked text, finding metadata, hashes/fingerprints, and aggregate statistics instead of raw high-risk user input wherever feasible.

Reason: GuardFlow is a leakage-prevention system; its own logs must not become a secondary sensitive-data store.

Consequence: Operational tests flag direct persistence of raw high-risk input in `audit_sessions.original_text`, serialized summaries, or export payloads as a productization gap.

## ADR-007: Operational observability without raw payload retention

Decision: Use request IDs, payload hashes, risk summaries, finding metadata, and graph edges as the primary audit correlation model.

Reason: Operators need to correlate incidents and reproduce policy decisions, but storing raw prompts and tool arguments can turn the safety product into a sensitive-data sink.

Consequence: The UI and export API emphasize session ID, request ID, payload hash, policy reasons, masked evidence, and graph paths rather than raw input.

## ADR-008: Policy and retention control plane

Decision: Expose the active policy profile, system status, dry-run analysis, and audit retention operations through explicit backend APIs and a frontend Admin page.

Reason: A mature security gateway must be operable after the live demo: operators need to know which policy/rule version made a decision, verify a policy before persisting an audit, and remove old minimized audit data.

Consequence: Audit rows now carry policy and rule version metadata, retention cleanup can be dry-run or applied, and the frontend has a control-plane surface separate from the detection workbench.

## ADR-009: Workspace-isolated runtime context

Decision: Treat `X-GuardFlow-Workspace` as the request-scoped isolation key, persist it on audits, and bind active policy profiles to workspace IDs in SQLite.

Reason: GuardFlow needs a realistic product boundary for multi-team or multi-project usage, not just a single global demo setting.

Consequence: Audit queries, policy dry-runs, retention, and active policy updates all act inside the selected workspace, while the frontend persists the current workspace locally and sends it on each request.

## ADR-010: Scoped API keys before full user management

Decision: Add scoped API-key principals through configuration before building a full user/account system.

Reason: GuardFlow needs production-like permission boundaries for demos and local deployments, but a full identity provider would add unnecessary account, secret, and network dependencies at this stage.

Consequence: `GUARDFLOW_API_KEYS` can bind tokens to workspaces and scopes; route handlers enforce scopes for analysis, audit, policy, system, and workspace operations.

## ADR-011: DB-managed keys and access-event audit before account system

Decision: Add hashed, SQLite-backed API keys and append-only access events while keeping external identity providers out of scope.

Reason: GuardFlow needs credible runtime operations for competition and local deployments, but account signup, OAuth, billing, and cloud identity would add nonessential dependencies.

Consequence: Operators can create/revoke workspace-scoped keys from the Admin page, inspect key metadata without seeing raw tokens, and review who listed/exported/deleted audits or changed policies.

## ADR-012: In-process evaluation fallback

Decision: The evaluation script first tries HTTP, then directly calls the GuardFlow analyzer in-process, and only then falls back to heuristic baselines.

Reason: The sandbox may block socket binding, but the evaluation report should still reflect the implemented GuardFlow detection pipeline when backend dependencies are installed.

Consequence: Competition reports remain reproducible on clean machines while better environments produce measured `full_guardflow` latency and effectiveness.

## ADR-013: GuardFlow-TCRG as a compatibility upgrade

Decision: Implement GuardFlow-TCRG as an additive runtime layer that enriches existing analysis responses with DataObjects, confidence-gated detection details, contextual RiskGraph nodes/edges, fingerprint traces, and tool-firewall evidence.

Reason: The project already has a working gateway, audit store, demo UI, and evaluation harness. A compatibility-first upgrade preserves runnability while making the method innovation explicit for competition defense and paper writing.

Consequence: Existing endpoints and frontend normalizers continue to work, while new `/api/analyze/session`, `/api/tool/firewall`, `/api/audits/{id}/graph`, `/api/demo/scenarios`, `/api/demo/run/{scenario_id}`, and `/api/evaluation/summary` aliases expose TCRG-specific contracts.

## ADR-014: MockReviewer by default for two-stage detection

Decision: `ENABLE_LLM_REVIEW=false` remains the default, and the second-stage detector uses a deterministic MockReviewer unless explicitly configured otherwise.

Reason: Local judging, tests, and reproducible experiments must not require real LLM keys, network access, or external services.

Consequence: The system can report LLM review ratio and two-stage behavior without transmitting prompts or secrets outside the local process.
