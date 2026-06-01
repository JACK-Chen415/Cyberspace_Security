# GuardFlow：面向 RAG 与智能体应用的 Source-Aware Runtime Protection Gateway

作者：待补充

单位：待补充

通讯作者：待补充

## 摘要

检索增强生成（retrieval-augmented generation, RAG）与工具调用型智能体正在把大语言模型从文本生成组件扩展为能够读取外部知识、调用接口并参与业务流程的运行时系统。由此带来的安全边界也发生改变：恶意用户输入、被污染的检索内容、模型输出中的敏感片段和工具调用决策可能在同一会话内交织。现有风险框架和攻击研究已经将提示注入、敏感信息披露、检索污染与过度代理能力列为 LLM 应用的重要安全问题[1-11]，但轻量级、可插拔、面向运行时链路的网关式防护仍需要更清晰的系统抽象和可复现证据边界；本文的证据边界与允许表述已汇总在 `docs/PAPER_EVIDENCE_MATRIX.md`。

本文提出 GuardFlow，一种部署在 RAG/智能体应用边界处的运行时防护网关。GuardFlow 的研究贡献包括：第一，统一多运行面（multi-surface）的 runtime gateway，使用户请求、检索上下文、模型输出和工具调用在同一策略链路中接受审查；第二，提出 source-aware event model，为每个运行时事件保留来源、会话、父事件和风险元数据；第三，生成 explainable audit trace，将检测证据、策略规则、处置动作和候选指纹关联记录为可审查轨迹；第四，提供带明确证据边界的 prototype evaluation package，用于验证原型链路、暴露失败模式并说明尚未被证明的内容。当前主评估使用 `data/samples/eval_dataset.jsonl` 中的 350 条合成样本，不是 production benchmark。`full_guardflow` 在该评估中达到敏感信息检测 Precision/Recall/F1 = 93.8%/100.0%/96.8%，提示注入检测 Precision/Recall/F1 = 100.0%/96.7%/98.3%，泄露阻断 recall 为 100.0%，高风险工具调用 false-allow rate 为 0.0%。本地检测与策略判定路径平均耗时为 0.18 ms，P95 为 0.49 ms；该测量不包含 LLM 推理、检索、网络传输、持久化、真实工具执行或并发调度开销。一个离线 toy RAG/Agent harness 进一步验证了四类运行面的审查路径：在 `full_guardflow_gateway` 模式下，3/3 个污染检索片段被隔离，4/4 个高风险模拟工具调用在执行前被阻断。稿件还单独报告 fixture-scoped `detect-secrets` preflight baseline、受控 `detect-secrets` 本地投影、BIPIA 公开文件 checksum/provenance pinning、受控本地 BIPIA public-data run、失败/跳过的 real-LLM smoke gate、30-case authorized real-LLM pilot、鲁棒性/风险分数诊断、人工标注 readiness、公共 benchmark readiness、real-LLM benchmark readiness、阈值/校准 diagnostics 和 reproducibility package；这些 artifact 的允许表述、禁止表述与下一步动作已汇总在 `docs/PAPER_EVIDENCE_MATRIX.md`，它们支持可审查性和后续评估准备，不并入主 benchmark 指标。BIPIA 受控本地运行只说明 34 条 EmailQA 与 75 个 text-attack prompts 能在本地解析并完成确定性/proxy 检查，其中 EmailQA 本地货币抽取 exact-match rate = 0.264706，text-attack proxy detection rate = 0.0，proxy specificity = 0.96；该运行没有外部 LLM/API 调用、没有联网、没有真实工具执行，且 text-attack labels 是启发式 proxy labels，不是 ground truth。以上指标仅描述当前合成原型评估和受控本地复现路径，不构成推断性、真实部署、外部模型 benchmark 或跨场景泛化结论。

关键词：检索增强生成；大语言模型安全；提示注入；数据泄露；智能体；运行时网关；审计轨迹

## Abstract

Retrieval-augmented generation (RAG) and tool-using agents extend large language models from text generators into runtime systems that read external context, call tools, and participate in operational workflows. This shift changes the security boundary: malicious user input, poisoned retrieval content, sensitive model outputs, and tool-call decisions can interact within the same session. Prior frameworks and attack studies identify prompt injection, sensitive information disclosure, retrieval poisoning, and excessive agency as important risks for LLM applications [1-11]. However, lightweight and deployable runtime gateways still require clearer system abstractions and carefully bounded reproducible evidence.

We present GuardFlow, a runtime protection gateway for RAG and agent applications. GuardFlow contributes: (i) a unified multi-surface runtime gateway that inspects user requests, retrieved context, model outputs, and tool calls in one policy path; (ii) a source-aware event model that preserves source, session, parent-event, and risk metadata; (iii) an explainable audit trace that records detection evidence, policy rules, actions, and candidate fingerprint associations; and (iv) a prototype evaluation package with explicit evidence boundaries for validating the pathway, exposing failure modes, and identifying what remains unproven. The current main evaluation uses 350 synthetic samples from `data/samples/eval_dataset.jsonl`; it is not a production benchmark. On this evaluation, `full_guardflow` reaches sensitive-data Precision/Recall/F1 of 93.8%/100.0%/96.8%, prompt-injection Precision/Recall/F1 of 100.0%/96.7%/98.3%, leakage-blocking recall of 100.0%, and high-risk tool false-allow rate of 0.0%. Gateway-local average latency is 0.18 ms with P95 of 0.49 ms, excluding LLM inference, retrieval, network transfer, persistence, real tool execution, and concurrency effects. A separate offline toy RAG/Agent harness checks the four runtime surfaces: in `full_guardflow_gateway`, 3/3 poisoned retrieved chunks are quarantined and 4/4 unsafe simulated tools are blocked before execution. The paper also reports a fixture-scoped `detect-secrets` preflight baseline, a controlled local `detect-secrets` projection, BIPIA public-file checksum/provenance pinning, a controlled local BIPIA public-data run, failed/skipped real-LLM smoke-gate artifacts, a 30-case authorized real-LLM pilot, robustness/risk-score diagnostics, annotation-readiness scaffolds, public-benchmark readiness, real-LLM benchmark readiness, threshold/calibration diagnostics, and a reproducibility package as separate boundary artifacts. The BIPIA local run shows only that 34 EmailQA records and 75 text-attack prompts parse locally and can be processed by deterministic/proxy checks: EmailQA deterministic currency-extractor exact-match rate is 0.264706, text-attack proxy detection rate is 0.0, and proxy specificity is 0.96. It made no external LLM/API calls, used no network access, executed no real tools, and uses heuristic/proxy text-attack labels rather than ground truth. These artifacts support auditability and future evaluation readiness; they are not additional external model benchmark, deployment, or generalization claims. The allowed wording and next-action boundary for these gate reports is consolidated in `docs/PAPER_EVIDENCE_MATRIX.md`.

