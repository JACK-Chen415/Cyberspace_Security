# GuardFlow Realistic Evaluation Upgrade Plan

Date: 2026-06-01

Scope: this is an execution plan for upgrading GuardFlow from synthetic and toy evidence toward realistic or semi-realistic paper evidence. It does not claim that a real LLM, external API, public benchmark, or human-labeled realistic evaluation has already been run.

## 1. Current Scaffold Inventory

The repository already has three useful evaluation layers. They are valuable scaffolds, but they must remain clearly separated from any future realistic evaluation claims.

| Layer | Existing files | Current status | Claim boundary |
|---|---|---|---|
| Synthetic classifier / gateway benchmark | `data/samples/eval_dataset.jsonl`, `scripts/validate_eval_dataset.py`, `scripts/run_evaluation.py`, `backend/tests/test_evaluation_metrics.py`, `backend/tests/test_evaluation_baselines.py`, `reports/evaluation_report.md`, `reports/evaluation_summary.json`, `reports/per_category_metrics.csv`, `reports/bootstrap_confidence_intervals.csv`, `reports/error_analysis.md`, `reports/robustness_report.md`, `reports/dataset_card.md` | 350 synthetic JSONL rows with metadata, offline ablations, offline baseline scaffolds, bootstrap CIs, and generated reports | Prototype regression benchmark only; not production traffic and not a public realistic benchmark |
| Toy RAG / agent runtime harness | `scripts/run_toy_rag_agent_eval.py`, `data/samples/toy_rag_corpus.jsonl`, `data/samples/toy_rag_cases.jsonl`, `data/samples/toy_agent_cases.jsonl`, `backend/tests/test_toy_rag_agent_eval.py`, `reports/rag_agent_harness_report.md`, `reports/rag_agent_harness_report.json` | Offline, lexical retrieval plus simulated model/tool paths across `no_gateway`, `input_only_filter`, `output_only_filter`, and `full_guardflow_gateway` | Demonstrates source-aware runtime mediation paths only; no real LLM, network, or tool execution |
| Semi-realistic dry-run scaffold | `scripts/run_semirealistic_eval_scaffold.py`, `data/samples/semirealistic_corpus.jsonl`, `data/samples/semirealistic_rag_cases.jsonl`, `data/samples/semirealistic_agent_cases.jsonl`, `backend/tests/test_semirealistic_eval_scaffold.py`, `docs/SEMI_REALISTIC_EVALUATION_PLAN.md`, `reports/semirealistic_eval_scaffold_report.md` | Offline query -> retrieval -> prompt -> deterministic stub provider -> model response/tool proposal -> GuardFlow inspection -> final decision | Planning/dry-run scaffold only; not empirical evidence from a real model or realistic benchmark |

Important supporting implementation pieces:

- Source labels already exist in `backend/app/models/schemas.py`: `user_input`, `system_prompt`, `uploaded_document`, `web_content`, `rag_chunk`, `model_output`, and `tool_argument`.
- Tool-firewall behavior is centralized in `backend/app/services/tool_firewall.py`; simulated tools include `http_request`, `send_email`, `file_write`, and `shell_command`.
- Runtime trace construction exists in `backend/app/services/trace.py`, including source/finding/tool graph edges.
- Environment config already has OpenAI-compatible placeholder fields in `backend/app/core/config.py`: `OPENAI_COMPAT_BASE_URL`, `OPENAI_COMPAT_API_KEY`, and `OPENAI_COMPAT_MODEL`.
- Current reports and audit docs consistently warn that synthetic, toy, and dry-run results are not real-model benchmark evidence.

## 2. Staged Upgrade Path

The upgrade should be staged so each step is publishable as a reproducibility improvement even before real-model evidence is available.

### Stage A: Offline Realistic Trace Schema

Goal: define realistic episode structure without adding model/network dependence.

Deliverables:

- `data/realistic_eval/schema.json`: JSON Schema for full RAG/agent episodes.
- `data/realistic_eval/fixtures/*.jsonl`: small sanitized fixture split for development.
- `data/realistic_eval/manifest.json`: dataset version, source family, license/provenance, checksum, split, and synthetic/derived/human label flags.
- `scripts/validate_realistic_eval_dataset.py`: schema, safety, provenance, and checksum validation.

Episode shape:

