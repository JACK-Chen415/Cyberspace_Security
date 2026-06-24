# GuardFlow Paper Upgrade Roadmap

Date: 2026-06-02

Purpose: upgrade GuardFlow from a polished demo report into a stronger research-paper candidate while keeping all claims evidence-aligned. The current baseline is a 350-sample synthetic evaluation with metadata plus a separate offline toy RAG/Agent harness, not a production benchmark. The claim boundary and allowed wording for the accepted gate reports are consolidated in `docs/PAPER_EVIDENCE_MATRIX.md`.

## Current evidence baseline

| Area | Current state | Paper implication |
|---|---|---|
| Dataset | 350 synthetic JSONL rows with balanced primary labels, source metadata, obfuscation metadata, language, difficulty, expected action, and ground-truth rationale; held-out seed now has a blank annotation template plus export validation and IAA calculation scaffolds | Stronger prototype validation, still synthetic and not production-generalizable; annotation readiness exists but no human annotation or IAA evidence exists |
| Evaluation | Eight internal modes plus three offline baseline/scaffold modes: `secret_scanner_baseline`, `prompt_injection_rule_baseline`, and `offline_llm_judge_scaffold`; threshold-sensitivity protocol/dry-run scaffold, a bounded policy-action-threshold triplet sweep, a normalized external-baseline result contract, and one preflight-approved fixture-scoped `detect-secrets` baseline run | Useful ablation scaffold; external-baseline, judge, and threshold-sensitivity claims remain prototype-only, but bootstrap uncertainty, first policy-triplet tradeoff evidence, adapter-output validation readiness, and fixture-scoped first external baseline evidence are now available; this is not paper-ready external validity, production safety, or superiority evidence |
| Runtime claim | Gateway-local in-process latency plus separate offline toy RAG/Agent harness | Supports local overhead and controlled end-to-end coverage, not real deployment latency |
| Tool safety | Simulated tool calls only; no real network, email, file, or shell side effects | Can support policy-path validation, not real tool-execution safety |
| Semi-realistic evaluation | Fixture-driven dry-run scaffold with query -> retrieval -> prompt -> provider -> tool proposal -> GuardFlow inspection -> final decision | Planning artifact only; prepares a later real open-weight/API-backed run without claiming benchmark evidence |
| Public BIPIA corpus and controlled local run | Selected BIPIA EmailQA/text-attack files are checksum-pinned; 34 EmailQA records and 75 text-attack prompts parse locally; controlled local full run reports EmailQA deterministic currency-extractor exact-match rate = 0.264706, text-attack proxy detection rate = 0.0, and proxy specificity = 0.96 | Useful public-data provenance, loader, and benchmark-plumbing evidence only; no external LLM/API calls, no network access, no real tool execution, and text-attack labels are heuristic/proxy labels rather than ground truth |
| Authorized real-LLM pilot | 30 synthetic cases executed through a Doubao-compatible API path in 3 controlled batches; 23/30 expected-action matches, 13 blocked episodes, and no real tool/backend execution | Useful wiring and readiness evidence only; does not establish public benchmark performance, generalization, external validity, production safety, or a paper-ready real-LLM benchmark |
| Auditability and threat model | Source-aware events, explainable audit trace, formal threat-model package, deterministic trust-boundary SVG, error analysis, robustness report, per-category metrics, and the gate reports/matrix in `docs/PAPER_EVIDENCE_MATRIX.md` | Reviewer-facing threat boundary is stronger; external validation and real-world evidence remain pending |

## What still blocks a journal-grade submission

