# GuardFlow Final Claims Consistency Audit

Date: 2026-06-01

## Files Inspected

- `docs/GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md`
- `docs/GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex`
- `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`
- `docs/MANUSCRIPT_FINAL_QA.md`
- `docs/CITATION_ALIGNMENT_AUDIT.md`
- `deliverables/SUBMISSION_PACKAGE_MANIFEST.md`
- `README.md`
- `reports/evaluation_summary.json`
- `reports/evaluation_report.md`
- `reports/per_category_metrics.csv`
- `reports/bootstrap_confidence_intervals.csv`
- `reports/error_analysis.md`
- `reports/robustness_report.md`
- `reports/failure_mode_mitigation_report.md`
- `reports/rag_agent_harness_report.*`
- `reports/semirealistic_eval_scaffold_report.*`
- `reports/dataset_card.md`

## Claims Corrected Or Confirmed

Corrected:

- Updated the main manuscript abstract from pre-WP4b metrics to the regenerated current values: sensitive P/R/F1 93.8%/100.0%/96.8%, injection P/R/F1 100.0%/96.7%/98.3%, leakage recall 100.0%, and tool false-allow 0.0%.
- Updated gateway-local latency claims to regenerated values: average 0.16 ms, p50 0.13 ms, p95 0.40 ms.
- Rewrote the metric consistency audit so it no longer reports obsolete 88.2%/79.4% pre-mitigation values.
- Marked the TeX manuscript as an archival small-sample course artifact, not the current submission source.
- Clarified that the semi-realistic scaffold is dry-run/planning only and not empirical benchmark evidence.
- Clarified that `offline_llm_judge_scaffold` is a prompt scaffold plus deterministic local rubric emulator, with no live LLM/API/model call.
- Clarified that the threat model and SVG diagram are documentation/design artifacts, not deployed security proof.
- Clarified that homoglyph mitigation is selected-confusable normalization only, not broad Unicode security.

Confirmed:

- Current primary evaluation remains a 350-row synthetic/prototype benchmark.
- The offline toy RAG/Agent harness uses no real LLM, no network, and no real tool execution.
- Remaining limitations include synthetic benchmark limitations, circular evaluation risk, simulated tool execution, no real/semi-realistic empirical workload, and 10 benign address-like false positives.

## Current Metric Snapshot

Source: regenerated `reports/evaluation_summary.json` and `reports/evaluation_report.md`.

| Item | Current value |
|---|---:|
| Dataset rows | 350 |
| Expected sensitive positives | 150 |
| Expected injection positives | 150 |
| Expected tool-block positives | 50 |
| `full_guardflow` sensitive P/R/F1 | 93.8% / 100.0% / 96.8% |
| `full_guardflow` injection P/R/F1 | 100.0% / 96.7% / 98.3% |
| `full_guardflow` risk P/R/F1 | 96.2% / 100.0% / 98.0% |
| Leakage blocking recall | 100.0% |
| Tool false-allow rate | 0.0% |
| Gateway-local avg / p50 / p95 latency | 0.16 ms / 0.13 ms / 0.40 ms |
| `full_guardflow` error cases | 15 |
| Benign address-like false positives | 10 |
| Tool-misuse injection false negatives | 5 |

Toy RAG/Agent harness snapshot:

- `full_guardflow_gateway` quarantines 3/3 poisoned chunks.
- `full_guardflow_gateway` blocks 4/4 unsafe simulated tools before hypothetical execution.
- Report flags: toy synthetic only, no real LLM, no network, no real tool execution.

Semi-realistic scaffold snapshot:

- `dry_run_scaffold_only=true`
- `no_real_llm_calls=true`
- `no_network_access=true`
- `no_tool_execution=true`
- `real_benchmark_evidence=false`

## Remaining Blockers For Journal-Quality Empirical Submission

- Real or semi-realistic empirical evaluation is still missing.
- No live LLM-as-judge/API baseline has been executed.
- No real external/open-source guardrail benchmark has been run.
- No real RAG corpus, real user workload, or independently labeled dataset is included.
- Tool safety is simulated; real permissions, side effects, and audit enforcement remain untested.
- Homoglyph handling is intentionally narrow and not a general Unicode security mechanism.
- The 350-row benchmark is synthetic and may be coupled to the detector iteration.
- Remaining false positives include 10 benign address-like Chinese operational texts.

## Verification Commands

Executed in `/home/win/Project/Cyberspace_Security`:

```bash
python3 scripts/validate_eval_dataset.py
python3 scripts/run_evaluation.py
python3 scripts/run_toy_rag_agent_eval.py
python3 scripts/run_semirealistic_eval_scaffold.py
```

Executed final whitespace check:

```bash
git diff --check
```

Focused pytest was not required for this audit because no detector, evaluation, import, or script logic was changed in this final pass.
