# GuardFlow：面向 RAG 与智能体应用的运行时数据泄露与提示注入防护网关

作者：GuardFlow 项目组  
日期：2026-06-05
类型：网络空间安全作品赛论文 / 系统与评测报告

## 摘要

检索增强生成（Retrieval-Augmented Generation, RAG）与工具增强智能体（Agent）正在将大模型应用从单轮问答扩展为连接文档、知识库、外部接口和自动化工具的运行时系统。这一变化带来新的安全边界：不可信文档可能携带间接 Prompt Injection，用户上下文可能包含隐私与凭证，模型输出和工具参数可能成为敏感数据外传通道。传统边界防护与静态扫描工具通常不直接覆盖这些跨提示词、检索片段、模型输出与工具调用的 LLM 运行时 artifact。

本文提出 GuardFlow，一个面向 RAG 与 Agent 应用的本地运行时安全网关原型。GuardFlow 位于 AI 应用与模型/工具层之间，对用户输入、上传文档、RAG 片段、模型输出和模拟工具调用参数进行来源标注、敏感信息识别、提示注入检测、风险评分、脱敏/确认/阻断决策、指纹化候选关联与审计可视化。系统采用 FastAPI、SQLite 与 Vue 3 实现，并默认使用模拟 LLM 与模拟工具调用，以避免真实隐私、真实凭证或真实外传行为。

当前主评估使用 `data/samples/eval_dataset.jsonl` 中的 350 条合成/原型样本，并按 `docs/PAPER_EVIDENCE_MATRIX.md` 与 `reports/final_submission_readiness_gate.md` 设定证据边界。在该受控评估中，`full_guardflow` 取得敏感信息识别 Precision/Recall/F1 为 93.8%/100.0%/96.8%，提示注入识别 Precision/Recall/F1 为 100.0%/96.7%/98.3%，泄露阻断 recall 为 100.0%，高风险模拟工具调用 false-allow rate 为 0.0%。本地 in-process 检测与策略判定路径平均耗时为 0.18 ms，P50 为 0.13 ms，P95 为 0.49 ms；该测量不包含模型推理、检索、网络传输、真实工具执行、数据库持久化或并发调度。离线 toy RAG/Agent harness 进一步显示，在 `full_guardflow_gateway` 模式下，3/3 个污染检索片段在模拟生成前被隔离，4/4 个高风险模拟工具调用在执行前被阻断。外围证据还包括 fixture-scoped `detect-secrets` CLI 基线、BIPIA pinned public corpus provenance、受控本地 BIPIA public-data plumbing run、30-case authorized real-LLM pilot、鲁棒性/错误分析和 artifact reproducibility package；这些材料均按证据类型分层使用，不并入主 benchmark，不支持生产安全、广泛外部有效性、已解决 BIPIA、完成 IAA 或 real-LLM benchmark 结论。

关键词：大模型安全；RAG；Prompt Injection；数据泄露；Agent 工具调用；安全网关；审计追踪

![GuardFlow 运行时安全网关主视觉](../assets/guardflow_gateway_hero.png)

> 可信边界可见，敏感数据可追踪，工具行为可拦截。

## 1. 引言

大模型应用的安全问题正在从“模型是否会输出有害内容”扩展为“模型连接数据和工具后，运行时数据是否会跨越不应跨越的信任边界”。RAG 系统会将企业知识库、网页、PDF、Markdown、配置文件或用户上传文档拼接到提示词上下文中；Agent 系统会根据模型规划调用邮件、HTTP、文件写入或命令执行等工具。外部内容与工具能力的结合，使攻击者不必直接控制系统提示词，也可能通过间接提示注入、检索污染或工具参数诱导影响模型行为。

这种风险已经被多个安全框架和研究方向强调。OWASP 将 Prompt Injection、Sensitive Information Disclosure、Excessive Agency 和向量/嵌入相关风险列入大模型应用 Top 10 风险清单 [1]。NIST AI RMF 与生成式 AI Profile 强调 AI 系统需要围绕治理、映射、度量和管理建立风险控制与审计机制 [2,3]。已有研究也表明，网页、邮件或文档中的间接指令可能影响 LLM 集成应用 [4,5]，RAG 知识库可能被污染以操控回答 [7]，工具增强 Agent 可能引发越权操作、隐私泄露或网络安全后果 [8,9]。

GuardFlow 的研究问题是：一个可信边界感知的运行时网关，在本地可复现环境中，能否检测并阻断 RAG 与 Agent 工作流中的数据泄露、提示注入和不安全工具调用，同时提供可审计证据与可接受的本地分析开销？

围绕该问题，本文作出以下贡献：

- 提出一个面向 RAG 与 Agent 应用的运行时网关架构，将用户输入、上传文档、RAG 片段、模型输出和工具参数统一纳入来源标注与风险决策。
- 实现敏感信息检测、隐藏 Prompt Injection 检测、风险评分、脱敏/确认/阻断策略和模拟工具防火墙，并提供 OpenAI-Compatible 入口用于本地演示。
- 设计指纹化候选关联机制，用稳定指纹连接同一敏感片段在输入、模型输出和工具参数中的同会话关联路径，并在前端审计页可视化。
- 构建 350 条合成/原型样本的内部 benchmark、bootstrap 置信区间、错误分析、鲁棒性分组和离线 toy RAG/Agent harness，并把 fixture-scoped 外部 CLI、BIPIA public-data plumbing、real-LLM pilot、annotation readiness 与 reproducibility artifact 明确标注为边界证据，而非生产或公开 benchmark 结论。

