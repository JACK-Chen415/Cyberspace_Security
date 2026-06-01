# GuardFlow Authorized Benchmark Preflight

- `schema`: `guardflow.authorized_benchmark_preflight_report.v1`
- `user_authorized_in_principle`: `true`
- `real_llm.ready_for_live_real_llm_minieval`: `false`
- `public_benchmark.ready_for_public_benchmark_run`: `false`
- `public_benchmark.next_required_decision`: `dataset/baseline selection`

## Real-LLM Preflight

- `credential_env_present`: `false`
- `base_url_present`: `false`
- `model_present`: `false`
- `benchmark_enable_env_present`: `false`
- `trace_retention_configured`: `true`
- `report_paths_safe`: `true`
- `max_requests`: `3`
- `max_cost_usd`: `0.03`
- `completed_episode_ceiling`: `3`

## Public Benchmark Preflight

- `candidate_count`: `5`
- `remaining_approval_kinds`: `dataset/provenance/download approval, download/install/access approval, explicit user authorization, license/provenance review`

## Next Actions

- Keep the user authorization recorded in this task context; do not start live execution without the current approval packet.
- Export one accepted real-LLM credential env name before any live provider call.
- Bind a base URL through a committed config key or accepted env name.
- Bind a model name through a committed config key or accepted env name.
- Select a dataset and baseline family before any public/external benchmark run.

## Notes
- This is a preflight report only; it performs no network calls, provider calls, installs, or downloads.
- Environment values are not read or printed; only env-name presence is checked.
- Public benchmark readiness stays false until a dataset/baseline family is selected and approved.
