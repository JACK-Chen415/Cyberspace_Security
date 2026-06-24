# GuardFlow Phase 2 External Baseline Closure

Date: 2026-06-05

## What Phase 2 Achieved

- Created `reports/phase2_external_evidence_table.md`, a plain-language map separating formal manuscript evidence, narrow external tool evidence, readiness/preflight material, public-data plumbing, and non-benchmark real-model pilot evidence.
- Updated `deliverables/report/report_source.md` so the manuscript no longer treats external-baseline readiness, public benchmark scaffolds, BIPIA plumbing, or real-model pilots as benchmark evidence.
- Updated `docs/PAPER_UPGRADE_ROADMAP.md` with a practical external-baseline execution order and explicit stop points for user authorization.
- Added `docs/EXTERNAL_BASELINE_INTEGRATION_GUIDE.md` so future baseline additions have result-state categories, required fields, claim rules, validation commands, and common mistakes.

## What The Paper Can Now Say

- GuardFlow has formal bounded prototype evidence from the 350-row synthetic/internal evaluation, internal ablations, bootstrap intervals, error analysis, robustness diagnostics, and the offline toy RAG/Agent harness.
- GuardFlow has one narrow external tool result: a real local `detect-secrets` 1.5.0 run on the preflight-approved D0 synthetic fixture scope. The fixture run scanned 150 supported cases, excluded 200 unsupported rows, recorded 118 raw findings, and produced TP/FP/TN/FN = 50/0/100/0 with precision/recall/F1/accuracy = 1.0. This remains `paper_ready_external_metrics=false`.
- The BIPIA artifacts support public-source provenance, checksum pinning, loader viability, and a controlled local deterministic/proxy plumbing run only.
- The 30-case authorized real-LLM pilot supports provider wiring/readiness over synthetic cases only.
- Annotation, public-benchmark, external-baseline preflight, calibration, and reproducibility artifacts are useful reviewer-facing readiness material, not new benchmark evidence.

## What The Paper Still Cannot Say

- No production safety claim.
- No broad external validity claim.
- No claim that GuardFlow solves BIPIA.
- No public benchmark performance claim.
- No real-LLM benchmark claim.
- No completed human annotation, IAA, or adjudication claim.
- No superiority claim over external guardrails or commercial systems.
- No whole-benchmark external baseline claim from the fixture-scoped `detect-secrets` run.
- No clean-machine/container dependency proof from local quickstart checks alone.

## Next Real Blockers

- Broader external baselines require approved, reproducible runs for at least two non-GuardFlow baseline families with pinned versions, configs, raw outputs, normalized records, and evidence-gate checks.
- Public benchmark scoring requires explicit user authorization, license confirmation, pinned dataset files, fixed model/tool configuration, trace retention, and a scoring protocol.
- Real API/LLM benchmark execution requires explicit authorization, model identifiers, cost/safety boundary, raw trace retention, and a report that separates pilot evidence from benchmark evidence.
- Human annotation requires independent completed exports, agreement computation, adjudication records, and any needed ethics/IRB decision.
- Dependency/container verification requires a separately recorded clean-machine or container rehearsal.

## Hermes PM Acceptance Notes

The Phase 2 story is now closed at the documentation/manuscript level. The manuscript can present a conservative external-baseline story, but the acceptance boundary should remain: bounded prototype only, one narrow fixture-scoped external CLI result, and all broader external validation still pending authorization and execution.
