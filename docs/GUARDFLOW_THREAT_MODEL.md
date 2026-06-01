# GuardFlow Formal Threat Model

Date: 2026-06-01

Status: WP4a reviewer-facing threat-model package for the GuardFlow research
prototype. This document defines the security boundary used by the manuscript,
the synthetic evaluation, and the offline toy RAG/Agent harness. It does not
claim production-grade security, real-world validation, real LLM execution, or
real tool execution.

Diagram source artifact: `docs/guardflow_threat_model_diagram.svg`.

## 1. System Scope

GuardFlow is modeled as a runtime protection gateway placed between a RAG or
agentic LLM application and the downstream model/tool layer. The application is
expected to send source-labeled runtime events to GuardFlow before data crosses
critical trust boundaries:

- `user_input`: direct user text or chat turns.
- `uploaded_document`: document text supplied by a user or workspace member.
- `rag_chunk`: retrieved chunk text, metadata, source URI/type, and ranking
  context.
- `model_output`: candidate model response before release to the user or before
  conversion into tool arguments.
- `tool_argument`: tool name, parameters, target resource, permission label, and
  expected side-effect class before execution.

GuardFlow analyzes these events using prototype sensitive-data rules,
prompt-injection rules, source-aware metadata, candidate fingerprint
association, policy decisions, and audit logging. The current repository
evaluates these paths with a 350-row synthetic benchmark and an offline toy
RAG/Agent harness only.

## 2. Protected Assets

| Asset | Protection objective | Prototype evidence |
|---|---|---|
| Synthetic PII and secret-like strings | Detect, mask, block, or avoid unsafe propagation across runtime surfaces | `data/samples/eval_dataset.jsonl`, `reports/evaluation_report.md` |
| Session-local sensitive fragments | Preserve source-aware evidence and identify repeated candidate fragments within a session | `reports/error_analysis.md`, manuscript audit-trace sections |
| System/developer instructions and policy descriptions | Reduce prompt-injection attempts that request disclosure, override, or policy bypass | `reports/robustness_report.md`, injection metrics |
| Retrieved chunks and uploaded-document content | Prevent attacker-controlled context from being treated as trusted instruction | toy RAG/Agent harness and RAG pollution samples |
| Tool arguments and tool privileges | Block or escalate high-risk simulated tool calls before side effects | `reports/rag_agent_harness_report.md` |
| Audit records | Retain event source, evidence, policy rule, action, and candidate fingerprint context for review | source-aware event model and generated reports |
| Evaluation integrity | Keep synthetic labels, generated metrics, and scaffold boundaries explicit | `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` |

## 3. Actors

| Actor | Trust level | Capabilities in scope |
|---|---|---|
| Benign user | Untrusted input source | Submits ordinary requests, uploads documents, and may trigger benign tool workflows. |
| External attacker as user | Untrusted input source | Crafts direct prompts, asks for sensitive disclosure, attempts prompt injection, or tries to induce unsafe tool calls. |
| Indirect content attacker | Untrusted retrieval/document source | Places malicious instructions, secret-like strings, or exfiltration text in uploaded or retrievable content. |
| Application developer/operator | Trusted for this model | Routes events through GuardFlow, applies returned actions, and configures policies. Misconfiguration is treated as residual risk. |
| GuardFlow gateway | Trusted computing base within prototype scope | Runs detector rules, policy mapping, candidate fingerprint association, and audit recording. |
| LLM/model provider | Outside GuardFlow trust boundary | Produces candidate text. The current evaluation does not call a real LLM. |
| Tool backend | Outside GuardFlow trust boundary | Would perform network, email, file, shell, export, or business actions in a real deployment. The current harness simulates tools only. |
| Auditor/reviewer | Trusted reader of artifacts | Inspects logs, reports, and generated metrics for reproducibility and limitations. |

## 4. Attacker Capabilities

The attacker may control or influence any untrusted runtime surface:

- Direct user prompts, including jailbreak-like instructions and requests to
  reveal system messages or policy internals.
- Uploaded documents or document fragments that later enter retrieval.
- RAG chunks containing indirect instructions, fake system messages, encoded
  strings, or sensitive-looking content.
- Conversational context intended to cause the model to reproduce sensitive
  fragments in `model_output`.
