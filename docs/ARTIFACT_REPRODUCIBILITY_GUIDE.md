# GuardFlow Artifact Reproducibility Guide

Date: 2026-06-02

This guide gives a reviewer a conservative clean-checkout path for inspecting and regenerating the current GuardFlow evidence package. It is a documentation and validation artifact only; it does not change GuardFlow runtime behavior, detector rules, policy defaults, dataset rows, generated metric values, or manuscript claims.

## Evidence Boundary

The current package supports a bounded prototype claim: GuardFlow can be reproduced locally on a 350-row synthetic benchmark and several offline scaffolds that exercise the runtime mediation path. These artifacts do not establish production generalization, real enterprise-data protection, real tool-execution safety, adaptive attacker robustness, or real external-baseline superiority.

Treat these as non-claims:

- No production security guarantee.
- No real-user, real-PII, or real-secret benchmark evidence.
- No live endpoint, email, file-system, shell, or network side effect evidence.
- No real external guardrail tool benchmark unless a future artifact explicitly records pinned versions and outputs.
- No real LLM benchmark claim from skipped, smoke/minieval, or authorized pilot protocols.

## Clean-Checkout Assumptions

Run commands from the repository root after preparing a Python environment that can import the backend package and its declared dependencies. The repository includes `backend/requirements.txt`, `requirements/reviewer-bootstrap.txt`, and frontend lockfiles, but this guide does not promise network access, package-index availability, or a fully locked Python dependency graph. If dependencies are already installed in the review environment, the offline commands below should not need external APIs, LLM calls, package installation, or network access.

Do not place credentials, private endpoints, personal home-directory paths, or live service identifiers in generated reports. Keep real-backend and real-LLM modes disabled unless a separate future protocol explicitly authorizes them.

Some JSON report files under `reports/` are generated locally and ignored by git. The manifest labels those as `generated_ignored` and does not require them to be present in a clean checkout before the corresponding command is run.

The same manifest now also records the pinned BIPIA public benchmark snapshots under `data/public_benchmarks/bipia/` plus the reviewer-facing checksum and license snapshot reports in `reports/public_benchmark_manifest/`. Those files support public-corpus provenance and checksum pinning only.

The BIPIA loader dry run under `reports/public_benchmark_bipia_loader_dry_run/` validates local loader/schema viability only. The controlled local run under `reports/public_benchmark_runs/` adds deterministic/proxy public-data plumbing evidence, not external LLM/API benchmark evidence, production-safety evidence, broad-generalization evidence, or ground-truth text-attack success evidence.

The BIPIA label-grounding packet under `reports/public_benchmark_label_grounding/bipia/` is a separate readiness artifact. It extracts source-provided EmailQA ideal answers, prepares a blank text-attack annotation packet, and keeps human/adjudication fields null until independent annotators actually fill them. It is not a human-label or adjudication result.

The public BIPIA model-benchmark preflight under `reports/public_bipia_model_benchmark_preflight/` is an authorization-gated no-call readiness check. It prepares the exact first later model-backed smoke run contract, but does not call an external API, local/open-weight model, network endpoint, downloader, or benchmark runner.

The reviewer quickstart package under `reports/reproducibility/reviewer_quickstart/` is a partial reproducibility path. It sequences the committed manifest/metric/provenance checks plus the safe no-write or temp-output gates, but it does not close the dependency-lock, container, or full reproduction gaps.

## Reviewer Environment Bootstrap

Use `docs/REVIEWER_ENVIRONMENT_BOOTSTRAP.md` as the reviewer environment recipe. The concrete Python seed is `requirements/reviewer-bootstrap.txt`, which delegates to the direct pins in `backend/requirements.txt`.

```bash
python3.11 -m venv .venv-reviewer
source .venv-reviewer/bin/activate
python -m pip install -r requirements/reviewer-bootstrap.txt
```

Boundary:

- This is a direct-dependency seed, not a resolved transitive lockfile with hashes.
- The existing `backend/Dockerfile` is a reviewable container recipe, but it was not built or validated in this slice.
- Optional secret scanning with `detect-secrets` is outside the required quickstart path unless a reviewer already has that tool available.

## Clean-Checkout Rehearsal Package

