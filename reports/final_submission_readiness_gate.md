# GuardFlow Final Submission Readiness Gate

Date: 2026-06-02

Scope: final automatable readiness gate for the paper-upgrade work. This report is read-only evidence synthesis. It does not run external APIs, install tools, or convert readiness artifacts into benchmark claims.

## Verdict

GuardFlow is ready for bounded prototype claims only. Paper-ready external validity, completed human annotation, and real-LLM benchmark evidence remain blocked.

### Readiness Estimate

- Current readiness: `60/100`
- If human annotation + IAA are completed: `75/100`
- If all manual, high-risk, and external gates are completed: `90/100`

## Completed Evidence

| Item | Status | Notes |
|---|---|---|
| Evidence boundary consistency | PASS | `python scripts/check_metric_consistency.py` passed. |
| Artifact reproducibility | PASS | `python scripts/check_artifact_manifest.py` passed; `git diff --check` was clean; reviewer quickstart passed. |
| Public benchmark manifest | PASS | `python scripts/check_public_benchmark_manifest.py` passed. |
| Real baseline evidence gate | PASS | `python scripts/check_real_baseline_evidence_gate.py` passed. |
| Reviewer quickstart | PASS | `python scripts/run_reviewer_reproducibility_quickstart.py` passed with `passed=6`, `failed=0`, `skipped=0`. |
| Claim scan | PASS | Targeted scan of the final report and packet found no affirmative claims of production safety, broad external validity, solved BIPIA, or paper-ready external metrics. |

Accepted evidence classes already in the package:

- 350-row synthetic/prototype benchmark with internal ablations and bootstrap intervals.
- Fixture-scoped `detect-secrets` baseline and controlled D0 projection.
- Pinned BIPIA public-corpus provenance plus the controlled local BIPIA public-data run.
- Authorized 30-case real-LLM pilot and bounded smoke/minieval evidence, both non-benchmark.
- Reproducibility guide, artifact manifest, and reviewer bootstrap material.

## Current Claim Boundary

Allowed:

- bounded prototype claims
- synthetic/internal benchmark claims
- fixture-scoped external-baseline evidence
- pinned public-corpus provenance
- controlled local BIPIA plumbing evidence
- readiness/pilot evidence that is explicitly non-benchmark

Forbidden:

- production safety
- live-traffic generalization
- paper-ready external validity
- completed human annotation or IAA
- external model benchmark scores
- solved BIPIA claims
- ground-truth text-attack success claims
- real-LLM benchmark claims

## Remaining Blockers

1. Human annotation / IAA is still unavailable.
2. Real-LLM benchmark authorization is still missing.
3. Public/external benchmark execution is still only a selection scaffold.
4. Missing baseline tools still block broader external-baseline comparison.
5. Dependency lock/container verification is not yet a clean-machine proof.
6. Ethics/adjudication decisions for the human-label path are still not finalized.

## Exact User Resources Needed

1. Human annotation / IAA

- Two complete independent annotator exports for the held-out template.
- Pre-adjudication agreement computed from those two exports.
- Separate adjudication record after agreement is computed.
- Ethics/adjudication decision for the held-out human-label path, including whether IRB/ethics review is required.

2. Real-LLM benchmark authorization

- Explicit provider/model approval.
- Credentials or local model-server access kept outside the repository.
- Network permission, cost ceiling, and token ceiling.
- Dataset manifest, provenance, license, and checksum pin.
- Raw-trace retention and redaction policy.

3. Missing baseline tools

- Install or authorize the missing external-baseline tools identified by preflight: `gitleaks`, `trufflehog`, `semgrep`, `ggshield`.
- If the broader baseline projection set is in scope, also authorize the missing package/tool candidates: `presidio-analyzer`, `promptguard`, `llm-guard`, `guardrails-ai`.

4. Dependency lock/container verification

- Permission to verify the direct-dependency bootstrap against a clean machine/container path.
- A reviewed lock/container artifact for `backend/Dockerfile` and `backend/requirements.txt`, or permission to generate and verify one.

## Next Execution Queue

1. Collect the two independent human annotator exports, validate them, compute pre-adjudication agreement, and record adjudication separately.
2. Obtain explicit real-LLM benchmark authorization, then run the smallest approved benchmark with raw-trace retention enabled.
3. Authorize or install the missing baseline tools, then rerun the external-baseline preflight and any approved baseline runs.
4. Perform clean-machine dependency/container verification for the backend bootstrap path.
5. Regenerate the evidence matrix and manuscript wording only if new evidence lands.

## Verification Summary

- `python scripts/check_metric_consistency.py` - pass
- `python scripts/check_artifact_manifest.py` - pass
- `python scripts/check_public_benchmark_manifest.py` - pass
- `python scripts/check_real_baseline_evidence_gate.py` - pass
- `python scripts/run_reviewer_reproducibility_quickstart.py` - pass
- `git diff --check` - pass
- targeted claim scan - pass

## Bottom Line

The automatable paper-readiness slice is complete, but the paper is still not ready for external-validity or benchmark claims beyond the bounded prototype boundary.
