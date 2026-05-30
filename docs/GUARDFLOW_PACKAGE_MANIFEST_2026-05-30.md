# GuardFlow package manifest

Timestamp: 2026-05-30

## Source artifacts

- `docs/GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md`
- `docs/GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex`
- `docs/GUARDFLOW_REFERENCES.bib`

## Audit and QA artifacts

- `docs/GUARDFLOW_CONTINUATION_BLOCKER_AND_CITATION_REFRESH_2026-05-30T0131Z.md`
- `docs/GUARDFLOW_REVIEWER_RISK_AUDIT_2026-05-30T0131Z.md`
- `docs/GUARDFLOW_REFERENCE_SPINE_AUDIT_2026-05-30T0131Z.md`
- `docs/GUARDFLOW_BUILD_AND_FINAL_QA_PLAN_2026-05-30.md`
- `docs/GUARDFLOW_BUILD_COMMAND_CORRECTION_2026-05-30.md`

## Intended figure outputs after backend selection

- `deliverables/figures/figure1_guardflow_threat_model.svg`
- `deliverables/figures/figure1_guardflow_threat_model.pdf`
- `deliverables/figures/figure1_guardflow_threat_model.png`
- `deliverables/figures/figure2_policy_flow.svg`
- `deliverables/figures/figure2_policy_flow.pdf`
- `deliverables/figures/figure2_policy_flow.png`
- `deliverables/figures/figure3_detection_blocking_results.svg`
- `deliverables/figures/figure3_detection_blocking_results.pdf`
- `deliverables/figures/figure3_detection_blocking_results.png`
- `deliverables/figures/figure4_gateway_latency.svg`
- `deliverables/figures/figure4_gateway_latency.pdf`
- `deliverables/figures/figure4_gateway_latency.png`

## Intended final deliverables once command execution recovers

- `deliverables/artifacts/GuardFlow_Course_Report.pdf`
- `deliverables/artifacts/GuardFlow_Course_Report.docx`
- `deliverables/report/GuardFlow_Course_Report.html`

## Current blocker

Local command execution still fails before shell startup with:

```text
CreateProcess { message: "Rejected(\"Failed to create unified exec process: No such file or directory (os error 2)\")" }
```

Because of this, the manifest above remains a target-state inventory rather than a verified output list.