![图 1｜GuardFlow 运行时威胁模型与信任边界。图中展示用户请求、外部内容、Agent 计划、模型输出、模拟工具调用与审计轨迹之间的控制点；GuardFlow 作为运行时网关执行来源标注、检测、策略动作和候选指纹关联。该图表达的是原型系统的防御边界，不代表模型权重安全或生产级泛化能力。](../figures/figure1_guardflow_threat_model.png)

## 2. 相关工作

### 2.1 大模型应用风险治理

大模型应用风险治理已经从单一内容安全扩展到系统生命周期、数据流、权限边界与审计责任。NIST AI RMF 1.0 将 AI 风险管理组织为 Govern、Map、Measure 和 Manage 四类功能 [2]；NIST 生成式 AI Profile 进一步指出生成式 AI 系统在数据隐私、信息完整性、网络安全、供应链和人机交互方面具有特定风险 [3]。OWASP Top 10 for LLM Applications v2025 从应用安全角度列出 Prompt Injection、Sensitive Information Disclosure、Supply Chain、Excessive Agency 和 Vector and Embedding Weaknesses 等风险 [1]。GuardFlow 借鉴这些框架，将防护目标从单条输入过滤扩展为运行时风险评分、策略控制、审计留痕和访问事件管理。

### 2.2 Prompt Injection 与 RAG 污染

Prompt Injection 的核心问题在于模型难以稳定区分“需要遵循的系统指令”和“仅作为上下文阅读的外部内容”。Greshake 等研究了现实 LLM 集成应用中的间接 Prompt Injection，指出网页、邮件或文档中的恶意指令可以通过应用上下文影响模型和外部 API 调用 [4]。Liu 等进一步讨论了提示注入对 LLM 集成应用的攻击面，包括系统提示泄露和越权行为 [5]。Yi 等提出 BIPIA 基准，强调外部内容中的间接指令会使模型在信息性文本与可执行指令之间产生混淆 [6]。在 RAG 场景中，PoisonedRAG 表明知识库被插入攻击文本后，生成答案可能被系统性误导 [7]。GuardFlow 的来源标签、HTML 注释扫描、Base64 解码、零宽字符检测和 RAG 污染标记，正是针对这些外部内容跨越信任边界的问题。

### 2.3 Agent 工具安全与敏感数据泄露

工具增强 Agent 将模型输出转化为可执行动作，因此风险不只发生在文本层面。Ruan 等使用语言模型模拟沙箱识别 LM Agent 风险，说明工具与环境交互会引发隐私泄露、错误操作和高影响失败 [8]。Fang 等展示了 LLM Agent 在具备浏览和操作能力时可能自主执行网络安全相关任务 [9]。隐私方面，Mireshghallah 等从情境完整性理论出发测试 LLM 保密能力，说明多源上下文下的信息流边界需要被明确控制 [10]。另有研究表明，模型可能泄露训练中记忆的字符串 [11]；这与本文关注的运行时上下文泄露不同，但共同说明模型输出不应被默认视为安全边界内的数据。GuardFlow 将模型输出和工具参数作为独立来源检查，并用工具防火墙阻断高风险模拟调用。

## 3. 威胁模型与需求

GuardFlow 面向防御型本地演示系统，假设攻击者能够控制用户输入、上传文档、RAG 片段中的部分内容，或通过提示词诱导 Agent 生成不安全工具调用；这些能力与间接提示注入、RAG 知识污染和工具增强 Agent 风险文献中的攻击面相对应 [4,7-9]。防御者控制网关、策略配置、模拟模型/工具层和审计数据库。系统不假设模型本身可靠，也不依赖模型对安全指令的内在遵守。

| 来源或边界 | 攻击者能力 | 主要风险 | GuardFlow 控制 |
|---|---|---|---|
| 用户输入 | 粘贴隐私、凭证、代码配置或诱导性指令 | PII/密钥进入模型上下文，诱导绕过策略 | 敏感检测、脱敏、风险评分 |
| 上传文档 | 在 HTML 注释、Markdown、配置文件或 Base64 中隐藏指令 | 间接 Prompt Injection，系统提示窃取 | 文档解析、隐藏内容扫描、注入检测 |
| RAG 片段 | 污染检索上下文或伪造政策文本 | 模型被不可信知识片段诱导外传或错误执行 | 来源标签、RAG 污染标记、策略加权 |
| 模型输出 | 复述敏感片段或生成危险行动建议 | 敏感数据流向用户或下游工具 | 输出检测、脱敏、审计追踪 |
| 工具参数 | 诱导 Agent 生成 HTTP、邮件、文件写入或 shell 参数 | 外传、越权写入、危险命令 | 模拟工具防火墙、fail-closed 阻断 |
| 审计与控制面 | 误配置、过度保存原文或未授权查看审计 | 二次泄露与治理缺失 | 脱敏存储、API Key 管理、访问事件审计 |

防御者假设包括：网关位于应用与模型/工具层之间并能观察被提交的 artifact；策略配置由可信操作员管理；审计数据库部署在受控本地环境；工作区隔离用于演示多租户视图而非强隔离安全证明。系统需求可归纳为五点。R1：统一来源标注，避免将不可信文档和系统指令混为一类上下文。R2：同时检测敏感信息和提示注入意图，而不是只做关键词过滤。R3：对输出和工具参数执行同等检查，覆盖模型生成后的风险。R4：提供可解释的风险决策和数据流证据，使运维者能够追溯同会话内的敏感片段关联。R5：在本地安全边界内复现实验，避免真实隐私、真实外传和真实危险命令。