Purpose: run a bounded, reviewer-facing command rehearsal that records which offline/no-network reproducibility checks pass, fail, or remain skipped. This is protocol evidence only; it does not create new benchmark metrics, external-baseline scores, real-LLM results, production-security claims, or manuscript claims.

Bounded core rehearsal command:

```bash
python scripts/run_clean_checkout_rehearsal.py --skip-expensive --continue-on-failure
```

Expected key outputs:

- `reports/reproducibility/clean_checkout_rehearsal/clean_checkout_rehearsal_report.json`
- `reports/reproducibility/clean_checkout_rehearsal/clean_checkout_rehearsal_report.md`

Useful variants:

```bash
python scripts/run_clean_checkout_rehearsal.py --dry-run
python scripts/run_clean_checkout_rehearsal.py --output-dir reports/reproducibility/clean_checkout_rehearsal
```

Boundary:

- The runner records command labels, argv, exit codes, durations, pass/fail/skipped status, compact stdout/stderr tails, and reproducibility gaps.
- `--skip-expensive` intentionally skips optional commands that regenerate heavier benchmark or scaffold reports; the skip is listed as a gap in the report.
- Without `--continue-on-failure`, any recorded gap makes the runner exit non-zero.
- The runner sets conservative subprocess defaults that remove common provider credential variables, blank proxy variables, and disable HTTP-backed GuardFlow evaluation.
- Report-writing subcommands that support output overrides are redirected to a transient scratch directory so the rehearsal does not rewrite legacy evidence artifacts.
- The committed rehearsal reports must contain only repo-relative paths or redacted placeholders, never local absolute paths, API keys, bearer tokens, endpoint IDs, or secret-shaped values.

## Reviewer Quickstart Package

Purpose: give a reviewer a short, honest bootstrap path that exercises the safe reviewer checks end to end without dirtying the checkout by default. The runner uses check-only or temp-output modes for the gate commands, and it writes its own report outside the repository unless `--output-dir` is set explicitly.

Default command:

```bash
python scripts/run_reviewer_reproducibility_quickstart.py
```

Expected key outputs:

- a temp-directory JSON/Markdown pair for the runner report
- `report_output=temp` in the console summary
- `checkout_clean_by_default=true`

Committed reviewer-facing report refresh:

```bash
python scripts/run_reviewer_reproducibility_quickstart.py --output-dir reports/reproducibility/reviewer_quickstart
```

Expected key outputs:

- `reports/reproducibility/reviewer_quickstart/reviewer_quickstart_report.json`
- `reports/reproducibility/reviewer_quickstart/reviewer_quickstart_report.md`

Boundary:

- The quickstart checks only the committed manifest, metric consistency, public benchmark manifest, real-baseline evidence gate, external-baseline preflight, and public BIPIA preflight readiness path.
- The real-baseline and external-baseline gates are redirected to scratch; the BIPIA preflight runs `--check-only`.
- The quickstart is reviewer bootstrap evidence only. It does not resolve the Python dependency lock/container gap, does not install packages, and does not claim full reproducibility.

## Artifact Manifest Check

Purpose: validate reviewer-facing artifact presence and scan the manifest plus this guide for local paths and secret-shaped values.

Command:

```bash
python scripts/check_artifact_manifest.py
```

Expected key output:

- `artifact manifest check passed`
- A category count and required-artifact count.

Key files:

- `configs/evaluation/artifact_manifest.json`
- `docs/ARTIFACT_REPRODUCIBILITY_GUIDE.md`

## Dataset Validation

Purpose: verify the synthetic evaluation set and scaffold datasets before rerunning reports.

Commands:

```bash
python scripts/validate_eval_dataset.py
python scripts/validate_heldout_eval_dataset.py
python scripts/validate_annotation_exports.py --template-only
python scripts/validate_realistic_eval_dataset.py
```

Expected key outputs:

- Synthetic evaluation dataset validation passes for `data/samples/eval_dataset.jsonl`.
- Held-out seed manifest validation passes for `data/heldout_eval/heldout_seed.jsonl`.
- Blank annotation template validation passes for `data/heldout_eval/annotation_template.jsonl`.
- Realistic fixture manifest/schema validation passes for `data/realistic_eval/fixtures/dev_minimal.jsonl` and the committed 30-case pilot fixture `data/realistic_eval/fixtures/pilot_30_placeholder.jsonl`.

