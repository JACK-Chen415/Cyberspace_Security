# GuardFlow Paper Upgrade Multi-Agent Orchestration

Date: 2026-06-01
Repo: `/home/win/Project/Cyberspace_Security`
PM: Hermes
Executor: Codex CLI (`gpt-5.5`, `xhigh`)

## Goal
Upgrade GuardFlow from a course/competition demo into a stronger paper-submission candidate by implementing a reproducible research package:

1. Resolve the initial manuscript/evaluation inconsistency observed at kickoff (12-sample draft vs then-current 80-sample report), then align the research package to the regenerated 350-row synthetic benchmark.
2. Expand synthetic benchmark to paper-grade 300-500 rows with metadata and validation.
3. Add richer baselines/ablations, grouped metrics, robustness, and error analysis.
4. Add a toy RAG/Agent evaluation harness to substantiate runtime-gateway claims.
5. Revise manuscript/docs with cautious, evidence-aligned claims.

## Hard boundaries
- Keep all data synthetic; no real PII, secrets, tokens, or real exfiltration endpoints.
- Use `example.invalid` for any outbound/exfiltration-like URL or domain.
- Do not claim production-grade generalization.
- Do not overwrite unrelated existing work.
- Do not commit automatically.

## Existing state
- Current repo has one untracked PM plan: `docs/PM_HIGH_LEVEL_PAPER_UPGRADE_2026-05-30.md`.
- Kickoff state: README/evaluation report showed 80 samples, while the manuscript still said 12 samples and old metrics. Post-upgrade source of truth is the 350-row synthetic benchmark plus the toy RAG/Agent harness; see `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`.

## Parallel slices

### Slice A: Benchmark schema + dataset expansion
Output focus: `data/samples/eval_dataset.jsonl`, dataset schema/notes, validation script.
Acceptance: 300-500 synthetic rows; metadata fields; validation passes; no real secrets/PII.

### Slice B: Metrics/baselines/robustness/error analysis
Output focus: `scripts/run_evaluation.py`, reports, grouped metrics, error analysis.
Acceptance: per-category metrics; robustness report; error analysis; no broken existing evaluation.

### Slice C: Toy RAG/Agent harness
Output focus: new scripts/tests for synthetic RAG and simulated Agent runtime evaluation.
Acceptance: no real network/tool execution; demonstrates input/retrieval/output/tool boundary; report generated.

### Slice D: Manuscript/docs alignment
Output focus: manuscript v2 + consistency audit + submission roadmap.
Acceptance: all metrics align with regenerated reports; claims bounded; contribution framing upgraded.

## PM verification after Codex
- Inspect git diff and changed files.
- Run narrow tests/evaluation scripts.
- Check dataset for real-looking secrets/domains.
- Run manuscript metric consistency audit.
- Optionally send final diff to Gemini for reviewer-style critique.