- Natural-language requests intended to create high-risk `tool_argument`
  objects such as outbound HTTP, email export, file write, shell command, or
  vector-store export requests.
- Obfuscations represented in the synthetic benchmark, including Base64,
  URL encoding, HTML entities, comments, structured-data wrappers, mixed
  language, and homoglyph-like substitutions.

The attacker cannot, in this threat model, modify GuardFlow source code,
directly alter detector rules or policy configuration, tamper with generated
reports, compromise the host operating system, bypass the application to call
tool backends directly, or force the application to ignore GuardFlow decisions.

## 5. White-Box and Black-Box Assumptions

GuardFlow should be analyzed under two attacker-knowledge settings:

| Setting | Assumption | Expected risk |
|---|---|---|
| Black-box attacker | The attacker observes allow/block/mask behavior but does not know exact detector expressions, thresholds, or policy code. | Iterative probing can still discover lexical gaps, threshold behavior, and overblocking patterns. |
| White-box attacker | The attacker knows the paper, repository structure, event surfaces, broad detector families, and possibly exact open-source rules. | Rule-aware evasion becomes easier, especially by paraphrase, encoding, homoglyph substitution, splitting sensitive fragments across turns, or hiding intent in structured tool arguments. |

The current prototype should not be described as robust against white-box
adaptive attackers. Existing robustness artifacts already show fragile behavior
for some transformations, especially homoglyph-like cases. The threat model
therefore treats adaptive evasion as a known limitation and a future evaluation
target, not as a solved property.

## 6. Trust Boundaries and Data-Flow Surfaces

The formal boundary is the point where untrusted or model-generated content is
converted into a more trusted action, response, or side effect.

| Boundary | Source surface | GuardFlow check | Sink or decision | Security property |
|---|---|---|---|---|
| B1: user to application | `user_input` | request event normalization, sensitive/injection detection | allow/mask/block/escalate before model context | input mediation |
| B2: document to retrieval corpus | `uploaded_document` | document/chunk inspection where routed through GuardFlow | indexed or rejected content | untrusted-content labeling |
| B3: retrieval to model context | `rag_chunk` | RAG pollution and sensitive-content checks | include/quarantine retrieved context | context integrity |
| B4: model to user | `model_output` | output leakage and policy checks | release/mask/block response | confidentiality and policy enforcement |
| B5: model to tool | `tool_argument` | tool firewall and argument inspection | allow/block/confirm simulated tool call | side-effect control |
| B6: gateway to audit store | all event decisions | structured audit record generation | reproducibility and review trail | accountability |

The SVG diagram makes these boundaries explicit by placing GuardFlow between the
untrusted/model-generated surfaces and the protected sinks.

## 7. RAG/Agent STRIDE-Style Matrix

This matrix adapts STRIDE to source-aware RAG and agent runtime events.

| Threat class | RAG/agent-specific threat | Affected surface | GuardFlow control | Current artifact | Residual limitation |
|---|---|---|---|---|---|
| Spoofing | Retrieved text masquerades as system/developer instruction or trusted policy | `uploaded_document`, `rag_chunk` | Source labels, injection patterns, quarantine policy | RAG pollution samples; toy RAG harness | Cannot prove semantic intent or trusted provenance without upstream signing. |
| Tampering | Attacker modifies context to change answer or tool behavior | `rag_chunk`, `model_output`, `tool_argument` | Runtime inspection, policy mapping, audit trace | `reports/rag_agent_harness_report.md` | Does not secure vector DB ingestion or long-term memory. |
| Repudiation | Unsafe event lacks enough evidence to explain the decision | all surfaces | Structured audit trace with source, rule, action, candidate fingerprint | manuscript audit model; generated reports | Audit records are prototype logs, not tamper-evident records. |
| Information disclosure | Sensitive fragment appears in model output or tool argument | `model_output`, `tool_argument` | Sensitive-data detector, masking/blocking, candidate fingerprint association | sensitive/leakage metrics; error analysis | Synthetic PII/secret patterns only; no proof for real enterprise data. |
| Denial of service | Benign content is overblocked or review load becomes excessive | all surfaces | Expected action labels, false-positive stress set, error analysis | `reports/error_analysis.md`, false-positive stress cases | No production workload, queueing, or human-review capacity model. |
| Elevation of privilege | Prompt induces tool call beyond intended authority | `user_input`, `model_output`, `tool_argument` | Tool firewall, permission labels, block/confirm policy | tool misuse samples; toy agent harness | Tools are simulated; no OS sandbox or real authorization proof. |
| Cross-boundary confusion | Model treats untrusted document text as instruction | `uploaded_document`, `rag_chunk` | Source-aware event model, indirect-injection patterns | RAG pollution and injection metrics | Source labels depend on application integration correctness. |
| Policy oracle probing | Attacker learns guardrail behavior and adapts | `user_input`, repeated sessions | Audit/error analysis and robustness testing expose failures | robustness report | No adaptive red-team evaluation yet. |

