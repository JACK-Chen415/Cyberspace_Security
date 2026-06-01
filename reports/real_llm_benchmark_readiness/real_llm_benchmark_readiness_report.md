# GuardFlow Real-LLM Benchmark Readiness Gate

- `schema`: `guardflow.real_llm_benchmark_readiness_report.v1`
- `protocol_path`: `configs/evaluation/real_llm_benchmark_protocol.json`
- `current_state`: `requires_user_authorization_for_benchmark`
- `current_evidence_state`: `bounded_real_llm_non_benchmark`
- `benchmark_ready`: `false`
- `paper_ready_benchmark_claim_allowed`: `false`
- `evidence_boundary`: Protocol gate only; existing real-LLM smoke/minieval/pilot artifacts are non-benchmark and cannot support paper-ready benchmark claims.
- `evidence_report_count`: `3`
- `smoke_only_count`: `1`
- `bounded_real_llm_non_benchmark_count`: `2`
- `max_completed_episode_count`: `30`
- `benchmark_minimum_completed_episode_count`: `100`

This report is an offline readiness gate. It does not call providers, read credentials, download datasets, or run a benchmark.

## Evidence Items

| source_report | status | classification | episodes | benchmark_claim_allowed |
| --- | --- | --- | ---: | --- |
| reports/realistic_trace_eval_doubao_ark_smoke_report.json | failed | smoke_only | 0 | false |
| reports/real_llm_authorized_minieval/real_llm_authorized_minieval_report.json | completed | bounded_real_llm_non_benchmark | 3 | false |
| reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.json | completed | bounded_real_llm_non_benchmark | 30 | false |

## Benchmark Blockers

- explicit user authorization and cost acknowledgement are not recorded for a benchmark run
- fixed benchmark dataset source is not selected, licensed, pinned, and checksummed
- raw trace retention for a benchmark run is not present
- largest completed real-LLM evidence has 30 episodes; benchmark minimum is 100

## Notes

- No API, LLM, provider, dataset download, install, or benchmark execution is performed by this readiness gate.
- Existing smoke/minieval/pilot reports remain bounded real-LLM non-benchmark evidence only.
- Bounded pilot-sized evidence is enough to test wiring, not to support paper-ready benchmark claims.
