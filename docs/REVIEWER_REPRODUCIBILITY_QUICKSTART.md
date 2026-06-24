# GuardFlow Reviewer Reproducibility Quickstart

Date: 2026-06-02

This is a partial reviewer bootstrap path. It exercises the safe no-write or temp-output checks that are already in the repository, but it does not claim full reproduction.

## Environment Bootstrap

Prepare Python in a virtual environment before running the checks. The reviewer bootstrap recipe is documented in `docs/REVIEWER_ENVIRONMENT_BOOTSTRAP.md`, and the direct-dependency seed is `requirements/reviewer-bootstrap.txt`.

```bash
python3.11 -m venv .venv-reviewer
source .venv-reviewer/bin/activate
python -m pip install -r requirements/reviewer-bootstrap.txt
```

The requirements seed reuses `backend/requirements.txt`. It is not a resolved transitive lockfile and does not prove fresh-machine reproducibility.

## What It Covers

- committed artifact manifest hygiene
- metric/evidence consistency
- held-out annotation evidence gate with scratch output
- public benchmark manifest checks
- real-baseline evidence gate with scratch output
- external-baseline preflight with scratch output
- public BIPIA model preflight in `--check-only` mode

## Default Command

```bash
python scripts/run_reviewer_reproducibility_quickstart.py
```

Expected outcome:

- the runner report is written to a temp directory outside the repository
- the subprocess gates either read only or write only to temp scratch
- the console summary includes `checkout_clean_by_default=true`

## Refresh The Committed Example Report

```bash
python scripts/run_reviewer_reproducibility_quickstart.py --output-dir reports/reproducibility/reviewer_quickstart
```

Expected outcome:

- `reports/reproducibility/reviewer_quickstart/reviewer_quickstart_report.json`
- `reports/reproducibility/reviewer_quickstart/reviewer_quickstart_report.md`

## Underlying Commands

```bash
python scripts/check_artifact_manifest.py
python scripts/check_metric_consistency.py
python scripts/check_annotation_agreement_evidence_gate.py --annotations reports/heldout_annotation/pre_adjudication_combined.jsonl --agreement-json reports/heldout_annotation/pre_adjudication_agreement.json --human-approval-json reports/heldout_annotation/human_approval_record.json --json-report <temp>/annotation_agreement_evidence_gate.json --markdown-report <temp>/annotation_agreement_evidence_gate.md
python scripts/check_public_benchmark_manifest.py
python scripts/check_real_baseline_evidence_gate.py --output-dir <temp>
python scripts/check_external_baseline_preflight.py --json-report <temp>/external_baseline_preflight.json --markdown-report <temp>/external_baseline_preflight.md
python scripts/check_public_bipia_model_benchmark_preflight.py --check-only
```

## Expected Boundary

This quickstart is reviewer bootstrap evidence only. It does not:

- install packages
- download data or models
- call external APIs or LLMs
- run optional expensive regeneration
- resolve the full dependency-lock/container gap
- establish full reproducibility or paper-ready external validity
- turn the 16-case human-approved held-out seed into broad held-out generalization evidence