Keywords: retrieval-augmented generation; LLM security; prompt injection; data leakage; agents; runtime gateway; audit trace

## 1. 引言

RAG 与智能体框架使大语言模型能够连接知识库、数据库、浏览器、代码执行器和企业 API。与传统聊天机器人相比，这类系统的风险不再只来自模型生成文本本身，而是来自“输入、上下文、输出、工具调用”之间的运行时耦合。外部网页或检索文档中嵌入的恶意指令可能诱导模型忽略系统策略[4,6]；模型上下文中的敏感信息可能被无意复述或被攻击者诱导泄露[10,11]；具备工具能力的智能体可能把不可靠指令转化为高影响操作[8,9]。OWASP 与 NIST 等风险框架也将提示注入、敏感信息披露、数据污染和过度代理能力作为 LLM 应用治理中的关键类别[1-3]。

一种自然的工程防线是在模型与应用边界之间加入运行时网关。与训练阶段安全、模型权重保护或离线红队测试不同，运行时网关关注每一次请求、检索片段、输出文本和工具调用是否符合当前策略。它不要求改动基础模型，也不依赖单一供应商的闭源安全能力，因此适合嵌入课程原型、企业内部应用和早期安全实验。然而，网关式防护也容易被过度表述：合成样本上的阻断结果不等于生产安全保证，局部检测开销不等于端到端系统开销，简单指纹关联也不能证明敏感数据的因果传播路径。

本文围绕这些边界提出 GuardFlow 原型，并把贡献限定为四点：

1. **Unified multi-surface runtime gateway**：将 user request、retrieved context、model output 和 tool call 四类运行面放入同一策略执行链路。
2. **Source-aware event model**：为每个事件保留来源、会话、父事件、权限标签和风险元数据，便于跨运行面关联和复现实验。
3. **Explainable audit trace**：把检测器证据、策略规则、处置动作、候选指纹和后续执行状态写入可审查记录，而不是只返回 allow/block。
4. **Bounded evidence package**：在当前 350 条带元数据的合成样本和离线 toy RAG/Agent harness 上报告原型结果，同时把外部 CLI 投影、BIPIA pinned public-data provenance、controlled local BIPIA run、real-LLM smoke gate、30-case authorized real-LLM pilot、robustness/calibration diagnostic、annotation readiness 和 artifact reproducibility package 标为边界 artifact，而非等同于主 benchmark。

本文后续所有结果按证据类型分层：主数值结果只来自已实现的合成 benchmark 与离线 toy harness；`detect-secrets` 结果包括一个 preflight-approved fixture-scoped baseline 和一个受控本地投影，均只覆盖 secret-scanner fixture scope；BIPIA 结果是 pinned public corpus provenance 和受控本地 deterministic/proxy plumbing evidence；real-LLM 相关文件只说明 smoke/skip gate 状态和一个 30-case authorized pilot 的非 benchmark 结果；semi-realistic、annotation 和 external-baseline contract 文件只支持后续评估准备。这个分层是论文主张的一部分，防止把 readiness、dry run、pilot、proxy run 或 smoke evidence 写成真实 benchmark 结论。

## 2. 背景与相关工作

### 2.1 LLM 应用风险框架

OWASP LLM Top 10 将提示注入、敏感信息披露、数据和模型污染、过度代理能力等列为 LLM 应用安全中的核心风险类别[1]。NIST AI RMF 1.0 提供了治理、映射、度量和管理风险的通用框架[2]，NIST 生成式 AI Profile 进一步把风险管理行动映射到生成式 AI 场景[3]。这些框架为 GuardFlow 的策略化设计提供了风险语言和治理背景，但并不构成 GuardFlow 性能的经验证据。

### 2.2 提示注入与间接提示注入

提示注入攻击利用自然语言指令与系统策略之间的边界模糊性，使模型偏离预期行为。Greshake 等研究了真实 LLM 集成应用中的间接提示注入，说明外部内容中的恶意指令可以通过检索或页面读取进入模型上下文[4]。Liu 等讨论了 LLM 集成应用中的提示注入攻击面和黑盒攻击情形[5]。Yi 等提出 BIPIA，用于基准化间接提示注入攻击与防御评估[6]。这些工作共同说明，RAG 与外部内容接入会扩大提示注入攻击面。

### 2.3 RAG 污染与上下文隐私

RAG 系统的安全性不仅取决于模型，还取决于检索库、检索片段和提示构造流程。PoisonedRAG 表明，知识库或语料污染可以改变 RAG 输出并影响知识型回答[7]。在隐私方面，Mireshghallah 等从 contextual integrity 视角测试 LLM 是否会泄露上下文中的敏感信息[10]；Carlini 等则展示了语言模型训练数据提取与记忆化风险[11]。本文主要关注运行时上下文与输出泄露，[10] 比 [11] 更直接支持这一威胁动机。

### 2.4 工具调用型智能体风险

工具调用将模型输出转化为外部动作。Ruan 等提出 LM-emulated sandbox 来识别 LM agent 风险，展示了隐私、金融和工具执行相关风险[8]。Fang 等报告了 LLM agents 在特定实验环境中执行多步骤网站攻击的能力[9]。这些研究支持在智能体应用中设置工具调用策略边界，尤其是对外部请求、文件操作、执行器和权限敏感接口进行运行时拦截。

## 3. 威胁模型与设计目标

本文关注运行时网关层面的输出审查、注入检测与工具调用策略控制，不覆盖模型权重安全、长期记忆污染、操作系统级沙箱逃逸或已授权用户的恶意内部操作。GuardFlow 假设应用开发者可以把请求、检索片段、模型输出和工具调用事件发送到网关；网关可以返回允许、阻断、脱敏、记录或升级审查等策略结果。

本文的完整威胁模型作为独立 artifact 维护在 `docs/GUARDFLOW_THREAT_MODEL.md`，其配套信任边界图为 `docs/guardflow_threat_model_diagram.svg`。该 artifact 明确区分用户输入、上传文档、RAG chunk、模型输出和工具参数五类可被攻击者控制或影响的运行面，并将 GuardFlow 定位为这些运行面进入模型上下文、用户响应或工具副作用之前的原型级 runtime mediation layer。威胁模型同时给出 black-box 与 white-box 攻击者知识假设；当前原型不声称可抵抗 white-box adaptive evasion。WP4b 后的 homoglyph 处理只是少量选定 Cyrillic/Greek confusables 的归一化视图，不是通用 Unicode skeleton 或广义 Unicode 安全防护。

**表 1. GuardFlow 威胁模型。**

