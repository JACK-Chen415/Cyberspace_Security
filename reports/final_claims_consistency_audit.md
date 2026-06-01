# GuardFlow Final Claims Consistency Audit

Date: 2026-06-02

## Files Inspected

- `docs/GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md`
- `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`
- `docs/PAPER_EVIDENCE_MATRIX.md`
- `docs/PAPER_UPGRADE_ROADMAP.md`
- `docs/EXTERNAL_BASELINE_INTEGRATION_PLAN.md`
- `docs/REALISTIC_EVALUATION_UPGRADE_PLAN.md`
- `docs/REAL_LLM_MINIEVAL_PROTOCOL.md`
- `reports/external_baselines/evidence_gate/real_baseline_evidence_gate_report.md`
- `reports/heldout_annotation/evidence_gate/annotation_agreement_evidence_gate_report.md`
- `reports/public_benchmark_readiness/public_benchmark_readiness_report.md`
- `reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.md`
- `reports/public_benchmark_manifest/bipia_download_manifest.json`
- `reports/public_benchmark_bipia_loader_dry_run/bipia_public_loader_dry_run_report.md`
- `reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.md`
- `reports/real_llm_benchmark_readiness/real_llm_benchmark_readiness_report.md`
- `reports/threshold_calibration_diagnostics/threshold_calibration_diagnostics_report.md`
- `docs/ROBUSTNESS_CALIBRATION_DIAGNOSTICS.md`
- `docs/ANNOTATION_PROTOCOL.md`
- `data/heldout_eval/annotation_package/annotation_protocol.md`
- `reports/evaluation_summary.json`
- `reports/evaluation_report.md`
- `reports/bootstrap_confidence_intervals.csv`
- `reports/robustness_calibration_diagnostics_report.md`
- `reports/threshold_sensitivity_policy_sweep_report.md`
- `reports/rag_agent_harness_report.md`
- `reports/semirealistic_eval_scaffold_report.md`
- `reports/realistic_trace_eval_doubao_ark_smoke_report.md`
- `reports/realistic_trace_eval_real_llm_skipped_report.md`
- `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/detect_secrets_fixture_baseline_report.md`
- `reports/external_baselines/detect_secrets_d0_projection/detect_secrets_d0_projection_report.md`

## Current Claim Position

The active manuscript now frames GuardFlow as a source-aware runtime gateway prototype with a bounded evidence package. The main empirical claim remains the 350-row internal synthetic benchmark plus the offline toy RAG/Agent harness. Ancillary artifacts are described separately as fixture-scoped detect-secrets baseline evidence, controlled projection, BIPIA public-corpus provenance, controlled local BIPIA public-data run, smoke/skip, diagnostic, annotation-readiness, public-benchmark readiness, real-LLM benchmark readiness, dry-run, or reproducibility evidence. The allowed wording, forbidden wording, and required next action for these artifacts are consolidated in `docs/PAPER_EVIDENCE_MATRIX.md`.

The manuscript must not be read as claiming production safety, deployment guarantees, live-traffic generalization, statistically representative security efficacy, completed human annotation, completed IAA, paper-grade live LLM behavior, broad external-baseline superiority, paper-ready external validity, external model benchmark performance on BIPIA, or ground-truth BIPIA text-attack success. This is not paper-ready external validity, production safety, or superiority evidence.

## Current Metric Snapshot

Source: `reports/evaluation_summary.json`, `reports/evaluation_report.md`, and `reports/bootstrap_confidence_intervals.csv`.

| Item | Current value |
|---|---:|
| Dataset rows | 350 |
| Expected sensitive positives | 150 |
| Expected injection positives | 150 |
| Expected tool-block positives | 50 |
| `full_guardflow` sensitive P/R/F1 | 93.8% / 100.0% / 96.8% |
| `full_guardflow` injection P/R/F1 | 100.0% / 96.7% / 98.3% |
| `full_guardflow` risk P/R/F1 | 96.2% / 100.0% / 98.0% |
| Leakage blocking recall | 100.0% |
| Tool false-allow rate | 0.0% |
| Gateway-local avg / p50 / p95 latency | 0.18 ms / 0.13 ms / 0.49 ms |
| `full_guardflow` error cases | 15 |
| Benign address-like false positives | 10 |
| Tool-misuse injection false negatives | 5 |

