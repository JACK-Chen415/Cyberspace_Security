# GuardFlow Paper Evidence Matrix

Date: 2026-06-01

Purpose: map current paper claim families to the evidence that exists now, and mark what must remain out of manuscript claims until stronger artifacts are produced.

## Evidence Boundary

The current package supports bounded prototype claims only. It can describe a source-aware runtime gateway, a 350-row synthetic benchmark, internal ablations, offline scaffolds, toy simulated RAG/Agent paths, and local dry-run/replay/probe artifacts. It does not support deployment safety, live-traffic generalization, statistically representative security efficacy, live LLM behavior, or real external benchmark comparisons.

## Matrix

| Claim family | Evidence type | Current artifacts | Supported wording | Boundary / not supported |
|---|---|---|---|---|
| Main detector and policy performance on the current benchmark | synthetic internal | `reports/evaluation_summary.json`; `reports/evaluation_report.md`; `reports/per_category_metrics.csv`; `reports/bootstrap_confidence_intervals.csv`; `reports/error_analysis.md`; `reports/robustness_report.md` | On 350 synthetic/prototype rows, `full_guardflow` reaches the generated precision/recall/F1, leakage-blocking, tool false-allow, and gateway-local latency values recorded in the source JSON. | Synthetic/prototype result only; no real traffic, no real secrets/PII, no external deployment, no representative prevalence claim. |
| Internal ablation contribution | synthetic internal | `reports/evaluation_summary.json`; `reports/evaluation_report.md` internal ablation table | Compare `full_guardflow` with internal modes such as `rules_only`, `rules_entropy`, `rules_injection`, and component-only paths on the same synthetic dataset. | These are not third-party baselines and should not be framed as external product comparisons. |
| Offline rule baseline comparison | synthetic internal | `secret_scanner_baseline` and `prompt_injection_rule_baseline` rows in `reports/evaluation_summary.json` and `reports/evaluation_report.md` | Offline, reproducible rule baselines help contextualize the synthetic benchmark. | Not real external scanner/guardrail execution; not an external benchmark. |
| Toy RAG and agent runtime-surface coverage | synthetic internal | `reports/rag_agent_harness_report.md`; `reports/rag_agent_harness_report.json`; `scripts/run_toy_rag_agent_eval.py` | In the offline toy harness, the full gateway quarantines the poisoned retrieved chunks and blocks the unsafe simulated tool calls before hypothetical execution. | No real model, retrieval stack, network, email, file, shell, or tool side effects; not a real RAG/Agent benchmark. |
| Dry-run realistic trace path | local mock | `reports/realistic_trace_eval_report.md`; `reports/realistic_trace_eval_report.json`; `configs/evaluation/local_mock.json` | A deterministic local mock path exercises the realistic-trace runner and local analyzer on three synthetic development episodes. | Development harness only; no live backend service, no network, no real LLM, no real tools. |
| Recorded trace replay path | recorded replay | `reports/realistic_trace_eval_replay_report.md`; `reports/realistic_trace_eval_replay_report.json`; `configs/evaluation/replay.json` | Recorded synthetic replay can validate that the runner consumes fixed local responses and tool proposals deterministically. | Replay of local synthetic fixtures only; no live model evidence and no claim about model behavior under distribution shift. |
| External scanner installation/parser smoke | external real CLI smoke | `reports/external_baseline_probe_report.md`; `reports/external_baselines/detect_secrets_probe/raw/detect_secrets.json`; `scripts/run_external_baseline_probe.py` | A real `detect-secrets` CLI was executed offline against a generated sanitized synthetic fixture as a parser/runtime smoke check. | Smoke/probe artifact only; it does not scan the project or dataset, and it does not produce paper metrics or external comparison scores. |
| Future external baseline adapters | external baseline plan-only | `reports/external_baseline_registry_report.md`; `configs/evaluation/external_baselines_dry_run.json`; `scripts/run_external_baselines.py`; `docs/EXTERNAL_BASELINE_INTEGRATION_PLAN.md` | The package has plan-only command templates and metadata for future external baseline runs. | No external baseline result, score, latency, or benchmark comparison exists from this artifact. |
| Held-out evaluation path | held-out seed not human annotated | `reports/heldout_dataset_card.md`; `data/heldout_eval/heldout_seed.jsonl`; `data/heldout_eval/manifest.json`; `docs/ANNOTATION_PROTOCOL.md`; `scripts/validate_heldout_eval_dataset.py` | A 16-row held-out seed scaffold exists for future independent annotation workflow testing. | Not yet human annotated, adjudicated, or run as held-out evaluation; should not be merged into current performance claims. |
| Live/open model evaluation path | real LLM skipped | `reports/realistic_trace_eval_real_llm_skipped_report.md`; `configs/evaluation/real_llm.example.json`; `backend/tests/test_openai_compatible_provider_gate.py` | The gated provider path records that required safety/configuration gates were missing and therefore no live model or network call was made. | Skip report only; no live model episode, output, metric, cost, latency, or safety conclusion. |
| Semi-realistic future benchmark scaffold | external baseline plan-only | `reports/semirealistic_eval_scaffold_report.md`; `reports/semirealistic_eval_scaffold_report.json`; `scripts/run_semirealistic_eval_scaffold.py` | The scaffold documents a reproducible path toward a stronger RAG/Agent evaluation loop with synthetic/sanitized fixtures. | Dry-run scaffold only; no empirical benchmark evidence for submission claims. |

## Claim Rules

- Use exact generated values from `reports/evaluation_summary.json` for benchmark metrics and latency.
- Label every quantitative result with the evidence type and synthetic/prototype boundary.
- Treat local mock, recorded replay, external CLI smoke, plan-only scaffolds, held-out seed, and skipped live-model artifacts as support for engineering readiness of the evaluation path, not as outcome evidence.
- Do not convert smoke checks, dry-run plans, or skipped runs into benchmark numbers.