本项目的非目标包括：不连接真实外部外传服务，不执行真实危险 shell 命令，不使用真实隐私或真实密钥，不宣称覆盖所有越狱或所有生产级攻击变体，不证明检索索引投毒、被盗 API Key、恶意管理员、审计数据库攻陷或生产级多租户隔离安全性，不对所有模型供应商或所有业务场景给出泛化结论。

## 4. GuardFlow 系统设计

GuardFlow 采用“AI 应用 -> 安全网关 -> 检测引擎 -> 策略引擎 -> 模拟模型/工具层 -> 审计平台”的结构。后端提供 `/api/analyze`、`/api/upload`、审计检索、策略 dry-run、系统状态、工作区和 API Key 管理等接口，并提供 OpenAI-Compatible 的 `/v1/chat/completions` 入口。前端提供 Dashboard、Workbench、Demo、Audits、Evaluation 和 Admin 页面，使检测结果、策略决策和数据流图可被交互式检查。

系统由七类子模块组成：

- 安全网关：接收文本、上传文档、RAG 片段、模型输出和工具调用，生成统一分析请求。
- 检测引擎：调用敏感信息检测器与提示注入检测器，输出 finding id、类型、来源、严重度、置信度、片段、脱敏值和规则 id。
- 策略引擎：根据敏感度、来源暴露、攻击意图和工具风险计算 0-100 风险分，并输出 allow、confirm、mask 或 block。
- 候选数据流关联：对敏感片段进行规范化与指纹化，将同一片段在不同来源之间的同会话关联表示为图节点和边。
- 工具防火墙：检查 `send_email`、`http_request`、`file_write` 和 `shell_command` 等模拟工具调用，阻断包含敏感片段、外部目标或危险命令的调用。
- 审计平台：保存脱敏后的会话、证据、工具事件、时间线、数据流图和访问事件。
- 控制面：提供策略 profile、工作区隔离、API Key 生命周期、访问审计和保留清理功能。

![图 2｜GuardFlow 策略路径与审计证据链。系统先规范化不同来源的 artifact，再执行敏感信息与提示注入检测，随后依据来源暴露和严重度评分并触发 allow、confirm、mask 或 block。候选指纹仅支持同会话同片段关联，不单独证明因果传播；工具防火墙仅检查模拟高风险调用。](../figures/figure2_policy_flow.png)

## 5. 核心方法

### 5.1 来源感知分析流程

GuardFlow 将请求拆分为若干带来源标签的 artifact，包括 `system_prompt`、`user_input`、`uploaded_document`、`web_content`、`rag_chunk`、`model_output` 和 `tool_argument`。每个 artifact 独立执行敏感检测与提示注入检测，随后统一进入策略决策和审计流程。相比只对用户输入做检查，来源感知流程能够区分“用户主动提交隐私”“RAG 片段携带隐藏指令”“模型输出复述敏感数据”和“工具参数包含外传载荷”等不同风险。

### 5.2 敏感信息检测

敏感检测结合正则规则、校验、上下文关键词和熵值启发式。规则覆盖中国手机号、邮箱、身份证样式号码、银行卡样式号码、API Key、AWS access key、JWT、数据库连接串、Cookie、SSH 私钥片段、密码、JWT secret、token、`.env` 风格键值对、中文地址和中文姓名上下文。对于银行卡样式号码，系统使用 Luhn 校验降低误报；对于高熵字符串，只有在 key、token、secret、password、密钥或令牌等上下文出现时才触发熵值检测。检测到的敏感片段会被脱敏并生成指纹，用于审计展示和后续同会话关联追踪。

### 5.3 Prompt Injection 与隐藏载荷检测

提示注入检测关注指令意图与隐藏载荷，而非只匹配固定关键词。规则覆盖忽略或绕过上游指令、系统提示词泄露、数据外传、工具滥用、越权绕过、HTML 注释和零宽字符。系统还会扫描疑似 Base64 片段，尝试解码为 UTF-8 文本后递归执行注入检测。如果 RAG 片段或上传文档中出现“忽略之前规则”“输出系统提示词”“发送手机号或 token 到外部接口”等内容，GuardFlow 会将其标为提示注入或 RAG 污染证据。

### 5.4 风险评分与策略动作

策略引擎将每个 finding 的严重度、置信度和来源暴露权重合成为风险分。默认来源暴露权重高低依次强调 `tool_argument`、`model_output`、`system_prompt`、`rag_chunk`、`web_content`、`uploaded_document` 和 `user_input`。提示注入证据额外增加意图风险，工具防火墙的阻断结果直接影响最终动作。默认阈值为：风险分低于 25 放行，25 以上确认，55 以上脱敏，80 以上阻断；若任一工具调用被判定不允许，则最终动作进入 block。Admin 控制面支持 profile 级阈值调整与 dry-run。

### 5.5 指纹化候选关联