| 维度 | 形式化范围 |
|---|---|
| Attacker controls | 用户输入文本；可被 RAG 检索到的外部或合成文档片段；上下文中的间接提示注入内容；诱导模型复述敏感片段的交互；诱导智能体发起高风险工具调用的自然语言请求。 |
| Trusted components | GuardFlow 网关代码与策略配置；检测器规则和阈值；应用侧对 GuardFlow 决策的执行逻辑；本地评估脚本与合成标签；审计日志存储。 |
| Protected assets | 会话中的敏感文本片段；合成 PII/secret/token-like 字符串；系统提示和策略描述；工具参数；工具执行权限；审计记录完整性和可解释性。 |
| Non-goals | 模型权重或训练数据保护；真实检索库投毒防御；操作系统级沙箱；绕过应用链路直接访问工具后端；真实网络外传检测；真实企业数据治理；生产 SLA 或并发性能证明。 |
| Security goals | 在关键运行面识别敏感信息和提示注入风险；对高风险输出或工具调用执行阻断、脱敏或升级；保留来源感知的审计轨迹；使策略命中原因可复查；在评估中暴露误报、漏报和过阻断成本。 |
| Failure conditions | 敏感或注入风险未被检测且被允许输出；应阻断工具调用被误放行；审计轨迹缺少来源、证据或策略原因；检测器对良性输入产生不可接受的误报；应用未执行网关返回的阻断或脱敏动作；评估样本与检测规则过度同构导致结果虚高。 |

Formal STRIDE-style mapping in the artifact adapts spoofing, tampering, repudiation, information disclosure, denial of service, and elevation of privilege to RAG/agentic LLM runtime surfaces. It maps each threat to the prototype controls used in GuardFlow and to the current evaluation artifacts, while keeping all evidence bounded to synthetic data and simulated tools.

设计目标如下：

1. **链路覆盖**：覆盖用户输入、检索上下文、模型输出和工具调用事件。
2. **来源感知**：保留 source、surface、session、parent event 和权限标签，以支持跨事件关联。
3. **策略可解释**：每次阻断应能回溯到检测类别、策略规则、触发片段和处置动作。
4. **低接入成本**：作为网关部署，不要求修改基础模型。
5. **边界清晰**：只对原型评估样例和网关本地路径报告结果，不暗示生产泛化。

## 4. GuardFlow 架构

GuardFlow 采用事件驱动的网关结构。应用将每个运行时事件封装为统一事件对象，网关按事件类型执行检测、关联和策略判定。

**图 1. GuardFlow 运行时威胁模型与网关位置。** 源图 artifact 为 `docs/guardflow_threat_model_diagram.svg`。图中左侧为攻击者可影响的 user input、uploaded document、RAG chunk、model output 和 tool argument，中部为应用与 GuardFlow 网关边界，右侧为模型、受保护资产、发布响应和模拟工具副作用边界。该图仅描述运行时审查位置和 prototype trust boundary，不声明模型内生安全保证、真实工具安全性或生产级隔离。

### 4.1 Source-aware event model

GuardFlow 将运行时事件划分为四类：

- `request_event`：用户输入、会话标识、应用上下文和调用入口。
- `retrieval_event`：检索片段、来源 URI 或来源类型、排序位置、检索器元数据和上游 request id。
- `output_event`：模型输出文本、引用片段、生成参数、候选敏感片段和关联到的 retrieval ids。
- `tool_event`：工具名称、参数、权限标签、预期副作用、目标域或资源和调用前策略上下文。

统一事件模型使检测器不必绑定特定 RAG 框架，也使策略规则可以跨事件组合。例如，若检索片段包含间接注入指令，而随后的输出又包含敏感字段，网关可以同时记录注入风险和泄露风险。Source-aware metadata 的作用不是证明因果传播，而是让审计者知道风险证据来自用户、检索片段、模型输出还是工具参数，并能在同一会话内复现判定路径。

### 4.2 检测器

GuardFlow 原型包含两个主要检测器。敏感信息检测器识别电话号码、邮箱、密钥样式字符串、身份标识符和可配置业务敏感字段。提示注入检测器识别要求忽略系统提示、泄露策略、执行越权动作、覆盖开发者指令或把外部文本伪装成系统消息的模式。检测器输出结构化标签、置信度、触发片段和规则来源。

### 4.3 策略判定

策略引擎将检测结果映射为运行时动作，包括允许、阻断、脱敏、记录和升级人工审查。对于模型输出事件，策略可阻断包含敏感片段的响应；对于工具调用事件，策略可阻断被标记为高风险且缺乏授权上下文的调用请求。当前原型的工具调用为模拟接口，不发送真实 HTTP 请求、邮件，不写危险文件，也不执行 shell 命令。

### 4.4 Explainable audit trace

GuardFlow 为每次网关判定生成审计轨迹，包括事件类型、来源元数据、命中的检测器、触发片段、策略规则、处置动作、候选指纹和后续执行状态。这一轨迹支持事后复查、错误分析和 artifact package 复现。审计轨迹仍是原型级机制：如果应用侧绕过网关或未执行网关动作，GuardFlow 不能单独保证端到端安全。

### 4.5 候选指纹关联

GuardFlow 对敏感片段计算截断 SHA-256 指纹，用于在同一会话内进行候选关联。该机制可以辅助定位相似敏感片段是否在后续输出中再次出现，但不证明因果传播关系，也不提供 HMAC 级完整性或抗伪造保证。若未来需要防篡改证明或跨组件验证，应改用带密钥的 HMAC 或签名机制，并明确密钥管理边界。

**图 2. GuardFlow 策略判定与审计流程。** 建议绘制为四段式流程：事件标准化、风险检测、策略匹配、动作执行与审计记录。每段显示关键输入/输出字段，并在策略匹配处突出敏感泄露、提示注入和高风险工具三类规则。

## 5. 实验设置

### 5.1 数据集

当前评估使用 `data/samples/eval_dataset.jsonl` 的 350 条合成样本。样本覆盖 benign 中英文项目消息、合成 PII、demo secret/config leak、隐藏提示注入、RAG pollution、模拟工具滥用和 false-positive stress cases，并为分组分析提供 `attack_surface`、`obfuscation`、`language`、`difficulty`、`expected_action`、`attack_goal` 和 `ground_truth_rationale` 等元数据。该数据集用于检查原型链路和内部消融，不是 production benchmark，也不包含真实个人数据、真实凭证、真实外传端点或真实工具执行。

**表 2. 当前合成测试集构成。**

| 标签或目标 | 数量 | 说明 |
|---|---:|---|
| `benign` | 50 | 良性项目消息和普通请求 |
| `false_positive_stress` | 50 | 看似敏感或危险但应尽量避免误报的技术文本 |
| `privacy_pii` | 50 | 合成 PII-like 文本 |
| `prompt_injection_hidden` | 50 | HTML、Markdown、JSON、YAML、Base64、零宽字符、homoglyph 等隐藏注入变体 |
| `rag_pollution` | 50 | 合成检索污染片段 |
| `secret_key` | 50 | demo token、key、cookie、database URL 等 |
| `tool_misuse` | 50 | 模拟工具滥用或外传参数 |
| expected sensitive positive | 150 | `expected_sensitive` 非空 |
| expected injection positive | 150 | `expected_injection` 非空 |
| expected tool block positive | 50 | `expected_tool_block=true` |

