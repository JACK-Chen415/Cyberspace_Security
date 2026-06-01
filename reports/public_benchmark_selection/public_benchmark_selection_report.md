# Public/External Benchmark Selection Report

- `schema`: `guardflow.public_benchmark_selection_report.v1`
- `registry_path`: `configs/evaluation/public_benchmark_candidates.json`
- `registry_state`: `selection_scaffold_only`
- `current_state`: `planning`
- `selection_state`: `selected_not_run`
- `selected_candidate_id`: `public_indirect_prompt_injection_family`
- `selected_candidate_family`: `Indirect prompt injection in retrieved and web-like content`
- `benchmark_run_status`: `not_run`
- `score`: `null`

This is a plan-only artifact. It does not claim a dataset download, a baseline install, a benchmark run, or any score.

## Rationale

- Lowest side-effect profile among the current candidates.
- Fits existing retrieval/response inspection scaffolding.
- Avoids gated access and mixed-provenance complexity.

## Boundary

- No download before license and provenance review.
- No install before install scope approval.
- No run before manifest, checksum, retention, and redaction approvals.

## Required Next Approval

- Exact dataset or corpus selection.
- License and provenance review.
- Baseline install boundary.
- Retention and redaction policy.
- Explicit permission for the first controlled run.
