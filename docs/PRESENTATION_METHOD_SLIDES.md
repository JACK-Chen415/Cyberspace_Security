# GuardFlow-TCRG Presentation Slides

## Slide 1: Title

GuardFlow-TCRG: Trust-boundary aware Contextual Risk Graph for RAG and Agent Runtime Security.

## Slide 2: Problem

RAG and Agent systems mix low-trust documents, user prompts, model outputs, and executable tool parameters. A flat detector cannot explain how risk propagates across these boundaries.

## Slide 3: Innovation 1

Trust-boundary aware DataObject modeling converts every artifact into a unified evidence carrier with source, trust level, stage, tags, fingerprints, and risk.

## Slide 4: Innovation 2

Confidence-gated two-stage detection combines fast local signals with selective MockReviewer/LLM review and contextual RiskGraph aggregation.

## Slide 5: Innovation 3

Sensitive fingerprint propagation plus Agent tool firewall reconstructs leakage paths and blocks simulated external egress.

## Slide 6: RiskGraph

Nodes: input, document, RAG chunk, prompt context, model output, tool argument, decision, audit event. Edges: data flow, reference, prompt inclusion, tool call, policy trigger, fingerprint match.

## Slide 7: Demo Scenarios

Hidden HTML injection, `.env` leakage, RAG exfiltration pollution, Agent HTTP/email exfiltration, and multi-turn contextual attack.

## Slide 8: Evaluation

Report Precision, Recall, F1, Attack Success Rate, Leakage Blocking Rate, Tool Misallow Rate, Avg/P95 Latency, and LLM Review Ratio.

## Slide 9: Safety Boundary

All examples are synthetic. Tools are simulated. No real secret, personal data, egress, or dangerous command is used.

## Slide 10: Takeaway

GuardFlow-TCRG makes runtime security explainable as typed data objects, gated evidence, graph risk, and enforceable tool decisions.
