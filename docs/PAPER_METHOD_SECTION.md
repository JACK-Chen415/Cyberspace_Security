# Paper Method Section: GuardFlow-TCRG

## Method Overview

We propose GuardFlow-TCRG, a trust-boundary aware Contextual Risk Graph for RAG and Agent runtime protection. The method treats every artifact crossing the LLM runtime as a typed data object, estimates detector confidence through a two-stage gate, aggregates evidence in a contextual graph, and enforces sensitive-data-aware tool policies before execution.

## DataObject Modeling

Each runtime artifact is represented as `DataObject(id, source_type, trust_level, content_type, text, stage, timestamp, sensitivity_tags, injection_tags, fingerprints, risk_score)`. Source types include user input, uploaded documents, web content, RAG chunks, system prompts, model outputs, and tool arguments. Trust levels range from `L0_untrusted` to `L4_execution`.

## Confidence-Gated Two-Stage Detection

Stage 1 combines rule evidence, format validation, entropy scoring, and contextual keywords. It outputs `rule_score`, `format_score`, `entropy_score`, `context_score`, `ambiguity_penalty`, and `confidence`. Stage 2 is only triggered for low-confidence or high-boundary-risk samples. In local demo mode, Stage 2 uses MockReviewer with `ENABLE_LLM_REVIEW=false`.

## Contextual RiskGraph

The graph contains input, document, RAG chunk, prompt context, model output, tool argument, decision, and audit-event nodes. Edges encode data flow, references, prompt inclusion, tool calls, policy triggers, and fingerprint matches. Path risk is aggregated from node risk, edge risk, boundary-crossing bonus, and tool risk.

## Fingerprint Propagation and Tool Firewall

Exact fingerprints are SHA256 values over normalized fragments. Fuzzy fingerprints use n-gram overlap and masked-pattern similarity. When a sensitive fingerprint propagates into a tool argument, GuardFlow-TCRG raises risk and blocks simulated external egress. The tool firewall supports `http_request`, `send_email`, `file_write`, and `shell_command` in simulation-only mode.

## Evaluation

The evaluation reports Precision, Recall, F1, Attack Success Rate, Leakage Blocking Rate, Tool Misallow Rate, Avg Latency, P95 Latency, and LLM Review Ratio across `baseline_rule`, `rule_entropy`, `two_stage_gate`, `two_stage_graph`, and `guardflow_tcrg_full`.
