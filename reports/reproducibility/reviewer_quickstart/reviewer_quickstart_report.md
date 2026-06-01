# GuardFlow Reviewer Reproducibility Quickstart Report

Generated at: `2026-06-01T22:09:25Z`

## Evidence Boundary

Partial reviewer quickstart/protocol evidence only. This run validates committed manifests, metric consistency, public benchmark provenance gates, and no-call/no-write readiness gates. It is not a full reproduction claim, does not resolve the Python dependency lock/container gap, and does not create new benchmark, external-baseline, real-LLM, production, or deployment-safety evidence.

## Summary

- Commands: 6
- Passed: 6
- Failed: 0
- Skipped: 0
- Checkout clean by default: true

## Ambient Assumptions

- Run from the repository root with an already prepared Python environment.
- The repository currently has backend/requirements.txt and frontend lockfiles, not a resolved Python lockfile or container recipe.
- No package installation, downloads, external APIs, LLM/model calls, or expensive optional regeneration are part of this quickstart.

## Command Outcomes

| Label | Status | Exit | Output mode | Command |
| --- | --- | ---: | --- | --- |
| artifact_manifest_check | passed | 0 | read_only_repo_check | `python scripts/check_artifact_manifest.py` |
| metric_consistency_check | passed | 0 | read_only_repo_check | `python scripts/check_metric_consistency.py` |
| public_benchmark_manifest_check | passed | 0 | read_only_repo_check | `python scripts/check_public_benchmark_manifest.py` |
| real_baseline_evidence_gate_temp_output | passed | 0 | temporary_output_only | `python scripts/check_real_baseline_evidence_gate.py --output-dir <redacted-temp-path>/real_baseline_evidence_gate` |
| external_baseline_preflight_temp_output | passed | 0 | temporary_output_only | `python scripts/check_external_baseline_preflight.py --json-report <redacted-temp-path>/external_baseline_preflight.json --markdown-report <redacted-temp-path>/external_baseline_preflight.md` |
| public_bipia_model_preflight_check_only | passed | 0 | check_only_no_write | `python scripts/check_public_bipia_model_benchmark_preflight.py --check-only` |

## Expected Outcomes

- `artifact_manifest_check`: Passes manifest/schema/existence checks and scans the reproducibility guide/manifest for local paths or secrets.
  - stdout tail: `artifact manifest check passed: 20 categories, 194 required artifacts`
- `metric_consistency_check`: Passes paper-facing metric and evidence-boundary consistency checks.
  - stdout tail: `paper metric/evidence consistency checks passed`
- `public_benchmark_manifest_check`: Passes public benchmark provenance, checksum, license, and controlled-run boundary checks.
  - stdout tail: `public benchmark manifest check passed: reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.json`
- `real_baseline_evidence_gate_temp_output`: Writes the real-baseline evidence gate to scratch and preserves the controlled/readiness-only boundary.
  - stdout tail: `real-baseline evidence gate passed: real_baseline_evidence_gate_report.json real_baseline_evidence_gate_report.md`
- `external_baseline_preflight_temp_output`: Writes install-free external-baseline preflight reports to scratch; missing tools are skipped, not scored.
  - stdout tail: `wrote <redacted-temp-path>/external_baseline_preflight.json and <redacted-temp-path>/external_baseline_preflight.md; installed=1; ready=1; missing=3`
- `public_bipia_model_preflight_check_only`: Runs the public BIPIA model benchmark readiness gate without writing reports or calling any model/API.
  - stdout tail: `public BIPIA model preflight checked without writing reports; selected_model_mode=external_openai_compatible; ready_for_authorized_first_run=false`

## Remaining Reproducibility Blockers

- No resolved Python dependency lockfile or container recipe for reviewer environment parity.
- No single command that installs/builds dependencies from a clean machine without network assumptions.
- No full external-model/public-benchmark reproduction path; current public BIPIA model gate is check-only/readiness-only.
- No completed independent human annotations, adjudication records, or IAA evidence.
