# GuardFlow-TCRG Method Innovation

## Method

GuardFlow-TCRG is a trust-boundary aware contextual risk graph method for RAG and Agent runtime security.

## Three Core Innovations

1. 可信边界感知的数据对象建模：all user input, uploaded documents, web content, RAG chunks, system prompts, model outputs, and tool arguments are normalized into `DataObject` records with source type, trust level, stage, fingerprints, and risk score.
2. 双阶段置信门控与上下文风险图谱检测：fast local rules, format checks, entropy signals, and context keywords produce a confidence score; uncertain or boundary-risk samples trigger deterministic MockReviewer review and are aggregated through `RiskGraph`.
3. 面向 Agent 的敏感数据流追踪与工具防火墙：exact SHA256 fingerprints and fuzzy n-gram/pattern matches trace synthetic sensitive values into model outputs and tool arguments; simulated tools are gated with allow/confirm/mask/block policy decisions.

## Runtime Flow

1. Convert artifacts into DataObjects.
2. Run stage-1 rule/format/entropy/context scoring.
3. Trigger MockReviewer only when confidence or boundary risk requires it.
4. Build contextual RiskGraph nodes and edges.
5. Trace sensitive fingerprints into model/tool sinks.
6. Apply Agent tool firewall decisions.
7. Persist masked audit evidence and graph summaries.

## Safety Boundary

The method is implemented only as a defensive local demo. All phones, emails, tokens, keys, passwords, URLs, and tool calls are synthetic. No real egress, email, file write, or shell command is executed.