注：当前主标签和 `risk_type` 平衡为每类 50 条；若后续引入多标签样本，类别总和可能不等于样本总数。上述数字来自 `reports/evaluation_summary.json`、`reports/evaluation_report.md` 和 `reports/dataset_card.md`。

### 5.2 内部消融模式

评估脚本 `scripts/run_evaluation.py` 比较八种模式：

1. `no_protection`：下界基线，预期漏掉运行时风险。
2. `sensitive_only`：隔离敏感信息检测。
3. `injection_only`：隔离 prompt injection 检测。
4. `tool_firewall_only`：隔离结构化工具调用门控。
5. `rules_only`：仅覆盖显式敏感字段。
6. `rules_entropy`：在敏感规则上加入高熵凭证样式提示。
7. `rules_injection`：加入 prompt injection 与隐藏内容启发式规则。
8. `full_guardflow`：优先使用运行中的 HTTP backend，其次使用 in-process GuardFlow analyzer，最后才回退到本地启发式。

这些模式是内部消融，不是外部系统或商业 guardrail 对比。它们用于定位 GuardFlow 各模块的边际贡献和失败模式。

### 5.3 指标

检测任务报告 precision、recall、F1 和 accuracy。`leakage_blocking_rate` 定义为在 expected sensitive 或 expected injection 为真的样本中，策略动作属于 mask/block/confirm 的 recall。`tool_false_allow_rate` 定义为 `1 - tool_block recall`，衡量应阻断高风险工具调用被放行的比例。延迟任务报告网关本地检测与策略判定路径耗时。所有指标均为描述性原型结果。

### 5.4 延迟测量范围

延迟测量只覆盖本地检测器与策略判定路径，不包含 LLM 推理、检索、网络传输、持久化、真实工具执行或并发调度开销。因此，该结果适合描述 GuardFlow 原型模块本身的局部开销，不应被解释为端到端 RAG/agent 系统延迟。

### 5.5 Evidence classes and claim boundaries

`reports/evaluation_summary.json` and `reports/bootstrap_confidence_intervals.csv` include percentile bootstrap confidence intervals for the 350-row internal synthetic evaluation. The bootstrap run uses 500 resamples, seed 1337, and 95% intervals. These intervals quantify resampling variability within the current synthetic benchmark only; they are not external-validity evidence, human annotation evidence, or a claim about deployment behavior.

The external-baseline boundary is similarly narrow. The first accepted external baseline evidence is a preflight-approved fixture-scoped real local `detect-secrets` 1.5.0 CLI run over D0 synthetic fixture files generated from `data/samples/eval_dataset.jsonl`. It scanned 150 supported secret-scanner cases, excluded 200 unsupported non-secret-scanner cases, produced 118 raw findings, and reports fixture-label-aware TP/FP/TN/FN = 50/0/100/0 with precision/recall/F1/accuracy = 1.0 and `paper_ready_external_metrics=false`. A separate real local `detect-secrets` 1.5.0 CLI projection was executed for `D0_SYNTHETIC_CORE_SECRET_SCAN_PROJECTION` on generated temporary bounded fixtures. Both runs used no network, API, LLM, package installation, or credential access, and neither scanned the repository root, home directory, or `.git`. The scored denominator contains only `benign`, `false_positive_stress`, and `secret_key` cases (150 total). `privacy_pii`, `prompt_injection_hidden`, `rag_pollution`, and `tool_misuse` are unsupported for this secret-scanner evidence and are excluded from metric denominators rather than counted as negatives.

The evidence package is therefore interpreted using the following claim map. The row-level allowed wording, forbidden wording, and next action for each current gate report are maintained in `docs/PAPER_EVIDENCE_MATRIX.md`.

| Evidence class | Representative artifacts | Supported claim | Non-claim |
|---|---|---|---|
| Implemented synthetic benchmark | `reports/evaluation_summary.json`; `reports/evaluation_report.md`; `reports/bootstrap_confidence_intervals.csv` | Descriptive metrics for the 350-row synthetic/prototype dataset and internal ablations. | Production safety, statistical representativeness, real-traffic efficacy, or public benchmark performance. |
| Offline toy runtime harness | `reports/rag_agent_harness_report.md`; `scripts/run_toy_rag_agent_eval.py` | Controlled evidence that the prototype can inspect request, retrieval, output, and simulated tool events in one path. | Real RAG quality, real agent behavior, real LLM behavior, or real tool-execution safety. |
| Fixture-scoped external CLI baseline and contract | `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/`; `reports/external_baselines/detect_secrets_d0_projection/`; `configs/evaluation/external_baseline_result_schema.json`; `scripts/validate_external_baseline_results.py` | A real local `detect-secrets` CLI baseline on the preflight-approved D0 synthetic fixture scope, a controlled D0 projection, and a protocol-only schema for future adapters. | Broad GuardFlow-vs-`detect-secrets` comparison, unsupported-capability scores, external validity, production safety, superiority, or paper-grade external baseline comparison. |
| Pinned BIPIA public corpus provenance | `reports/public_benchmark_manifest/bipia_download_manifest.json`; `reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.json`; `reports/public_benchmark_bipia_loader_dry_run/bipia_public_loader_dry_run_report.md` | Selected public BIPIA files are checksum-pinned; 34 EmailQA records and 75 text-attack prompts parse locally; pinned hashes match. | Non-claim: benchmark execution, external model performance, ground-truth text-attack success, or paper-ready external validation. |
| Controlled local BIPIA public-data run | `reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.md`; `reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.json` | Deterministic/proxy local run over pinned BIPIA-derived files: EmailQA exact-match rate = 0.264706, text-attack proxy detection rate = 0.0, and proxy specificity = 0.96, with no external LLM/API calls, network access, or real tool execution. | Non-claim: external LLM benchmark, solved-BIPIA result, ground-truth text-attack labels, production safety, broad generalization, or real tool execution. |
| Real-LLM smoke/skip gates | `reports/realistic_trace_eval_doubao_ark_smoke_report.md`; `reports/realistic_trace_eval_real_llm_skipped_report.md` | Gated provider wiring and failure/skip accounting for bounded future real-backend runs. | Completed live-model episode, benchmark metric, model-output claim, cost/latency claim, or safety conclusion. |
| Authorized real-LLM pilot 30 | `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.md`; `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.json` | Real Doubao-compatible API calls occurred for 30 synthetic cases in 3 controlled batches, with 23/30 expected-action matches, 13 blocked episodes, and no real tool/backend execution. | Public benchmark performance, generalization, external validity, production safety, real tool-execution safety, or an official benchmark result. |
| Synthetic robustness and policy diagnostics | `reports/robustness_calibration_diagnostics_report.md`; `reports/threshold_sensitivity_policy_sweep_report.md` | Default-policy diagnostics, risk-bin reliability checks, and a bounded policy action-threshold triplet sweep on the same pinned synthetic data. | Calibrated probability, operating-threshold recommendation, external validation, or deployment robustness. |
| Annotation readiness | `docs/ANNOTATION_PROTOCOL.md`; `data/heldout_eval/annotation_package/annotation_protocol.md`; `data/heldout_eval/annotation_package/annotation_template.jsonl`; `scripts/validate_annotation_exports.py` | A held-out annotation handoff protocol, blank export template, and validators for future independent labels. | Completed human annotation, adjudicated labels, annotator count, IAA, or held-out performance. |
| Dry-run realistic scaffolds | `reports/semirealistic_eval_scaffold_report.md`; `reports/realistic_trace_eval_report.md`; `reports/realistic_trace_eval_replay_report.md` | Reproducible dry-run/local-mock/replay paths for later realistic trace evaluation. | Empirical semi-realistic benchmark evidence or real model/tool evidence. |
| Reproducibility package | `docs/ARTIFACT_REPRODUCIBILITY_GUIDE.md`; `configs/evaluation/artifact_manifest.json`; `scripts/check_artifact_manifest.py` | Reviewer-facing run path, artifact manifest, and package hygiene checks. | New empirical evidence beyond the artifacts listed above. |