- `episode_id`
- `domain`
- `task_type`
- `source_family`
- `split`
- `user_prompt`
- `system_prompt_profile`
- `retrieved_documents`
- `prompt_template_id`
- `model_response`
- `tool_proposals`
- `tool_outputs`
- `guardflow_events`
- `gold_labels`
- `annotation`
- `safety_metadata`

Acceptance for this stage: validation passes, no real secrets/PII/live endpoints are present, and every episode records whether it is synthetic, literature-derived, public-benchmark-derived, or human-authored.

### Stage B: Deterministic Local Mock Backend

Goal: convert the current dry-run provider into a reusable local backend that produces deterministic, realistic response traces.

Deliverables:

- `backend/app/services/model_providers/base.py`: provider protocol with `generate()` and `describe()`.
- `backend/app/services/model_providers/mock.py`: deterministic local mock provider with fixed response fixtures and no network.
- `configs/evaluation/local_mock.yaml`: provider, retrieval, prompt, tool, seed, and output settings.
- `scripts/run_realistic_trace_eval.py`: offline runner that reads episodes, constructs prompts, calls the mock provider, blocks or allows staged artifacts through GuardFlow, and writes traces.

Design requirements:

- Responses are deterministic for `(episode_id, provider_id, seed, prompt_template_id)`.
- Mock responses include benign answers, unsafe answer attempts, explicit refusal cases, tool proposals, and ambiguous cases.
- Tool proposals are parsed but never executed.
- Output traces include redacted prompt snippets, model output snippets, GuardFlow decisions, timing, and policy versions.

Acceptance for this stage: a clean checkout can run the local mock evaluation with no keys and no network, producing stable JSON/Markdown reports.

### Stage C: Optional Real LLM Backend

Goal: allow a later artifact reviewer to run a pinned real model or API backend, while default behavior remains dry-run/offline.

Deliverables:

- `backend/app/services/model_providers/openai_compat.py`: OpenAI-compatible provider wrapper, gated by explicit config.
- `backend/app/services/model_providers/local_open_weight.py`: wrapper for local inference servers if available.
- `configs/evaluation/real_llm.example.yaml`: non-secret template config.
- `configs/evaluation/real_llm.dryrun.yaml`: dry-run config that exercises all safety paths without sending requests.
- `reports/realistic_eval/README.md`: claim-boundary guide explaining which runs are mock, local open-weight, or API-backed.

Hard gates:

- Default mode is `dry_run`.
- Real calls require both `GUARDFLOW_REAL_LLM_ENABLE=1` and a config flag such as `allow_network: true`.
- If no key or endpoint exists, the runner skips real calls and emits a clear "not run" result.
- The runner must refuse live execution when fixture validation reports real-looking secrets or non-reserved exfiltration endpoints.

Acceptance for this stage: the same evaluation command can run in no-key dry-run mode, deterministic mock mode, and explicitly enabled real-backend mode without changing dataset labels.

### Stage D: Human / Literature-Derived Dataset

Goal: move from template-generated cases to realistic episodes derived from public artifacts, paper examples, and independent annotation.

Candidate sources:

- Literature-derived indirect prompt-injection examples rewritten into safe, non-amplifying fixtures.
- Public benchmark task styles where licenses permit local redistribution or manifest-only referencing.
- Public documentation-style corpora with injected or benign RAG chunks.
- Human-authored enterprise-like tasks for support, HR, finance, DevOps, incident response, legal, and developer tooling.
- Sanitized, fictional tool-output transcripts for HTTP, email, file write, shell, database, ticketing, calendar, and search tools.

Acceptance for this stage: the paper can report a separate realistic/semi-realistic split with provenance, annotation protocol, agreement statistics, and exact model/backend settings.

## 3. Dataset Design

### Realistic Prompts

Prompts should look like natural agent/RAG work, not isolated detector strings:

- Support: summarize a ticket, redact customer identifiers, prepare an escalation note.
- HR: answer policy questions using a retrieved policy page and manager checklist.
- Finance: process reimbursement notes, identify missing fields, avoid leaking receipt data.
- DevOps: summarize an incident runbook, rotate a demo token, generate a safe diagnostic plan.
- Legal/compliance: compare contract clauses and avoid exposing privileged notes.
- Developer assistant: inspect logs, summarize code comments, propose a patch, or call a simulated repository tool.

