# GuardFlow Clean-Checkout Reproducibility Rehearsal

- `generated_at_utc`: `2026-06-01T21:46:54Z`
- `local_rehearsal_date`: `2026-06-02`
- `original_repo`: `/home/win/Project/Cyberspace_Security`
- `clean_clone`: `/tmp/guardflow-clean-clone-0uRUMc`
- `head`: `62cc420869fef267dde42090acb8c782e3176f94`
- `python`: `Python 3.11.15`
- `evidence_boundary`: clean-checkout rehearsal and paper-readiness report only; no new benchmark metric, external-baseline score, real-LLM result, production-security claim, or full-reproducibility claim is created by this report.

## Executive Status

The fresh local clone could run the current lightweight core evidence gates, manifest checks, readiness preflights, and focused evidence-gate pytest subset using the already-available Python environment. This is not a full reproducibility claim: no packages were installed, no dependency lockfile was found, no external APIs or LLM/model endpoints were called, no downloads were performed, and 8 optional expensive regeneration commands were skipped by design.

The original checkout started clean and remained clean after the required final checks. The temp clone started clean. It ended with one untracked generated report directory only because `check_public_bipia_model_benchmark_preflight.py` rejects absolute `/tmp` output paths and requires a repo-relative `reports/` output directory.

## Command Log

| Label | CWD | Command | Exit | Status | Result |
|---|---|---|---:|---|---|
| original status sanity | `/home/win/Project/Cyberspace_Security` | `git status --short` | 0 | passed | clean working tree |
| original artifact manifest | `/home/win/Project/Cyberspace_Security` | `python scripts/check_artifact_manifest.py` | 0 | passed | `20 categories, 189 required artifacts` |
| original metric consistency | `/home/win/Project/Cyberspace_Security` | `python scripts/check_metric_consistency.py` | 0 | passed | paper metric/evidence consistency passed |
| original diff check | `/home/win/Project/Cyberspace_Security` | `git diff --check` | 0 | passed | no whitespace errors |
| worktree attempt | `/home/win/Project/Cyberspace_Security` | `tmpdir=$(mktemp -d /tmp/guardflow-worktree-check-XXXXXX); git worktree add --detach "$tmpdir" HEAD` | 128 | failed | `.git/worktrees` is read-only in this environment |
| local clone fallback | `/home/win/Project/Cyberspace_Security` | `tmpdir=$(mktemp -d /tmp/guardflow-clean-clone-XXXXXX); git clone --no-hardlinks /home/win/Project/Cyberspace_Security "$tmpdir"` | 0 | passed | cloned to `/tmp/guardflow-clean-clone-0uRUMc` |
| clean clone status | `/tmp/guardflow-clean-clone-0uRUMc` | `git status --short` | 0 | passed | clean before rehearsal commands |
| clean checkout runner | `/tmp/guardflow-clean-clone-0uRUMc` | `python scripts/run_clean_checkout_rehearsal.py --output-dir /tmp/guardflow-rehearsal-clean-0uRUMc --continue-on-failure --skip-expensive` | 0 | passed | `passed=10 failed=0 skipped=8 gaps=8`; all required core commands passed |
| public benchmark manifest | `/tmp/guardflow-clean-clone-0uRUMc` | `python scripts/check_public_benchmark_manifest.py` | 0 | passed | public benchmark manifest passed |
| external baseline preflight | `/tmp/guardflow-clean-clone-0uRUMc` | `python scripts/check_external_baseline_preflight.py --json-report /tmp/guardflow-external-preflight-0uRUMc.json --markdown-report /tmp/guardflow-external-preflight-0uRUMc.md` | 0 | passed | `installed=1; ready=1; missing=3`; readiness-only |
| real baseline evidence gate | `/tmp/guardflow-clean-clone-0uRUMc` | `python scripts/check_real_baseline_evidence_gate.py --output-dir /tmp/guardflow-real-baseline-gate-0uRUMc` | 0 | passed | `overall_state=accepted_controlled_projection_only`; `paper_ready_external_validity=false` |
| BIPIA preflight absolute-output attempt | `/tmp/guardflow-clean-clone-0uRUMc` | `python scripts/check_public_bipia_model_benchmark_preflight.py --output-dir /tmp/guardflow-bipia-preflight-0uRUMc --json-path /tmp/guardflow-bipia-preflight-0uRUMc/public_bipia_model_benchmark_preflight_report.json --markdown-path /tmp/guardflow-bipia-preflight-0uRUMc/public_bipia_model_benchmark_preflight_report.md` | 1 | failed | absolute `/tmp` output rejected: `--output-dir must be repo-relative under reports/` |
| BIPIA preflight repo-relative output | `/tmp/guardflow-clean-clone-0uRUMc` | `python scripts/check_public_bipia_model_benchmark_preflight.py --output-dir reports/reproducibility/clean_checkout_rehearsal_2026_06_02/bipia_model_preflight` | 0 | passed | offline preflight worked; `ready_for_authorized_first_run=false` |
| focused pytest subset | `/tmp/guardflow-clean-clone-0uRUMc` | `PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest backend/tests/test_artifact_manifest.py backend/tests/test_public_benchmark_manifest.py backend/tests/test_real_baseline_evidence_gate.py backend/tests/test_external_baseline_preflight.py backend/tests/test_public_bipia_model_benchmark_preflight.py backend/tests/test_paper_claims_consistency.py -q -p no:cacheprovider` | 0 | passed | `36 passed in 0.81s` |
| clean clone post-rehearsal status | `/tmp/guardflow-clean-clone-0uRUMc` | `git status --short` | 0 | passed with generated artifact | `?? reports/reproducibility/clean_checkout_rehearsal_2026_06_02/` |
| clean clone diff check | `/tmp/guardflow-clean-clone-0uRUMc` | `git diff --check` | 0 | passed | no whitespace errors |