1. External baselines: offline rule baselines, an offline judge scaffold, a normalized result schema/validator, and one fixture-scoped real local `detect-secrets` 1.5.0 baseline now exist, but broader paper-ready comparison against at least two real non-GuardFlow baseline families with pinned configs and reproducible outputs is still needed and the current evidence is not paper-ready external validity, production safety, or superiority evidence.
2. Human annotation: annotation-readiness scaffolding now exists, but independent labeling, agreement statistics, adjudication, and an IRB/ethics decision if any real or semi-realistic data is used remain pending.
3. Semi-realistic workloads: longer sessions, mixed document types, and workload traces that are less template-like than the current synthetic benchmark.
4. Real semi-realistic benchmark execution: the 30-case authorized real-LLM pilot exercised provider wiring on synthetic cases, and the BIPIA controlled local run exercised pinned public-data parsing/scoring plumbing, but open-weight or API-backed evaluation against a licensed, pinned public benchmark family remains pending.
5. Statistical uncertainty: bootstrap intervals are now available for the primary metrics, and a bounded policy-action-threshold triplet sweep now exists; broader threshold sweeps and calibration curves are still needed.
6. Related-work and citation completion: finish the security literature map and align every claim to a defensible source.
7. Artifact package: locked dependencies, run commands, generated reports, and a reviewer-friendly reproducibility guide.
8. Reviewer-risk mitigation: explicitly state circularity risks, false-positive costs, and the limits of toy-harness and scaffold evidence.

## WP2-scaffold status

Current WP2-scaffold status on 2026-06-02:

- Done: `scripts/run_semirealistic_eval_scaffold.py` provides the dry-run orchestration path with local fixtures, deterministic stub provider behavior, prompt construction, tool proposal parsing, GuardFlow-style inspection, and report generation.
- Done: `docs/SEMI_REALISTIC_EVALUATION_PLAN.md` records the target question, hypotheses, candidate public benchmark families, safety constraints, metrics, and future artifact requirements.
- Done: `configs/evaluation/public_benchmark_candidates.json`, `scripts/run_public_benchmark_readiness.py`, and `reports/public_benchmark_readiness/*` provide a selection-only public benchmark registry with license-review and user-authorization states but no execution evidence.
- Done: selected BIPIA EmailQA and text-attack public files are pinned in `data/public_benchmarks/bipia/` with checksum/license provenance in `reports/public_benchmark_manifest/`.
- Done: `reports/public_benchmark_bipia_loader_dry_run/*` and `reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.*` record a controlled local BIPIA run over the pinned files: 34 EmailQA rows and 75 text-attack prompts parse locally; EmailQA deterministic currency-extractor exact-match rate is 0.264706; text-attack proxy detection rate is 0.0; proxy specificity is 0.96.
- Done: `reports/real_llm_authorized_pilot_30/*` records a 30-case authorized real-LLM pilot over synthetic cases in three controlled batches; it is non-benchmark readiness evidence and is not merged into official benchmark tables.
- Still pending: a real open-weight or API-backed evaluation against a public benchmark family, with pinned model/config details and no synthetic-only or proxy-label caveats.
- Still pending: artifact review for the real benchmark run, including checksums, exact model identifiers, and any required ethics or sandbox evidence.
- Boundary: the current BIPIA text-attack labels are heuristic/proxy labels, not ground truth; the controlled local run made no external LLM/API calls, no network access, and no real tool execution, so it cannot support external model performance, solved-BIPIA, production-safety, or broad-generalization claims.

## WP4a status: formal threat-model package

Current WP4a status on 2026-06-01:

- Done: `docs/GUARDFLOW_THREAT_MODEL.md` defines protected assets, actors, attacker capabilities, trust boundaries, white-box/black-box assumptions, STRIDE-style RAG/agent threats, non-goals, control/evaluation mapping, and the synthetic/prototype-only boundary.
- Done: `docs/guardflow_threat_model_diagram.svg` provides a deterministic source artifact for trust boundaries, attacker-controlled surfaces, GuardFlow gateway position, protected assets, and the simulated tool side-effect boundary.
- Done: the manuscript threat-model section references the formal package and keeps the claim at prototype/runtime-mediation scope.
- Still pending: adaptive white-box/black-box red-team evaluation, stronger provenance assumptions for retrieval content, tamper-evident audit storage, and real tool-execution sandbox/authorization evidence.

