# Paper Outline

Title: GuardFlow: A Runtime Security Gateway for Data Leakage and Prompt Injection Defense in RAG and Agent Applications

## Abstract

Introduce RAG/Agent risks, present GuardFlow's trust-boundary-aware detection, sensitive data-flow tracing, tool firewall, and evaluation results.

## 1. Introduction

- Growth of LLM applications.
- Runtime risks in RAG and Agent workflows.
- Limitations of simple sensitive-word filtering.
- Contributions.

## 2. Related Work

- Sensitive information detection.
- Prompt Injection defense.
- RAG security and data poisoning.
- Agent tool-use safety.
- AI security gateways.

## 3. Threat Model and Requirements

- Untrusted sources.
- Sensitive assets.
- Attack goals.
- Defensive boundaries.

## 4. GuardFlow Design

- Gateway architecture.
- Source labels and trust boundaries.
- Detection pipeline.
- Policy and audit model.

## 5. Core Methods

- Sensitive data detection.
- Prompt Injection/RAG pollution detection.
- Fingerprint-based data-flow tracing.
- Agent tool firewall.
- Risk scoring.

## 6. Experiments

- Dataset construction.
- Metrics.
- Baselines and ablation.
- Results and latency.

## 7. System Demonstration

- Five demo scenarios.
- Audit visualization.
- Deployment and reproducibility.

## 8. Conclusion

- Summary.
- Limitations.
- Future work: browser plugin, enterprise gateway, richer models, private deployment.

