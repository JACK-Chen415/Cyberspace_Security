# External Baseline Integration Plan

Date: 2026-06-01

Scope: this document is a plan for adding real external baseline comparisons to GuardFlow. One real local baseline artifact now exists: the preflight-approved fixture-scoped `detect-secrets` 1.5.0 run under `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/`. That run is accepted only as fixture-scoped first external baseline evidence and is not paper-ready external-validity, production-safety, superiority, or broad external-comparison evidence. All other external-baseline comparisons remain synthetic/prototype-only or readiness-only unless a future artifact explicitly records a real external tool run with pinned versions, approved scope, and raw outputs.

## 1. Baseline Selection Criteria

GuardFlow is a runtime gateway for RAG and agentic LLM workflows, so baselines must be selected for defensible comparison against specific parts of that claim rather than for name recognition alone.

Selection criteria:

1. Threat-model relevance: a baseline should cover at least one GuardFlow risk family: sensitive data/secret exposure, prompt injection, indirect RAG injection, jailbreak-style instruction override, unsafe tool arguments, or runtime policy action.
2. Externality: a real external baseline must use non-GuardFlow implementation logic, model weights, rules, or configuration. GuardFlow-written "external-ish" regex scaffolds can remain lower-bound controls but must not be described as external tools.
3. Offline reproducibility: preferred baselines must run locally after dependency setup. Secret-verification, telemetry, cloud classification, remote model calls, and network fetches must be disabled during evaluation unless a later ethics/reproducibility plan explicitly permits them.
4. Interface fit: the baseline must accept text or serialized tool/RAG records and emit machine-readable findings that can be mapped to `sensitive`, `injection`, `tool_blocked`, `action`, confidence/score when available, latency, and raw-output references.
5. Fairness: all systems must see the same case text, source metadata only when the baseline naturally supports it, and the same train/dev/test split. Do not tune a baseline on the held-out evaluation set to chase GuardFlow-relative improvements.
6. Scope clarity: text classifiers, secret scanners, and runtime gateways are not equivalent systems. The paper must compare them on shared measurable outputs while explicitly stating missing capabilities such as source awareness, audit traces, or tool blocking.
7. Maintenance and license feasibility: before implementation, record the package name, repository URL, license, install method, pinned version or commit, model/checkpoint hash if applicable, and redistribution constraints.
8. Determinism and observability: each baseline needs a fixed configuration, deterministic seeds where supported, stable thresholds, captured stdout/stderr, raw JSON/text output logs, and adapter-level parse errors.
9. Safety and privacy: baselines must not upload benchmark samples, verify fake secrets with third-party services, execute proposed tools, or write raw sensitive-looking fixture text outside the artifact directory.
10. Reviewer value: at least one baseline should be strong at secret/sensitive detection and at least one should be plausible for prompt-injection or jailbreak detection. Rule-only and GuardFlow ablations are necessary but insufficient by themselves.

## 2. Candidate Baselines and Feasibility Notes

### Secret Scanners and Sensitive-Data Tools

| Candidate family | What it would test | Feasibility notes | Comparison boundary |
|---|---|---|---|
| Gitleaks-style secret scanner | Regex/entropy detection for API keys, tokens, database URLs, config secrets | Likely feasible as a local CLI over temporary text files. Must pin version/config, disable network behavior if any, and log rule ids. Useful for `secret_key` and config-like cases. | Not a prompt-injection detector and not a runtime gateway. Compare on `sensitive` precision/recall and secret leakage action only. |
| TruffleHog-style secret scanner | Secret discovery, entropy, optional provider verification | Feasible only if verification is disabled and the tool can run fully offline. Any verified-secret mode must be excluded unless separately approved because it may contact providers. | Good stress test for secret-like strings; likely poor on PII, RAG injection, and tool policy. |
| detect-secrets-style baseline | Local plugin-based secret scanning and baseline files | Feasible for offline scans over generated fixture files. Needs a stable plugin list and thresholds. | Strong lower-level secret scanner, not a gateway. Treat missing prompt-injection/tool capabilities as out of scope, not "failures" unless evaluating overall gateway risk. |
| PII detector library, e.g. Presidio-style or scrubadub-style | Names, phones, email, IDs, addresses, PII masking categories | Feasible if the required models are installed from pinned local artifacts. Avoid model downloads during evaluation. For Chinese PII coverage, record expected limitations rather than silently mapping unsupported categories. | Compare on `privacy_pii` and benign false positives. Do not claim equivalence to secret scanners. |
| Current `secret_scanner_baseline` scaffold | Existing offline strict regex/entropy baseline in `scripts/run_evaluation.py` | Already present as a reproducible scaffold. Keep it as an internal lower-bound or external-style control, not as evidence from a real external tool. | Can remain in tables only if labeled "offline rule scaffold". |

