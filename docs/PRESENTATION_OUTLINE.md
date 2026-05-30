# Presentation Outline

## Slide 1 - Title

GuardFlow: 面向 RAG 与智能体的大模型数据泄露与提示注入防护系统

## Slide 2 - Problem

Traditional security controls protect networks and web apps, but LLM applications add runtime risks: polluted documents, leaked context, and unsafe Agent tools.

## Slide 3 - Threat Scenarios

- RAG document hidden Prompt Injection.
- Secrets in `.env` or code snippets.
- Tool-call exfiltration.

## Slide 4 - System Architecture

AI app -> GuardFlow gateway -> detectors -> policy engine -> simulated LLM/tool layer -> audit visualization -> Admin control plane.

## Slide 5 - Innovation 1

Trust-boundary-aware RAG security detection.

## Slide 6 - Innovation 2

Sensitive data-flow tracing and leakage path reconstruction.

## Slide 7 - Innovation 3

Agent tool-call firewall.

## Slide 8 - Demo

Run the five built-in scenarios and show the audit detail graph, key lifecycle, and access-event panel.

## Slide 9 - Experiments

Detection metrics, blocking rate, false-allow rate, latency, and ablation.

## Slide 10 - Summary

GuardFlow provides a practical defensive runtime control layer for LLM applications.