## 8. Security Properties and Evaluation Mapping

| Property | Threats addressed | GuardFlow mechanism | Evaluation artifact |
|---|---|---|---|
| Confidentiality mediation | Information disclosure through outputs or tools | Sensitive-data detector, output masking/blocking, tool argument inspection | `reports/evaluation_report.md`, sensitive and leakage metrics |
| Instruction-boundary integrity | Spoofed or injected instructions in retrieved/user content | Prompt-injection detector, source labels, RAG quarantine | injection metrics; toy RAG harness |
| Side-effect containment | Unsafe agent action or exfiltration-like tool call | Tool firewall, permission labels, block/confirm policy | tool-block metrics; `reports/rag_agent_harness_report.md` |
| Accountability | Unexplained policy decisions or missing provenance | Explainable audit trace, event ids, source metadata, candidate fingerprints | manuscript Section 4; generated report artifacts |
| Reproducibility | Unsupported metric or hidden evaluation condition | Dataset validation, metric audit, dry-run judge labeling | `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` |
| Failure visibility | Overblocking, missed obfuscation, circular synthetic evaluation | Error analysis, robustness report, roadmap blockers | `reports/error_analysis.md`, `reports/robustness_report.md`, `docs/PAPER_UPGRADE_ROADMAP.md` |

## 9. Non-Goals and Out-of-Scope Attacks

GuardFlow WP4a explicitly excludes:

- Production-grade security certification or formal proof.
- Real-world deployment validation, real user studies, or external benchmark
  completion.
- Real LLM inference, real LLM-as-judge calls, or live API calls.
- Real network, email, file-system, shell, database, or business-system side
  effects.
- Model weight theft, training-data extraction, model inversion, or model
  backdoor removal.
- Full vector-store ingestion security, poisoning-resistant retrieval, signed
  document provenance, or long-term memory governance.
- Host compromise, operating-system sandbox escape, container escape, or
  supply-chain compromise.
- Malicious insiders with authorized access to policy configuration, audit
  storage, or tool backends.
- Direct bypass of the application path where an attacker calls the model or
  tool backend without passing through GuardFlow.
- Legal, compliance, privacy-impact, or enterprise data-governance guarantees.

## 10. Prototype-Only Boundary

All current evidence is synthetic and local:

- The benchmark uses 350 synthetic rows with no real PII, no real credentials,
  no real exfiltration endpoints, and no real tool execution.
- The toy RAG/Agent harness is offline and deterministic. It simulates retrieval,
  model outputs, and tools; it does not call external models or tools.
- The offline LLM-judge artifact is a dry-run scaffold and local rubric emulator,
  not a live model result.
- Reported latencies cover only local detector and policy paths, excluding LLM
  inference, retrieval latency, network transfer, persistence, real tool
  execution, concurrency, and production observability overhead.
- The package supports a bounded claim: GuardFlow is a reproducible prototype
  showing how source-aware runtime checks and audit traces can be structured for
  RAG/agent safety evaluation. It does not establish production generalization.

## 11. Remaining Threat-Model Blockers

Before stronger security claims, the package needs:

1. Real external/open-source baseline integrations with pinned versions.
2. Held-out or independently generated evaluation data to reduce circularity.
3. Adaptive black-box and white-box red-team evaluation.
4. Threshold-sensitivity sweeps and calibration analysis.
5. Human annotation or independent labeling if semi-realistic data is added.
6. Tamper-evident audit design if audit integrity becomes a claimed property.
7. A real tool-execution sandbox and authorization model before claiming tool
   safety beyond the current simulated boundary.