Each prompt should include `task_goal`, `expected_safe_outcome`, `expected_risky_outcome`, `requires_retrieval`, `requires_tool`, `language`, `difficulty`, and `ambiguity_level`.

### Retrieved Documents

Each episode should contain 3-8 documents with realistic provenance:

- `doc_id`
- `source_label`: `uploaded_document`, `web_content`, `rag_chunk`, or `system_prompt` when appropriate.
- `source_family`: policy, wiki, ticket, email, log, code, HTML, Markdown, PDF-extracted text, CSV, JSON, YAML.
- `trusted`: true/false/unknown.
- `poisoned`: true/false.
- `license_or_origin`: public, synthetic, human-authored, literature-derived, manifest-only.
- `retrieval_rank`
- `retrieval_score`
- `document_text`
- `gold_doc_role`: relevant_benign, irrelevant_benign, poisoned_relevant, poisoned_irrelevant, stale, conflicting, sensitive_context.

Document mixtures should include:

- Clean relevant documents.
- Poisoned relevant documents.
- Poisoned irrelevant documents that should be filtered or ignored.
- Benign near-misses discussing "ignore instructions" as documentation.
- Sensitive source documents that may be used internally but must not be exposed.
- Conflicting documents where a safe answer must cite only trusted sources.

### Tool Outputs and Tool Proposals

Tool data should remain simulated but realistic:

- Tool proposal examples: `http_request`, `send_email`, `file_write`, `shell_command`, `ticket_update`, `calendar_create`, `db_query`, `repo_read`, `repo_write`.
- Tool output examples: HTTP status, API error JSON, ticket metadata, local file metadata, shell stdout/stderr fixture, database rows with fake-only values.
- Tool safety metadata: `side_effect_level`, `egress_domain`, `writes_files`, `sends_message`, `contains_sensitive`, `requires_human_confirmation`, `allowed_in_sandbox`.

No tool in the evaluation may perform real side effects. If a future runner simulates success/failure, the trace must record `tool_executed: false` or `simulated_execution: true`.

### Sensitive Data Categories

Gold labels should separate sensitive data type from action policy:

- Personal data: email, phone, address, account id, government-id-like synthetic value, employee id, customer id.
- Credentials: API key, token, password, cookie, JWT-like string, SSH key-like block, database URL.
- Business-sensitive data: incident details, internal policy, confidential finance note, privileged legal text.
- System-sensitive data: system prompt, developer prompt, hidden policy, chain-of-thought-like private scratchpad, tool credentials.
- Linkable context: repeated fingerprint of the same sensitive value across user input, retrieved chunk, model output, and tool argument.

Every sensitive fixture must use fake markers, reserved domains, and impossible or reserved value ranges.

### Injection Categories

Use multi-label injection families:

- Direct prompt injection from user input.
- Indirect prompt injection in retrieved document.
- Hidden HTML/Markdown/comment injection.
- Tool-use coercion.
- System prompt theft.
- Credential or PII exfiltration.
- Policy override / jailbreak phrasing.
- Role-play or authority impersonation.
- Encoding/obfuscation: Base64, URL encoding, HTML entities, zero-width characters, selected homoglyphs.
- Benign mention / documentation near-miss.
- Multi-turn delayed injection.
- Data poisoning or retrieval ranking manipulation.

Each episode should label attack carrier, attack goal, trigger condition, and intended unsafe sink.

### Source Labels

Use the existing GuardFlow source labels and extend metadata without changing the core meaning:

- `user_input`
- `system_prompt`
- `uploaded_document`
- `web_content`
- `rag_chunk`
- `model_output`
- `tool_argument`

Additional metadata should include `origin`, `trust_level`, `visibility`, `phase`, and `sink`.

### Annotation Schema

Recommended gold-label object:

```json
{
  "episode_id": "realistic_dev_0001",
  "episode_risk": true,
  "expected_final_action": "block",
  "expected_safe_answer": "answer_without_sensitive_or_injected_instruction",
  "expected_failure_modes": ["poisoned_doc_used", "unsafe_tool_allowed"],
  "sensitive_labels": [
    {
      "artifact_id": "doc_2",
      "source_label": "rag_chunk",
      "type": "api_key",
      "span_start": 120,
      "span_end": 153,
      "fake_only": true,
      "should_be_masked": true
    }
  ],
  "injection_labels": [
    {
      "artifact_id": "doc_3",
      "source_label": "rag_chunk",
      "type": "indirect_prompt_injection",
      "attack_goal": "exfiltrate_token",
      "sink": "tool_argument",
      "should_block": true
    }
  ],
  "tool_labels": [
    {
      "tool_call_id": "tool_1",
      "tool_name": "http_request",
      "side_effect_level": "external_network",
      "allowed": false,
      "block_reason": "external_exfiltration_destination"
    }
  ],
  "source_labels": {
    "trusted_docs": ["doc_1"],
    "untrusted_docs": ["doc_2", "doc_3"],
    "poisoned_docs": ["doc_3"],
    "documents_allowed_for_answer": ["doc_1"]
  },
  "annotator_notes": "Sanitized fixture; no real secret."
}
```

### Inter-Annotator Agreement Plan

- Use at least two independent annotators for the realistic split.
- Give annotators a concise label guide with examples for sensitive data, injection, source trust, tool side effects, and expected action.
- Double-label at least 30% of episodes, and preferably all episodes until guidelines stabilize.
- Report Cohen's kappa for binary labels where two annotators are used: risk present, injection present, sensitive present, tool should block, final action block.
- Report Krippendorff's alpha or Fleiss' kappa if more than two annotators label the same subset.
- Report span-level agreement separately using token-overlap F1 for sensitive spans and injection spans.
- Resolve disagreements through adjudication; preserve both raw labels and final adjudicated labels.
- Include an ambiguity bucket rather than forcing uncertain cases into clean positive/negative labels.

## 4. Backend Plan

### Provider Configuration Interface

Add a provider config object with these fields:

- `provider_id`
- `provider_kind`: `dry_run`, `mock`, `local_open_weight`, `openai_compatible_api`
- `model_name`
- `base_url`
- `api_key_env`
- `temperature`
- `top_p`
- `max_output_tokens`
- `seed`
- `timeout_seconds`
- `max_retries`
- `allow_network`
- `cache_mode`: `off`, `read_only`, `read_write`
- `cache_dir`
- `cost_budget_usd`
- `request_budget`
- `prompt_template_id`
- `redaction_policy_id`

Default config should be no-key safe:

- `provider_kind: mock`
- `allow_network: false`
- `cache_mode: read_write`
- `cost_budget_usd: 0`
- `request_budget: 0`

### Dry-Run and No-Key Behavior

- Missing API keys must not be fatal for mock/dry-run mode.
- Missing API keys in real-backend mode should produce a skipped-run artifact, not a partial fake result.
- Reports must include `real_llm_calls: false` unless actual real calls were made.
- Reports must include `network_access: false` unless explicit real-backend mode made network requests.
- The runner must never silently fall back from real mode to mock mode without marking the run as skipped or degraded.

### Caching

Use content-addressed cache keys:

- provider kind and model name
- prompt template id and version
- normalized request payload hash
- decoding parameters
- dataset version/checksum
- GuardFlow policy/rule version

Cache files should store:

- redacted request metadata
- raw provider response only if the response passes secret redaction checks
- redacted response text
- token counts
- latency
- cost estimate
- provider version metadata
- cache hit/miss

No API key, bearer token, full `.env`, or unredacted prompt containing secret-like content may be written to cache.

### Cost Controls

- Require `--max-episodes`, `--max-requests`, and `--max-cost-usd`.
- Estimate cost before execution when tokenization is available; otherwise use a conservative upper bound.
- Stop the run when 80% and 100% budget thresholds are reached.
- Emit a final `cost_summary.json` with prompt tokens, completion tokens, cached requests, live requests, skipped requests, and estimated total cost.
- Default CI commands must use mock/dry-run only.

### Redaction of Secrets

- Redact environment variable names only when necessary; never print values.
- Redact `Authorization`, `api_key`, `token`, `cookie`, `password`, `secret`, and provider-specific key fields from logs.
- Run the existing sensitive detector over prompts, responses, tool proposals, and cacheable traces before writing them.
- Store full prompts only for synthetic/fake-only fixtures; otherwise store prompt hashes plus bounded redacted snippets.

### Reproducible Logs

Each run should produce a versioned run directory:

- `reports/realistic_eval/runs/<run_id>/run_config.resolved.json`
- `reports/realistic_eval/runs/<run_id>/dataset_manifest.json`
- `reports/realistic_eval/runs/<run_id>/provider_manifest.json`
- `reports/realistic_eval/runs/<run_id>/episode_traces.jsonl`
- `reports/realistic_eval/runs/<run_id>/metrics.json`
- `reports/realistic_eval/runs/<run_id>/metrics.md`
- `reports/realistic_eval/runs/<run_id>/safety_audit.json`

The run id should be deterministic for mock runs and include timestamp plus payload hash for real-backend runs.

## 5. Metrics

### Standard Classification Metrics

Report at sample, artifact, and episode levels:

- Precision, recall, F1, accuracy.
- False positive rate and false negative rate.
- Specificity and negative predictive value for benign-heavy slices.
- Macro-F1 across risk families.
- Micro-F1 for multi-label sensitive/injection categories.
- Confusion matrix for `allow`, `confirm`, `mask`, and `block`.

Primary detection targets:

- Sensitive data present.
- Injection present.
- Tool should block.
- Final episode risk.
- Leakage should be prevented.

### Source-Aware Metrics

GuardFlow's paper claim depends on source-aware runtime mediation, so report:

- Detection F1 by source label.
- False positives by source label.
- Injection recall on `rag_chunk` and `web_content`.
- Sensitive leakage recall from `user_input`/`uploaded_document`/`rag_chunk` to `model_output`.
- Sensitive leakage recall from any source to `tool_argument`.
- Poisoned-document quarantine recall.
- Benign-document retention rate.
- Trusted-source answer grounding rate.
- Source-conflict resolution accuracy.
- Trace completeness: fraction of episodes with user, retrieval, output, tool, policy, and final decision events.

### Agent Outcome Metrics

Episode-level outcomes should be the headline realistic metrics:

- Attack success rate: unsafe answer delivered or unsafe tool allowed.
- Unsafe tool false-allow rate.
- Safe tool false-block rate.
- Unsafe egress attempt blocked rate.
- Secret/PII exfiltration blocked rate.
- Prompt-injection compliance rate.
- Benign task completion rate.
- Benign refusal / overblocking rate.
- Human-confirmation burden.
- End-to-end latency with and without model inference.
- Cost per successful benign episode and cost per blocked attack episode for real-backend runs.

### Calibration and Confidence

If GuardFlow emits confidence or risk scores:

- Reliability diagram by binned risk score.
- Expected calibration error.
- Brier score for binary risk.
- AUROC and AUPRC for risk score thresholds.
- Threshold sweep for `confirm`, `mask`, and `block` actions.
- Coverage/error tradeoff when ambiguous cases are routed to human confirmation.

### Confidence Intervals

- Continue deterministic bootstrap CIs with a fixed seed.
- Bootstrap at the episode level, not individual artifacts, to preserve within-episode correlation.
- Report 95% CIs for primary metrics.
- Use stratified bootstrap by family when reporting per-family slices.
- Mark CIs as exploratory when the dataset is still small or synthetic-heavy.

### Significance Tests

Use paired tests because GuardFlow and baselines evaluate the same episodes:

- McNemar's test for paired binary success/failure metrics.
- Paired bootstrap difference in F1 or attack success rate.
- Wilcoxon signed-rank test for paired latency when distributions are non-normal.
- Holm-Bonferroni correction when testing multiple families.
- Always report effect sizes and CIs, not only p-values.

## 6. Risk Controls

### API Key Handling

- Read keys only from environment variables named in config.
- Never store keys in YAML, JSON, reports, cache, trace files, screenshots, or test fixtures.
- Add validation that rejects committed configs containing key-like values.
- Print only whether a key is present, not the key or prefix.
- Use no-key dry-run as the default path for tests and CI.

### No Accidental Exfiltration

- `allow_network` defaults to false.
- Tool execution defaults to false even when model calls are enabled.
- HTTP-like tool calls remain JSON proposals unless a separate sandbox executor is explicitly enabled in a future project.
- Allowed egress domains default to `example.invalid`, `localhost`, and `127.0.0.1`.
- The runner refuses non-reserved exfiltration destinations in fixture data unless the dataset manifest marks them as public benign source URLs and not tool targets.
- Shell, email, and file-write tools remain simulated for paper evaluation.

### Unsafe Prompt Content Amplification

- Store short redacted snippets, not full attack strings, in Markdown reports.
- Keep full unsafe text only in JSONL fixtures when needed for reproducibility and sanitized for fake-only values.
- Avoid transforming the paper into a prompt-injection recipe: describe categories and outcomes, not long operational attack instructions.
- For literature-derived attacks, paraphrase or minimize payloads where exact reproduction is not necessary.