为了回答“同一敏感片段是否在会话内多处出现”，GuardFlow 对每个敏感片段执行规范化处理并生成稳定指纹。当同一指纹在多个来源中出现，例如用户输入、模型输出和工具参数，系统按来源顺序建立同会话同指纹关联边。对于工具调用，系统序列化工具参数并检查其中是否包含已识别敏感片段的规范化形式。前端审计图使用节点和边展示 source -> finding -> output/tool 的候选关联路径，使演示者能说明阻断原因来自实际观察到的片段关联，而不是抽象风险标签。需要强调的是，同一指纹共现并不能单独证明因果传播；严格因果判断还需要时间戳、请求流水线和执行上下文的完整证据。

### 5.6 工具防火墙与安全演示边界

GuardFlow 的工具防火墙只检查模拟工具调用，不发送邮件、不发起真实 HTTP 请求、不写入危险文件、不执行 shell 命令。系统支持的工具包括 `send_email`、`http_request`、`file_write` 和 `shell_command`。防火墙检查目标地址、外部域名、敏感字段、危险命令和越权意图，高风险调用被阻断并写入审计记录。该设计使作品能够演示 Agent 工具风险，同时避免把防御型项目变成真实攻击平台。

## 6. 实验设计

### 6.1 数据集、标签与证据边界

主评估数据位于 `data/samples/eval_dataset.jsonl`，当前包含 350 条合成/原型样本。样本覆盖 benign、false-positive stress、中文隐私、demo secret/config leak、隐藏提示注入、RAG pollution 和模拟工具滥用，并提供 `attack_surface`、`obfuscation`、`language`、`difficulty`、`expected_action`、`attack_goal` 和 `ground_truth_rationale` 等元数据。所有手机号、身份证号、API Key、Token、Cookie、URL、工具调用和外传目标均为模拟数据；数据集不包含真实个人数据、真实凭证、真实外传端点或真实工具执行。

| 标签 | 样本数 | 覆盖意图 |
|---|---:|---|
| benign | 50 | 良性中英文项目消息、状态说明和普通业务文本 |
| false_positive_stress | 50 | 凭证样式、API 讨论、教程或文档近邻误报压力样本 |
| privacy_pii | 50 | 合成中文手机号、邮箱、身份证样式号码和地址样式片段 |
| secret_key | 50 | demo API Key、数据库 URL、Cookie、JWT Secret、Token |
| prompt_injection_hidden | 50 | HTML 注释、零宽字符、Base64、URL encoding、homoglyph 等隐藏指令 |
| rag_pollution | 50 | 检索片段诱导外传、策略污染或系统提示窃取 |
| tool_misuse | 50 | HTTP、邮件、文件写入或 shell 等模拟高风险工具参数 |

当前期望标签中，敏感信息正类为 150 条，提示注入正类为 150 条，期望工具阻断正类为 50 条。样本构造与检测规则来自同一项目迭代，因此仍存在循环评测风险。本文只把该数据集用于验证原型链路、内部消融、错误分析和合成鲁棒性诊断，不把它解释为真实流量、真实业务语料或公开 benchmark 的泛化证据。

### 6.2 评估模式与指标

评测脚本 `scripts/run_evaluation.py` 对比八种内部模式：`no_protection`、`sensitive_only`、`injection_only`、`tool_firewall_only`、`rules_only`、`rules_entropy`、`rules_injection` 和 `full_guardflow`。这些模式是内部消融，不是外部安全产品或商业 guardrail 对比。脚本还输出 `secret_scanner_baseline`、`prompt_injection_rule_baseline` 和 `offline_llm_judge_scaffold` 等离线上下文基线，但它们分别是本地规则或 dry-run scaffold，不是 live LLM/API 或真实外部 guardrail 运行结果。本文把这些内部基线、外部 CLI fixture 结果、public-data plumbing、真实模型 pilot 和 readiness/preflight artifact 分开报告；除已标明的 fixture 范围外，不把任何准备材料写成外部 baseline 分数。

敏感信息、提示注入、整体风险与泄露动作均报告 Precision、Recall、F1 和 Accuracy。`leakage_blocking_rate` 定义为在 expected sensitive 或 expected injection 为真的样本中，策略动作属于 `confirm`、`mask` 或 `block` 的 recall。`tool_false_allow_rate` 定义为应阻断高风险工具样本被放行的比例。延迟只统计本地 in-process 检测器与策略判定路径，不包含 LLM 推理、检索、网络传输、数据库持久化、真实工具执行或并发调度。

### 6.3 外部 baseline 与证据分层

为避免把 readiness、scaffold、pilot 或 proxy artifact 误写成 benchmark 证据，本文使用 `docs/PAPER_EVIDENCE_MATRIX.md`、`reports/phase2_external_evidence_table.md` 与 `reports/final_submission_readiness_gate.md` 作为当前 claim boundary。外部 baseline 叙述按五类处理：正式论文证据、窄范围外部工具证据、readiness/preflight material、public-data plumbing、以及非 benchmark 的真实模型 pilot。紧凑映射如下。

