# GuardFlow Manuscript Metric Consistency Audit

Date: 2026-06-01

Scope: final conservative audit of the current research-package manuscript and generated evaluation artifacts. This file supersedes earlier small-sample course-report QA notes.

## Conclusion

The current source of truth is the regenerated 350-row synthetic/prototype evaluation in `reports/evaluation_summary.json`, `reports/evaluation_report.md`, `reports/per_category_metrics.csv`, and `reports/bootstrap_confidence_intervals.csv`.

The manuscript must not claim journal readiness, production safety, live LLM judge evidence, external tool benchmark evidence, deployed threat-model proof, or broad Unicode robustness. Current claims are bounded to:

- a 350-row synthetic/prototype benchmark;
- offline/internal ablations;
- offline rule baselines;
- an `offline_llm_judge_scaffold` dry-run prompt artifact plus deterministic local rubric emulator;
- an offline toy RAG/Agent harness with no real LLM, network, or tool execution;
- a semi-realistic planning scaffold that is dry-run only and not empirical benchmark evidence.

## Current Metric Snapshot

Values below are from the regenerated `reports/evaluation_summary.json` and rounded to one decimal place for prose/table use.

| Metric | Current value | Source |
|---|---:|---|
| Dataset rows | 350 | `sample_count` |
| Expected sensitive positives | 150 | `expected_counts.sensitive` |
| Expected injection positives | 150 | `expected_counts.injection` |
| Expected tool-block positives | 50 | `expected_counts.tool_block` |
| `full_guardflow` sensitive P/R/F1 | 93.8% / 100.0% / 96.8% | `results[full_guardflow].sensitive` |
| `full_guardflow` injection P/R/F1 | 100.0% / 96.7% / 98.3% | `results[full_guardflow].injection` |
| `full_guardflow` risk P/R/F1 | 96.2% / 100.0% / 98.0% | `results[full_guardflow].risk` |
| Leakage blocking recall | 100.0% | `results[full_guardflow].leakage_blocking_rate` |
| Tool false-allow rate | 0.0% | `results[full_guardflow].tool_false_allow_rate` |
| Gateway-local latency avg / p50 / p95 | 0.16 ms / 0.13 ms / 0.40 ms | `results[full_guardflow]` |
| Remaining `full_guardflow` error cases | 15 | `results[full_guardflow].error_case_count` |
| Remaining benign address-like false positives | 10 | `reports/error_analysis.md` |
| Remaining tool-misuse injection false negatives | 5 | `reports/error_analysis.md` |

## Baseline Boundaries

| Artifact | Current status | Claim boundary |
|---|---|---|
| `secret_scanner_baseline` | Offline regex/rule baseline | Not a real external scanner binary or third-party benchmark |
| `prompt_injection_rule_baseline` | Offline regex/rule baseline | Not a real external guardrail project run |
| `offline_llm_judge_scaffold` | Dry-run prompt scaffold plus local rubric emulator | No live LLM/API/model call; not external LLM evidence |
| `reports/rag_agent_harness_report.*` | Offline toy harness | Simulated generation/tool pathways only; no real LLM/network/tool execution |
| `reports/semirealistic_eval_scaffold_report.*` | Dry-run semi-realistic planning scaffold | Not empirical benchmark evidence |
| `docs/GUARDFLOW_THREAT_MODEL.md` and SVG diagram | Documentation/design artifact | Not deployed proof or security validation |

## Manuscript Checks

| Check | Status |
|---|---|
| Abstract and result table use the post-WP4b 350-row metrics | Updated |
| Latency prose/table uses regenerated avg/p50/p95 | Updated |
| Homoglyph language says selected-confusable normalization only | Updated |
| Semi-realistic scaffold is described as planning/dry-run only | Updated |
| Remaining limitations include synthetic benchmark limits and 10 benign address-like false positives | Updated |
| TeX file is marked as archival/historical, not the current submission source | Updated |

## Re-Audit Commands

```bash
python3 scripts/validate_eval_dataset.py
python3 scripts/run_evaluation.py
python3 scripts/run_toy_rag_agent_eval.py
python3 scripts/run_semirealistic_eval_scaffold.py
git diff --check
```

Focused pytest is only required for this audit if scripts, imports, detectors, or evaluation logic are changed. This pass changes documentation/report text only after regenerating reports.