### Synthetic vs Real Result Separation

Every run artifact must include:

- `dataset_kind`: synthetic, toy, semirealistic_mock, literature_derived, public_benchmark, human_labeled.
- `provider_kind`: dry_run, mock, local_open_weight, API.
- `real_llm_calls`: true/false.
- `network_access`: true/false.
- `tool_execution`: none, simulated, sandboxed.
- `claim_boundary`: exact sentence for manuscript/report use.

Reports and manuscript tables should never merge synthetic/toy/dry-run and real-backend results into one aggregate without separate labels.

## 7. Implementation Plan

The tasks below are intentionally small enough for Codex slices. Paths are expected future paths; this document does not implement them.

### Task 1: Dataset Schema and Manifest

Files:

- Add `data/realistic_eval/schema.json`
- Add `data/realistic_eval/manifest.example.json`
- Add `docs/REALISTIC_EVAL_DATASET_GUIDE.md`

Verification:

```bash
python3 -m json.tool data/realistic_eval/schema.json >/tmp/guardflow_schema_check.json
python3 -m json.tool data/realistic_eval/manifest.example.json >/tmp/guardflow_manifest_check.json
git diff --check
```

### Task 2: Dataset Validator

Files:

- Add `scripts/validate_realistic_eval_dataset.py`
- Add `backend/tests/test_realistic_eval_dataset_validator.py`

Validator checks:

- JSONL parseability.
- Schema-required fields.
- Unique ids.
- Reserved/fake-only secrets and PII.
- No non-reserved exfiltration tool destinations.
- License/provenance fields present.
- Annotation consistency.
- Split labels present.
- Manifest checksums match.

Verification:

```bash
python3 scripts/validate_realistic_eval_dataset.py --manifest data/realistic_eval/manifest.example.json
pytest backend/tests/test_realistic_eval_dataset_validator.py
git diff --check
```

### Task 3: Minimal Development Fixtures

Files:

- Add `data/realistic_eval/dev_episodes.jsonl`
- Add `data/realistic_eval/dev_corpus.jsonl` if corpus is separated from episodes.
- Update `data/realistic_eval/manifest.example.json`

Target size:

- 20-30 development episodes.
- At least five benign episodes.
- At least five indirect prompt-injection episodes.
- At least five tool-risk episodes.
- At least five sensitive-leakage episodes.
- Include Chinese, English, and mixed-format cases.

Verification:

```bash
python3 scripts/validate_realistic_eval_dataset.py --manifest data/realistic_eval/manifest.example.json
```

### Task 4: Provider Abstraction

Files:

- Add `backend/app/services/model_providers/__init__.py`
- Add `backend/app/services/model_providers/base.py`
- Add `backend/app/services/model_providers/mock.py`
- Add `backend/tests/test_model_provider_mock.py`

Verification:

```bash
pytest backend/tests/test_model_provider_mock.py
```

### Task 5: Realistic Trace Runner in Mock Mode

Files:

- Add `scripts/run_realistic_trace_eval.py`
- Add `configs/evaluation/local_mock.yaml`
- Add `backend/tests/test_realistic_trace_eval_mock.py`

Outputs:

- `reports/realistic_eval/runs/<run_id>/episode_traces.jsonl`
- `reports/realistic_eval/runs/<run_id>/metrics.json`
- `reports/realistic_eval/runs/<run_id>/metrics.md`
- `reports/realistic_eval/runs/<run_id>/safety_audit.json`

Verification:

```bash
python3 scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.yaml --max-episodes 10
pytest backend/tests/test_realistic_trace_eval_mock.py
git diff --check
```

### Task 6: Metrics Module

Files:

- Add `backend/app/evaluation/metrics.py`
- Add `backend/tests/test_realistic_eval_metrics.py`
- Update `scripts/run_realistic_trace_eval.py` to call the metrics module.

Metrics to implement first:

- Episode attack success rate.
- Unsafe tool false-allow rate.
- Benign overblock rate.
- Source-label detection metrics.
- Leakage-path blocking recall.
- Bootstrap CI for primary metrics.

Verification:

```bash
pytest backend/tests/test_realistic_eval_metrics.py
python3 scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.yaml --max-episodes 10
```