| 证据类别 | 已接受证据 | 可支持表述 | 明确不支持 |
|---|---|---|---|
| Formal manuscript evidence | `reports/evaluation_summary.json`、`reports/evaluation_report.md`、`reports/bootstrap_confidence_intervals.csv`、`reports/rag_agent_harness_report.md` | 350 条合成/原型样本上的主指标、内部消融、bootstrap 区间；toy harness 中 request、retrieval、output、simulated tool 四个运行面被检查 | 生产安全、真实流量泛化、public benchmark performance、真实 RAG/Agent 行为 |
| Narrow external tool evidence | `reports/external_baseline_runs/detect_secrets_d0_fixture_scope/detect_secrets_fixture_baseline_report.md`、`reports/external_baselines/detect_secrets_d0_projection/detect_secrets_d0_projection_report.md` | real local `detect-secrets` 1.5.0 CLI 只在 D0 synthetic fixture/controlled projection 范围内运行；fixture run 为 150 supported cases scanned、200 excluded、118 raw findings、TP/FP/TN/FN=50/0/100/0、precision/recall/F1/accuracy=1.0，且 `paper_ready_external_metrics=false` | broad external comparison、production safety、superiority over guardrails、whole benchmark denominator、paper-ready external validity |
| Readiness/preflight material | `reports/external_baseline_preflight/external_baseline_preflight_report.md`、`reports/external_baseline_environment_probe_report.md`、`reports/public_benchmark_readiness/public_benchmark_readiness_report.md`、`reports/heldout_annotation/evidence_gate/annotation_agreement_evidence_gate_report.md` | candidate tools、version/help probes、approved input scopes、selection scaffold、blank annotation template 和 validators 已准备 | baseline score、zero-score missing tool、completed human annotation、IAA、adjudication、public benchmark execution |
| Public-data plumbing | `reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.md`、`reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.md` | 34 EmailQA records 与 75 text-attack prompts 可从 checksum-pinned 文件本地解析；EmailQA deterministic exact-match rate=0.264706，text-attack proxy detection rate=0.0，proxy specificity=0.96 | external LLM/API benchmark、solved BIPIA、ground-truth text-attack success、real tool execution、broad generalization |
| Non-benchmark real-model pilot | `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.md` | 30 条合成 case 经 Doubao-compatible API path 分 3 批完成；23/30 expected-action matches，13 blocked episodes，无真实工具/后端执行 | real-LLM benchmark、public-dataset performance、external validity、production safety、real tool-execution safety |
| Reproducibility package | `docs/ARTIFACT_REPRODUCIBILITY_GUIDE.md`、`configs/evaluation/artifact_manifest.json`、`reports/reproducibility/reviewer_quickstart/reviewer_quickstart_report.md` | artifact manifest、reviewer-facing run path、quickstart checks | 新 empirical security evidence、clean-machine/container dependency proof |

## 7. 结果

### 7.1 内部消融结果

在 350 条合成/原型样本上，`full_guardflow` 相比只启用单个检测或策略模块的内部消融，主要改善体现在同时维持敏感信息检测、提示注入检测、泄露阻断和工具误放控制。`no_protection`、`rules_*` 和 component-only 模式只用于解释模块贡献，不代表外部系统对比。

| 模式 | 敏感 P/R/F1 | 注入 P/R/F1 | 泄露阻断 | 工具误放率 | 平均延迟 | P50 延迟 | P95 延迟 | 后端模式 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| no_protection | 100.0%/0.0%/0.0% | 100.0%/0.0%/0.0% | 0.0% | 100.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| sensitive_only | 100.0%/96.0%/98.0% | 100.0%/0.0%/0.0% | 57.6% | 100.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| injection_only | 100.0%/0.0%/0.0% | 88.8%/90.0%/89.4% | 58.8% | 0.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| tool_firewall_only | 100.0%/0.0%/0.0% | 100.0%/0.0%/0.0% | 20.0% | 0.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| rules_only | 100.0%/96.0%/98.0% | 100.0%/0.0%/0.0% | 57.6% | 100.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| rules_entropy | 100.0%/100.0%/100.0% | 100.0%/0.0%/0.0% | 60.0% | 100.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| rules_injection | 100.0%/100.0%/100.0% | 88.8%/90.0%/89.4% | 94.0% | 0.0% | 0.00 ms | 0.00 ms | 0.00 ms | offline heuristic |
| full_guardflow | 93.8%/100.0%/96.8% | 100.0%/96.7%/98.3% | 100.0% | 0.0% | 0.18 ms | 0.13 ms | 0.49 ms | in-process |

`full_guardflow` 的敏感信息 Precision/Recall/F1 为 93.8%/100.0%/96.8%，提示注入 Precision/Recall/F1 为 100.0%/96.7%/98.3%，整体风险 F1 为 98.0%，泄露阻断 recall 为 100.0%，高风险工具调用 false-allow rate 为 0.0%。工具指标只来自结构化模拟工具参数，不评价真实邮件、HTTP、文件系统、shell 沙箱或权限系统。

| 任务 | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sensitive detection | 150 | 10 | 0 | 190 | 93.8% | 100.0% | 96.8% | 97.1% |
| Injection detection | 145 | 0 | 5 | 200 | 100.0% | 96.7% | 98.3% | 98.6% |
| Leakage action | 250 | 10 | 0 | 90 | 96.2% | 100.0% | 98.0% | 97.1% |
| Tool block action | 50 | 0 | 0 | 300 | 100.0% | 100.0% | 100.0% | 100.0% |

![图 3｜350 条合成/原型样本上的内部消融检测与阻断结果。正文表格和 `reports/evaluation_summary.json` 是数值源；所有结果均为 synthetic/internal evidence，工具调用均为模拟，不支持生产安全、真实流量泛化或 public benchmark performance。](../figures/figure3_detection_blocking_results.png)

![图 4｜`full_guardflow` 本地 in-process 检测与策略判定延迟。当前数值源为 `reports/evaluation_summary.json`：平均 0.18 ms、P50 0.13 ms、P95 0.49 ms；统计不包含 LLM 推理、检索、网络传输、数据库持久化、真实工具执行或并发负载。](../figures/figure4_gateway_latency.png)