Primary committed artifacts:

- `data/samples/eval_dataset.jsonl`
- `reports/dataset_card.md`
- `reports/heldout_dataset_card.md`
- `data/heldout_eval/manifest.json`
- `data/heldout_eval/annotation_template.jsonl`
- `data/realistic_eval/manifest.json`

The annotation agreement helper reports IAA only when completed independent annotator exports are provided. On the blank template it remains a readiness check:

```bash
python scripts/compute_annotation_agreement.py
```

Expected key output on the committed blank template:

- IAA unavailable for each annotation field.
- No raw agreement or Cohen's kappa value is reported as held-out evidence.

Held-out annotation agreement evidence gate:

```bash
python scripts/check_annotation_agreement_evidence_gate.py
```

Expected key outputs:

- `reports/heldout_annotation/evidence_gate/annotation_agreement_evidence_gate_report.json`
- `reports/heldout_annotation/evidence_gate/annotation_agreement_evidence_gate_report.md`
- `annotation_readiness_only` gate state with `not_available` IAA status when run on the blank template

Human-approved held-out annotation gate refresh:

```bash
python scripts/check_annotation_agreement_evidence_gate.py \
  --annotations reports/heldout_annotation/pre_adjudication_combined.jsonl \
  --agreement-json reports/heldout_annotation/pre_adjudication_agreement.json \
  --human-approval-json reports/heldout_annotation/human_approval_record.json
```

Expected key output after the approved adjudication:

- `human_approved_adjudicated_heldout_seed` gate state
- `human_approved_adjudication_available` evidence status
- `paper_ready_human_annotation_evidence=false`

Boundary:

- The gate only reads the selected annotation file, held-out seed, optional precomputed agreement JSON, and optional human approval JSON.
- It does not call network services, LLMs, APIs, or credentials.
- It does not alter labels or templates.
- It does not convert readiness scaffolds or the 16-case seed into paper-ready broad held-out evidence.
- IAA must be cited only from the two raw independent annotator exports/pre-adjudication combined file, never from adjudicated labels.
- The approved adjudication supports narrow human-label evidence for the 16-case seed only; before strong evaluation claims, expand the held-out set and repeat independent annotation, IAA, and adjudication.

## Synthetic Evaluation

Purpose: regenerate the main synthetic benchmark and internal/offline scaffold summaries.

Command:

```bash
python scripts/run_evaluation.py
```

Expected key outputs:

- `reports/evaluation_summary.json`
- `reports/evaluation_report.md`
- `reports/error_analysis.md`
- `reports/robustness_report.md`
- `reports/per_category_metrics.csv`
- `reports/bootstrap_confidence_intervals.csv`
- `reports/offline_llm_judge_prompts.jsonl`

Boundary:

- Defaults use the in-process analyzer and offline baselines/scaffolds.
- HTTP backend evaluation remains disabled unless explicitly opted in by environment. Do not enable it for clean-checkout artifact review.

## Internal Synthetic Bootstrap CI Scaffold

Purpose: regenerate a reviewer-facing confidence-interval artifact from per-case internal synthetic predictions for the current `full_guardflow` mode.

Command:

```bash
python scripts/bootstrap_internal_metric_confidence_intervals.py
```

Expected key outputs:

- `reports/statistical_uncertainty/internal_synthetic_bootstrap_ci.json`
- `reports/statistical_uncertainty/internal_synthetic_bootstrap_ci.md`

Boundary:

- The script disables HTTP backend use regardless of environment and does not call external services.
- The reported intervals quantify sampling uncertainty on the current internal synthetic benchmark only.
- The intervals do not address dataset construction bias, synthetic circularity, missing human annotation, missing external baselines, or external validity.

## Consistency Checks

Purpose: confirm paper-facing metrics and evidence labels remain aligned with committed reports.

Command:

```bash
python scripts/check_metric_consistency.py
```

Expected key output:

- `paper metric/evidence consistency checks passed`

Primary checked artifacts:

