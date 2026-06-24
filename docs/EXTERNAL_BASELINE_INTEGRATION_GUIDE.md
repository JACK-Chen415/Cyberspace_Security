# GuardFlow External Baseline Integration Guide

Date: 2026-06-05

Purpose: give reviewers and future maintainers a short rulebook for adding external baseline evidence without mixing readiness-only artifacts with benchmark results. The claim boundary remains `docs/PAPER_EVIDENCE_MATRIX.md`; the plain-language companion is `reports/phase2_external_evidence_table.md`.

## Result-State Categories

| State | Meaning | Manuscript use |
|---|---|---|
| `accepted_controlled_projection` | A real local tool ran on an approved bounded fixture, with raw output, normalized records, summary, checksums or equivalent provenance, and evidence-gate approval. | May be cited narrowly, with scope and non-claim language. |
| `readiness_only` | Tool availability, version/help probing, config review, scope approval, or artifact existence checks. | May describe preparation only. No score. |
| `selection_scaffold_only` | Candidate public benchmark registry, license/status checklist, or planned run contract. | May describe selection and blockers only. No execution claim. |
| `annotation_readiness_only` | Blank templates, schemas, validators, or adjudication packet scaffolds. | May describe handoff readiness only. No human labels, IAA, or adjudication. |
| `pinned_public_corpus_provenance_only` | Public files are checksum-pinned and locally parseable. | May cite provenance/loader viability only. |
| `controlled_local_public_data_run` | A local deterministic/proxy run over pinned public data without real LLM/API/tool execution. | May cite plumbing and local deterministic/proxy values only. |
| `authorized_real_llm_30_episode_pilot_non_benchmark` | A small approved real-model connectivity/pilot run over synthetic cases. | May cite wiring/readiness only. No benchmark claim. |
| `example_only` | Synthetic validator example or contract fixture. | Never a result. |

## Required Fields For A New Baseline Result

Every future normalized per-case baseline record must validate against `configs/evaluation/external_baseline_result_schema.json` and be checked by `scripts/validate_external_baseline_results.py`.

Required record fields include:

- `schema`, `run_id`, `baseline_id`, `baseline_family`, `tool_version`
- `dataset_id`, `case_id`, `case_index`
- `prediction.kind`, `prediction.labels`, `prediction.action`, `prediction.confidence`, `prediction.details`
- `score`, `raw_output_ref`, `unsupported_capability`, `execution_status`, `latency_ms`
- `generated_at`, `evidence_boundary`

Run-level artifacts should also include:

- Raw tool/model output, sanitized and stored under `reports/`
- Normalized JSONL records
- Human-readable report with scope, command, version, excluded rows, and non-claims
- Summary JSON with counts and any metric values
- Checksums for raw, normalized, summary, and report artifacts when feasible
- Evidence-gate report or equivalent validator output

## Claim Rules

1. A missing tool is `skipped` or `unsupported`, not a zero-score baseline.
2. Readiness/preflight reports do not create benchmark evidence.
3. Public benchmark registries do not create public benchmark scores.
4. Human annotation claims require completed independent exports, agreement statistics, adjudication records, and any needed ethics/IRB decision.
5. Real API/LLM runs require explicit user authorization, fixed model/config details, raw trace retention policy, and a separate report. A pilot is not a benchmark unless the authorized protocol says it is.
6. Public-data plumbing values may be reported only as local deterministic/proxy checks when no real LLM/API/tool execution occurred.
7. Fixture-scoped external tool values must name the fixture denominator and excluded rows. Do not reuse them as whole-benchmark or external-validity evidence.
8. Do not claim GuardFlow superiority over external guardrails until at least two non-GuardFlow baseline families have approved, reproducible, scope-compatible runs.

## Verification Commands

Use these commands when adding or reviewing external baseline artifacts:

```bash
python scripts/build_phase2_external_evidence_table.py
python scripts/check_external_baseline_preflight.py
python scripts/check_real_baseline_evidence_gate.py
python scripts/validate_external_baseline_results.py --results reports/external_baseline_runs/detect_secrets_d0_fixture_scope/normalized/detect_secrets_results.jsonl
python scripts/validate_external_baseline_results.py --example-only
PYTHONPATH=backend python -m pytest -q backend/tests/test_external_baseline_result_schema.py backend/tests/test_real_baseline_evidence_gate.py
```

For broader paper consistency, also run:

```bash
python scripts/check_metric_consistency.py
python scripts/check_artifact_manifest.py
python scripts/check_public_benchmark_manifest.py
python scripts/run_reviewer_reproducibility_quickstart.py
PYTHONPATH=backend python -m pytest -q backend/tests/test_paper_claims_consistency.py
git diff --check
```

## Common Mistakes

- Calling a preflight report a baseline result.
- Encoding unsupported rows as `0.0` scores.
- Reporting fixture metrics over the full 350-row denominator.
- Merging the 30-case real-LLM pilot into the main benchmark table.
- Treating BIPIA text-attack proxy labels as ground truth.
- Treating EmailQA deterministic extractor exact match as external LLM performance.
- Saying human annotation or IAA is complete when only templates and validators exist.
- Claiming clean-machine reproducibility from local quickstart checks alone.
- Omitting `paper_ready_external_metrics=false` or equivalent boundary language from narrow fixture results.