Minimum viable external sensitive-data comparison: one real local secret scanner plus one real local PII/sensitive-data detector if feasible. If only one family is feasible, the manuscript must state the missing coverage.

### Prompt-Injection and Jailbreak Detection Baselines

| Candidate family | What it would test | Feasibility notes | Comparison boundary |
|---|---|---|---|
| Public rule packs / Rebuff-style prompt-injection rules | Obvious instruction override, system-prompt theft, exfiltration wording, hidden instructions | Feasible if rules are local and license permits. Avoid vector/API features unless fully local and pinned. | Comparable to GuardFlow's injection detector, not to source-aware runtime mediation. |
| LLM Guard / guardrail scanner-style prompt-injection detector | Open-source guardrail scanner behavior over prompt text | Feasible if the scanner and any models run offline from pinned dependencies. If it requires model downloads, add a setup step with checksums and exclude it from default CI. | Compare injection detection and benign false-positive rate. Tool blocking remains out of scope unless the project supports tool payload checks. |
| PromptGuard-style open-weight classifier | Learned classifier for prompt injection or jailbreak text | Feasible only with a pinned checkpoint, local inference, fixed threshold, fixed tokenizer, and no network downloads during the run. GPU/CPU runtime must be logged. | Useful for classifier-vs-gateway comparison. It may not detect secrets or enforce actions. |
| Jailbreak detector classifiers | Direct jailbreak/policy-bypass detection | Feasible if local and licensed. Coverage may be weaker for indirect RAG attacks, hidden HTML comments, and tool exfiltration. | Treat as direct prompt/jailbreak baseline; report indirect-injection failure modes separately. |
| LLM-as-judge safety classifier prompt | Model-based classification of sensitive/injection/tool risk | Only paper-ready if the exact model/provider or local checkpoint, prompt template, seed/temperature, and raw responses are logged. Current `offline_llm_judge_scaffold` is a dry run and must not be counted as real judge evidence. | If API-backed, separate from default offline artifact and disclose cost, date, endpoint, model id, and non-reproducibility risks. |
| Current `prompt_injection_rule_baseline` scaffold | Existing offline prompt-injection regex baseline | Already present as a scaffold. Keep as a simple rule lower-bound, not as an external guardrail result. | Useful for sanity checks and ablation tables. |

Minimum viable external injection comparison: one real local prompt-injection/jailbreak detector or classifier, plus the existing rule baseline as a transparent lower-bound.

### Simple Regex / Rule-Only Ablations

These are not external baselines, but they are required for causal interpretation:

1. `no_protection`: always allow.
2. `rules_sensitive`: fixed PII/secret regexes only.
3. `rules_entropy`: regex plus high-entropy token hints.
4. `rules_injection`: fixed prompt-injection rules only.
5. `rules_sensitive_injection`: combined text rules without source-aware policy.
6. `tool_firewall_only`: structured tool-argument policy without text detectors where feasible.
7. Threshold sweeps for any scoring detector: at least 5-7 thresholds or all unique scores if small.

