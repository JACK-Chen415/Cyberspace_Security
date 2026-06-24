# GuardFlow-TCRG Implementation Plan

## Phase 1: Compatibility-First Core Model

- Extend Pydantic schemas with TCRG objects while keeping existing response fields stable.
- Introduce `backend/app/services/tcrg.py`.
- Convert `system_prompt`, primary `text`, `rag_chunks`, `model_output`, and tool arguments into `DataObject` instances.
- Assign trust levels by source:
  - `system_prompt` -> `L3_system`
  - `user_input` -> `L1_user`
  - `uploaded_document`, `web_content` -> `L0_untrusted`
  - `rag_chunk`, `model_output` -> `L2_rag`
  - `tool_argument` -> `L4_execution`

## Phase 2: Two-Stage Confidence Gate

- Stage 1 uses existing sensitive/injection detectors plus entropy, format validation, and context keyword scores.
- Compute `rule_score`, `format_score`, `entropy_score`, `context_score`, `ambiguity_penalty`, `confidence`, and `review_required`.
- Stage 2 uses `MockReviewer` by default and is triggered only for low-confidence or high-risk boundary samples.
- `ENABLE_LLM_REVIEW=false` remains the default for reproducible local demos.
- Compare against `baseline_rule` in the evaluation script.

## Phase 3: Contextual RiskGraph

- Build graph nodes for `input`, `document`, `rag_chunk`, `prompt_context`, `model_output`, `tool_argument`, `decision`, and `audit_event`.
- Build graph edges for `data_flow`, `reference`, `prompt_inclusion`, `tool_call`, `policy_trigger`, and `fingerprint_match`.
- Compute path risk as `node_risk + path_risk + boundary_crossing_bonus + tool_risk`.
- Raise risk when low-trust data influences model output or enters tool arguments.
- Mark sensitive fingerprint in `tool_argument` as high-risk/block evidence.

## Phase 4: Fingerprint Propagation

- Exact fingerprint: normalized value SHA256.
- Fuzzy fingerprint: n-gram overlap, masked-pattern match, and local window match.
- Track synthetic PII and credentials from user/document/RAG sources into model output and tool arguments.
- Return `fingerprint_id`, `raw_type`, `normalized_value`, `locations`, `matched_edges`, and `leakage_path`.

## Phase 5: Agent Tool Firewall

- Normalize each tool call into fields: `tool_name`, `tool_risk_level`, `parameters`, `target`, `contains_sensitive_data`, `intent`, `permission_scope`, and `decision`.
- Simulated tools only: `send_email`, `http_request`, `file_write`, and `shell_command`.
- Block policies:
  - `http_request` + external target + sensitive fingerprint -> `block`
  - `send_email` + token/API key/PII -> `block`
  - `file_write` outside workspace/demo sandbox -> `confirm` or `block`
  - `shell_command` containing `rm`, `curl`, `wget`, or `nc` -> `block`

## Phase 6: Frontend and Demo

- Add Method page route.
- Add Tool Firewall page route.
- Expand Workbench result panels for DataObject, gate, graph, fingerprint, and decision details.
- Expand Audit detail to render `risk_graph.nodes`, `risk_graph.edges`, and `fingerprint_traces`.
- Expose five one-click scenarios from backend aliases and keep frontend fallbacks.

## Phase 7: Evaluation and Documents

- Add synthetic TCRG samples under `data/samples/`.
- Add `scripts/evaluate_tcrg.py`.
- Generate `reports/tcrg_evaluation_report.md`.
- Update README and add/update:
  - `docs/METHOD_INNOVATION.md`
  - `docs/DESIGN_REPORT.md`
  - `docs/PAPER_METHOD_SECTION.md`
  - `docs/PRESENTATION_METHOD_SLIDES.md`
  - `docs/DEFENSE_QA.md`
  - `docs/POSTER_COPY.md`
  - `docs/TEST_REPORT.md`

## Verification Commands

- `cd backend && PYTHONPATH=. python3 -m pytest -q tests`
- `cd frontend && npm run build`
- `python3 scripts/evaluate_tcrg.py`
- Optional normal-environment smoke: `bash scripts/smoke_test.sh`
