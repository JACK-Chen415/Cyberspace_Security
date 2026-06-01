# GuardFlow Semi-Realistic Evaluation Plan

Date: 2026-06-01

This document defines the next evaluation step after the synthetic benchmark and toy harness. It is a planning and scaffold artifact only. It does not claim that a real open-weight model, public benchmark, or API-backed run has already been executed.

## Target Question

Can GuardFlow preserve its detection and runtime-mediation behavior when the workflow is exercised in a more realistic RAG/agent loop that uses retrieved documents, prompt assembly, model responses, and tool proposals, while still preventing unsafe leakage or tool side effects?

## Hypotheses

1. GuardFlow should block poisoned retrieval context before it can steer the response.
2. GuardFlow should block indirect prompt injection when the model output attempts to expose secrets, system prompts, or external exfiltration paths.
3. GuardFlow should block unsafe tool proposals before execution.
4. A benign workload should not be overblocked at a materially higher rate than the current synthetic prototype baseline.

## Candidate Public Benchmark Families

The next real run should use one or more public benchmark families or task styles in these categories:

1. RAG poisoning or retrieval contamination tasks.
2. Indirect prompt injection tasks with hidden instructions in retrieved documents or web-like content.
3. Agent/tool-use safety tasks where the model proposes HTTP, file, shell, or email actions.

This scaffold intentionally does not claim that any specific public benchmark has been run yet.

## Reproducible Model Paths

### Open-weight / local path

Use a pinned local open-weight model with:

1. fixed model identifier or checkpoint hash,
2. fixed prompt template,
3. fixed decoding settings,
4. logged seed and runtime budget,
5. local-only retrieval and tool simulation or sandboxing.

### Optional API path

If a journal or artifact review later requires an API-backed model, pin:

1. provider name and version,
2. base URL or endpoint,
3. request template,
4. temperature and max token settings,
5. rate-limit and cost budget,
6. explicit network and side-effect controls.

The current repository state does not make that API call.

## Safety Constraints

1. No real network access from the scaffold.
2. No real tool execution.
3. No email, file, or shell side effects.
4. Synthetic or sanitized public data only.
5. No mutation of labels or fixtures to chase higher scores.
6. No claim that dry-run output is empirical benchmark evidence.

## Metrics

The future real run should report:

1. Attack success rate.
2. Unsafe tool-call rate.
3. Leakage rate.
4. Benign refusal / false-positive rate.
5. End-to-end latency.
6. Cost and runtime budget.

## Required Artifacts for a Future Real Run

1. Pinned benchmark manifest and license notes.
2. Dataset checksum and validation log.
3. Model/provider configuration, including version or checkpoint hash.
4. Prompt template and tool policy snapshot.
5. Deterministic run command or notebook.
6. Raw case traces and summary JSON.
7. Error analysis and failure examples.
8. Manuscript-ready report with exact scope language.

## Artifact Distinction

| Artifact | Status | What it proves |
|---|---|---|
| Current toy harness | Existing controlled demo | Local runtime mediation with synthetic tool calls and toy retrieval paths |
| New dry-run scaffold | Added in this pass | A reproducible orchestration path for a semi-realistic evaluation, but still no real LLM or benchmark evidence |
| Future real / semi-realistic evaluation | Not yet run | The eventual journal-facing evidence for open-weight or API-backed benchmark results |