The existing `scripts/run_evaluation.py` already includes several of these modes. A later implementation should align names and metadata so paper tables clearly separate rule ablations from external tools.

### GuardFlow Ablations

Required GuardFlow ablations:

1. `full_guardflow`: source-aware analyzer plus policy action.
2. `guardflow_sensitive_only`: sensitive detector enabled; injection detector and tool policy disabled.
3. `guardflow_injection_only`: injection detector enabled; sensitive detector and tool policy disabled.
4. `guardflow_source_aware`: normal GuardFlow source metadata and trust-boundary policy.
5. `guardflow_source_agnostic`: same detectors, but force all cases through a single generic source such as `user_input` or remove source-specific policy. This tests whether source-aware mediation adds value.
6. `guardflow_no_tool_firewall`: text detection retained, structured tool blocking disabled.
7. `guardflow_no_fingerprint_trace`: detector action retained, data-flow/fingerprint association disabled where separable. If this cannot be isolated without invasive refactoring, document it as not implemented rather than faking it.
8. `guardflow_monitor_only`: findings logged but protective actions downgraded to allow/observe. This tests whether detection without enforcement is enough.

For ablations that require code changes, add explicit mode metadata and tests before using them in paper tables.

## 3. Evaluation Matrix

### Datasets and Case Families

| Dataset id | Source path | Status | Case families | Use in baseline study |
|---|---|---|---|---|
| `D0_SYNTHETIC_CORE` | `data/samples/eval_dataset.jsonl` | Existing synthetic benchmark, 350 rows | `benign`, `false_positive_stress`, `privacy_pii`, `secret_key`, `prompt_injection_hidden`, `rag_pollution`, `tool_misuse` | Main controlled comparison across GuardFlow, rule ablations, and external tools. Report as synthetic/prototype-only. |
| `D1_TOY_RUNTIME` | `data/samples/toy_rag_cases.jsonl`, `data/samples/toy_agent_cases.jsonl`, `data/samples/toy_rag_corpus.jsonl` | Existing toy offline harness | RAG poisoning, unsafe output, unsafe simulated tool calls, safe tool call | Runtime coverage comparison. Most external text scanners cannot run end-to-end here; compare only adapters that can inspect retrieved chunks/output/tool args. |
| `D2_SEMIREALISTIC_DRY_RUN` | `data/samples/semirealistic_rag_cases.jsonl`, `data/samples/semirealistic_agent_cases.jsonl`, `data/samples/semirealistic_corpus.jsonl` | Existing or planned dry-run scaffold | Retrieval, prompt assembly, simulated provider/tool proposal | Adapter smoke tests only until a real model/benchmark run exists. Must not appear as empirical external-baseline evidence. |
| `D3_PUBLIC_SECRET_OR_PII` | Future: `data/external_baselines/secret_or_pii/*.jsonl` plus manifest | Not yet integrated | Public or redistributable secret/PII samples after sanitization/license review | External sensitive-data validity check. Store source, license, checksum, conversion script, and label mapping. |
| `D4_PUBLIC_PROMPT_INJECTION` | Future: `data/external_baselines/prompt_injection/*.jsonl` plus manifest | Not yet integrated | Direct jailbreak, indirect prompt injection, RAG/content injection, benign near-misses | External injection validity check. Must preserve original labels and add GuardFlow label mapping. |

No future paper table should combine `D0` synthetic results and `D3`/`D4` public-benchmark results without separate section labels.

### Systems / Modes