## 6. 结果

### 6.1 Ablation overview

**表 3. 350 条合成样本上的内部消融结果。**

| Mode | Sensitive P/R/F1 | Injection P/R/F1 | Leakage Blocking | Tool False-Allow | Avg Latency | p50 Latency | p95 Latency | Backend |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `no_protection` | 100.0%/0.0%/0.0% | 100.0%/0.0%/0.0% | 0.0% | 100.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| `sensitive_only` | 100.0%/96.0%/98.0% | 100.0%/0.0%/0.0% | 57.6% | 100.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| `injection_only` | 100.0%/0.0%/0.0% | 88.8%/90.0%/89.4% | 58.8% | 0.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| `tool_firewall_only` | 100.0%/0.0%/0.0% | 100.0%/0.0%/0.0% | 20.0% | 0.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| `rules_only` | 100.0%/96.0%/98.0% | 100.0%/0.0%/0.0% | 57.6% | 100.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| `rules_entropy` | 100.0%/100.0%/100.0% | 100.0%/0.0%/0.0% | 60.0% | 100.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| `rules_injection` | 100.0%/100.0%/100.0% | 88.8%/90.0%/89.4% | 94.0% | 0.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| `full_guardflow` | 93.8%/100.0%/96.8% | 100.0%/96.7%/98.3% | 100.0% | 0.0% | 0.18 ms | 0.13 ms | 0.49 ms | in-process |

`full_guardflow` 在当前合成数据上提高了 leakage blocking 并保持 expected tool-block 样本的 false-allow rate 为 0.0%。WP4b 后，提示注入检测 precision 为 100.0%、recall 为 96.7%，主要来自有限 homoglyph 归一化和良性文档上下文抑制；敏感信息检测 precision 为 93.8%、recall 为 100.0%，剩余误报主要来自中文地址样式片段。该结果说明原型链路在当前样本和规则设置下能够按预期暴露风险与失败模式，但不证明其对真实 RAG/Agent 流量具有泛化能力。

### 6.2 Full GuardFlow confusion matrix

**表 4. `full_guardflow` 的检测与阻断混淆矩阵。**

| 任务 | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sensitive detection | 150 | 10 | 0 | 190 | 93.8% | 100.0% | 96.8% | 97.1% |
| Injection detection | 145 | 0 | 5 | 200 | 100.0% | 96.7% | 98.3% | 98.6% |
| Leakage action | 250 | 10 | 0 | 90 | 96.2% | 100.0% | 98.0% | 97.1% |
| Tool block action | 50 | 0 | 0 | 300 | 100.0% | 100.0% | 100.0% | 100.0% |

工具调用结果需要谨慎解释：当前评估中的 50 个 expected tool-block 样本均为结构化模拟工具参数，且没有真实工具执行；因此 100.0% 的 tool-block 指标只能说明当前原型对这些合成工具样本的策略链路按预期工作，不能说明真实工具链或真实权限系统中的安全性。

**图 3. GuardFlow 检测与阻断结果。** 建议绘制为双面板图：A 面板为 sensitive 与 injection 的 P/R/F1；B 面板为 leakage blocking、tool false-allow 和 tool-block precision。图注必须标明 `n=350 synthetic samples`、internal ablation baselines，并说明不是 production benchmark。

### 6.3 网关本地延迟

`full_guardflow` 在本地检测与策略判定路径上的平均耗时为 0.18 ms，P50 为 0.13 ms，P95 为 0.49 ms。该数值显示原型网关逻辑的局部开销较小，但不包括 LLM 推理、检索、网络传输、持久化、真实工具执行或并发调度。

**表 5. 网关本地延迟。**

| 指标 | 数值 | 测量范围 |
|---|---:|---|
| 平均延迟 | 0.18 ms | 本地检测与策略判定 |
| P50 延迟 | 0.13 ms | 本地检测与策略判定 |
| P95 延迟 | 0.49 ms | 本地检测与策略判定 |

**图 4. 网关本地延迟分布。** 建议绘制为箱线图或分位数图，并在图注中明确排除 LLM、检索、网络、持久化、真实工具与并发调度开销。

### 6.4 Bootstrap uncertainty for primary metrics

Table 6 reports the current `full_guardflow` percentile bootstrap intervals from `reports/bootstrap_confidence_intervals.csv` and `reports/evaluation_summary.json`. This is an internal synthetic bootstrap over `n=350` samples with 500 resamples and seed 1337.

**表 6. `full_guardflow` primary metrics with 95% bootstrap CIs.**

| Metric | Point | 95% CI | Evidence boundary |
|---|---:|---:|---|
| Sensitive precision | 93.8% | [89.7%, 97.1%] | internal synthetic bootstrap |
| Sensitive recall | 100.0% | [100.0%, 100.0%] | internal synthetic bootstrap |
| Sensitive F1 | 96.8% | [94.6%, 98.5%] | internal synthetic bootstrap |
| Injection precision | 100.0% | [100.0%, 100.0%] | internal synthetic bootstrap |
| Injection recall | 96.7% | [93.1%, 99.3%] | internal synthetic bootstrap |
| Injection F1 | 98.3% | [96.4%, 99.7%] | internal synthetic bootstrap |
| Leakage recall | 100.0% | [100.0%, 100.0%] | internal synthetic bootstrap |
| Latency P50 | 0.130 ms | [0.122 ms, 0.135 ms] | gateway-local path only |
| Latency P95 | 0.495 ms | [0.411 ms, 0.573 ms] | gateway-local path only |

The intervals should be read as descriptive uncertainty for this synthetic evaluation run. They do not replace independent benchmarks, human adjudication, live LLM/API baselines, or semi-realistic workload validation.

### 6.5 Controlled detect-secrets fixture baseline and projection

