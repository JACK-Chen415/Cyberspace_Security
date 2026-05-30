# GuardFlow build and final QA plan

Timestamp: 2026-05-30

This plan records the remaining build and verification steps for the GuardFlow
manuscript package. It is necessary because local command execution is currently
failing before any shell process starts.

## Current source artifacts

- Markdown manuscript draft:
  `docs/GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md`
- LaTeX manuscript source:
  `docs/GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex`
- BibTeX reference file:
  `docs/GUARDFLOW_REFERENCES.bib`
- Reference-spine audit:
  `docs/GUARDFLOW_REFERENCE_SPINE_AUDIT_2026-05-30T0131Z.md`
- Reviewer-risk audit:
  `docs/GUARDFLOW_REVIEWER_RISK_AUDIT_2026-05-30T0131Z.md`
- Continuation/blocker record:
  `docs/GUARDFLOW_CONTINUATION_BLOCKER_AND_CITATION_REFRESH_2026-05-30T0131Z.md`

## Nature figure gate

Before generating, previewing, exporting, or QA'ing Nature-style figures, the
user must choose one plotting backend:

```text
Python or R?
```

After the choice is made, use only the chosen backend for all figure generation
and figure QA.

## Figure package still required

The LaTeX source currently contains figure placeholders. Replace them with
submission-quality assets after backend selection:

1. `figure1_guardflow_threat_model`
   - Conclusion: GuardFlow sits at the runtime boundary between RAG/agent events
     and application actions.
   - Panels: user input, retrieval source, RAG/agent orchestrator, LLM, gateway,
     tool gate, final response/logging.
   - Expected outputs: SVG, PDF, PNG/TIFF preview.

2. `figure2_policy_flow`
   - Conclusion: GuardFlow converts event evidence into explicit policy actions.
   - Panels: event normalization, risk detection, policy matching, action.
   - Expected outputs: SVG, PDF, PNG/TIFF preview.

3. `figure3_detection_blocking_results`
   - Conclusion: preliminary synthetic evaluation triggers expected detections
     and blocking decisions.
   - Panels: detection metrics and blocking rates.
   - Caption must state `n=12 synthetic samples`.
   - Do not visually imply large-scale benchmark evidence.

4. `figure4_gateway_latency`
   - Conclusion: the local gateway path has millisecond-scale prototype overhead.
   - Caption must state that latency excludes LLM inference, retrieval, network,
     persistence, real tool execution, and concurrency.

## Build steps after command execution recovers

Run from the workspace root or from `docs/`, adjusting paths as needed:

```bash
cd /mnt/d/users/win/documents/cyberspace_security/docs
xelatex GUARDFlow_FINAL_MANUSCRIPT_NATURE_STYLE.tex
bibtex GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE
xelatex GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex
xelatex GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex
```

Note: the actual filename is `GUARDFLOW_FINAL_MANUSCRIPT_NATURE_STYLE.tex`;
keep capitalization consistent when running on a case-sensitive filesystem.

If `latexmk` is available, prefer:

```bash
latexmk -xelatex GUARDFlow_FINAL_MANUSCRIPT_NATURE_STYLE.tex
```

and correct the command to the exact existing filename if needed.

## Required manuscript QA

1. Citation closure
   - All citation keys in the `.tex` source resolve to `docs/GUARDFLOW_REFERENCES.bib`.
   - Bibliography contains exactly the cited references unless additional text
     has introduced new claims.
   - [1]-[11] remain aligned with the reference-spine audit.

2. Claim-boundary scan
   - No unqualified claims such as `robust`, `production-grade`, `generalizable`,
     `proves`, or `guarantees`.
   - All performance claims are scoped to `12 synthetic samples`.
   - Latency exclusions are present in abstract, results, and figure/table captions.
   - Fingerprint language remains `candidate association`, not causal tracing.
   - Tool-call language remains `simulated`, not real-world execution proof.

3. Figure QA
   - Figures export in vector format for line art and high-resolution raster for
     preview/submission copies.
   - Axis labels, panel letters, captions, legends, and icons are legible at
     manuscript column width.
   - No figure contradicts the small-sample evidence boundary.

4. Layout QA
   - PDF compiles without missing references, overfull boxes, or broken links.
   - Tables fit page width.
   - Chinese and English text render correctly.
   - Hyperlinks and DOIs are clickable.

5. DOCX/HTML/PDF final package
   - Generate final PDF from LaTeX or the existing report generator.
   - Generate DOCX using the document workflow once local commands work.
   - Generate HTML if required by the existing deliverables pipeline.
   - Render/preview every page before claiming final completion.

## Known blocker

Local commands currently fail with:

```text
CreateProcess { message: "Rejected(\"Failed to create unified exec process: No such file or directory (os error 2)\")" }
```

This prevents command-verified compilation, file inspection, PDF/DOCX generation,
and visual QA in the current continuation.