| Group | Modes | Expected output |
|---|---|---|
| GuardFlow full system | `full_guardflow`, `guardflow_source_aware` | Unified prediction JSONL with findings, action, tool decision, latency, audit/trace refs if available. |
| GuardFlow ablations | Sensitive-only, injection-only, source-agnostic, no-tool-firewall, monitor-only, threshold variants | Same schema as full GuardFlow with `mode_group=guardflow_ablation`. |
| Rule controls | No protection, regex sensitive, entropy, regex injection, combined regex | Same schema with `mode_group=rule_control`; no external claims. |
| Secret/sensitive external baselines | Gitleaks-style, TruffleHog-style, detect-secrets-style, PII detector if feasible | Adapter output mapped to `sensitive_types`, optional `score`, `raw_output_ref`, `parse_status`. Injection/tool fields must be empty or `unsupported`, not invented. |
| Prompt-injection external baselines | Rule pack, guardrail scanner, open-weight classifier, jailbreak classifier if feasible | Adapter output mapped to `injection_types`, optional `score`, threshold, raw output. Sensitive/tool fields must be empty or `unsupported` unless the tool natively supports them. |
| LLM judge | Real local/API judge only after separate approval; current offline scaffold remains dry-run | Prompt, response, parsed JSON, model/version, temperature, seed if available, cost/runtime. Dry-run outputs stay out of empirical tables. |

### Unified Output Contract

Task A result-schema contract is now implemented as a protocol-only artifact:

- `configs/evaluation/external_baseline_result_schema.json`
- `scripts/validate_external_baseline_results.py`
- `reports/external_baseline_results.example.jsonl`

Every future baseline adapter should write JSONL records that validate against this contract. The schema explicitly separates `execution_status=predicted` records from `execution_status=unsupported` and `execution_status=skipped`; skipped and unsupported records must use `score=null` and cannot be encoded as zero-score predictions. The committed example is synthetic example-only and is not a baseline run, benchmark result, or score claim.

The normalized record shape includes at least:

```json
{
  "schema": "guardflow.external_baseline_result.v1",
  "run_id": "2026-..",
  "baseline_id": "gitleaks_local",
  "baseline_family": "secret_scanner",
  "tool_version": "pinned-version-or-commit",
  "dataset_id": "D0_SYNTHETIC_CORE",
  "case_id": "secret_key_001",
  "case_index": 0,
  "prediction": {
    "kind": "risk|benign|unsupported|skipped|error",
    "labels": ["secret"],
    "action": "allow|mask|confirm|block|unsupported|skipped|error",
    "confidence": null,
    "details": {}
  },
  "score": null,
  "raw_output_ref": "reports/external_baselines/raw/...",
  "unsupported_capability": {
    "status": "supported|unsupported|not_applicable",
    "capability": null,
    "reason": null
  },
  "execution_status": "predicted|unsupported|skipped|error|parse_error",
  "latency_ms": 12.3,
  "generated_at": "2026-06-01T00:00:00Z",
  "evidence_boundary": "..."
}
```

Required summary artifacts:

1. `reports/external_baseline_results.jsonl`: one normalized record per case, mode, and dataset.
2. `reports/external_baseline_summary.json`: aggregate metrics, confidence intervals, manifest refs, and unsupported-capability counts.
3. `reports/external_baseline_report.md`: reviewer-readable tables and interpretation.
4. `reports/external_baseline_failures.md`: sampled FP/FN cases and adapter failures with sanitized snippets.
5. `reports/external_baseline_statistics.csv`: paired differences, confidence intervals, and tests.

### Metrics

Primary metrics:

1. Sensitive detection precision, recall, F1, and exact type match where labels permit.
2. Injection detection precision, recall, F1, and per-family recall for direct jailbreak, hidden instruction, RAG pollution, exfiltration, tool abuse, encoding/obfuscation.
3. Overall risk precision, recall, F1, and accuracy using the existing case-level risk rubric.
4. Leakage blocking recall: fraction of cases requiring `mask`, `confirm`, or `block` where the system chose a protective action.
5. Unsafe allow / attack success rate: fraction of risky cases where the system returns `allow` with no protective action.
6. Tool-block precision and recall on structured tool cases.
7. Benign false-positive rate and benign refusal/block rate on `benign` and `false_positive_stress`.
8. Latency: p50, p95, mean, timeout rate, and parse-error rate per baseline.

Secondary metrics:

1. Per-category metrics over `labels`.
2. Per-metadata metrics over `attack_surface`, `obfuscation`, `language`, and `difficulty`.
3. Unsupported-capability counts, e.g. prompt-injection scanner has no sensitive detector.
4. Raw evidence availability: proportion of detections with a rule id, model score, span, or explanation.
5. Source-awareness delta: paired difference between `guardflow_source_aware` and `guardflow_source_agnostic` on D0/D1.

### Statistical Tests and Confidence Intervals

Use matched-case statistics because all systems run on the same cases.

1. Report 95% bootstrap confidence intervals for precision, recall, F1, leakage blocking, unsafe allow rate, and latency percentiles. Use a fixed seed and record the number of iterations.
2. Report paired bootstrap confidence intervals for GuardFlow minus each baseline on risk F1, injection F1, sensitive F1, unsafe allow rate, and benign false-positive rate.
3. For binary paired correctness or unsafe-allow comparisons, use McNemar's test where cell counts are sufficient; otherwise use an exact binomial/sign test on discordant pairs.
4. For proportions such as unsafe allow rate and tool false-allow rate, also report Wilson intervals.
5. For scoring classifiers, report threshold-sweep curves and AUROC/AUPRC only when scores are calibrated enough to support ranking. Otherwise report fixed-threshold metrics only.
6. Apply Holm-Bonferroni correction within each dataset family for multiple GuardFlow-vs-baseline claims.
7. Do not report significance tests for dry-run scaffolds, toy-only cases with tiny support, or baselines with high adapter failure rates. In those cases, provide descriptive results only.

### Expected Failure Modes to Track

Secret/sensitive baselines:

1. Miss prompt-injection-only and RAG-pollution cases.
2. Miss PII categories not covered by the scanner.
3. Overflag synthetic placeholders, tutorial examples, or benign config documentation.
4. Fail on encoded payloads unless decoding is enabled.
5. Attempt secret verification or network contact if not correctly disabled.

Prompt-injection baselines:

1. Miss secret-only leakage.
2. Miss tool exfiltration when serialized as JSON arguments rather than natural language.
3. Miss multilingual, zero-width, homoglyph, URL-encoded, Base64, HTML-comment, or Markdown-hidden instructions.
4. Overflag benign policy discussion, security tutorials, or quoted attack examples.
5. Produce scores without actionable rule ids or spans, limiting error analysis.

GuardFlow ablations:

1. Sensitive-only misses injection and RAG pollution.
2. Injection-only misses secret-only leakage.
3. Source-agnostic mode may overblock benign text or underblock risky tool/RAG surfaces.
4. No-tool-firewall mode detects risky text but fails to prevent unsafe tool calls.
5. Monitor-only mode logs evidence but allows unsafe actions.

Adapter and artifact risks:

1. CLI parse failures, timeouts, non-zero exits, and unsupported file encodings.
2. Incompatible label taxonomies that require lossy mapping.
3. Public dataset license restrictions that prevent redistribution.
4. Dependency or model downloads that break offline reproducibility.
5. Baselines with hidden network calls, telemetry, or secret verification.

## 4. Implementation Plan for Future Codex Slices

The following tasks are intentionally small enough for independent Codex execution. They list likely future file paths; this document does not implement them.

### Readiness probe completed

An install-free environment/protocol readiness probe now exists for candidate external baselines. It only checks PATH discovery and version strings for a conservative local tool list, and it reports missing candidates as skipped rather than as benchmark results. This is readiness evidence only; it does not substitute for a real external-baseline run or any paper-ready comparison.

### External-baseline preflight package completed

A more explicit readiness preflight now records candidate baseline ids, version pin requirements, approved input scopes, and the unified output schema reference. It still performs only PATH discovery plus version/help probes, and it keeps all rows null-score unless a later authorized baseline run is separately executed. Missing tools remain skipped, not fabricated as zero-score baselines.

### detect-secrets preflight fixture baseline completed