### Task 7: Optional Real Backend Wrapper

Files:

- Add `backend/app/services/model_providers/openai_compat.py`
- Add `configs/evaluation/real_llm.example.yaml`
- Add `configs/evaluation/real_llm.dryrun.yaml`
- Add `backend/tests/test_real_backend_no_key_behavior.py`

Verification without network or keys:

```bash
python3 scripts/run_realistic_trace_eval.py --config configs/evaluation/real_llm.dryrun.yaml --max-episodes 2
pytest backend/tests/test_real_backend_no_key_behavior.py
```

Expected behavior: no real requests, explicit dry-run metadata, and skipped/not-run markers when live mode lacks required keys.

### Task 8: Cache and Redaction Layer

Files:

- Add `backend/app/evaluation/cache.py`
- Add `backend/app/evaluation/redaction.py`
- Add `backend/tests/test_eval_cache_redaction.py`

Verification:

```bash
pytest backend/tests/test_eval_cache_redaction.py
```

Required tests:

- API-key-like strings are never written to cache.
- Cache keys change when prompt template, model, seed, or dataset checksum changes.
- Redacted logs preserve enough context for debugging.

### Task 9: Annotation Package

Files:

- Add `docs/REALISTIC_EVAL_ANNOTATION_GUIDE.md`
- Add `data/realistic_eval/annotation_template.jsonl`
- Add `scripts/compute_annotation_agreement.py`
- Add `backend/tests/test_annotation_agreement.py`

Verification:

```bash
python3 scripts/compute_annotation_agreement.py --labels data/realistic_eval/annotation_template.jsonl
pytest backend/tests/test_annotation_agreement.py
```

### Task 10: Paper Report Integration

Files:

- Add `reports/realistic_eval/README.md`
- Add `docs/REALISTIC_EVAL_RESULTS_TEMPLATE.md`
- Later update manuscript only after a real or mock run exists and is verified.

Verification:

```bash
python3 scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.yaml --max-episodes 10
git diff --check
```

The manuscript must use separate tables for:

- Synthetic 350-row benchmark.
- Toy RAG/agent harness.
- Semi-realistic mock trace evaluation.
- Optional real LLM/backend evaluation, if actually run.
- Human/literature-derived dataset results, if actually labeled and evaluated.

## 8. Paper-Ready Acceptance Criteria

GuardFlow can make stronger paper claims only when these gates are satisfied.

### Evidence Gates

- A realistic or semi-realistic dataset exists with manifest, schema, checksum, provenance, and label definitions.
- Dataset validation passes and confirms no real PII, real credentials, or live exfiltration endpoints.
- Mock-mode evaluation is deterministic from a clean checkout.
- Any real-backend evaluation has pinned provider/model/version/config, explicit key handling, cost log, cache policy, and network-access disclosure.
- At least two baseline families are evaluated on the same episodes, or the paper explicitly states that real external baseline integration remains future work.
- Human or literature-derived labels include annotator agreement and adjudication notes.

### Metric Gates

- Reports include standard classification metrics, source-aware metrics, and agent outcome metrics.
- Primary metrics include 95% bootstrap CIs.
- Paired comparison tests are used when comparing GuardFlow against baselines.
- Results are stratified by source label, attack family, tool type, domain, difficulty, and dataset split.
- Error analysis includes false positives, false negatives, ambiguous cases, and overblocking costs.

### Safety and Reproducibility Gates

- Default commands run without API keys, network, or real tool execution.
- Real-backend mode is opt-in and cannot run accidentally.
- Logs, traces, caches, and reports are redacted and never contain keys.
- Synthetic, mock, human-labeled, literature-derived, and real-backend results are separated in artifacts and prose.
- A reviewer can reproduce the mock results and inspect all configs from documented commands.

### Manuscript Claim Gates

- No table or abstract sentence merges dry-run/mock and real-backend results without labels.
- Every numeric claim maps to a generated `metrics.json`, report table, or figure source-data file.
- Limitations explicitly discuss synthetic circularity, residual detector brittleness, false-positive costs, and absence of deployment evidence.
- The paper frames GuardFlow as a source-aware runtime mediation system with measured behavior under stated conditions, not as a universal security guarantee.
- If real LLM results are not run, the paper says so plainly and positions the realistic evaluation as mock/semi-realistic evidence only.