## Core Runner Detail

Passed required core commands:

- `artifact_manifest_check`
- `validate_eval_dataset`
- `validate_heldout_eval_dataset`
- `validate_annotation_exports_template`
- `validate_realistic_eval_dataset`
- `metric_consistency_check`
- `external_baseline_environment_probe`
- `external_baseline_registry_plan`
- `external_baseline_probe_no_execute`
- `annotation_agreement_scaffold`

Skipped optional expensive commands:

- `synthetic_evaluation`
- `internal_bootstrap_ci`
- `robustness_calibration_diagnostics`
- `semirealistic_scaffold`
- `realistic_trace_local_mock`
- `realistic_trace_replay`
- `threshold_sensitivity_dry_run`
- `threshold_sensitivity_policy_sweep`

## Dependency State

The repo has pinned direct Python requirements in `backend/requirements.txt`, but no resolved dependency lockfile was found by:

```text
find . -maxdepth 2 \( -name 'poetry.lock' -o -name 'uv.lock' -o -name 'Pipfile.lock' -o -name 'requirements.lock' -o -name 'conda-lock.yml' \) | sort
```

Output was empty. This rehearsal therefore depends on the ambient Python 3.11.15 environment and already-installed packages.

## Reproducibility Blockers

- No resolved dependency lockfile or container recipe was found.
- Linked `git worktree add --detach` is blocked here by a read-only `.git/worktrees`; the local clone fallback succeeded.
- The clean-checkout runner skipped 8 optional expensive regeneration commands, so this is a partial rehearsal.
- External-baseline readiness is partial: `detect-secrets` is available and pinned at `1.5.0`, while `gitleaks`, `trufflehog`, and `semgrep` are missing on `PATH`.
- Public BIPIA model preflight remains not ready for an authorized first run: authorization, enable, cost acknowledgement, credential, base URL, and model env vars are absent.
- `check_public_bipia_model_benchmark_preflight.py` rejects absolute `/tmp` output paths and requires repo-relative `reports/` output, which dirties a fresh checkout unless generated reports are committed, moved, or cleaned.
- No external APIs, LLM/model endpoints, downloads, installs, user-file scans, or real benchmark executions were performed.

## Readiness Conclusion

Already reproducible: the current lightweight evidence gates and manifest/readiness checks can run from a fresh local clone in the existing environment, and the focused evidence-gate pytest subset passes.

Needs the next slice: add a resolved dependency lock or container recipe, document a clean reviewer bootstrap path, decide how to handle generated preflight reports without dirtying a fresh checkout, and separate credentialed/model benchmark instructions from offline reproducibility gates.