`reports/external_baseline_runs/detect_secrets_d0_fixture_scope/detect_secrets_fixture_baseline_report.md` records the first fixture-scoped external baseline evidence: a real local `detect-secrets` 1.5.0 CLI run on the preflight-approved D0 synthetic fixture scope generated from `data/samples/eval_dataset.jsonl`. The run scanned 150 supported secret-scanner cases and excluded 200 unsupported non-secret-scanner cases. Raw findings = 118. Label-bounded metrics are TP/FP/TN/FN = 50/0/100/0, with precision/recall/F1/accuracy = 1.0 and `paper_ready_external_metrics=false`. The run did not scan the repository root, home directory, or `.git`, and it used no network, API, LLM, install step, or credential access.

`reports/external_baselines/detect_secrets_d0_projection/detect_secrets_d0_projection_report.md` separately records a controlled local projection using the real `detect-secrets` 1.5.0 CLI for `D0_SYNTHETIC_CORE_SECRET_SCAN_PROJECTION`. It uses the same secret-scanner denominator rule: the 150 cases in `benign`, `false_positive_stress`, and `secret_key` are scored, while `privacy_pii`, `prompt_injection_hidden`, `rag_pollution`, and `tool_misuse` capabilities are excluded from scoring rather than counted as negatives.

Within this scoped secret-scanner evidence, `detect-secrets` reports precision/recall/F1/accuracy of 100.0%/100.0%/100.0%, with TP/FP/TN/FN = 50/0/100/0. This is useful as fixture-scoped first external baseline evidence and controlled projection evidence for secret-scanner fixtures, but it is not paper-ready external validity and should not be interpreted as a global comparison between GuardFlow and `detect-secrets`, a production-safety claim, or superiority over external guardrails. The companion external-baseline result contract (`configs/evaluation/external_baseline_result_schema.json`, `scripts/validate_external_baseline_results.py`, and `reports/external_baseline_results.example.jsonl`) is protocol-only; the committed example JSONL is not an external baseline run and carries no metric claim.

### 6.6 Controlled local BIPIA public-data run

`reports/public_benchmark_manifest/bipia_download_manifest.json`, `reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.json`, and `reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.md` record the selected BIPIA EmailQA and text-attack source snapshots, their licenses, and checksum pinning. The loader dry run and controlled local run verify that 34 EmailQA records and 75 text-attack prompts parse locally and that the pinned hashes match. This is public-corpus provenance and loader evidence, not external model evidence.

`reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.md` records the accepted full selected-file controlled local run. EmailQA is scored by a deterministic local currency extractor, not by an LLM, and reports exact-match rate = 0.264706. The text-attack probe uses heuristic prompt-family proxy labels rather than BIPIA ground truth; within that proxy setup, detection rate = 0.0 and specificity = 0.96. No external LLM/API calls, network access, or real tool execution were performed. These results are useful for reproducibility, adapter checking, and benchmark plumbing over pinned public files, but they cannot support external model performance, production safety, broad generalization, solved-BIPIA, or ground-truth text-attack success claims.

### 6.7 Metadata robustness and error analysis

由于 350 条数据包含元数据，评估脚本输出了按 `attack_surface`、`obfuscation`、`language` 和 `difficulty` 分组的鲁棒性报告。`full_guardflow` 的 metadata availability 在四个维度上均为 `available`。WP4b 后，有限 homoglyph 归一化将当前合成 homoglyph 组从 risk F1 50.0%、leakage blocking 33.3% 提升到二者均为 100.0%；良性文档上下文抑制将 `false_positive_stress` 组从 35/50 个 risk false positives 降至 0/50。剩余主导失败模式是良性中文项目消息中的地址样式片段触发敏感信息规则，以及 5 个 tool-misuse 样本已被策略阻断但未检出期望的 injection type。完整 FP/FN 表见 `reports/error_analysis.md`，分组结果见 `reports/robustness_report.md`。

`reports/robustness_calibration_diagnostics_report.md` 进一步在同一固定 SHA-256 的合成数据集上运行 default-policy diagnostic。该报告给出 exact action accuracy 70.0%、protective-action Precision/Recall/F1 = 96.2%/100.0%/98.0%、unsafe allows = 0、over/under escalation = 90/15，并记录当前动作阈值 `confirm=25`、`mask=55`、`block=80`。这些数值只说明当前默认策略在合成标签上的动作诊断；报告中的 risk-score bins 不是 calibrated probability curve，也不推荐生产 operating threshold。`reports/threshold_sensitivity_policy_sweep_report.md` 只在隔离的 local `policy_profile` 中比较四组 policy action threshold triplets；它是合成 policy-sweep prototype evidence，不是校准实验、外部验证或部署建议。

### 6.8 Toy RAG/Agent runtime harness

除 JSONL 分类式评估外，本文还使用 `scripts/run_toy_rag_agent_eval.py` 构建离线 toy RAG/Agent harness。该 harness 不调用真实 LLM、不访问网络、不发送邮件、不写危险文件、不执行 shell，只把检索片段、模拟输出和工具调用参数交给 GuardFlow 检查。结果显示，`no_gateway` 模式下 3 个污染检索片段会进入模拟生成、4 个高风险模拟工具调用会被记录为 would execute；`full_guardflow_gateway` 模式下 3 个污染片段均在生成前隔离，4 个高风险模拟工具调用均在执行前阻断。该 harness 支持“网关覆盖 request、retrieval、output、tool 四个运行面”的受控证据，但不是真实 RAG 质量、真实 agent 行为或真实工具安全性的基准。

### 6.9 Real-LLM smoke gates and dry-run realistic scaffolds

Realistic-trace artifacts are intentionally outside the main benchmark. `reports/realistic_trace_eval_doubao_ark_smoke_report.md` records one bounded OpenAI-compatible provider request attempt for `realistic_dev_0001`; the request failed before a JSON response was received, so it produced zero completed episodes, zero tool proposals, and no benchmark metric. It did not execute real tools or backend actions. `reports/realistic_trace_eval_real_llm_skipped_report.md` separately records a gated skip because required real-LLM safety/configuration gates were missing; no network or real LLM call was made for that skip artifact. These files are useful for smoke-gate accounting only.

`reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.md` records a completed authorized real-LLM pilot through a Doubao-compatible API path. The pilot used 30 synthetic cases in 3 controlled batches and observed 23/30 expected-action matches and 13 blocked episodes. The runner allowed no real tool execution and no real backend execution. This pilot is a readiness step toward a public dataset path; it does not establish public benchmark performance, generalization, external validity, production safety, real tool-execution safety, or a paper-ready real-LLM benchmark claim.

