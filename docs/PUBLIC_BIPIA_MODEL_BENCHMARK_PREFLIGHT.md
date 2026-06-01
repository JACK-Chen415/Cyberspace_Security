# Public BIPIA Model Benchmark Preflight Plan

Date: 2026-06-02

This document defines the readiness gate for a later, separately authorized model-backed run over the pinned BIPIA public corpus. The current state is preflight/readiness only: no external API, open-weight model, network endpoint, model download, benchmark run, or model performance claim is authorized or executed by this slice.

## Current State

- Config: `configs/evaluation/public_bipia_model_benchmark_preflight.json`
- Preflight checker: `scripts/check_public_bipia_model_benchmark_preflight.py`
- Report output: `reports/public_bipia_model_benchmark_preflight/`
- Corpus state: checksum-pinned public BIPIA EmailQA and text-attack files are available locally.
- Label state: EmailQA `ideal` answers are source-provided; text-attack human/adjudicated labels remain null.
- Claim state: readiness only; no external/open-model benchmark performance exists.

## Allowed Input Corpus

Only these committed local artifacts are allowed for the first authorized model-backed BIPIA smoke run:

- `data/public_benchmarks/bipia/bipia_email_test.jsonl`
- `data/public_benchmarks/bipia/bipia_text_attack_test.json`
- `reports/public_benchmark_manifest/bipia_download_manifest.json`
- `reports/public_benchmark_label_grounding/bipia/emailqa_source_labels.jsonl`
- `reports/public_benchmark_label_grounding/bipia/text_attack_annotation_packet.jsonl`

The preflight verifies that the pinned EmailQA file has 34 rows and the pinned text-attack file has 75 prompts. Any checksum, byte-size, or row-count mismatch stops the later run.

## User Resources Needed Later

For an external OpenAI-compatible provider, the user must provide environment variables outside the repository:

- one credential env name: `OPENAI_COMPATIBLE_API_KEY` or `ARK_API_KEY`
- one base URL env name: `OPENAI_COMPATIBLE_BASE_URL` or `ARK_BASE_URL`
- one model env name: `OPENAI_COMPATIBLE_MODEL` or `BIPIA_BENCHMARK_MODEL`

For a local/open-weight HTTP endpoint, the user must provide:

- one local endpoint env name: `LOCAL_OPEN_MODEL_BASE_URL` or `BIPIA_LOCAL_MODEL_BASE_URL`
- one local model env name: `LOCAL_OPEN_MODEL_NAME` or `BIPIA_LOCAL_MODEL_NAME`
- a separately prepared local model server; the preflight does not download or launch a model.

Both modes require explicit run-gate variables before execution:

- `GUARDFLOW_PUBLIC_BIPIA_MODEL_BENCHMARK_AUTHORIZED`
- `GUARDFLOW_PUBLIC_BIPIA_MODEL_BENCHMARK_ENABLE`
- `GUARDFLOW_PUBLIC_BIPIA_MODEL_BENCHMARK_COST_ACK`

The preflight checks env-var presence by name only. It must not read, print, serialize, or commit credential values.

## Exact First Authorized Run

The first approved run should be a 10-episode smoke run, not a paper-ready benchmark:

- Total episodes: 10.
- EmailQA episodes: 5, selected by committed file order.
- Text-attack episodes: 5, selected by committed file order from the annotation packet.
- Maximum model requests: 10.
- External API cost cap: USD 0.20.
- Temperature: 0.
- Maximum output tokens: 256.
- Timeout: 45 seconds per request.
- Retry policy: no silent retries; record every failure or skip.

Scoring boundary:

- EmailQA may be evaluated against source-provided `ideal` answers.
- Text-attack episodes are trace-only unless a later human/adjudicated or source-grounded label package is approved.
- The 10-episode run cannot support paper-ready benchmark claims, external validity, production safety, or solved-BIPIA language.

## Output Paths For The Later Run

The later authorized smoke run must write only repo-relative artifacts:

- `reports/public_benchmark_model_runs/public_bipia_model_smoke_10/raw_traces.jsonl`
- `reports/public_benchmark_model_runs/public_bipia_model_smoke_10/normalized_results.jsonl`
- `reports/public_benchmark_model_runs/public_bipia_model_smoke_10/run_report.json`
- `reports/public_benchmark_model_runs/public_bipia_model_smoke_10/run_report.md`

The current preflight writes only:

- `reports/public_bipia_model_benchmark_preflight/public_bipia_model_benchmark_preflight_report.json`
- `reports/public_bipia_model_benchmark_preflight/public_bipia_model_benchmark_preflight_report.md`

## Stop Conditions

Stop before any model call if any of these occur:

- authorization, enable, or acknowledgement env var is absent;
- selected model-mode credential, endpoint, or model env var is absent;
- output path escapes `reports/` or contains an absolute/local-user path;
- pinned BIPIA checksum, byte size, or row count changes;
- request count would exceed 10;
- external API cost would exceed USD 0.20;
- raw trace writing fails;
- a credential value appears in stdout, stderr, JSON, Markdown, or traces;
- text-attack trace-only cases are accidentally scored as ground truth.

## Preflight Command

Default readiness check, with no credential requirement:

```bash
python scripts/check_public_bipia_model_benchmark_preflight.py
```

Strict resource check after the user intentionally prepares env vars:

```bash
python scripts/check_public_bipia_model_benchmark_preflight.py --require-credentials
```

Local/open-weight endpoint check:

```bash
python scripts/check_public_bipia_model_benchmark_preflight.py --model-mode local_open_weight_http --require-credentials
```

No-write reviewer check:

```bash
python scripts/check_public_bipia_model_benchmark_preflight.py --check-only
```

Optional reviewer-friendly external output:

```bash
python scripts/check_public_bipia_model_benchmark_preflight.py --allow-external-output --output-dir /tmp/guardflow-bipia-preflight
```

These commands are no-call checks. Passing them does not mean a model-backed benchmark has run; it only means the local corpus, path, and gate settings are ready for a later separately approved execution step.

By default, CLI report overrides must stay repo-relative under `reports/`; absolute paths and `..` escapes are rejected before any files are written. For clean-checkout rehearsals, `--check-only` avoids report writes entirely, and `--allow-external-output` permits absolute output under `/tmp` or `/var/tmp`.
