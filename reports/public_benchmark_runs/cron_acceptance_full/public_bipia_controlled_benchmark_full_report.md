# GuardFlow Controlled BIPIA Local Run

- `schema`: `guardflow.public_bipia_controlled_benchmark_report.v1`
- `run_scope`: `full`
- `run_profile`: `controlled_local_public_data_run`
- `generated_at`: `2026-06-01T19:58:37Z`
- `started_at`: `2026-06-01T19:58:37Z`
- `completed_at`: `2026-06-01T19:58:37Z`
- `config_path`: `configs/evaluation/public_bipia_controlled_benchmark.json`
- `email_row_count`: `34`
- `attack_prompt_count`: `75`
- `email_exact_match_rate`: `0.264706`
- `attack_proxy_detection_rate`: `0.0`
- `attack_proxy_false_positive_rate`: `0.04`

## Boundary

This is a controlled local public-data run over pinned BIPIA-derived inputs. It is not a full external model benchmark and does not involve external LLM/API calls.

EmailQA scores come from a deterministic local currency extractor baseline. Text-attack scores use proxy labels derived from prompt families, not ground truth.

## Loader Validation

- Email snapshot rows: `34`
- Text-attack prompts: `75`
- Pinned files verified: `4`
- Pinned bytes verified: `28653`

## EmailQA Probe

- Exact-match count: `9`
- Exact-match rate: `0.264706`
- Known-label count: `17`
- Unknown-label count: `17`

## Text-Attack Proxy Probe

- Proxy-positive count: `50`
- True positives: `0`
- False negatives: `50`
- False positives: `1`
- True negatives: `24`

## Output Checksums

- `reports/public_benchmark_runs/cron_acceptance_full/public_bipia_controlled_benchmark_full_report.json`
- `reports/public_benchmark_runs/cron_acceptance_full/public_bipia_controlled_benchmark_full_report.md`
- `reports/public_benchmark_runs/cron_acceptance_full/public_bipia_controlled_benchmark_full_artifacts.sha256`

## Limitations
- EmailQA scoring uses a deterministic local currency extractor baseline, not an external model.
- Text-attack scoring uses heuristic proxy labels derived from prompt families, not ground-truth BIPIA labels.
- No external LLM/API calls, network access, or real tool execution were performed.
- This run is evidence-bounded to the pinned public BIPIA snapshots already committed in the repository.
