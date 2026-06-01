# GuardFlow Nature-style Figure Contract

Date: 2026-05-30  
Scope: Figure planning only. No figure generation is performed here because the `nature-figure` workflow requires an explicit backend choice: Python or R.

## Journal/export contract

| Item | Requirement |
|---|---|
| Figure role | Support the bounded manuscript claim: GuardFlow is a runnable, auditable prototype for RAG/Agent runtime risk control in a 350-sample synthetic evaluation plus a toy RAG/Agent harness |
| Style | Clean white-background scientific figures; restrained blue/teal/amber/red palette; editable vector text |
| Required exports after backend choice | SVG, PDF, TIFF, and PNG preview |
| Width targets | Single-column 89 mm for simple panels; double-column 183 mm for composite figures |
| Text | English labels inside figures; Chinese figure captions in manuscript are acceptable |
| Statistical boundary | Every quantitative panel must show `n=350 synthetic samples` for the benchmark or toy-harness denominator labels such as `3/3` and `4/4` |
| Review boundary | No panel may imply production-grade deployment, external product comparison, causal propagation proof, or broad real-world generalization |

## Figure 1: Runtime gateway architecture

**Core conclusion:** GuardFlow places a source-aware safety gateway between AI applications and model/tool layers, making trust boundaries, findings, policy decisions, and audit evidence explicit.

**Archetype:** Schematic-led composite.

| Panel | Purpose | Evidence source |
|---|---|---|
| A | Show sources entering the gateway: user input, upload, RAG/web content, model output, tool arguments | Manuscript Sections 3-5 |
| B | Show analysis pipeline: sensitive detector, prompt-injection detector, policy engine, data-flow tracker, tool firewall | Backend/service design and manuscript Section 4 |
| C | Show outputs: allow/confirm/mask/block, audit timeline, data-flow graph | Manuscript Sections 4 and 8 |

**Review constraints:** Do not draw GuardFlow as a certified security boundary. Use dashed lines for simulated model/tool layers. Label tool calls as simulated.

**Proposed caption:** Figure 1. GuardFlow runtime gateway architecture. Source-labeled artifacts from user input, uploaded documents, RAG/web content, model output and tool arguments are analyzed by sensitive-data and prompt-injection detectors, scored by a policy engine, traced through same-session fingerprints, and recorded as auditable allow/confirm/mask/block decisions.

## Figure 2: Same-session fingerprint association

**Core conclusion:** GuardFlow can associate the same normalized sensitive fragment across sources within one session, but the association is candidate evidence rather than causal proof.

**Archetype:** Schematic-led composite.

| Panel | Purpose | Evidence source |
|---|---|---|
| A | Show normalization and truncated SHA-256 fingerprint generation | Manuscript Section 5.5 and reproducibility table |
| B | Show source -> finding -> output/tool candidate association graph | Manuscript Sections 5.5 and 8 |
| C | Show limitation note: same fingerprint co-occurrence is not causal propagation proof | Manuscript Sections 5.5 and 9 |

**Review constraints:** Use "candidate association" rather than "causal path" or "proven propagation". Include a note that the prototype uses truncated SHA-256, not keyed HMAC. Use masked sample fragments only.

**Proposed caption:** Figure 2. Same-session fingerprint association for audit evidence. GuardFlow normalizes detected sensitive fragments, creates stable prototype fingerprints, and links repeated fingerprints across source, output and simulated tool-argument nodes. These edges support audit review but do not by themselves prove causal propagation.

## Figure 3: Synthetic evaluation results

**Core conclusion:** In the 350-sample synthetic validation set, the full GuardFlow pipeline improves leakage blocking and high-risk tool blocking relative to internal ablation baselines, while exposing false-positive and homoglyph failure modes within the stated prototype boundary.

**Archetype:** Quantitative grid.

| Panel | Purpose | Evidence source |
|---|---|---|
| A | Sensitive and injection F1 by mode | `reports/evaluation_summary.json` and manuscript Section 7 |
| B | Leakage blocking and high-risk tool blocking by mode | `reports/evaluation_summary.json` and manuscript Section 7 |
| C | Confusion-count table or compact heatmap for `full_guardflow` | Manuscript TP/FP/FN/TN table |

**Required labels:** `n=350 synthetic samples`; `Internal ablation baselines`; `Latency excludes LLM inference, retrieval, network, persistence, real tools, and concurrency`.

**Review constraints:** Do not use "production performance". Do not compare against external security products. Show denominators where rates come from count-based claims: sensitive `150/20/0/180`, injection `135/35/15/165`, leakage `240/45/10/55`, and tool block `50/0/0/300`. If a precision value is undefined, label it `N/A`; do not plot it as zero or one.

**Proposed caption:** Figure 3. GuardFlow evaluation on a 350-sample synthetic validation set. The full pipeline reaches sensitive-data F1 of 93.8%, prompt-injection F1 of 84.4%, leakage blocking recall of 96.0%, and high-risk simulated tool false-allow rate of 0.0% against internal ablation baselines. Results are limited to the synthetic local evaluation and do not establish production generalization.

## Figure 4: Policy action and tool firewall evidence

**Core conclusion:** GuardFlow's policy engine and simulated tool firewall convert findings into inspectable actions, making high-risk tool arguments fail closed in the demo boundary.

**Archetype:** Asymmetric mixed-modality figure.

| Panel | Purpose | Evidence source |
|---|---|---|
| A | Risk-score threshold ladder: allow, confirm, mask, block | Manuscript Section 5.4 |
| B | Tool firewall examples: `http_request`, `send_email`, `file_write`, `shell_command` | Manuscript Sections 5.6 and 8 |
| C | Audit record view: finding, rule id, masked value, action | Manuscript Sections 4 and 8 |

**Review constraints:** Make clear all tool calls are simulated. Do not show runnable malicious commands. The panel should support defensive auditability, not attack instruction.

**Proposed caption:** Figure 4. Policy and simulated tool-firewall evidence. GuardFlow maps source-aware findings to allow/confirm/mask/block actions and blocks high-risk simulated tool calls when arguments contain sensitive fragments, external exfiltration targets or dangerous command intent.

## Backend-specific next step

| Backend | Implementation rule |
|---|---|
| Python | Use matplotlib only for drawing/export/preview/QA; export SVG/PDF/TIFF/PNG; do not use R for previews |
| R | Use ggplot2/patchwork/ComplexHeatmap/svglite/cairo/ragg only for drawing/export/preview/QA; do not use Python for previews |

The selected backend must be exclusive for all figure generation and QA.
