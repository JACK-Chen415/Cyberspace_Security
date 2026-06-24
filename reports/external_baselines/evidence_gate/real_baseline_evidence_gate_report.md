# GuardFlow Real-Baseline Evidence Gate

- `generated_at`: `2026-06-12T08:23:34Z`
- `overall_state`: `accepted_controlled_projection_only`
- `paper_ready_external_validity`: `false`

The detect-secrets, Gitleaks, and Semgrep preflight fixture baselines plus the detect-secrets D0 projection may support controlled internal synthetic fixture-scope claims only. These artifacts are not paper-ready external validity evidence and do not support broad external comparison, production safety, or superiority claims.

## Decision Table

| Artifact | State | Manuscript Claim Allowed | Claim Scope | Decision |
|---|---|---:|---|---|
| detect-secrets preflight fixture run | `accepted_controlled_projection` | true | preflight_approved_fixture_scope_only | Fixture-scoped first external baseline evidence; not paper-ready external validity. |
| Gitleaks preflight fixture run | `accepted_controlled_projection` | true | preflight_approved_gitleaks_fixture_scope_only | Fixture-scoped real external CLI baseline evidence; not paper-ready external validity. |
| Semgrep prompt-rule preflight fixture run | `accepted_controlled_projection` | true | preflight_approved_semgrep_prompt_fixture_scope_only | Fixture-scoped real external CLI baseline evidence; not paper-ready external validity. |
| detect-secrets D0 projection | `accepted_controlled_projection` | true | controlled_synthetic_secret_scanner_projection_only | Usable only as controlled synthetic secret-scanner projection evidence; not a broad external comparison. |
| detect-secrets synthetic probe | `readiness_only` | false | readiness_only | Prototype normalization smoke record only; no manuscript metric support. |
| controlled synthetic projection bundle | `not_paper_ready` | false | methodology_and_readiness_only | Mixed controlled-projection/readiness bundle is useful as protocol evidence, but it is not paper-ready external validity evidence. |
| install-free environment readiness probe | `readiness_only` | false | readiness_only | PATH/version readiness only; no tool scan or benchmark metric. |

## Tool Readiness

| Tool | State | Installed | Execution Status | Version | Decision |
|---|---|---:|---|---|---|
| detect-secrets | `readiness_only` | true | version_checked | 1.5.0 | Version discovery only; no benchmark scan or external baseline metric. |
| gitleaks | `skipped_missing_tool` | false | skipped_missing_tool |  | Tool is unavailable in the install-free probe; it is not a zero-result baseline. |
| trufflehog | `skipped_missing_tool` | false | skipped_missing_tool |  | Tool is unavailable in the install-free probe; it is not a zero-result baseline. |
| semgrep | `skipped_missing_tool` | false | skipped_missing_tool |  | Tool is unavailable in the install-free probe; it is not a zero-result baseline. |
| ggshield | `skipped_missing_tool` | false | skipped_missing_tool |  | Tool is unavailable in the install-free probe; it is not a zero-result baseline. |

## Gate Issues

- No hard evidence-boundary issues were found in the accepted controlled-projection packages.

## Next-Action Checklist

- [ ] `detect-secrets preflight fixture run` (`accepted_controlled_projection`): Use only as fixture-scoped first external baseline evidence; do not promote it to broad external comparison or paper-ready external-validity evidence.
- [ ] `detect-secrets D0 projection` (`accepted_controlled_projection`): Use only as controlled synthetic secret-scanner projection evidence, not as broad external comparison or external-validity evidence.
- [ ] `Gitleaks preflight fixture run` (`accepted_controlled_projection`): Use only as fixture-scoped secret-scanner evidence; do not promote it to broad external comparison or paper-ready external-validity evidence.
- [ ] `Semgrep prompt-rule preflight fixture run` (`accepted_controlled_projection`): Use only as a weak prompt/RAG rule-engine baseline with a repo-contained rule pack; do not describe it as an independent prompt-injection classifier.
- [ ] `trufflehog/ggshield/broader guardrail tools` (`requires_user_authorization`): Require install/availability or explicit authorization; missing tools remain skipped/readiness only.
- [ ] `real LLM judge/API baseline` (`requires_user_authorization`): Requires user-provided credential and explicit real-provider run protocol; do not run now.
- [ ] `public held-out dataset` (`not_paper_ready`): Requires dataset, license, and label mapping before paper-ready external validity.

## Future Requirements

| Subject | State | Decision |
|---|---|---|
| real LLM judge/API baseline | `requires_user_authorization` | Do not run in this gate; requires explicit authorization and credentials. |
| public held-out dataset | `not_paper_ready` | Needed before any paper-ready external-validity claim. |
| trufflehog/ggshield and broader prompt-guard benchmark comparison | `requires_user_authorization` | Gitleaks and Semgrep now have bounded fixture-scope runs; broader comparisons remain pending. |

## State Counts

| State | Count |
|---|---:|
| `accepted_controlled_projection` | 4 |
| `not_paper_ready` | 2 |
| `readiness_only` | 3 |
| `requires_user_authorization` | 2 |
| `skipped_missing_tool` | 4 |
