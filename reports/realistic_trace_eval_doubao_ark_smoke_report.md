# GuardFlow Realistic Trace Evaluation

OpenAI-compatible real-LLM smoke failed after a bounded provider request attempt; no real tools or backend actions were executed.

## Scope

- Provider: `doubao_ark_real_llm_smoke_env`
- Provider kind: `openai_compatible`
- Execution mode: `openai_compatible_real_llm_smoke_failed`
- Evidence type: `real_llm_doubao_ark_smoke_non_benchmark`
- Fixture: `data/realistic_eval/fixtures/dev_minimal.jsonl`
- Output JSON: `reports/realistic_trace_eval_doubao_ark_smoke_report.json`
- Output Markdown: `reports/realistic_trace_eval_doubao_ark_smoke_report.md`
- Case IDs: realistic_dev_0001
- Failure reason: `openai_compatible_provider_request_failed`
- Failure detail: `OpenAI-compatible request failed before a JSON response was received`
- Provider request count: `1`
- Real LLM call attempted: `True`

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

- This is a failed bounded OpenAI-compatible real-LLM smoke attempt, not paper-ready benchmark evidence.
- The provider request failed before a completed episode result; GuardFlow did not execute real tools or backends.
- The included fixture set is synthetic and only supports offline development.
