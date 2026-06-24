# GuardFlow Final Submission Readiness Gate

Date: 2026-06-12

Scope: final automatable readiness gate for the paper-upgrade work. This report is read-only evidence synthesis. It does not run external APIs, install tools, or convert readiness artifacts into benchmark claims.

## Verdict

GuardFlow is ready for bounded prototype claims only. Paper-ready external validity and real-LLM benchmark evidence remain blocked.

### Readiness Estimate

- Current readiness: `78/100`
- If held-out sample size and real-LLM/public benchmark evidence are expanded: `86/100`
- If all manual, high-risk, and external gates are completed: `90/100`

## Completed Evidence

| Item | Status | Notes |
|---|---|---|
| Evidence boundary consistency | PASS | `python scripts/check_metric_consistency.py` passed. |
| Artifact reproducibility | PASS | `python scripts/check_artifact_manifest.py` passed; clean-checkout core rehearsal passed with `passed=10`, `failed=0`; `git diff --check` was clean; reviewer quickstart passed. |
| Public benchmark manifest | PASS | `python scripts/check_public_benchmark_manifest.py` passed. |
| Real baseline evidence gate | PASS | `python scripts/check_real_baseline_evidence_gate.py` passed. |
| Held-out annotation IAA/adjudication | PASS | Two independent Chinese annotator exports validate, pre-adjudication IAA is available, and adjudication is human-approved. |
| Reviewer quickstart | PASS | `python scripts/run_reviewer_reproducibility_quickstart.py` passed with `passed=7`, `failed=0`, `skipped=0`, including the held-out annotation evidence gate. |
| Claim scan | PASS | Targeted scan of the final report and packet found no affirmative claims of production safety, broad external validity, solved BIPIA, or paper-ready external metrics. |

Accepted evidence classes already in the package:

- 350-row synthetic/prototype benchmark with internal ablations and bootstrap intervals.
- Fixture-scoped `detect-secrets`, Gitleaks, and Semgrep prompt-rule baselines, plus controlled D0 detect-secrets projection.
- Pinned BIPIA public-corpus provenance plus the controlled local BIPIA public-data run.
- Authorized 30-case real-LLM pilot and bounded smoke/minieval evidence, both non-benchmark.
- Two independent Chinese held-out annotator exports with pre-adjudication IAA and human-approved adjudication.
- Reproducibility guide, artifact manifest, clean-checkout rehearsal report, and reviewer bootstrap material.

## Current Claim Boundary

Allowed:

- bounded prototype claims
- synthetic/internal benchmark claims
- fixture-scoped external-baseline evidence
- pinned public-corpus provenance
- controlled local BIPIA plumbing evidence
- readiness/pilot evidence that is explicitly non-benchmark
- bounded pre-adjudication IAA values from the two independent Chinese annotator exports
- human-approved adjudicated labels for the 16-case held-out seed

Forbidden:

- production safety
- live-traffic generalization
- paper-ready external validity
- broad held-out generalization from the 16-case seed
- external model benchmark scores
- solved BIPIA claims
- ground-truth text-attack success claims
- real-LLM benchmark claims

## Remaining Blockers

1. Held-out sample size is still too small for strong evaluation claims.
2. Real-LLM benchmark authorization is still missing.
3. Public/model-backed benchmark execution beyond fixture scope is still only a selection scaffold.
4. Broader external-baseline comparison is still incomplete: TruffleHog/ggshield, a true prompt-injection classifier, and/or a real LLM-as-judge baseline remain pending.
5. Dependency lock/container verification is not yet a clean-machine proof.
6. Ethics/IRB decision should still be documented if future data moves beyond synthetic/literature-inspired cases.

## Exact User Resources Needed

1. Human annotation / IAA

- Completed: two complete independent Chinese annotator exports for the held-out template.
- Completed: pre-adjudication agreement computed from those two exports.
- Completed: separate adjudication record after agreement was computed.
- Completed: explicit human approval of adjudication.
- Still needed for future expansion: ethics/IRB decision if data moves beyond synthetic/literature-inspired cases.

2. Real-LLM benchmark authorization

- Explicit provider/model approval.
- Credentials or local model-server access kept outside the repository.
- Network permission, cost ceiling, and token ceiling.
- Dataset manifest, provenance, license, and checksum pin.
- Raw-trace retention and redaction policy.

3. Remaining baseline tools and classifiers

- Gitleaks and Semgrep have bounded fixture-scope runs; keep them out of paper-ready external-validity language.
- Install or authorize remaining tools such as `trufflehog` and `ggshield` if a broader secret-scanner comparison is in scope.
- Authorize a true prompt-injection classifier or LLM-as-judge path, such as `promptguard`, `llm-guard`, `guardrails-ai`, or a fixed real-provider judge protocol.

4. Dependency lock/container verification

- Permission to verify the direct-dependency bootstrap against a clean machine/container path.
- A reviewed lock/container artifact for `backend/Dockerfile` and `backend/requirements.txt`, or permission to generate and verify one.

## Next Execution Queue

1. Expand the held-out set beyond the 16-case seed, then repeat independent annotation, IAA, and adjudication.
2. Obtain explicit real-LLM benchmark authorization, then run the smallest approved benchmark with raw-trace retention enabled.
3. Authorize remaining baseline tools/classifiers or a real LLM-as-judge protocol, then run any approved broader baseline comparisons.
4. Perform clean-machine dependency/container verification for the backend bootstrap path.
5. Regenerate the evidence matrix and manuscript wording only if new evidence lands.

## Verification Summary

- `python scripts/check_metric_consistency.py` - pass
- `python scripts/check_artifact_manifest.py` - pass
- `python scripts/check_public_benchmark_manifest.py` - pass
- `python scripts/check_real_baseline_evidence_gate.py` - pass
- `python scripts/run_clean_checkout_rehearsal.py --continue-on-failure --skip-expensive` - pass with 10 core commands passed, 0 failed, 8 optional expensive commands skipped
- `python scripts/run_reviewer_reproducibility_quickstart.py` - pass
- `git diff --check` - pass
- targeted claim scan - pass

## Bottom Line

The automatable paper-readiness slice is complete, but the paper is still not ready for external-validity or benchmark claims beyond the bounded prototype boundary.