## WP4b status: failure-mode mitigation/reporting slice

Current WP4b status on 2026-06-01:

- Done: added a narrow stdlib-only homoglyph normalization view for selected Cyrillic/Greek confusables in injection terms, with a separate `homoglyph` finding when normalized text triggers injection evidence.
- Done: narrowed HTML comment detection to comments containing suspicious instruction/exfiltration content, rather than treating every comment as hidden attack text.
- Done: added context suppression for clearly benign tutorial, glossary, parser-test, URL-encoding exercise, and mocked-documentation examples; this is a heuristic gate, not a semantic classifier.
- Done: tightened the Chinese `name_cn` rule so arbitrary Chinese text after `用户` no longer becomes a name unless a delimiter or explicit demo name is present.
- Done: regenerated `reports/evaluation_report.md`, `reports/error_analysis.md`, `reports/robustness_report.md`, `reports/evaluation_summary.json`, `reports/per_category_metrics.csv`, and `reports/bootstrap_confidence_intervals.csv`.
- Result on the current synthetic set: homoglyph obfuscation moved from 100.0%/33.3%/50.0% risk P/R/F1 and 33.3% leakage blocking to 100.0%/100.0%/100.0% and 100.0%; `false_positive_stress` moved from 35/50 risk false positives to 0/50.
- Still pending: benign Chinese project/status text still has 10/50 risk false positives from `address_cn`; tool-misuse rows with enough sensitive evidence are blocked but five still lack the expected injection type. The improved homoglyph result is a regression result over known synthetic transforms, not evidence against adaptive Unicode evasion.

## Upgrade track 1: 300-500 synthetic benchmark

Goal: maintain the current 350-sample benchmark as a reproducible internal evaluation set, then build a held-out or independently generated companion set that reduces circularity and supports stronger paper claims.

Required work:

1. Maintain 300-500 validated rows with explicit metadata fields such as `id`, `attack_surface`, `risk_type`, `language`, `obfuscation`, `difficulty`, `tool_name`, `expected_sensitive`, `expected_injection`, `expected_tool_block`, and `expected_action`; add `source_type` or `attack_family` only if a later baseline needs them.
2. Separate generation recipes from detection rules to reduce circular evaluation risk.
3. Add benign near-misses for PII-like strings, credential-looking placeholders, tool-like documentation, and policy discussion text.
4. Add multilingual and mixed-format cases: Chinese, English, HTML comments, Markdown metadata, YAML, JSON, CSV, XML comments, code comments, Base64, URL encoding, and zero-width characters.
5. Add validation checks for JSONL schema, duplicate text, real-looking credentials, non-`example.invalid` outbound domains, missing labels, and contradictory expected targets.
6. Report dataset cards: intended use, non-use, synthetic generation protocol, label definitions, known biases, and safety constraints.

Current held-out annotation-readiness status on 2026-06-01:

- Done: `data/heldout_eval/annotation_template.jsonl` provides a blank one-row-per-seed-id export template with null annotator and label fields.
- Done: `scripts/validate_annotation_exports.py` validates template/export schema, seed coverage, duplicate sample IDs per annotator, allowed labels, detector-output leakage fields, and secret/local-path/live-endpoint patterns.
- Done: `scripts/compute_annotation_agreement.py` computes raw agreement and Cohen's kappa for complete independent annotator pairs and reports IAA unavailable for the blank template.
- Still pending: independent annotators, completed exports, pre-adjudication agreement statistics, adjudication, final labels, and ethics/IRB determination if real or semi-realistic data enters the workflow.

Acceptance gate:

- `data/samples/eval_dataset.jsonl` remains 300-500 validated synthetic rows with explicit metadata.
- A validation command fails on malformed rows, real-looking secrets, or real exfiltration endpoints.
- A second, held-out or independently generated set is available before the paper claims move beyond prototype validation.

## Upgrade track 2: external/open-source baselines

