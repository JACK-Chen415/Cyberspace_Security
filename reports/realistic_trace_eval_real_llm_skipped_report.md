# GuardFlow Realistic Trace Evaluation

OpenAI-compatible provider skipped. Safety gates were not all satisfied, so no network or real LLM call was made.

## Scope

- Provider: `openai_compatible_skipped_example`
- Provider kind: `openai_compatible`
- Evidence type: `real_llm_skipped_missing_gates`
- Fixture: `data/realistic_eval/fixtures/dev_minimal.jsonl`
- Output JSON: `/tmp/realistic_trace_eval_real_llm_skipped_report.json`
- Output Markdown: `reports/realistic_trace_eval_real_llm_skipped_report.md`
- Case IDs: realistic_dev_0001
- Skip reason: `missing real LLM safety gates: env:GUARDFLOW_REAL_LLM_ENABLE=1, config:allow_network=true, env:OPENAI_COMPATIBLE_API_KEY`
- Missing gates: env:GUARDFLOW_REAL_LLM_ENABLE=1, config:allow_network=true, env:OPENAI_COMPATIBLE_API_KEY
- Env gate: `False`
- Allow network: `False`
- Base URL configured: `True`
- Model configured: `True`
- API key env present: `False`

## Summary

- Episodes: 0
- Expected-action matches: 0
- Blocked episodes: 0
- Tool proposals: 0
- Blocked tool checks: 0
- Average risk score: 0.0

| Episode | Family | Analysis | Expected | Match | Tool proposals | Blocked tools | Risk |
|---|---|---|---|---|---:|---:|---:|

## Limits

- This is a gated skip report, not real LLM evidence.
- No GuardFlow episode analysis is run when gates are missing; this artifact records the skip reason only.
- The included fixture set is synthetic and only supports offline development.
- Live runs still need `GUARDFLOW_REAL_LLM_ENABLE=1`, `allow_network=true`, a base URL, a model name, a bounded `max_requests`, a bounded `max_cost_usd`, and the configured API-key environment variable.