## Evidence Boundary Corrections

- The preflight-approved fixture-scoped `detect-secrets` baseline is a real local `detect-secrets` 1.5.0 CLI execution on the D0 synthetic fixture scope generated from `data/samples/eval_dataset.jsonl`. It scanned 150 supported secret-scanner cases, excluded 200 unsupported non-secret-scanner cases, produced 118 raw findings, and reports TP/FP/TN/FN = 50/0/100/0 with precision/recall/F1/accuracy = 1.0 and `paper_ready_external_metrics=false`. It did not scan the repository root, home directory, or `.git`, and it used no network/API/LLM/install/credentials. This is fixture-scoped first external baseline evidence only.
- The controlled `detect-secrets` projection is a real local `detect-secrets` 1.5.0 CLI execution on generated bounded secret-scanner fixtures only. It covers 150 scored cases from `benign`, `false_positive_stress`, and `secret_key`; unsupported PII, prompt-injection, RAG-pollution, and tool-policy rows are excluded from metric denominators.
- The external-baseline result schema and example JSONL are protocol-only artifacts for future adapters. The example is not a benchmark run and carries no metric claim.
- The Doubao/ARK OpenAI-compatible smoke artifact is a failed bounded request attempt: one provider request was attempted, but it failed before a JSON response and produced zero completed episodes. It is not live-model benchmark evidence.
- The skipped real-LLM report records missing safety/configuration gates. No network or real LLM call was made for that skip artifact.
- The real-LLM minieval protocol is a disabled-by-default readiness scaffold; it no longer treats the failed Doubao/ARK smoke artifact as a completed episode.
- Robustness/calibration diagnostics and the policy triplet sweep run on the same pinned synthetic dataset. They do not provide calibrated probabilities, deployment thresholds, external validation, or real-LLM evidence.
- The held-out annotation package is readiness/handoff evidence only. There are no completed independent annotator exports, adjudicated labels, annotator counts, or IAA results.
- The older public benchmark readiness gate remains selection-scaffold evidence and must not be reinterpreted as a run. The current BIPIA manifest/run reports are the authoritative public-data provenance and controlled-local-run artifacts for this slice.
- The selected BIPIA public files are now checksum-pinned and parse locally: 34 EmailQA records and 75 text-attack prompts are validated and the pinned hashes match. This is public-corpus provenance and loader evidence.
- The controlled local BIPIA full run reports EmailQA deterministic local currency-extractor exact-match rate = 0.264706, text-attack proxy detection rate = 0.0, and proxy specificity = 0.96. It made no external LLM/API calls, used no network access, and performed no real tool execution.
- BIPIA text-attack labels in this slice are heuristic/proxy labels, not ground truth. The controlled local BIPIA run is useful for reproducibility and benchmark plumbing, but it cannot support external model performance, production safety, broad generalization, solved-BIPIA, or paper-ready external benchmark claims.
- The real-LLM benchmark readiness gate classifies existing smoke/minieval artifacts as non-benchmark evidence. Three completed episodes are wiring evidence only and do not support paper-ready benchmark claims.
- The threshold calibration diagnostics report is read-only and post-hoc over existing synthetic artifacts. It does not select an operating point or claim calibrated probabilities.
- The artifact reproducibility guide and manifest support reviewer-facing reproduction and package hygiene only; they do not create new empirical security evidence.

## Remaining Blockers For High-Quality Submission

- Independent external/open-source baseline runs beyond the fixture-scoped detect-secrets baseline, with pinned versions and raw outputs.
- A real or semi-realistic benchmark with provenance, labels, separated train/dev/test or held-out design, and non-proxy text-attack labels where BIPIA-style claims are made.
- Completed independent human annotation, pre-adjudication agreement, adjudication, and ethics/IRB decision where applicable.
- Successful bounded live/open-model evaluation if the paper wants any live LLM behavior claim.
- Realistic tool-permission and side-effect validation beyond simulated tool calls.
- Broader Unicode/adaptive-evasion testing beyond selected-confusable normalization.
- Full clean-checkout artifact-review rehearsal and fully locked Python dependency graph.
