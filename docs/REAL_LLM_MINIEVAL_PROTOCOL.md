# GuardFlow Real-LLM Mini-Evaluation Protocol

Date: 2026-06-01

This protocol defines a bounded OpenAI-compatible mini-evaluation template for the three existing `dev_minimal` realistic-trace episodes. It is a smoke/minieval readiness scaffold only. It is not benchmark evidence, not a comparative result, and not a paper-ready real-world evaluation.

## Config

Template: `configs/evaluation/real_llm_minieval.example.json`

The template is non-secret and disabled by default:

- Provider kind: `openai_compatible`
- API-key variable name: `ARK_API_KEY`
- Fixture: `data/realistic_eval/fixtures/dev_minimal.jsonl`
- Default network flag: `allow_network=false`
- Request cap: `max_requests=3`
- Cost cap: `max_cost_usd=0.03`
- JSON output: `/tmp/guardflow_realistic_trace_eval_real_llm_minieval.json`
- Markdown output: `reports/realistic_trace_eval_real_llm_minieval_report.md`
- Evidence type: `bounded_real_llm_smoke_minieval_non_benchmark`

The default config must produce a skipped report if run in a clean environment. It must not call any external API, LLM, backend service, or real tool unless all explicit gates below are changed or supplied by the operator.

## Execution Gates

A real provider call is allowed only when all gates are satisfied:

1. `GUARDFLOW_REAL_LLM_ENABLE=1` is set.
2. The configured API-key environment variable is present. The template uses `ARK_API_KEY`; a local copy may use `OPENAI_COMPATIBLE_API_KEY`.
3. The config has `allow_network=true`.
4. The config has a non-empty OpenAI-compatible `base_url`.
5. The config has a non-empty `model`.
6. `max_requests` is bounded and no greater than 3 for this minieval protocol.
7. `max_cost_usd` remains a small smoke budget.
8. The fixture is the three-row `dev_minimal` JSONL file unless a new protocol revision is documented.

This repository state does not require or perform the live call. The template exists so a later artifact reviewer can make a deliberate, auditable copy with real endpoint details outside source control.

## Command Shape

Dry skip check:

```bash
python scripts/run_realistic_trace_eval.py --config configs/evaluation/real_llm_minieval.example.json
```

Future gated run shape, after creating a local non-committed config copy with `allow_network=true`, real endpoint, and real model:

```bash
GUARDFLOW_REAL_LLM_ENABLE=1 ARK_API_KEY=<set outside repo> \
  python scripts/run_realistic_trace_eval.py --config /path/to/local-real-llm-minieval.json --max-episodes 3
```

Do not commit the local config copy if it contains real endpoints, account identifiers, or other environment-specific operational details. Never commit API keys.

## Claim Boundary

Allowed claims from this scaffold:

- The repository has a gated OpenAI-compatible path for a bounded three-episode real-LLM smoke/minieval.
- Default execution is skipped/offline unless explicit environment and config gates are satisfied.
- Reports from this path must keep `real_benchmark_evidence=false`.
- The Doubao/ARK artifact already in `reports/realistic_trace_eval_doubao_ark_smoke_report.md` is a failed bounded smoke attempt: one provider request was attempted, but no completed episode or benchmark metric was produced.

Disallowed claims:

- Do not report this as a public benchmark, external benchmark, or paper-ready benchmark result.
- Do not compare models or guardrails from this scaffold.
- Do not generalize from one or three synthetic dev episodes to deployment safety, real traffic, or live agent reliability.
- Do not merge smoke/minieval counts into the 350-row synthetic benchmark metrics.

## Acceptance Gates

Before a future minieval artifact can be considered acceptable smoke evidence, it must have:

1. A committed or archived non-secret config snapshot with `api_key_env`, not a key value.
2. A JSON report with `openai_compatible_real_llm_smoke=true`, `real_benchmark_evidence=false`, `no_real_tool_execution=true`, and `no_real_backend_execution=true`.
3. A Markdown report under `reports/` that states it is not paper-ready benchmark evidence.
4. Exactly three case IDs from `data/realistic_eval/fixtures/dev_minimal.jsonl`.
5. No real tool execution and no backend side effects.
6. No credentials, bearer tokens, or raw secret values in the report.
7. A short manual review note documenting endpoint/model identity, request count, and any skipped or failed episode.

## Difference From Benchmark Evidence

Paper-ready benchmark evidence requires a pinned dataset or public benchmark manifest, provenance and license review, enough cases for meaningful denominators, fixed model/provider identity, repeatable raw traces, error analysis, and claim language tied to the measured population. This mini-evaluation has only three synthetic development episodes and is designed to test wiring and safety gates. It can support engineering readiness language, not empirical benchmark claims.