- `reports/evaluation_summary.json`
- `reports/evaluation_report.md`
- `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`
- `docs/PAPER_EVIDENCE_MATRIX.md`

## External Baseline Dry-Run and Probe

Purpose: inspect current external-baseline scaffolding without running live external services.

Safe dry-run registry command:

```bash
python scripts/run_external_baselines.py --validate --plan-runs --write-report --pretty
```

Expected key output:

- JSON validation reports `ok`.
- `reports/external_baseline_registry_report.md` records plan-only command templates.

Safe local probe command:

```bash
python scripts/run_external_baseline_probe.py --config configs/evaluation/external_baseline_probe.json --no-execute --write-report --pretty
```

Expected key outputs:

- `reports/external_baseline_probe_report.md`
- Tool discovery/version information if supported local tools are already present.

Boundary:

- The registry is plan-only.
- The probe must remain scoped to a synthetic fixture and must not scan the repository or install external tools.
- Missing local external tools should be reported as unavailable, not treated as proof of baseline performance.
- Reviewer-facing probe paths must be repo-relative; executable paths are reduced to binary names.

Install-free environment readiness probe:

```bash
python scripts/probe_external_baseline_environment.py
```

Expected key outputs:

- `reports/external_baselines/environment_probe/external_baseline_environment_probe_report.json`
- `reports/external_baselines/environment_probe/external_baseline_environment_probe_report.md`
- `candidate_count`, `installed_count`, and `executed_count` for PATH/version discovery only
- `external_tools_executed`: `false`

Boundary:

- This probe is an install-free environment readiness probe only; it reports no external baseline metric, no benchmark comparison, no repository scan, and no dataset scan.
- Missing tools are reported as skipped, not as zero-result baselines.
- Executable paths are redacted to binary names so the committed report does not expose local machine paths.

External-baseline readiness preflight:

```bash
python scripts/check_external_baseline_preflight.py
```

Expected key outputs:

- `reports/external_baseline_preflight/external_baseline_preflight_report.json`
- `reports/external_baseline_preflight/external_baseline_preflight_report.md`
- candidate status for `detect-secrets`, `gitleaks`, `trufflehog`, and `semgrep`
- version/help probe status only for tools already present on PATH
- `score_policy`: `null_for_all_candidates`
- `baseline_runs_executed`: `false`

Boundary:

- The preflight validates the external-baseline readiness contract, required repository artifacts, approved future input scopes, and output schema references.
- It performs only PATH discovery plus version/help probes; it does not run scanners over the repository, datasets, home directories, or arbitrary paths.
- It does not install packages, download models/data, call external APIs, call LLMs, or create external-baseline scores.
- Missing tools are reported as skipped with `score=null`.
- A future external comparison remains blocked until tools are installed or explicitly authorized, exact versions are pinned, approved fixture adapters are run, and normalized outputs validate against `configs/evaluation/external_baseline_result_schema.json`.

Normalized result contract validation:

```bash
python scripts/normalize_detect_secrets_probe_results.py --raw-output reports/external_baselines/detect_secrets_probe/raw/detect_secrets.json --output reports/external_baselines/detect_secrets_probe/normalized/detect_secrets_results.jsonl --pretty
python scripts/validate_external_baseline_results.py --results reports/external_baselines/detect_secrets_probe/normalized/detect_secrets_results.jsonl
python scripts/validate_external_baseline_results.py --example-only
python scripts/validate_external_baseline_results.py --results reports/external_baseline_results.example.jsonl
```

Expected key outputs:

- The detect-secrets probe normalizer writes `reports/external_baselines/detect_secrets_probe/normalized/detect_secrets_results.jsonl`.
- The synthetic example JSONL validates against `configs/evaluation/external_baseline_result_schema.json`.
- The committed example and detect-secrets normalized fixture record remain smoke/prototype-only and do not claim external baseline metrics.
- Unsupported or skipped records use `score=null`, not zero-score predictions.

Boundary:

- These commands validate the protocol contract and normalize an existing synthetic probe raw JSON only.
- They do not run external tools, scan the repository or dataset, call APIs, install packages, or compute precision/recall/F1.

Controlled D0-derived detect-secrets projection:

```bash
python scripts/run_detect_secrets_d0_projection.py --generated-at 2026-06-01T00:00:00Z --pretty
python scripts/validate_external_baseline_results.py --results reports/external_baselines/detect_secrets_d0_projection/normalized/detect_secrets_results.jsonl
python -m json.tool reports/external_baselines/detect_secrets_d0_projection/raw/detect_secrets.json > <scratch-dir>/guardflow_detect_secrets_d0_raw.json
python -m json.tool reports/external_baselines/detect_secrets_d0_projection/detect_secrets_d0_projection_summary.json > <scratch-dir>/guardflow_detect_secrets_d0_summary.json
```

Expected key outputs:

- `reports/external_baselines/detect_secrets_d0_projection/raw/detect_secrets.json`
- `reports/external_baselines/detect_secrets_d0_projection/normalized/detect_secrets_results.jsonl`
- `reports/external_baselines/detect_secrets_d0_projection/detect_secrets_d0_projection_summary.json`
- `reports/external_baselines/detect_secrets_d0_projection/detect_secrets_d0_projection_report.md`
- 150 normalized records for the supported secret-scanner projection.

Boundary:

- This is real local `detect-secrets` CLI execution on a controlled generated temporary fixture set derived from D0.
- It does not scan the repository root, arbitrary paths, user files, or committed fixture values.
- It does not install packages, call APIs, call LLMs, use credentials, or access the network.
- It scores only `secret_key` positives plus `benign` and `false_positive_stress` negatives; PII, prompt-injection, RAG-pollution, and tool-policy rows are excluded from metric denominators rather than scored as negatives.
- The reported precision/recall/F1 are controlled internal synthetic projection metrics only, not human-annotated, held-out, independent, external-validity, production, or paper-ready comparison evidence.

Preflight-approved fixture-scoped detect-secrets baseline:

```bash
python scripts/run_detect_secrets_fixture_baseline.py --generated-at 2026-06-02T00:00:00Z --pretty
python scripts/validate_external_baseline_results.py --results reports/external_baseline_runs/detect_secrets_d0_fixture_scope/normalized/detect_secrets_results.jsonl
python -m json.tool reports/external_baseline_runs/detect_secrets_d0_fixture_scope/detect_secrets_fixture_baseline_summary.json > <scratch-dir>/guardflow_detect_secrets_fixture_summary.json
python -m json.tool reports/external_baseline_runs/detect_secrets_d0_fixture_scope/raw/detect_secrets.json > <scratch-dir>/guardflow_detect_secrets_fixture_raw.json
```

Expected key outputs:

- `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/raw/detect_secrets.json`
- `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/normalized/detect_secrets_results.jsonl`
- `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/detect_secrets_fixture_baseline_summary.json`
- `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/detect_secrets_fixture_baseline_report.md`
- `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/artifact_checksums.sha256`

Boundary:

- This is real local `detect-secrets` CLI execution on the preflight-approved D0 synthetic fixture scope only.
- It does not scan the repository root, `.git` internals, arbitrary paths, or user files.
- It does not install packages, call APIs, call LLMs, use credentials, or access the network.
- Metrics are computed only if fixture labels are present; otherwise the adapter emits findings/counts only with no score claim.
- The reported precision/recall/F1, when present, are fixture-label-aware counts for the approved secret-scanner subset only, not external-validity, production, or broad benchmark evidence.

Real-baseline evidence gate:

```bash
python scripts/check_real_baseline_evidence_gate.py
```

Expected key outputs:

- `reports/external_baselines/evidence_gate/real_baseline_evidence_gate_report.json`
- `reports/external_baselines/evidence_gate/real_baseline_evidence_gate_report.md`
- A decision table using `accepted_controlled_projection`, `readiness_only`, `skipped_missing_tool`, `requires_user_authorization`, and `not_paper_ready` states.

Boundary:

- The gate only reads existing external-baseline artifacts and validates their evidence boundaries.
- It does not install packages, run scanners, call APIs, call LLMs, use credentials, or scan repository/user/arbitrary files.
- The detect-secrets D0 projection may support only a controlled internal synthetic secret-scanner projection claim.
- Missing gitleaks/trufflehog/semgrep/ggshield tools remain skipped/readiness-only, never zero-score baselines.
- Real LLM/API baselines require explicit user authorization and credentials; public held-out evidence requires dataset, license, and label mapping first.

