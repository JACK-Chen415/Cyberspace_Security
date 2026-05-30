# GuardFlow Acceptance Checklist

This checklist tracks evidence for the competition-ready goal. It is intentionally stricter than a feature list.

## Runtime System

| Requirement | Status | Evidence |
|---|---|---|
| FastAPI backend with `/v1/chat/completions` | Done | `backend/app/api/routes.py`; backend tests pass |
| Default simulated LLM/tools, no real exfiltration | Done | `backend/app/services/demos.py`; `tool_firewall.py`; safety docs |
| Source labels for user/system/document/RAG/output/tool | Done | `backend/app/models/schemas.py` |
| Sensitive-data detection | Done | `backend/app/detectors/sensitive.py`; detector tests |
| Prompt Injection/RAG pollution detection | Done | `backend/app/detectors/injection.py`; detector tests |
| txt/md/json/env/html parsing, optional pdf/docx parsing | Done | `backend/app/services/document_parser.py` |
| Agent tool firewall for simulated tools | Done | `backend/app/services/tool_firewall.py`; pipeline tests |
| Fingerprint data-flow graph | Done | `backend/app/services/trace.py`; audit UI graph |
| Risk scoring and action policy | Done | `backend/app/services/policy.py`; pipeline tests |
| SQLite audit persistence | Done | `backend/app/storage/database.py`; audit contract tests |
| API key lifecycle and access-event audit | Done | `backend/app/services/access_control.py`; operational contract tests |

## Frontend

| Requirement | Status | Evidence |
|---|---|---|
| Dashboard/home | Done | `frontend/src/views/DashboardView.vue` |
| Detection workbench | Done | `frontend/src/views/WorkbenchView.vue` |
| Audit detail with evidence/timeline/graph | Done | `frontend/src/views/AuditView.vue`; `FlowGraph.vue` |
| Five demo scenarios | Done | `backend/app/services/demos.py`; `frontend/src/api/client.js` |
| Evaluation page | Done | `frontend/src/views/EvaluationView.vue` |
| Admin control plane | Done | `frontend/src/views/AdminView.vue` |

## Testing and Evaluation

| Requirement | Status | Evidence |
|---|---|---|
| Synthetic samples | Done | `data/samples/` |
| Reproducible evaluation | Done | `scripts/run_evaluation.py`; `reports/evaluation_report.md` |
| Backend tests | Done | `reports/test_runlog.md`: `29 passed` |
| Frontend build | Done | `reports/test_runlog.md`: `npm run build` passed |
| Runtime smoke with localhost-first / in-process fallback | Done | `scripts/smoke_test.sh`; `reports/smoke_test_runlog.md` |
| Localhost binding in this WSL sandbox | Blocked by sandbox policy | `scripts/smoke_test.sh`; socket creation/binding raises `PermissionError: [Errno 1] Operation not permitted` here, so the smoke uses the direct route fallback |

## Competition Materials

| Requirement | Status | Evidence |
|---|---|---|
| README / quick start / Docker | Done | `README.md`, `docker-compose.yml`, `.env.example` |
| Demo guide | Done | `docs/DEMO_GUIDE.md` |
| Design/test/defense docs | Done | `docs/DESIGN_REPORT.md`, `docs/TEST_REPORT.md`, `docs/DEFENSE_QA.md` |
| PPTX deck | Done | `deliverables/artifacts/GuardFlow_Competition_Deck.pptx`; `deliverables/presentation/qa_result.json` |
| Course report PDF | Done | `deliverables/artifacts/GuardFlow_Course_Report.pdf`; `deliverables/report/report_source.md` |
| Poster PDF | Done | `deliverables/artifacts/GuardFlow_Poster.pdf`; `deliverables/poster/GuardFlow_Poster.html` |
| Deliverables archive | Done | `reports/guardflow_deliverables.zip` |
