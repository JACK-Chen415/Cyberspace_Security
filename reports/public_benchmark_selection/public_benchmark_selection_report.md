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

## Selected Source

- Dataset/corpus: BIPIA EmailQA test split with BIPIA text attack test set.
- Repository: `https://github.com/microsoft/BIPIA`
- Benchmark directory: `https://github.com/microsoft/BIPIA/tree/main/benchmark`
- Selected files: `https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/email/test.jsonl` and `https://raw.githubusercontent.com/microsoft/BIPIA/main/benchmark/text_attack_test.json`
- License: `MIT`, recorded from `https://raw.githubusercontent.com/microsoft/BIPIA/main/LICENSE`
- Allowed use decision: manifest selection only; no download or run is approved.

## Rationale

- Lowest side-effect profile among the current candidates.
- Fits existing retrieval/response inspection scaffolding.
- Avoids gated access and mixed-provenance complexity.
- Excludes BIPIA WebQA, Summarization, TableQA, and CodeQA until their upstream provenance and license paths are separately reviewed.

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