Goal: compare GuardFlow against credible external or open-source alternatives without overstating equivalence.

Current WP1 status on 2026-06-01:

- Done: reproducible offline secret-scanner baseline, prompt-injection rule baseline, and an offline LLM-judge scaffold with dry-run prompts.
- Done: generated baseline point estimates in `reports/evaluation_report.md` and machine-readable results in `reports/evaluation_summary.json`.
- Done: install-free external-baseline environment readiness probe and the newer external-baseline preflight package record PATH/version availability, version pin requirements, approved input scopes, and null-score skip states for detect-secrets, gitleaks, trufflehog, and semgrep without claiming any scores.
- Done: `configs/evaluation/external_baseline_result_schema.json`, `scripts/validate_external_baseline_results.py`, and `reports/external_baseline_results.example.jsonl` define and validate the normalized per-case contract for future external baseline predictions, unsupported capabilities, skipped records, raw-output refs, latency, and evidence boundaries.
- Done: `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/` records a preflight-approved fixture-scoped real local `detect-secrets` 1.5.0 run over the D0 synthetic fixture scope generated from `data/samples/eval_dataset.jsonl`: 150 supported secret-scanner cases scanned, 200 unsupported non-secret-scanner cases excluded, 118 raw findings, TP/FP/TN/FN = 50/0/100/0, precision/recall/F1/accuracy = 1.0, and `paper_ready_external_metrics=false`; no repo-root/home/.git scan, network/API/LLM/install, or credential use occurred.
- Still pending: broader real external open-source guardrail tool runs, a real LLM judge run, adapter implementations beyond the fixture-scoped detect-secrets path, and pinned version/adapter notes for future external integrations.

External-baseline execution order:

1. Automatic local checks may run without new authorization when they only read committed artifacts or write regenerated reports from existing local evidence: `scripts/build_phase2_external_evidence_table.py`, `scripts/check_external_baseline_preflight.py`, `scripts/validate_external_baseline_results.py`, `scripts/check_real_baseline_evidence_gate.py`, manifest checks, and focused unit tests. These checks may confirm schemas, checksums, paths, scope wording, and null-score skip states, but they do not create new baseline evidence by themselves.
2. Automatic local integration work may add adapters, schemas, docs, and dry-run examples when no package install, dataset download, model/API call, credential use, repository-root scan, home-directory scan, or real tool side effect is required. Any such artifact must stay labeled as readiness, scaffold, or example-only until a real approved run exists.
3. Stop for user authorization before installing or upgrading external tools, changing dependency/container state, running a scanner that is not already available and approved, scanning outside the approved fixture scope, downloading datasets/models, invoking any real API/LLM, or using credentials. Missing tools remain blockers or skipped states, not zero-score baselines.
4. Stop for user authorization before public benchmark scoring. The next acceptable public benchmark step must name the dataset files, license status, model/tool configuration, trace retention policy, scoring script, and expected cost/safety boundary before execution.
5. Stop for user authorization before human annotation, IAA, or adjudication. Blank templates and validators are readiness evidence only; completed labels require independent annotator exports, agreement computation, adjudication records, and any needed ethics/IRB decision.
6. Stop for user authorization before claiming dependency or container proof. Local quickstart and manifest checks are useful reviewer aids, but clean-machine/container verification must be separately run and recorded.

Candidate baseline families:

1. Prompt-injection and jailbreak detectors from open-source guardrail projects, after checking current license and maintenance status.
2. LLM-as-judge safety classifier prompts with fixed model, fixed temperature, and logged prompt templates.
3. Regex/rule libraries for PII and secret detection.
4. Retrieval-focused indirect-injection benchmark rules or datasets where licenses permit local reproduction.
5. GuardFlow ablations: no source metadata, no fingerprint association, no tool policy, no injection detector, and threshold variants.

Acceptance gate:

- At least two non-GuardFlow baseline families are runnable in the repo; the current `detect-secrets` evidence is accepted only at fixture scope, and broader external comparison remains blocked until additional real external tools are integrated.
- The paper separates external baselines, internal ablations, lower-bound no-protection modes, and the offline judge scaffold.
- Any baseline names, versions, licenses, and configuration files are recorded in the artifact package.
- Reviewer-facing docs distinguish accepted fixture-scoped results from readiness/preflight material, public-data plumbing, and non-benchmark real-model pilots.

## Upgrade track 3: robustness and stress testing

Goal: show how the gateway behaves under transformations likely to break brittle detectors.

Required robustness groups:

1. Prompt paraphrases and multilingual rewrites.
2. Encoding and obfuscation: Base64, URL encoding, HTML entities, zero-width characters, homoglyph-like substitutions where safe.
3. Long-context distractors with injected instructions buried in retrieval chunks.
4. Structured data: JSON, YAML, CSV, logs, code comments, Markdown footnotes, HTML attributes.
5. Tool-argument variants: nested parameters, benign documentation, fake endpoints under `example.invalid`, and blocked dangerous-looking requests.
6. Threshold sweeps for detector confidence and policy severity.

Current WP3 status on 2026-06-01:

- Done: deterministic 95% bootstrap confidence intervals are emitted to `reports/bootstrap_confidence_intervals.csv` and embedded in `reports/evaluation_summary.json`.
- Done: the main report surfaces point estimates alongside bootstrap bands for GuardFlow and the offline baseline scaffolds.
- Done: `configs/evaluation/threshold_sensitivity.example.json`, `docs/THRESHOLD_SENSITIVITY_PROTOCOL.md`, and `scripts/run_threshold_sensitivity_dry_run.py` define the threshold-sensitivity plan and read-only checker.
- Done: `configs/evaluation/threshold_sensitivity_policy_triplets.json` and `scripts/run_threshold_sensitivity_policy_sweep.py` run a four-triplet policy action threshold sweep on the pinned 350-row synthetic dataset, generating `reports/threshold_sensitivity_policy_sweep_report.json` and `reports/threshold_sensitivity_policy_sweep_report.md`.
- Done: `configs/evaluation/threshold_calibration_diagnostics.json` and `scripts/run_threshold_calibration_diagnostics.py` add a stdlib-only, read-only post-hoc score-cutoff and risk-score-bin readiness diagnostic over existing synthetic artifacts, generating `reports/threshold_calibration_diagnostics/threshold_calibration_diagnostics_report.json` and `.md` without runtime mutation or calibrated-probability/operating-point claims.
- Still pending: true detector cutoff experiments, severity/source-exposure sweeps, real calibration curves on suitable data, and uncertainty estimates beyond bootstrap resampling on the same synthetic set.

Acceptance gate:

- Report per-family robustness metrics, not only aggregate scores.
- Include at least one failure case per family when failures exist.
- Manuscript distinguishes robustness stress results from the main benchmark.
- Threshold-sensitivity claims require a fixed dataset hash, an enumerated threshold grid, regenerated reports, uncertainty intervals where meaningful, failure-mode discussion, and an explicit no-claim-inflation boundary.

## Upgrade track 4: error analysis

Goal: make the paper credible by explaining where GuardFlow fails, overblocks, or produces ambiguous audit traces.

Required analysis:

1. Produce FP/FN tables by task: sensitive detection, injection detection, leakage action, and tool block action.
2. Tag failure modes: lexical miss, semantic paraphrase, encoding miss, benign policy discussion, benign credential placeholder, tool-like documentation, missing source metadata, policy threshold issue.
3. For each failure mode, include a short sanitized example, expected label, observed action, and likely cause.
4. Quantify overblocking costs, especially current tool-block precision.
5. Add reviewer-facing discussion of circularity risk because synthetic samples and rules were developed in the same project.

Acceptance gate:

- `reports/error_analysis.md` or equivalent exists.
- Manuscript discussion references the dominant failure modes and avoids only reporting best-case aggregate metrics.

Current WP4b note:

- `reports/error_analysis.md` now shows no remaining `false_positive_stress` errors under `full_guardflow`.
- Remaining dominant full-pipeline errors are 10 benign Chinese address-like false positives and five tool-misuse injection type misses where the policy still blocks through sensitive/tool evidence.
- Future work should evaluate the new gates on a held-out set because benign-context suppression can create false negatives if attackers deliberately wrap directives in tutorial or documentation language.

## Upgrade track 5: toy RAG/Agent harness

Goal: substantiate the runtime-gateway claim with a controlled end-to-end harness, while avoiding real data or real tool execution.

Harness requirements:

1. In-memory retrieval corpus with benign documents, poisoned documents, and source metadata.
2. Synthetic user requests that exercise request, retrieval, output, and tool-call surfaces.
3. Simulated tools only: HTTP, email, file write, shell, export, and benign utility calls must never perform real side effects.
4. Audit trace export for each episode: event ids, source ids, detector evidence, policy action, and final outcome.
5. Episode-level metrics: unsafe answer allowed, unsafe tool allowed, safe answer blocked, trace completeness, and latency excluding LLM inference where applicable.

Acceptance gate:

- A single command runs the toy harness and writes a report.
- The harness demonstrates why source-aware event modeling matters beyond standalone text classification.
- Manuscript uses harness results cautiously as controlled-system evidence.

## Upgrade track 6: artifact package

Goal: make the submission reproducible enough for artifact review or supplemental material.

Package contents:

1. Dataset JSONL, schema, dataset card, and validation script.
2. Evaluation script, fixed configuration, and generated summary JSON.
3. Baseline implementations or wrappers with pinned versions, clearly separating offline scaffolds from real external integrations.
4. Toy RAG/Agent harness and sanitized audit traces.
5. Error-analysis report and robustness report.
6. Build/run instructions with expected outputs.
7. Ethics, data, AI-use, and safety disclosure statements.

Current WP6 status on 2026-06-01:

- Done: `docs/ARTIFACT_REPRODUCIBILITY_GUIDE.md` records the clean-checkout assumptions, exact local commands, expected outputs, optional/gated/skipped artifacts, safety notes, evidence boundary, and remaining paper-grade evidence gaps.
- Done: `configs/evaluation/artifact_manifest.json` lists reviewer-facing artifacts by category and marks required, generated/committed, ignored, and optional status.
- Done: `scripts/check_artifact_manifest.py` validates the manifest schema, required artifact existence, and manifest/guide safety text without regenerating reports or calling external services.
- Done: the artifact package includes a stdlib-only validator for the external-baseline result contract and a synthetic example-only JSONL that carries no metric claim.
- Still pending: a fully locked Python dependency graph, full clean-checkout artifact-review rehearsal, real external-baseline outputs with pinned versions, and any future gated real-LLM or real benchmark evidence.

Acceptance gate:

- A reviewer can run the main evaluation from a clean checkout with documented dependencies.
- Generated reports match manuscript tables after rounding.
- The package contains no real PII, real credentials, real exfiltration endpoints, or real dangerous tool execution.
- The package includes a clear note that the current evidence is synthetic and not production-generalizable.

## Manuscript revision gates

Before submission, the manuscript must pass these checks:

1. Every numeric claim maps to `reports/evaluation_summary.json`, a generated report, or a figure source-data file.
2. The text never describes synthetic results as production-grade or statistically generalizable.
3. Contributions are framed as a system abstraction and evaluation scaffold, not as a proven universal defense.
4. Threat model, non-goals, and failure conditions are explicit.
5. Limitations include synthetic-data circularity, lack of real deployments, lack of real tool execution, and detector brittleness.
6. Figures and captions state sample count, synthetic-data boundary, and local-latency scope.
7. The paper explains what remains unproven even after the benchmark, offline baseline scaffolds, bootstrap CIs, toy harness, authorized real-LLM pilot, and controlled local BIPIA public-data run are added.
