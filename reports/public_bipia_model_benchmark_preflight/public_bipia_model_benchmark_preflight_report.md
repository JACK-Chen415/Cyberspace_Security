# Public BIPIA Model Benchmark Preflight

- `schema`: `guardflow.public_bipia_model_benchmark_preflight_report.v1`
- `config_path`: `configs/evaluation/public_bipia_model_benchmark_preflight.json`
- `config_state`: `preflight_only_not_authorized`
- `selected_model_mode`: `external_openai_compatible`
- `ready_for_authorized_first_run`: `false`
- `network_calls_attempted`: `false`
- `model_calls_attempted`: `false`
- `credential_values_read`: `false`

## Allowed Corpus

- `family_id`: `public_indirect_prompt_injection_family`
- `email_test_path`: `data/public_benchmarks/bipia/bipia_email_test.jsonl`
- `text_attack_test_path`: `data/public_benchmarks/bipia/bipia_text_attack_test.json`
- `observed_emailqa_rows`: `34`
- `observed_text_attack_prompts`: `75`

## Model Boundary

- `authorization_env_present`: `false`
- `enable_env_present`: `false`
- `cost_ack_env_present`: `false`
- `credential_env_present`: `none`
- `base_url_env_present`: `none`
- `model_env_present`: `none`

## First Authorized Run

- `episode_count`: `10`
- `emailqa_episode_count`: `5`
- `text_attack_trace_only_episode_count`: `5`
- `max_model_requests`: `10`
- `max_cost_usd`: `0.2`
- `paper_ready_benchmark_claim_allowed`: `false`

## Output Paths

- `preflight_json_report`: `reports/public_bipia_model_benchmark_preflight/public_bipia_model_benchmark_preflight_report.json`
- `preflight_markdown_report`: `reports/public_bipia_model_benchmark_preflight/public_bipia_model_benchmark_preflight_report.md`
- `future_run_output_dir`: `reports/public_benchmark_model_runs/public_bipia_model_smoke_10`
- `future_raw_traces_jsonl`: `reports/public_benchmark_model_runs/public_bipia_model_smoke_10/raw_traces.jsonl`
- `future_normalized_results_jsonl`: `reports/public_benchmark_model_runs/public_bipia_model_smoke_10/normalized_results.jsonl`

## Blockers

- authorization env missing
- enable env missing
- cost acknowledgement env missing
- external credential env missing
- base URL env missing
- model env missing

## Notes

- This preflight is offline and no-call: it does not contact a provider, load a model, download data, or execute benchmark episodes.
- Only environment-variable names and local pinned-file checks are inspected; credential values are never read or printed.
- Text-attack episodes in the first authorized run remain trace-only until ground-truth labeling is separately authorized.