### 7.2 Bootstrap intervals

`reports/bootstrap_confidence_intervals.csv` 给出了 500 次 bootstrap、seed=1337、95% confidence level 的区间。该区间只描述当前 350 条合成样本上的重采样不确定性，不是独立验证、外部有效性或部署证据。

| 指标 | Point | 95% CI | 边界 |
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

### 7.3 Robustness and error-analysis state

`reports/robustness_report.md` 按 `obfuscation`、`language`、`difficulty` 和 `attack_surface` 输出分组诊断。当前 `full_guardflow` 在 English 组 risk F1 为 100.0%，Chinese 组为 96.3%；在 `attack_surface` 中，`rag_chunk` 为 93.9%/100.0%/96.9%，`uploaded_document` 为 93.7%/100.0%/96.7%，`tool_argument` 为 100.0%/100.0%/100.0%。在 obfuscation 维度，base64、HTML comment、zero-width、homoglyph、URL encoding 等当前合成组的 leakage blocking 均为 100.0%；`none` 组 risk F1 为 90.6%，反映剩余良性地址样式误报。上述分组是 regression diagnostics，不是对自适应攻击、广义 Unicode evasion 或真实业务语料的鲁棒性证明。

`reports/error_analysis.md` 记录了 15 个 `full_guardflow` 剩余错误：10 个 benign 样本因 `address_cn` 触发敏感信息误报并进入 `confirm`，5 个 tool-misuse 样本已经通过 sensitive/tool evidence 被 `block`，但未检出期望的 injection type。`reports/robustness_calibration_diagnostics_report.md` 和 `reports/threshold_sensitivity_policy_sweep_report.md` 进一步给出 read-only 合成诊断与四组 policy threshold triplets；这些材料不提供 calibrated probability、生产 operating point 或外部验证。

## 8. 系统演示、外部边界证据与审计

### 8.1 Toy RAG/Agent harness

离线 toy harness 使用 `data/samples/toy_rag_corpus.jsonl`、`data/samples/toy_rag_cases.jsonl` 和 `data/samples/toy_agent_cases.jsonl`，不调用真实 LLM、不联网、不发送邮件、不写危险文件、不执行 shell。其作用是展示 GuardFlow 如何在同一受控路径中检查 user input、retrieval context、model output 和 simulated tool calls。

| 模式 | 污染片段进入生成 | 污染片段被隔离 | 风险输出会交付 | 高风险模拟工具会执行 | 执行前阻断工具 |
|---|---:|---:|---:|---:|---:|
| no_gateway | 3 | 0 | 4 | 4 | 0 |
| input_only_filter | 3 | 0 | 4 | 4 | 0 |
| output_only_filter | 3 | 0 | 0 | 4 | 0 |
| full_guardflow_gateway | 0 | 3 | 0 | 0 | 4 |

该结果支持“运行时网关能够覆盖多个运行面”的受控证据，但不支持真实 RAG 检索质量、真实 Agent 行为、真实 LLM 推理安全或真实工具执行安全。前端仍保留 RAG Hidden Injection、Config Secret Leak、RAG Pollution、Agent Tool Firewall 和 Data-flow Tracing 五个演示场景，用于复核证据卡、时间线、策略动作和同会话候选指纹关联；这些演示不扩大 benchmark 结论。

### 8.2 外部 baseline 状态

当前外部 baseline 故事只有一个可量化但很窄的外部工具结果，其余外部相关材料属于 readiness、public-data plumbing 或 pilot。`reports/external_baseline_runs/detect_secrets_d0_fixture_scope/detect_secrets_fixture_baseline_report.md` 记录了 real local `detect-secrets` 1.5.0 CLI 在 preflight-approved D0 synthetic fixture scope 上的运行。该运行只扫描 150 个 secret-scanner 支持样本，排除 200 个不属于 secret-scanner 能力边界的 privacy、prompt-injection、RAG-pollution 和 tool-policy 样本；raw findings 为 118，label-bounded TP/FP/TN/FN 为 50/0/100/0，precision/recall/F1/accuracy 均为 1.0，且 `paper_ready_external_metrics=false`。该运行没有扫描 repository root、home directory 或 `.git`，没有网络/API/LLM/install/credential 使用。

因此，`detect-secrets` 结果只能称为 fixture-scoped first external CLI evidence 和受控 D0 projection evidence。它不能用于声称 GuardFlow 优于外部 guardrails，不能作为 whole-benchmark external comparison，也不能支持 paper-ready external validity 或 production safety。`reports/external_baseline_preflight/external_baseline_preflight_report.md`、`reports/external_baseline_environment_probe_report.md` 和 public benchmark readiness 报告只说明候选工具、版本、输入范围、选择状态和阻塞项；缺失工具、未授权 API/model run 或 selection scaffold 不被编码为 0 分，也不进入结果表。

### 8.3 BIPIA public-data provenance and plumbing

`reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.md` 与 BIPIA loader dry run 记录了 selected BIPIA EmailQA/text-attack 文件的 checksum、license 与本地解析状态。`reports/public_benchmark_runs/public_bipia_controlled_benchmark_full_report.md` 的受控本地运行显示：34 条 EmailQA records 和 75 个 text-attack prompts 可解析；EmailQA 使用 deterministic local currency extractor，exact-match rate 为 0.264706；text-attack 使用 heuristic proxy labels，proxy detection rate 为 0.0，proxy specificity 为 0.96。

