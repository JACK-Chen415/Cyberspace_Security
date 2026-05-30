# GuardFlow manuscript continuation: blocker and citation refresh

Timestamp: 2026-05-30T01:31Z

## Active objective

Continue the 12-hour iterative manuscript workflow for the GuardFlow paper, using the
requested research-writing skills and Nature-style tooling, until the final academic
paper package is verified as complete. The requested final state remains:

- standard academic manuscript structure and layout;
- professional figures/icons;
- professional citations;
- final manuscript artifacts suitable for review/submission packaging.

This continuation does not mark the goal complete.

## Current blocker

Local command execution is still failing before a shell process can start. The failure
occurs even for trivial commands such as `pwd` and for attempts to read the requested
skill files with `sed`.

Representative error:

```text
CreateProcess { message: "Rejected(\"Failed to create unified exec process: No such file or directory (os error 2)\")" }
```

Because of this, the following items remain unverified in the current worktree:

- current manuscript source;
- previously generated PDF/HTML/DOCX artifacts;
- citation-closure scripts and QA outputs;
- exact figure assets and layout state;
- contents of the named skill files beyond the metadata available in the active session.

## Nature figure gate

The Nature figure workflow requires a plotting backend selection before any figure
generation, preview, export, or QA. No backend selection is recorded in the current
thread state.

Required user input:

```text
Python or R?
```

Until this is answered, no Nature-style figures should be generated.

## Citation refresh from external verification

The reference spine remains viable for a bounded GuardFlow manuscript if claims are
kept conservative and tied to the small synthetic evaluation.

1. OWASP GenAI Security Project, *OWASP Top 10 for LLM Applications 2025*.
   Authoritative source: OWASP project and 2025 PDF.
   Supports: threat taxonomy for LLM applications, especially prompt injection,
   sensitive information disclosure, insecure output handling, excessive agency,
   and related GenAI application security risks.
   Use conservatively: not empirical evidence for GuardFlow performance.

2. NIST, *Artificial Intelligence Risk Management Framework (AI RMF 1.0)*,
   NIST AI 100-1, 2023. DOI: 10.6028/NIST.AI.100-1.
   Supports: risk management framing, governance, mapping, measurement, and
   management language for AI systems.
   Use conservatively: not specific to GuardFlow or prompt-injection detection
   performance.

3. NIST, *Artificial Intelligence Risk Management Framework: Generative Artificial
   Intelligence Profile*, NIST AI 600-1, 2024.
   Supports: generative-AI-specific risk framing and lifecycle controls.
   Use conservatively: policy/profile support, not a benchmark.

4. Greshake et al., *Not what you've signed up for: Compromising Real-World
   LLM-Integrated Applications with Indirect Prompt Injection*, ACM AISec 2023.
   Supports: indirect prompt injection as a concrete attack class against
   LLM-integrated applications.
   Use conservatively: supports threat model and attack surface, not GuardFlow
   detection metrics.

5. Liu et al., *Prompt Injection Attack against LLM-Integrated Applications*,
   arXiv:2306.05499, 2023.
   Supports: prompt injection in LLM-integrated applications and attack outcomes
   such as prompt theft or unauthorized model use.
   Use conservatively: preprint/non-peer-reviewed unless citing arXiv status.

6. Yi et al., *Benchmarking and Defending against Indirect Prompt Injection
   Attacks on Large Language Models*, KDD 2025.
   Supports: benchmark framing for indirect prompt-injection evaluation and
   defense discussion.
   Use conservatively: 2025 KDD publication; verify final bibliographic details
   before camera-ready export.

7. Zou et al., *PoisonedRAG: Knowledge Corruption Attacks to Retrieval-Augmented
   Generation of Large Language Models*, USENIX Security 2025.
   Supports: RAG-specific knowledge corruption and retrieval poisoning threat
   context.
   Use conservatively: supports RAG threat motivation, not runtime gateway
   effectiveness.

8. Ruan et al., *Identifying the Risks of LM Agents with an LM-Emulated Sandbox*,
   ICLR 2024.
   Supports: tool-using LM agent risk, high-stakes tool scenarios, and sandboxed
   agent-risk evaluation.
   Use conservatively: supports agent/tool risk framing and simulation language.

9. Fang et al., *LLM Agents can Autonomously Hack Websites*, arXiv:2402.06664,
   2024.
   Supports: security risks from autonomous, tool-capable LLM agents.
   Use conservatively: arXiv status; avoid broad claims about all models or all
   deployment settings.

10. Mireshghallah et al., *Can LLMs Keep a Secret? Testing Privacy Implications
    of Language Models via Contextual Integrity Theory*, ICLR 2024.
    Supports: inference-time privacy leakage and contextual privacy-risk framing.
    Use conservatively: supports privacy motivation, not GuardFlow PII classifier
    generalization.

11. Carlini et al., *Extracting Training Data from Large Language Models*,
    USENIX Security 2021.
    Supports: language-model memorization and data-extraction risk background.
    Use conservatively: training-data extraction is adjacent privacy background,
    not equivalent to runtime leakage in GuardFlow.

## Claim boundaries to preserve

- Evaluation uses 12 synthetic samples only.
- Sensitive-data F1: 90.9%.
- Prompt-injection F1: 92.3%.
- Leakage blocking: 9/9.
- High-risk tool blocking: 3/3.
- Average latency: 0.68 ms.
- P95 latency: 1.52 ms.
- Latency excludes LLM inference, retrieval, network, persistence, real tools,
  and concurrency.
- Fingerprint tracing is candidate same-session association, not causal
  propagation proof.
- Current fingerprinting uses truncated SHA-256, not keyed HMAC.
- Tool calls are simulated, not production tool executions.

## Next executable steps after environment recovery

1. Re-read the requested skill files and any referenced templates/scripts.
2. Inspect the current manuscript source and deliverables.
3. Apply citation wording and claim-boundary fixes only where current text needs them.
4. After the user chooses `Python` or `R`, generate and QA Nature-style figures using
   that backend only.
5. Regenerate HTML/PDF/DOCX deliverables.
6. Run citation closure, overclaim scan, visual QA, and manifest update.

