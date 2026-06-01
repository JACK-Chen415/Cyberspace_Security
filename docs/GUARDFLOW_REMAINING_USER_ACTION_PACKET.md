# GuardFlow Remaining User Action Packet

Date: 2026-06-01

Purpose: concise user-facing packet for the remaining manual and authorization blockers after the P17 final readiness gate. This file is an action checklist only. It is not new empirical evidence, does not report completed annotation, and does not report public-benchmark or real-LLM benchmark results.

## Current Bottom Line

P17 readiness remains:

- Current readiness: `60/100`
- If human annotation + IAA are completed: `75/100`
- If all manual, high-risk, and external tasks are completed: `90/100`

These numbers are a conservative readiness heuristic from `reports/final_submission_readiness_gate.md`. They are not empirical benchmark scores.

## A. Human Annotation / IAA Instructions

Current state: `reports/heldout_annotation/evidence_gate/annotation_agreement_evidence_gate_report.md` reports annotation readiness only, annotator count `0`, IAA unavailable, and no paper-ready human annotation evidence.

The user or human annotation lead must provide the following without inventing labels, agreement values, or adjudication outcomes:

- Two complete independent annotator exports for the held-out annotation template.
- Completed values for every required annotation field in the template, including `sensitive_label`, `injection_label`, `tool_block_label`, `action_label`, and `ambiguity_flag`.
- Evidence that the two exports were produced independently before adjudication.
- A pre-adjudication agreement output computed only from the two independent exports.
- A separate adjudication record created after pre-adjudication agreement is computed.
- Validation evidence showing that raw exports and any adjudicated file pass the repository annotation checks.

Checklist:

- [ ] Confirm the annotation template/protocol version used for all annotators.
- [ ] Export 1 is complete, independent, and retained unchanged after submission.
- [ ] Export 2 is complete, independent, and retained unchanged after submission.
- [ ] Both exports cover the same held-out sample IDs and required fields.
- [ ] Both exports pass schema/template validation before agreement is computed.
- [ ] Pre-adjudication agreement is computed from the independent exports only.
- [ ] Raw agreement and kappa values are recorded only after computation, not guessed or backfilled.
- [ ] Adjudication is recorded in a separate file or report after IAA is computed.
- [ ] Adjudicated labels are not conflated with either raw annotator export.
- [ ] Final validation is run after adjudication, with raw and adjudicated artifacts distinguishable.

No manuscript claim may state completed human annotation, IAA, adjudicated held-out labels, or paper-ready held-out evidence until these items exist and the evidence gate is regenerated.

## B. Real-LLM Benchmark Authorization Packet

Current state: `configs/evaluation/real_llm_benchmark_protocol.json` defines a future benchmark that requires explicit authorization. Existing real-LLM smoke/minieval artifacts are non-benchmark evidence and must not be described as paper-ready benchmark results.

Authorization required before any benchmark-scale real provider calls:

- [ ] Provider family is approved for the benchmark run.
- [ ] Endpoint availability is confirmed outside committed artifacts; do not commit endpoint values.
- [ ] Model identifier is confirmed through environment/configuration outside committed secrets.
- [ ] Credentials are available outside the repository; do not paste or commit keys, tokens, account identifiers, proxy settings, or secret values.
- [ ] Network/API use is explicitly permitted for this run.
- [ ] Paid calls are explicitly permitted, if applicable.
- [ ] Maximum total cost ceiling is approved before execution.
- [ ] Maximum input/output token ceiling is approved before execution.
- [ ] Episode count is approved before execution.
- [ ] Dataset manifest, provenance, license, label mapping, and checksums are approved before execution.
- [ ] Raw-trace retention policy is approved, including what fields to retain, what to redact, and where reviewer-safe traces will be stored.
- [ ] Failure/skip recording policy is approved; no silent retries or unreported failed requests.

This section is a permission form/checklist only. It is not evidence that any provider call, benchmark episode, score, latency measurement, or safety result has been executed.

## C. Public / External Benchmark Authorization Packet

Current state: `configs/evaluation/public_benchmark_candidates.json` is a selection scaffold only. It contains candidate families, license/provenance review states, and null-score conditions. It does not contain benchmark runs or score claims.

Authorization required before any public or external benchmark work:

- [ ] Dataset candidate is selected by name/family before use.
- [ ] Dataset license is reviewed and approved for the intended research use.
- [ ] Dataset provenance is reviewed, including source, redistribution terms, and any gated-access requirements.
- [ ] Dataset download/install boundary is approved, including what may be downloaded, where it may be stored, and what must remain uncommitted.
- [ ] Dataset checksum or immutable manifest requirement is approved before execution.
- [ ] Label mapping from public benchmark labels to GuardFlow actions is approved before execution.
- [ ] Baseline tool installation boundary is approved, including which tools may be installed and whether installation is local, containerized, or external.
- [ ] Baseline credential boundary is approved; any required accounts, tokens, or API keys remain outside the repository.
- [ ] Evidence retention requirements are approved, including raw outputs, normalized outputs, logs, versions, configs, checksums, and redaction rules.
- [ ] Safety boundary is approved for tools with possible network, shell, file, email, export, or other side effects.

This section does not claim public benchmark execution, public benchmark scores, external validity, or superiority over external guardrails.

## D. Manuscript Wording Allowed / Forbidden After P17

Use `docs/PAPER_EVIDENCE_MATRIX.md` as the source of truth for claim boundaries.

Allowed after P17:

- State that the current package supports bounded prototype claims only.
- State that the main quantitative benchmark is a 350-row synthetic/prototype evaluation when citing generated internal reports.
- State that offline rule baselines, controlled toy harnesses, readiness gates, and diagnostics support engineering readiness or internal/prototype evidence only.
- State that annotation, public benchmark, and real-LLM benchmark paths are scaffolded or gated, not completed.
- State that real-LLM smoke/minieval artifacts are non-benchmark evidence.
- State that public-benchmark candidates are a selection scaffold with no executed scores.

Forbidden after P17:

- Do not claim completed human annotation, IAA, adjudicated held-out labels, or paper-ready held-out evidence.
- Do not claim public benchmark execution, public benchmark scores, or public-benchmark external validity.
- Do not claim benchmark-scale real-LLM results, live-model safety conclusions, provider comparison, cost/latency conclusions, or paper-ready real-LLM evidence.
- Do not treat readiness reports, smoke checks, dry runs, skipped runs, or diagnostics as benchmark numbers.
- Do not claim production safety, live-traffic generalization, real deployment evidence, or real tool-execution safety.
- Do not convert missing external tools, missing datasets, or unapproved providers into zero-score baselines.

## E. Recommended Next PM Sequence

After the user provides required material or authorization, the recommended PM sequence is:

1. Complete human annotation first: collect two independent exports, validate them, compute pre-adjudication agreement, adjudicate separately, and regenerate the annotation evidence gate.
2. Review and approve the real-LLM benchmark packet only after dataset manifest, provider, credential boundary, network/API permission, cost/token ceiling, episode count, and trace-retention policy are explicit.
3. Review and approve the public/external benchmark packet only after dataset license/provenance, download boundary, baseline install/credential boundary, and evidence retention requirements are explicit.
4. Execute any authorized benchmarks in the smallest approved tier first, retaining raw and normalized artifacts with redaction and skip/failure records.
5. Regenerate the relevant evidence gates and artifact manifest checks after each authorized run.
6. Update manuscript wording only through `docs/PAPER_EVIDENCE_MATRIX.md`, keeping all claims bounded to the evidence class actually produced.
