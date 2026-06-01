# GuardFlow High-Level Paper Upgrade Wave

Date: 2026-05-30
Repo: `/home/win/Project/Cyberspace_Security`
Baseline commit: `eec5750 feat: publish GuardFlow security gateway project`

## Goal
Upgrade GuardFlow from a strong engineering/course demo into a more credible high-level paper candidate by strengthening:

1. Research framing and contribution claims.
2. Benchmark scale/diversity/metrics.
3. Baselines, ablations, robustness, and error analysis.
4. Method layer: runtime risk pipeline, data-flow/trust-boundary rationale, explainability.
5. Reproducibility package and paper-oriented documentation.

## Constraints
- Keep all data synthetic. No real secrets, PII, or real exfiltration endpoints.
- Do not overclaim production-grade or real-world benchmark validity.
- Preserve working backend/frontend behavior.
- Use Codex for implementation; Hermes PM verifies; Gemini reviews if available.
- Final state must be committed and pushed to GitHub.

## Target acceptance
- Backend tests pass.
- Frontend build passes.
- Evaluation regenerates with expanded dataset and richer metrics.
- Smoke test passes.
- Docs clearly distinguish synthetic benchmark from real-world production claims.
- README/paper docs explain research questions, contributions, threat model, limitations, and next steps.