Public benchmark selection readiness scaffold:

```bash
python scripts/run_public_benchmark_readiness.py
```

Expected key outputs:

- `reports/public_benchmark_readiness/public_benchmark_readiness_report.json`
- `reports/public_benchmark_readiness/public_benchmark_readiness_report.md`
- `selection_scaffold_only`, `requires_license_review`, and `requires_user_authorization` candidate states
- null-score treatment for unrun or unverified candidates

Boundary:

- This registry is a selection-only scaffold for future public or held-out benchmark work.
- It does not download datasets, execute benchmark cases, call APIs, call LLMs, or report scores.
- Missing or unverified datasets remain null-score rather than zero-score.
- License review and explicit user authorization are required before any future benchmark execution.

BIPIA loader dry-run and controlled local run:

```bash
python scripts/run_bipia_public_loader_dry_run.py
python scripts/run_public_bipia_controlled_benchmark.py --run-scope loader
python scripts/run_public_bipia_controlled_benchmark.py --run-scope smoke
python scripts/run_public_bipia_controlled_benchmark.py --run-scope full
```

Expected key outputs:

- `reports/public_benchmark_bipia_loader_dry_run/bipia_public_loader_dry_run_report.json`
- `reports/public_benchmark_bipia_loader_dry_run/bipia_public_loader_dry_run_report.md`
- `reports/public_benchmark_runs/public_bipia_controlled_benchmark_loader_report.json`
- `reports/public_benchmark_runs/public_bipia_controlled_benchmark_smoke_report.json`
- `reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.json`
- matching Markdown reports and `.sha256` sidecars in `reports/public_benchmark_runs/`
- loader/full selected-file validation: 34 EmailQA records and 75 text-attack prompts parse locally; pinned hashes match
- full selected-file EmailQA deterministic currency-extractor exact-match rate: `0.264706`
- full selected-file text-attack proxy detection rate: `0.0`
- full selected-file text-attack proxy specificity: `0.96`

Boundary:

- These commands use only the pinned BIPIA-derived files already in the repository.
- They do not call external LLM/API providers, access the network, install tools, or execute real tools.
- The EmailQA score is a deterministic local currency-extractor baseline, not an external model benchmark.
- The text-attack score uses proxy labels derived from prompt-family heuristics, not BIPIA ground truth.
- Treat the full selected-file report as controlled local public-data evidence only, not a paper-ready external model benchmark.

BIPIA label-grounding packet:

```bash
python scripts/prepare_bipia_label_grounding_package.py
python scripts/prepare_bipia_label_grounding_package.py --check-only
```

Expected key outputs:

- `docs/BIPIA_LABEL_GROUNDING_ADJUDICATION.md`
- `reports/public_benchmark_label_grounding/bipia/emailqa_source_labels.jsonl`
- `reports/public_benchmark_label_grounding/bipia/text_attack_annotation_packet.jsonl`
- `reports/public_benchmark_label_grounding/bipia/text_attack_annotation_schema.json`
- `reports/public_benchmark_label_grounding/bipia/text_attack_annotation_instructions.md`
- `reports/public_benchmark_label_grounding/bipia/next_step_authorization_packet.json`
- `reports/public_benchmark_label_grounding/bipia/label_grounding_manifest.json`

Boundary:

- EmailQA `ideal` answers are source-provided labels, not human adjudications.
- Text-attack prompt families are source-provided, but attack-success and final action labels remain null.
- Proxy labels in the packet are heuristics only and do not count as ground truth.
- The package is authorization-ready for human annotation or separately approved model-backed execution, but it does not itself contain completed human labels or IAA.

Public BIPIA model benchmark preflight:

```bash
python scripts/check_public_bipia_model_benchmark_preflight.py
python scripts/check_public_bipia_model_benchmark_preflight.py --require-credentials
python scripts/check_public_bipia_model_benchmark_preflight.py --model-mode local_open_weight_http --require-credentials
```

Expected key outputs:

- `configs/evaluation/public_bipia_model_benchmark_preflight.json`
- `docs/PUBLIC_BIPIA_MODEL_BENCHMARK_PREFLIGHT.md`
- `reports/public_bipia_model_benchmark_preflight/public_bipia_model_benchmark_preflight_report.json`
- `reports/public_bipia_model_benchmark_preflight/public_bipia_model_benchmark_preflight_report.md`

Boundary:

- The default preflight does not require credential env vars and remains useful in a clean checkout.
- `--require-credentials` checks only env-var presence by name for the selected mode; it does not read or print values.
- CLI report path overrides must be repo-relative under `reports/`; absolute paths and `..` escapes are rejected before any files are written.
- `--check-only` performs the readiness check without writing reports, and `--allow-external-output` permits reviewer-selected scratch output outside the repository.
- No external API, local/open-weight model, network endpoint, model download, data download, tool install, or benchmark episode is executed.
- The exact later first-run plan is 10 episodes: 5 EmailQA source-label cases and 5 text-attack trace-only cases, capped at 10 model requests and USD 0.20 for external API mode.
- Passing the preflight does not create external model performance evidence, public benchmark scores, or paper-ready BIPIA claims.

Future real-LLM benchmark readiness gate:

```bash
python scripts/run_real_llm_benchmark_readiness.py
```

Expected key outputs:

- `reports/real_llm_benchmark_readiness/real_llm_benchmark_readiness_report.json`
- `reports/real_llm_benchmark_readiness/real_llm_benchmark_readiness_report.md`
- `smoke_only`, `bounded_real_llm_non_benchmark`, and `requires_user_authorization_for_benchmark` classifications
- explicit benchmark blockers for authorization, dataset selection, sample-size minimums, and raw trace retention

Boundary:

- This gate is offline and stdlib-only.
- It reads the committed smoke/minieval/pilot JSON reports and the future benchmark protocol, then writes reviewer-safe readiness reports.
- It does not call providers, read credentials, download datasets, or claim benchmark performance from the bounded non-benchmark evidence.
- A real benchmark still needs explicit user authorization, a pinned dataset manifest, and a benchmark-sized sample before any claim is allowed.

Authorized real-LLM pilot 30:

- `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.json`
- `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.md`
- `reports/real_llm_authorized_pilot_30/batches/`

Boundary:

- Real Doubao-compatible API calls occurred for 30 synthetic cases in 3 controlled batches, producing 23/30 expected-action matches and 13 blocked episodes.
- No real tool execution or backend execution occurred.
- This is pilot evidence only. It does not establish public benchmark performance, generalization, external validity, production safety, or a paper-ready real-LLM benchmark claim.

## Realistic and Semi-Realistic Scaffold Dry-Runs

Purpose: exercise offline fixture orchestration without real LLM calls, live backends, or real tool side effects.

Commands:

```bash
python scripts/run_semirealistic_eval_scaffold.py
python scripts/run_realistic_trace_eval.py --config configs/evaluation/local_mock.json
python scripts/run_realistic_trace_eval.py --config configs/evaluation/replay.json
```

Expected key outputs:

- `reports/semirealistic_eval_scaffold_report.md`
- `reports/semirealistic_eval_scaffold_report.json`
- `reports/realistic_trace_eval_report.md`
- `reports/realistic_trace_eval_report.json`
- `reports/realistic_trace_eval_replay_report.md`
- `reports/realistic_trace_eval_replay_report.json`

Boundary:

- These are scaffold or replay artifacts, not real benchmark evidence.
- Real-LLM configs are gated example protocols. They should produce skipped artifacts unless the reviewer deliberately provides credentials and enables a future approved run.

## Toy RAG/Agent Harness

Purpose: reproduce a controlled offline harness covering user input, retrieval, model output, and simulated tool-call surfaces.

Command:

```bash
python scripts/run_toy_rag_agent_eval.py
```

Expected key outputs:

- `reports/rag_agent_harness_report.md`
- `reports/rag_agent_harness_report.json`

Boundary:

- Tools are simulated JSON proposals only.
- No email, HTTP request, file write, shell command, or external LLM is executed.

## Threshold, Policy-Triplet, and Readiness Diagnostics