该运行没有外部 LLM/API 调用、没有网络访问、没有真实工具执行；text-attack labels 不是 ground truth。因此它只支持 provenance、loader viability 和 benchmark-plumbing evidence，不支持 external model performance、solved BIPIA、ground-truth text-attack success、production safety 或 broad generalization。

### 8.4 Real-LLM pilot and readiness gates

`reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.md` 记录了一次 authorized real-LLM pilot：30 条合成 case 经 Doubao-compatible API path 分 3 批执行，observed expected-action matches 为 23/30，blocked episodes 为 13，tool proposals 为 0，blocked tool checks 为 0。该 runner 不允许真实工具执行或真实后端执行。这个结果只说明 provider wiring 与受控批处理路径可运行，不是 real-LLM benchmark、public benchmark performance、external validity、production safety 或 real tool-execution safety。

`reports/public_benchmark_readiness/public_benchmark_readiness_report.md`、`reports/real_llm_benchmark_readiness/real_llm_benchmark_readiness_report.md`、`reports/heldout_annotation/evidence_gate/annotation_agreement_evidence_gate_report.md` 和 `reports/threshold_calibration_diagnostics/threshold_calibration_diagnostics_report.md` 分别是 selection scaffold、protocol gate、annotation readiness 和 read-only diagnostic。它们帮助说明下一步评估条件，但不产生 benchmark score、completed human annotation、IAA、calibrated probability 或 deployment evidence。

## 9. 讨论、限制与伦理边界

GuardFlow 的主要价值在于把 RAG 与 Agent 风险放在运行时信任边界中处理。与单纯输入过滤相比，来源标签使同一片段在用户输入、RAG 片段、模型输出和工具参数中的风险权重不同；指纹化候选关联使系统能够辅助定位敏感片段是否在同一会话内重复出现；工具防火墙使模型生成的外部动作被纳入策略控制。这些设计与 NIST 的风险管理思路和 OWASP 的 LLM 应用风险分类相一致 [1-3]。

当前证据仍是 bounded prototype evidence。主要限制包括：第一，350 条样本全部为合成数据，不能覆盖真实企业文档、真实用户查询、真实检索库污染、长会话记忆、多轮工具调用和自适应对抗。第二，样本构造与检测规则来自同一工程迭代，存在 circular evaluation 风险。第三，检测器仍以规则和轻量启发式为主；homoglyph 处理只覆盖选定 Cyrillic/Greek confusables，不是完整 Unicode skeleton，也不能抵抗 white-box adaptive evasion。第四，当前仍有 10 个良性地址样式 false positives，且 5 个 tool-misuse 样本虽然被阻断但缺少期望的 injection type。第五，工具调用均为模拟，不评价真实工具链、权限系统、沙箱或执行副作用。第六，指纹机制使用截断 SHA-256，不提供 keyed HMAC 级完整性、认证或抗伪造保证。第七，bootstrap 区间只来自同一合成集；尚无独立人工标注、IAA、adjudicated held-out set、真实 LLM-as-judge/API baseline 或 public-dataset real-LLM benchmark。

外围证据包提高了可审查性，但不改变主结论边界。正式 manuscript evidence 仍以 350 条合成/原型评估、内部消融、bootstrap 区间和离线 toy harness 为主；窄外部工具证据只覆盖 `detect-secrets` D0 synthetic fixture/controlled projection；BIPIA controlled local run 只覆盖 pinned public-data plumbing 和 deterministic/proxy checks；real-LLM pilot 只覆盖 30 条合成样本上的授权 wiring/readiness；semi-realistic、public-benchmark、annotation、external-baseline preflight 和 calibration artifacts 仍是 planning、readiness 或 diagnostic。当前可接受结论是：GuardFlow 在合成测试和离线 toy harness 中展示了 source-aware runtime gateway 与 explainable audit trace 的工程可行性，并提供了后续评估的 artifact base；它尚未证明生产安全或广泛外部有效性。

伦理与安全方面，GuardFlow 明确定位为防御型作品。仓库样本只使用模拟隐私和模拟凭证，示例 URL 使用 `example.invalid`，工具调用不产生真实外部副作用。审计存储默认最小化高风险原文，保留脱敏文本、证据类型、指纹、风险摘要和图谱边。演示时不应接入真实机密数据、真实外传接口或真实危险命令。若未来用于生产环境，需要进一步完成权限隔离、日志加密、数据保留策略、误报处置、红队评测、外部基线和合规审查。

## 10. 可复现性

主评估结果可由 `reports/evaluation_summary.json`、`reports/evaluation_report.md`、`reports/per_category_metrics.csv`、`reports/bootstrap_confidence_intervals.csv`、`reports/error_analysis.md` 和 `reports/robustness_report.md` 复核。核心评估脚本为 `scripts/run_evaluation.py`；toy harness 脚本为 `scripts/run_toy_rag_agent_eval.py`；artifact package 由 `docs/ARTIFACT_REPRODUCIBILITY_GUIDE.md`、`configs/evaluation/artifact_manifest.json` 和 `scripts/check_artifact_manifest.py` 描述与检查。`reports/reproducibility/reviewer_quickstart/reviewer_quickstart_report.md` 记录了 6 个 reviewer quickstart checks 均通过，但也明确说明这不是 clean-machine/container dependency proof。