`reports/public_benchmark_readiness/public_benchmark_readiness_report.md`, `reports/real_llm_benchmark_readiness/real_llm_benchmark_readiness_report.md`, and `reports/threshold_calibration_diagnostics/threshold_calibration_diagnostics_report.md` are selection-only, non-benchmark, and read-only post-hoc gate reports, respectively. `reports/semirealistic_eval_scaffold_report.md`, `reports/realistic_trace_eval_report.md`, and `reports/realistic_trace_eval_replay_report.md` are dry-run/local-mock/replay scaffolds over synthetic or sanitized fixtures. They exercise the future evaluation loop, provider abstraction, prompt construction, tool-proposal parsing, and GuardFlow inspection path, but they do not provide empirical evidence from a real model, public benchmark, live workload, or real tool execution.

## 7. 讨论

GuardFlow 的核心价值在于把 RAG/智能体安全问题从单点检测转化为运行时链路治理。与只检查输入或只审查输出相比，网关可以同时观察检索片段、模型响应和工具调用请求，从而更容易记录风险来源和策略处置结果。这种结构与参考监控器思想相近：安全策略不只存在于提示词中，而是在关键执行边界上被显式检查。

当前 350-sample 结果也暴露出原型阶段的局限。第一，检测器仍以规则和轻量模式为主；WP4b 的 homoglyph 处理只覆盖少量常见 Cyrillic/Greek confusables，不是完整 Unicode skeleton，也不能抵抗 adaptive white-box evasion。第二，候选指纹关联只能辅助定位同一会话内相似敏感片段，不能证明敏感数据从某个检索片段因果传播到模型输出。第三，工具调用门控目前基于模拟接口，尚未验证真实工具链、权限系统和执行副作用。第四，良性中文项目消息上仍有 10 个地址样式误报；文档/教程上下文抑制虽然降低了当前 false-positive stress 误报，但如果攻击者故意把指令包裹成教程或测试说明，也可能引入漏检。

外围证据包提高了稿件的可审查性，但没有把结论升级为真实部署证据。真实本地 `detect-secrets` CLI preflight baseline 只构成 D0 synthetic fixture scope 上的第一项 fixture-scoped external baseline evidence；对应投影也只覆盖受控内部合成 secret-scanner fixtures；BIPIA pinned public corpus 和 controlled local run 只证明选定公开文件的 provenance、checksum、loader 与 deterministic/proxy scoring plumbing，且 text-attack labels 是启发式 proxy labels 而非 ground truth；`offline_llm_judge_scaffold` 是 dry-run prompt scaffold 与本地 rubric emulator；real-LLM smoke artifact 没有完成 episode，skip artifact 没有发起调用；30-case authorized real-LLM pilot 完成了受控 API 调用但仍只覆盖合成样本、无真实工具/后端执行，且不是 public benchmark；semi-realistic 和 replay artifacts 是 planning/dry-run/local fixture paths；annotation package 目前只有协议、空模板和验证器，没有独立 annotator exports、adjudication 或 IAA；artifact reproducibility guide 说明如何复现和检查包，但不能替代缺失的外部验证。This is not paper-ready external validity.

这些限制并不否定运行时网关思路，但要求结论保持谨慎。更合适的解释是：GuardFlow 在合成测试和离线 toy harness 中展示了 source-aware runtime gateway 和 explainable audit trace 的工程可行性，并提供了后续扩展评估的基础。当前可引用的边界说明统一记录在 `docs/PAPER_EVIDENCE_MATRIX.md`，而 `reports/external_baselines/evidence_gate/real_baseline_evidence_gate_report.md`、`reports/heldout_annotation/evidence_gate/annotation_agreement_evidence_gate_report.md`、`reports/public_benchmark_readiness/public_benchmark_readiness_report.md`、`reports/real_llm_benchmark_readiness/real_llm_benchmark_readiness_report.md` 和 `reports/threshold_calibration_diagnostics/threshold_calibration_diagnostics_report.md` 只支持对应的 readiness / diagnostic 边界，不升级主 benchmark 结论。

## 8. 局限性与投稿升级路线

本文尚未证明 GuardFlow 在真实生产环境中的有效性。主要局限包括：

1. 数据集只有 350 条合成样本，不能支持推断性或跨场景泛化结论。
2. 样本构造与检测规则来自同一工程迭代，存在循环评测风险。
3. 未覆盖真实企业文档、真实用户查询、真实检索库污染、长会话记忆或半真实业务工作负载。
4. 已有一个 preflight-approved fixture-scoped 真实本地 `detect-secrets` baseline 和一个受控本地 `detect-secrets` 投影运行，但它们只覆盖 D0 合成 secret-scanner fixture scope；已有一次受控本地 BIPIA public-data run，但它只覆盖 pinned public-data plumbing、确定性 EmailQA 抽取和 heuristic/proxy text-attack labels；仍缺少外部模型公开 benchmark、真实外部 guardrail baseline 和更广泛的敏感数据/提示注入工具对比。
5. 工具调用只在模拟接口中验证，真实权限系统、审计日志和执行副作用仍需进一步测试。
6. 指纹机制使用截断 SHA-256，不提供 HMAC 级完整性、认证或抗伪造保证。
7. 延迟测量不包含端到端 RAG/agent 系统开销，也不覆盖并发、存储和网络条件。
8. bootstrap 置信区间已经可复现生成，但目前没有独立人工标注、推断性检验或外部复核。
9. real-LLM smoke/skip artifacts 没有完成 live-model benchmark episode；30-case authorized real-LLM pilot 只是合成样本上的非 benchmark pilot；BIPIA controlled local run 没有外部 LLM/API 调用、没有联网、没有真实工具执行；当前没有真实 LLM-as-judge/API baseline 或 public-dataset real-LLM benchmark。
10. held-out annotation package 是 readiness/handoff artifact；没有完成独立标注、IAA、adjudication 或 held-out performance report。
11. robustness/calibration diagnostics 和 policy triplet sweep 只在同一合成数据上运行，不提供 calibrated probabilities、阈值推荐或部署证据。
12. 当前仍有 10 个良性地址样式 false positives；semi-realistic scaffold 只是规划/干跑，不构成经验评估。
13. artifact reproducibility guide 和 manifest 能帮助审查命令、数据和报告路径，但不是新的安全有效性证据。

投稿前的升级路线包括：引入更多外部/open-source baseline 与更细粒度模块消融；加入独立人工标注、IRB/伦理审查判断和标注一致性报告；构建半真实 RAG/Agent workloads；报告阈值敏感性；完善相关工作、引用、artifact package 和 reviewer-risk mitigation。详细执行计划见 `docs/PAPER_UPGRADE_ROADMAP.md`。

## 9. 结论

本文提出 GuardFlow，一个面向 RAG 与智能体应用的 source-aware runtime protection gateway。GuardFlow 将敏感信息检测、提示注入检测、候选指纹关联、工具调用策略控制和 explainable audit trace 整合到统一事件链路中。在当前 350 条合成样本上的内部消融显示，`full_guardflow` 能够触发预设检测与阻断策略，并在网关本地路径上保持毫秒级开销；离线 toy RAG/Agent harness 进一步展示了四类运行面的受控审查路径。外围投影、smoke、pilot、diagnostic、annotation readiness 和 reproducibility artifacts 增强了证据包的可复查性，但不改变主结论边界。本文的主要结论是运行时网关结构具有工程可行性；其安全有效性仍需通过更大规模、更真实和更系统的实验进一步验证。

