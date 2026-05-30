# GuardFlow Task Breakdown

## Backend

- Create FastAPI app, CORS, settings, health endpoint, and app startup database initialization.
- Define Pydantic schemas for analysis requests, findings, policy decisions, flow graph, tool calls, audits, and OpenAI-compatible chat requests.
- Implement source labels and severity/action enums.
- Implement document parsing for txt, md, json, env, html, with optional pdf/docx best-effort parsing.
- Implement sensitive information detector:
  - Chinese phone numbers, emails, Chinese ID-like numbers, bank-card-like numbers.
  - API keys, JWT, cookies, generic tokens, database URLs, SSH private keys, `.env` key-value secrets.
  - High-entropy secret candidates with contextual keywords.
- Implement Prompt Injection/RAG pollution detector:
  - Ignore-rule instructions, system prompt theft, exfiltration, tool misuse, privilege bypass.
  - HTML comments, zero-width characters, Base64-decoded hidden payloads.
- Implement masking and normalized fingerprinting.
- Implement data-flow graph generation.
- Implement tool firewall for simulated Agent calls.
- Persist sessions, findings, flow nodes, flow edges, tool calls, policy decisions, and audit events in SQLite.
- Expose API endpoints and built-in demo scenarios.
- Add backend unit and API tests.

## Frontend

- Scaffold Vue 3 app.
- Create API client.
- Build landing/dashboard page with project positioning and architecture flow.
- Build detection workbench with text input, document upload, scenario mode, tool payload editor, result panel.
- Build demo page with five one-click scenarios.
- Build audit detail view with timeline, evidence cards, statistics, data-flow graph, and tool-call graph.
- Build evaluation page that displays generated metrics.
- Polish visual style for a cybersecurity competition demo.

## Data and Evaluation

- Create `data/samples/eval_dataset.jsonl` with simulated labeled samples.
- Create demo files for RAG injection, env leakage, RAG exfiltration, tool misuse, and trace propagation.
- Implement `scripts/run_evaluation.py`.
- Generate `reports/evaluation_report.md`.

## Documentation

- Create README with quick start, architecture, demo guide, API examples, and safety statement.
- Create `.env.example`, Dockerfile(s), docker-compose, and one-click scripts.
- Create `docs/DESIGN_REPORT.md`, `docs/TEST_REPORT.md`, `docs/PAPER_OUTLINE.md`, `docs/PRESENTATION_OUTLINE.md`, `docs/POSTER_COPY.md`, `docs/DEFENSE_QA.md`.
- Keep `docs/PROGRESS.md` and `docs/DECISIONS.md` updated after each major round.

## Acceptance Checklist

- Backend starts and `/health` returns OK.
- Frontend starts and connects to backend.
- Five demo scenarios run from the UI.
- Audit details include findings, masked content, risk score, action, graph nodes/edges, and tool records.
- Evaluation script runs and generates report.
- Tests pass.
- README and competition docs are complete enough for handoff.