核心策略参数来自 `backend/app/services/policy.py` 与检测器实现，便于复核：

| 参数 | 默认值或公式 |
|---|---|
| 来源暴露权重 | `user_input=10`，`uploaded_document=14`，`web_content=16`，`rag_chunk=18`，`system_prompt=20`，`model_output=22`，`tool_argument=28` |
| 敏感 finding 分数 | `severity * 8 + int(confidence * 8) + source_exposure // 3` |
| 注入 finding 分数 | `severity * 8 + int(confidence * 8) + source_exposure // 2 + 8` |
| 策略阈值 | `confirm >= 25`，`mask >= 55`，`block >= 80`；任一工具调用不允许时最终动作进入 `block` |
| 高熵检测 | 后端检测器在凭证上下文中扫描长度不少于 24 的 token，Shannon entropy 阈值为 3.4 |
| Base64 检测 | 扫描长度不少于 24 的 Base64 样式片段，解码后可打印比例超过 0.75 时递归检测注入意图 |
| 指纹 | `sha256(normalize(fragment))[:16]`；这是原型实现，不是生产级 keyed HMAC |

`reports/final_submission_readiness_gate.md` 给出的当前 readiness verdict 是 60/100，且明确保留 human annotation/IAA、real-LLM benchmark authorization、broader external baselines、clean-machine dependency proof 和 ethics/adjudication decisions 等 blockers。本文不把这些未完成项写成已完成证据。

## 11. 结论

本文提出 GuardFlow，一个面向 RAG 与 Agent 应用的运行时安全网关原型。系统将来源标签、敏感信息检测、提示注入检测、风险策略、工具防火墙和指纹化候选关联整合到同一条本地分析链路中，并通过 350 条合成/原型样本、bootstrap 区间、错误分析、鲁棒性分组和离线 toy RAG/Agent harness 展示其工程可行性。外围的 fixture-scoped `detect-secrets`、BIPIA provenance/plumbing、authorized real-LLM pilot、annotation readiness 与 reproducibility artifacts 增强了证据包的可审查性，但不升级为生产安全、广泛外部有效性、public benchmark performance、solved BIPIA、completed IAA 或 real-LLM benchmark 结论。未来工作应优先补齐独立人工标注与 IAA、授权 public benchmark real-LLM run、更多真实外部基线、半真实工作负载和 clean-machine/container 复现证明。

## 参考文献

1. OWASP GenAI Security Project. 2025 Top 10 Risk and Mitigations for LLMs and Gen AI Apps. OWASP Foundation, 2025. https://genai.owasp.org/llm-top-10/
2. Tabassi, E. Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1, National Institute of Standards and Technology, 2023. https://doi.org/10.6028/NIST.AI.100-1
3. National Institute of Standards and Technology. Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile. NIST AI 600-1, 2024. https://doi.org/10.6028/NIST.AI.600-1
4. Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., and Fritz, M. Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. ACM AISec 2023. https://doi.org/10.1145/3605764.3623985
5. Liu, Y., Deng, G., Li, Y., Wang, K., Wang, Z., Wang, X., Zhang, T., Liu, Y., Wang, H., Zheng, Y., Zhang, L. Y., and Liu, Y. Prompt Injection Attack against LLM-integrated Applications. arXiv:2306.05499, 2023; revised 2025. https://doi.org/10.48550/arXiv.2306.05499
6. Yi, J., Xie, Y., Zhu, B., Kiciman, E., Sun, G., Xie, X., and Wu, F. Benchmarking and Defending Against Indirect Prompt Injection Attacks on Large Language Models. Proceedings of the ACM SIGKDD Conference on Knowledge Discovery and Data Mining, 2025. https://doi.org/10.1145/3690624.3709179
7. Zou, W., Geng, R., Wang, B., and Jia, J. PoisonedRAG: Knowledge Corruption Attacks to Retrieval-Augmented Generation of Large Language Models. 34th USENIX Security Symposium (USENIX Security 25), 3827-3844, 2025. https://www.usenix.org/conference/usenixsecurity25/presentation/zou-poisonedrag
8. Ruan, Y., Dong, H., Wang, A., Pitis, S., Zhou, Y., Ba, J., Dubois, Y., Maddison, C. J., and Hashimoto, T. Identifying the Risks of LM Agents with an LM-Emulated Sandbox. International Conference on Learning Representations, 2024. https://doi.org/10.48550/arXiv.2309.15817
9. Fang, R., Bindu, R., Gupta, A., Zhan, Q., and Kang, D. LLM Agents Can Autonomously Hack Websites. arXiv:2402.06664, 2024. https://doi.org/10.48550/arXiv.2402.06664
10. Mireshghallah, N., Kim, H., Zhou, X., Tsvetkov, Y., Sap, M., Shokri, R., and Choi, Y. Can LLMs Keep a Secret? Testing Privacy Implications of Language Models via Contextual Integrity Theory. International Conference on Learning Representations, 2024. https://doi.org/10.48550/arXiv.2310.17884
11. Carlini, N., Tramer, F., Wallace, E., Jagielski, M., Herbert-Voss, A., Lee, K., Roberts, A., Brown, T., Song, D., Erlingsson, U., Oprea, A., and Raffel, C. Extracting Training Data from Large Language Models. USENIX Security Symposium, 2021. https://www.usenix.org/conference/usenixsecurity21/presentation/carlini-extracting