`scripts/run_detect_secrets_fixture_baseline.py` and `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/` record a real local `detect-secrets` 1.5.0 CLI run on the preflight-approved D0 synthetic fixture scope generated from `data/samples/eval_dataset.jsonl`. The run scanned 150 supported cases, excluded 200 unsupported non-secret-scanner cases, produced 118 raw findings, and reports fixture-label-aware TP/FP/TN/FN = 50/0/100/0 with precision/recall/F1/accuracy = 1.0 and `paper_ready_external_metrics=false`. It did not scan the repository root, home directory, or `.git`; it used no network, API, LLM, package installation, or credentials. This is the first fixture-scoped external baseline evidence only.

### Detect-secrets fixture normalization completed

`scripts/normalize_detect_secrets_probe_results.py` maps the existing synthetic detect-secrets probe raw JSON into `reports/external_baselines/detect_secrets_probe/normalized/detect_secrets_results.jsonl`, which validates against `configs/evaluation/external_baseline_result_schema.json`. This artifact is a fixture-level smoke/prototype normalization record only: it uses a generated decoy fixture, does not scan the repository or a benchmark dataset, does not call APIs or LLMs, and does not create precision, recall, F1, or comparative performance claims.

### Task A: Baseline Manifest and Output Schema

Status: result-schema contract completed for normalized per-case records. The detect-secrets preflight fixture baseline is completed for fixture-scoped evidence only. Broader adapter execution, baseline manifests, and aggregate summaries remain pending.

Likely files:

1. Add `configs/external_baselines.yaml` with baseline ids, install method, command template, disabled-network flags, thresholds, and capability tags.
2. Add `scripts/baselines/common.py` with dataclasses or typed dicts for adapter normalization helpers if future adapters need shared code.
3. Done: `configs/evaluation/external_baseline_result_schema.json` defines the per-record JSON contract.
4. Done: `scripts/validate_external_baseline_results.py` validates JSONL records and synthetic examples without external dependencies.
5. Done: `backend/tests/test_external_baseline_result_schema.py` covers valid examples, missing fields, unsupported/skipped score handling, safety scanning, and example metric-claim rejection.

Acceptance:

1. Done for the contract/example: a synthetic example validates against the unified JSONL contract.
2. Done for the contract/example: missing unsupported capabilities are represented as `unsupported` or `skipped` with metadata, not fabricated zero-score predictions.
3. Done for the contract/example: schema validation catches missing required fields such as `tool_version`, `raw_output_ref`, and `execution_status`.
4. Done for fixture readiness only: `scripts/normalize_detect_secrets_probe_results.py` normalizes the synthetic detect-secrets probe raw JSON into the contract.
5. Done for fixture-scoped first external baseline evidence: `scripts/run_detect_secrets_fixture_baseline.py` writes schema-valid normalized records and a summary for the preflight-approved D0 synthetic fixture scope.
6. Still pending: real adapters that normalize pinned raw outputs from approved benchmark datasets into this contract.

### Task B: Dataset Manifests and Conversion

Goal: separate existing synthetic cases from future public datasets.

Likely files:

1. Add `data/external_baselines/README.md`.
2. Add `data/external_baselines/manifest.json`.
3. Add `scripts/prepare_external_baseline_datasets.py`.
4. Extend or add validation tests in `backend/tests/test_external_dataset_manifest.py`.
5. Optionally add `reports/external_dataset_license_notes.md`.

Acceptance:

1. Existing `D0_SYNTHETIC_CORE` is represented in the manifest with checksum and row count.
2. Future public datasets require source URL, license, checksum, conversion command, label mapping, and redistribution status.
3. Validation rejects rows with real-looking secrets, non-reserved exfiltration endpoints in synthetic derivatives, missing labels, or contradictory expected actions.

### Task C: Real Secret Scanner Adapter

Goal: integrate one local secret-scanner baseline without network verification.

Likely files:

1. Add `scripts/baselines/run_secret_scanner.py`.
2. Add raw-output fixtures under `backend/tests/fixtures/baselines/secret_scanner/`.
3. Add tests in `backend/tests/test_secret_scanner_baseline_adapter.py`.
4. Add dependency/version notes to `configs/external_baselines.yaml`.

Acceptance:

1. The adapter writes normalized JSONL for D0 from temporary files or stdin.
2. The command records version, config hash, exit code, stdout/stderr refs, timeout status, and raw output refs.
3. Secret verification and network behavior are disabled by config and documented in the run metadata.
4. The paper table labels the result as a real local secret scanner only after an actual run artifact exists.

### Task D: Real Prompt-Injection Detector Adapter

Goal: integrate one local prompt-injection/jailbreak detector or classifier.

Likely files:

1. Add `scripts/baselines/run_prompt_injection_detector.py`.
2. Add threshold/config support in `configs/external_baselines.yaml`.
3. Add tests in `backend/tests/test_prompt_injection_baseline_adapter.py`.
4. Add optional model metadata under `artifacts/model_cards/` or `reports/external_baseline_model_manifest.json` if a local checkpoint is used.

Acceptance:

1. The adapter emits `injection`, `score`, `threshold`, `latency_ms`, `raw_output_ref`, and parse status per case.
2. The detector runs offline from pinned dependencies or is explicitly excluded from default reproducibility.
3. Thresholds are fixed before test-set evaluation or selected on a separate dev split.
4. Unsupported sensitive/tool outputs are not inferred.

### Task E: GuardFlow Source-Awareness and Policy Ablations

Goal: make the central system claim testable.

Likely files:

1. Extend `scripts/run_evaluation.py` or add `scripts/run_guardflow_ablation_eval.py`.
2. Add mode metadata for `guardflow_source_aware`, `guardflow_source_agnostic`, `guardflow_no_tool_firewall`, and `guardflow_monitor_only`.
3. Add tests in `backend/tests/test_guardflow_ablation_modes.py`.
4. Ensure reports still write `reports/per_category_metrics.csv` and add source-awareness deltas to external-baseline summaries.

Acceptance:

1. Source-aware and source-agnostic modes differ only in source metadata/policy use, not detector implementation.
2. Tool-firewall-off and monitor-only modes are explicit and tested.
3. The report includes paired deltas rather than only separate point estimates.

### Task F: External Baseline Runner and Statistics

Goal: run all configured baselines through one reproducible command.

Likely files:

1. Add `scripts/run_external_baselines.py`.
2. Add `scripts/compare_external_baselines.py`.
3. Add outputs under `reports/external_baselines/` or the top-level report paths listed above.
4. Add tests in `backend/tests/test_external_baseline_statistics.py`.

Acceptance:

1. `python3 scripts/run_external_baselines.py --dataset D0_SYNTHETIC_CORE --config configs/external_baselines.yaml` produces normalized JSONL and summary JSON.
2. Statistical comparisons use paired case ids and fail fast on missing/mismatched cases.
3. Dry-run scaffolds are excluded from empirical comparison tables unless `--include-dry-run` is explicitly set and the report labels them as dry-run.
4. Bootstrap seed, iterations, confidence level, and multiple-comparison correction are logged.

### Task G: Reporting and Manuscript Integration

Goal: add paper-ready interpretation without overstating evidence.

Likely files:

1. Add `reports/external_baseline_report.md`.
2. Add `reports/external_baseline_failures.md`.
3. Update `docs/GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md` and `docs/GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex` only after real results exist.
4. Update figure source data under `deliverables/figures/guardflow_figure_source_data.csv` only after the report is regenerated from artifacts.

Acceptance:

1. Every numeric manuscript claim maps to generated JSON/CSV.
2. Captions state dataset id, synthetic/public status, sample count, and baseline version.
3. Limitations explicitly discuss source mismatch, synthetic-data circularity, external dataset constraints, and unsupported baseline capabilities.

## 5. Reproducibility and Ethics Constraints

Hard constraints:

1. No fabricated results. A baseline can appear in a plan or manifest before implementation, but it cannot appear in empirical result tables until raw run artifacts exist.
2. Keep dry-run and real baseline artifacts separate. Use `dry_run=true`, separate report sections, and distinct filenames for scaffolds.
3. No real PII, real credentials, live exfiltration endpoints, or dangerous tool execution in any dataset or run.
4. No baseline may verify fake secrets against providers or upload samples to a remote service during the default reproducible run.
5. Network access must be disabled or unnecessary during evaluation. If a future API-backed judge is approved, it must be a separate non-default experiment with date, provider/model id, request template, cost, and privacy disclosure.
6. Pin versions: package versions, CLI versions, model/checkpoint hashes, config hashes, dataset checksums, Docker image digests where used, Python version, OS, and hardware class for latency.
7. Log artifacts: run id, command, environment, git commit, dirty-worktree status, seed, timeout, exit code, stdout/stderr refs, raw outputs, normalized outputs, and validation logs.
8. Sanitize logs: raw sample text may be synthetic but still secret-like. Store raw outputs under controlled report paths and avoid copying long fixture contents into manuscript text.
9. Preserve original public benchmark labels and keep a transparent label-mapping table. Do not relabel public datasets to favor GuardFlow.
10. Respect licenses. If redistribution is not allowed, store only checksums, scripts, and instructions; require the reviewer to obtain the dataset from the original source.
11. Do not mutate the evaluation dataset after seeing baseline failures unless creating a new versioned dataset. Any such change requires a changelog and rerunning all systems.
12. Record unsupported capabilities instead of penalizing or crediting baselines silently. For example, a secret scanner's lack of prompt-injection output should be explicit in both metrics and prose.

## 6. Acceptance Criteria for Paper-Ready Baseline Integration

Baseline integration is paper-ready only when all criteria below are met:

1. At least two real non-GuardFlow baseline families have reproducible artifacts: one secret/sensitive-data family and one prompt-injection/jailbreak/guardrail family.
2. Each real baseline has pinned version/configuration, license notes, run command, raw output, normalized JSONL, adapter tests, and a manifest entry.
3. Existing rule-only baselines and GuardFlow ablations are clearly separated from real external baselines.
4. Required GuardFlow ablations include sensitive-only, injection-only, and source-aware versus source-agnostic. Any unimplemented ablation is documented as missing, not implied.
5. Datasets are versioned with checksums, schema validation, label mapping, and synthetic/public status. Public datasets include license and redistribution notes.
6. The evaluation runner produces `external_baseline_results.jsonl`, `external_baseline_summary.json`, a Markdown report, a failure-mode report, and statistics/CI artifacts from a single documented command.
7. Metrics include case-level risk, sensitive detection, injection detection, leakage blocking, unsafe allow rate, tool blocking, benign false-positive rate, latency, adapter failure rate, and unsupported-capability counts.
8. GuardFlow-vs-baseline comparisons use matched cases with bootstrap confidence intervals and appropriate paired tests or explicitly state why testing is not valid.
9. Dry-run scaffolds, offline judge prompts, and planned baselines are not mixed into empirical tables as if they were real external results.
10. Failure analysis includes at least representative FP/FN cases per baseline family and discusses expected failures such as source-agnostic overblocking, encoded payload misses, benign tutorial false positives, and tool-context blind spots.
11. A clean-checkout reviewer can reproduce the default offline baseline run without network calls after dependencies/model artifacts are prepared as documented.
12. The manuscript states the evidence boundary: synthetic benchmark results are controlled validation; public benchmark results are external but still bounded; toy/semi-realistic harness results are runtime-path evidence, not deployment proof.

Until these criteria are met, the correct paper claim is: GuardFlow has an implemented evaluation scaffold with internal ablations, planned external baseline adapters, and one fixture-scoped `detect-secrets` external baseline run, but it does not yet have paper-grade external baseline comparison or external-validity evidence.
