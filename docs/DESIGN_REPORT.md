# GuardFlow Design Report

## 1. Background

RAG and Agent-based LLM applications introduce runtime security risks that are not fully covered by traditional web, host, or network defenses. Untrusted documents may inject instructions into prompts, user context may contain privacy data or credentials, and Agents may be induced to call tools that leak data or perform unsafe actions.

GuardFlow addresses these risks as a runtime security gateway between AI applications and model/tool layers.

## 2. Threat Model

Protected assets:

- Simulated personal information and credentials.
- System prompts and policy instructions.
- RAG knowledge-base content.
- Tool-call parameters.
- Audit evidence and data-flow records.

Threats:

- Sensitive data leakage from user input or documents.
- Prompt Injection and RAG document pollution.
- System prompt theft.
- Agent tool misuse and simulated external exfiltration.
- Hidden malicious instructions in comments, encodings, or invisible characters.

Out of scope:

- Real offensive exploitation.
- Real external network exfiltration.
- Real shell execution.
- Protection against every possible natural-language jailbreak.

## 3. System Architecture

GuardFlow contains seven subsystems:

- Security gateway: OpenAI-compatible facade and analysis API.
- Detection engine: sensitive information and Prompt Injection detectors.
- Policy engine: risk scoring and allow/confirm/mask/block decisioning.
- Trace engine: normalized fingerprints, graph nodes, and propagation edges.
- Audit platform: persisted sessions, findings, tool events, timelines, and visualization.
- Control plane: system readiness, active policy profile, policy dry-run, export limits, audit retention cleanup, API-key lifecycle, and access-event audit.
- Workspace context: `X-GuardFlow-Workspace`-scoped audit storage, policy binding, and isolation-aware statistics.
- Authorization: scoped API-key principals for analysis, audit, policy, system, and workspace operations.

## 4. Key Algorithms

Sensitive detection combines regular expressions, checksum-style validation where practical, entropy heuristics, and context keywords.

Prompt Injection detection combines explicit instruction patterns, exfiltration intent patterns, tool-abuse patterns, HTML comment scanning, Base64 decoding, and zero-width character detection.

Data-flow tracing normalizes sensitive fragments, hashes them into fingerprints, and links source and sink nodes when the same fingerprint appears in prompt, output, or tool arguments.

Risk scoring uses four factors:

- Sensitive severity.
- Exposure location.
- Attack intent.
- Tool danger.

## 5. Implementation

Backend uses FastAPI and SQLite. Frontend uses Vue 3 and Vite. The default LLM and tool layer are simulated to ensure safe, reproducible local demonstration.

The productized control plane exposes `/api/system/status`, `/api/policies/active`, `/api/policies/dry-run`, `/api/policies/profiles`, `/api/workspaces`, `/api/tokens`, `/api/access-events`, `/api/audits/search`, and `/api/audits/retention/run` so operators can inspect gateway readiness, see the active policy and rule version, test a risky payload without persistence, inspect workspace scope, manage runtime credentials, search access history, and clean old minimized audit traces.

## 6. GuardFlow-TCRG Method Upgrade

The upgraded method adds five implementation-level mechanisms:

- Trust-boundary aware `DataObject` modeling for all runtime artifacts.
- Confidence-Gated Two-Stage Detection with rule, format, entropy, context, ambiguity, confidence, and MockReviewer review fields.
- Contextual `RiskGraph` aggregation over data-flow, prompt-inclusion, fingerprint-match, tool-call, policy-trigger, and audit-event edges.
- Exact and fuzzy sensitive fingerprint propagation from low-trust sources into model output and tool arguments.
- Simulation-only Agent tool firewall for `http_request`, `send_email`, `file_write`, and `shell_command`.

The three paper-facing method innovations are:

1. 可信边界感知的数据对象建模。
2. 双阶段置信门控与上下文风险图谱检测。
3. 面向 Agent 的敏感数据流追踪与工具防火墙。