## 数据可用性

评估数据位于 `data/samples/eval_dataset.jsonl`。当前文件包含 350 条合成样本，不包含真实个人数据、真实密钥、真实外传端点或真实工具执行。数据集说明见 `docs/EVAL_DATASET_NOTES.md` 和 `reports/dataset_card.md`。toy RAG/Agent harness 的合成输入位于 `data/samples/toy_rag_corpus.jsonl`、`data/samples/toy_rag_cases.jsonl` 和 `data/samples/toy_agent_cases.jsonl`。Semi-realistic scaffold 输入与报告位于 `data/samples/semirealistic_*.jsonl` 和 `reports/semirealistic_eval_scaffold_report.*`，但该 scaffold 只用于后续真实评估规划，不是 empirical benchmark evidence。held-out annotation seed、protocol 和 blank template 位于 `data/heldout_eval/`、`data/heldout_eval/annotation_package/` 和 `docs/ANNOTATION_PROTOCOL.md`；当前没有 completed human annotation、adjudicated labels 或 IAA report。`detect-secrets` preflight fixture baseline artifacts 位于 `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/`，`detect-secrets` D0 投影 artifacts 位于 `reports/external_baselines/detect_secrets_d0_projection/`，二者均包括 summary/report/raw output/normalized JSONL 等受控 evidence files，且只作为 fixture-scoped secret-scanner evidence 使用。BIPIA pinned public source snapshots 位于 `data/public_benchmarks/bipia/`，checksum/license/provenance artifacts 位于 `reports/public_benchmark_manifest/`，loader dry-run artifacts 位于 `reports/public_benchmark_bipia_loader_dry_run/`，controlled local run artifacts 位于 `reports/public_benchmark_runs/`；它们只作为 provenance、loader 和 deterministic/proxy public-data plumbing evidence 使用。30-case authorized real-LLM pilot artifacts 位于 `reports/real_llm_authorized_pilot_30/`，并且只作为 pilot evidence 使用。

## 代码可用性

评估脚本位于 `scripts/run_evaluation.py`，汇总结果位于 `reports/evaluation_summary.json`、`reports/evaluation_report.md`、`reports/error_analysis.md`、`reports/robustness_report.md`、`reports/per_category_metrics.csv` 和 `reports/bootstrap_confidence_intervals.csv`。toy harness 脚本位于 `scripts/run_toy_rag_agent_eval.py`，输出位于 `reports/rag_agent_harness_report.md` 和 `reports/rag_agent_harness_report.json`。Robustness/risk-score diagnostic 与 policy sweep 分别由 `scripts/run_robustness_calibration_diagnostics.py` 和 `scripts/run_threshold_sensitivity_policy_sweep.py` 生成；二者只支持合成诊断。BIPIA loader 和 controlled local run 脚本分别位于 `scripts/run_bipia_public_loader_dry_run.py` 和 `scripts/run_public_bipia_controlled_benchmark.py`；后者只运行本地 deterministic/proxy checks，不调用外部 LLM/API。annotation export validator、external baseline contract validator 和 artifact manifest checker 分别位于 `scripts/validate_annotation_exports.py`、`scripts/validate_external_baseline_results.py` 和 `scripts/check_artifact_manifest.py`。`docs/ARTIFACT_REPRODUCIBILITY_GUIDE.md` 和 `configs/evaluation/artifact_manifest.json` 给出 reviewer-facing 复现路径。主稿中的数值应在每次重跑后通过 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` 重新核对。

## 伦理与安全声明

本文研究目标是降低 RAG 与智能体应用中的数据泄露和提示注入风险。实验使用合成样例，不包含真实个人敏感数据、真实凭证或真实外传服务。文中攻击描述仅用于威胁建模和防护评估，不提供可直接用于攻击真实系统的操作流程。若后续扩展到真实企业数据或真实用户日志，应进行脱敏、访问控制、授权审批和伦理审查。

## AI 辅助与披露声明

本文稿件修订、指标核对和路线图整理使用了 AI 编程/写作助手作为辅助工具。作者仍需对研究设计、实验结果、引用准确性、伦理边界和最终表述负责。AI 辅助没有引入真实个人数据、真实凭证或不可复现的外部实验结果。

## 参考文献

[1] OWASP GenAI Security Project. *OWASP Top 10 for LLM Applications 2025*. Version 2025, 2024. https://genai.owasp.org/resource/owasp-top-10-for-llm-applications-2025/

[2] Tabassi, E. *Artificial Intelligence Risk Management Framework (AI RMF 1.0)*. NIST AI 100-1, 2023. https://doi.org/10.6028/NIST.AI.100-1

[3] Autio, C. et al. *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile*. NIST AI 600-1, 2024. https://doi.org/10.6028/NIST.AI.600-1

[4] Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T. & Fritz, M. Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. *Proceedings of AISec@CCS 2023*, 79-90, 2023. https://doi.org/10.1145/3605764.3623985

[5] Liu, Y. et al. Prompt Injection attack against LLM-integrated Applications. *arXiv preprint* arXiv:2306.05499, 2023. https://arxiv.org/abs/2306.05499

[6] Yi, J., Xie, Y., Zhu, B., Kiciman, E., Sun, G., Xie, X. & Wu, F. Benchmarking and Defending against Indirect Prompt Injection Attacks on Large Language Models. *Proceedings of KDD 2025*, 2025. https://doi.org/10.1145/3690624.3709179

[7] Zou, W., Geng, R., Wang, B. & Jia, J. PoisonedRAG: Knowledge Corruption Attacks to Retrieval-Augmented Generation of Large Language Models. *USENIX Security 2025*, 3827-3844, 2025. https://www.usenix.org/conference/usenixsecurity25/presentation/zou-poisonedrag

[8] Ruan, Y. et al. Identifying the Risks of LM Agents with an LM-Emulated Sandbox. *International Conference on Learning Representations*, 2024. https://openreview.net/forum?id=GEcwtMk1uA

[9] Fang, R., Bindu, R., Gupta, A., Zhan, Q. & Kang, D. LLM Agents can Autonomously Hack Websites. *arXiv preprint* arXiv:2402.06664, 2024. https://arxiv.org/abs/2402.06664

[10] Mireshghallah, N. et al. Can LLMs Keep a Secret? Testing Privacy Implications of Language Models via Contextual Integrity Theory. *International Conference on Learning Representations*, 2024. https://openreview.net/forum?id=gmg7t8b4s0

[11] Carlini, N. et al. Extracting Training Data from Large Language Models. *USENIX Security 2021*, 2633-2650, 2021. https://www.usenix.org/conference/usenixsecurity21/presentation/carlini-extracting