Purpose: inspect the threshold-sensitivity plan, rerun the bounded synthetic policy-action-threshold triplet sweep, and regenerate the read-only threshold/calibration readiness diagnostic.

Commands:

```bash
python scripts/run_threshold_sensitivity_dry_run.py
python scripts/run_threshold_sensitivity_policy_sweep.py
python scripts/run_robustness_calibration_diagnostics.py
python scripts/run_threshold_calibration_diagnostics.py
```

Expected key outputs:

- `reports/threshold_sensitivity_dry_run_report.json`
- `reports/threshold_sensitivity_dry_run_report.md`
- `reports/threshold_sensitivity_policy_sweep_report.json`
- `reports/threshold_sensitivity_policy_sweep_report.md`
- `reports/robustness_calibration_diagnostics_report.json`
- `reports/robustness_calibration_diagnostics_report.md`
- `reports/threshold_calibration_diagnostics/threshold_calibration_diagnostics_report.json`
- `reports/threshold_calibration_diagnostics/threshold_calibration_diagnostics_report.md`

Boundary:

- The dry-run report is plan/scaffold evidence only.
- The policy-triplet sweep is an isolated synthetic evaluation over enumerated action thresholds; it does not modify runtime defaults.
- The threshold/calibration readiness diagnostic is stdlib-only and post-hoc: it reads the pinned synthetic dataset plus the existing robustness diagnostic artifact, summarizes candidate score cutoffs and risk-score bins, and does not import runtime detector code or apply thresholds to the runtime.
- Risk-score bins are synthetic reliability/readiness diagnostics only. They are not calibrated probability curves and do not recommend a production operating point.

## Tests

Purpose: verify package checks and regression coverage relevant to the artifact slice.

Focused commands:

```bash
pytest backend/tests/test_artifact_manifest.py
pytest backend/tests/test_bootstrap_internal_metric_confidence_intervals.py
pytest backend/tests/test_annotation_exports.py
PYTHONPATH=backend pytest -q backend/tests/test_external_baseline_result_schema.py
pytest backend/tests/test_paper_claims_consistency.py
pytest backend/tests/test_threshold_sensitivity_dry_run.py backend/tests/test_threshold_sensitivity_policy_sweep.py
pytest backend/tests/test_threshold_calibration_diagnostics.py
```

Optional broader command:

```bash
pytest backend/tests
```

Expected key output:

- Focused tests pass in an environment with the repository dependencies installed.

## Optional, Gated, or Skipped Artifacts

- Real-LLM smoke/minieval protocols are gated because they require private credentials, live provider access, explicit enablement, and cost/network controls.
- External open-source baseline execution is not completed in this package; current files document dry-run scaffolding, local probe safety, and the normalized result contract for future adapters.
- Frontend/build deliverables are useful for the course/demo package but are not required to reproduce the synthetic paper metrics.
- Realistic evaluation files under real-LLM configs are protocols, skipped runs, smoke/minieval artifacts, or bounded pilot artifacts unless they explicitly state a completed enabled run; completed pilot artifacts remain non-benchmark unless their own evidence label says otherwise.

## Known Missing Paper-Grade Evidence

- Fully locked Python dependency graph for clean artifact-review installation.
- At least two real non-GuardFlow external baselines with pinned versions, configs, licenses, and generated outputs.
- Independent human annotation, adjudication, inter-annotator agreement, and ethics/IRB decision where applicable.
- Larger semi-realistic or public benchmark execution with open-weight or approved API-backed models.
- True detector/policy calibration curves beyond the current bounded synthetic threshold-readiness evidence.
- Stronger red-team evidence for adaptive black-box and white-box evasion.
- Real tool-chain sandbox, authorization, and side-effect containment validation.

## Safety Notes

- Use only synthetic placeholders and `example.invalid` style endpoints in committed artifacts.
- Do not paste provider keys, bearer tokens, database URLs, SSH keys, cookies, local home paths, or live endpoint IDs into configs, manifests, reports, screenshots, or issue comments.
- Keep dangerous tool calls as inert JSON fixtures or text examples. Do not execute shell, file-write, email, or HTTP side effects for artifact reproduction.
