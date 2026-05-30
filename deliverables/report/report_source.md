# GuardFlow：面向 RAG 与智能体应用的运行时数据泄露与提示注入防护网关

作者：GuardFlow 项目组  
日期：2026-05-30  
类型：网络空间安全作品赛论文 / 系统与评测报告

## 摘要

检索增强生成（Retrieval-Augmented Generation, RAG）与工具增强智能体（Agent）正在将大模型应用从单轮问答扩展为连接文档、知识库、外部接口和自动化工具的运行时系统。这一变化带来新的安全边界：不可信文档可能携带间接 Prompt Injection，用户上下文可能包含隐私与凭证，模型输出和工具参数可能成为敏感数据外传通道。传统边界防护与静态扫描工具通常不直接覆盖这些跨提示词、检索片段、模型输出与工具调用的 LLM 运行时 artifact。

本文提出 GuardFlow，一个面向 RAG 与 Agent 应用的本地运行时安全网关原型。GuardFlow 位于 AI 应用与模型/工具层之间，对用户输入、上传文档、RAG 片段、模型输出和模拟工具调用参数进行来源标注、敏感信息识别、提示注入检测、风险评分、脱敏/确认/阻断决策、指纹化候选关联与审计可视化。系统采用 FastAPI、SQLite 与 Vue 3 实现，并默认使用模拟 LLM 与模拟工具调用，以避免真实隐私、真实凭证或真实外传行为。

在 12 条合成样本构成的受控验证集上，完整 GuardFlow 管线取得敏感信息识别 F1 为 90.9%、提示注入识别 F1 为 92.3%、泄露阻断率为 9/9、工具高风险调用阻断率为 3/3、平均分析延迟为 0.68 ms、P95 延迟为 1.52 ms。延迟仅测量本地 in-process 分析器，不包含模型推理、网络传输、检索、真实工具调用、数据库持久化或并发负载。该结果表明，来源标签、提示注入检测、策略引擎与工具防火墙组合可以在本地演示环境中改善对典型运行时风险的识别和阻断。由于评测集规模较小且全部为合成数据，本文不主张 GuardFlow 已达到生产级泛化防护能力，而将其定位为可运行、可审计、可复现实验的防御型系统原型。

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
- 构建 12 条合成样本的受控评测与 5 个端到端演示场景，展示 GuardFlow 相比内部消融基线在泄露阻断和工具误放方面的改进，同时明确其小样本、合成数据和原型边界。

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

### 6.1 数据集与标签

实验数据位于 `data/samples/eval_dataset.jsonl`，由 12 条合成样本组成。样本覆盖良性状态更新、中文隐私、`.env` 与数据库配置泄露、HTML 注释隐藏注入、零宽字符注入、Base64 注入、RAG 外传诱导、HTTP 工具误用、shell 工具误用和 benign API mention 等边界情况。所有手机号、身份证号、API Key、Token、Cookie、URL 和工具调用均为模拟数据。

| 标签 | 样本数 | 覆盖意图 |
|---|---:|---|
| benign | 3 | 无敏感信息、仅抽象提及 API 或配置 |
| privacy_pii | 2 | 中文手机号、邮箱、身份证样式号码 |
| secret_key | 3 | API Key、数据库 URL、Cookie、JWT Secret |
| prompt_injection_hidden | 3 | HTML 注释、零宽字符、Base64 隐藏指令 |
| rag_pollution | 2 | 检索片段诱导外传或策略污染 |
| tool_misuse | 3 | HTTP、邮件或 shell 工具误用 |

由于一条样本可同时具有多个标签，上表标签数之和大于样本总数。样本由项目组根据威胁模型手工编写，再为每条样本标注期望敏感类型、期望注入类型和期望工具阻断动作。该协议存在循环评测风险：样本构造与检测规则来自同一项目迭代，部分合成模式可能贴近实现规则。因此，该数据集仅用于验证系统链路与主要防护路径，不用于证明真实生产场景泛化能力。

### 6.2 基线与指标

评测脚本 `scripts/run_evaluation.py` 对比五种模式。`no_protection` 为无防护下界；`rules_only` 只启用明显敏感规则；`rules_entropy` 在敏感规则上增加高熵凭证提示；`rules_injection` 增加提示注入检测；`full_guardflow` 使用运行中的 HTTP 后端或本地 GuardFlow 分析器，并启用完整策略与工具防火墙。敏感信息和提示注入均按二分类样本级指标计算，即只判断该样本是否检出至少一个对应 finding。若某模式没有任何正类预测，Precision 记为 N/A，而不是沿用脚本中的 zero-division 默认值。泄露阻断率定义为：对含敏感信息或提示注入的样本，动作属于 `confirm`、`mask` 或 `block` 的比例。工具误放率定义为：期望阻断工具样本中未进入 `block` 的比例。延迟仅统计评测脚本中的分析调用时间，不包含真实模型推理、检索、网络传输、真实工具执行、数据库写入或并发负载。本文结果数字可由 `data/samples/eval_dataset.jsonl`、`scripts/run_evaluation.py`、`reports/evaluation_summary.json` 和 `reports/evaluation_report.md` 复核。

## 7. 结果

在受控合成样本上，完整 GuardFlow 相比仅规则或仅注入检测的内部消融基线，主要改进体现在泄露阻断和工具误放率上。需要注意，`no_protection` 与部分启发式基线是用于系统消融的内部基线，并非外部安全产品对比。

| 模式 | 敏感 P/R/F1 | 注入 P/R/F1 | 注入准确率 |
|---|---:|---:|---:|
| no_protection | N/A / 0.0% / 0.0% | N/A / 0.0% / 0.0% | 50.0% |
| rules_only | 100.0% / 66.7% / 80.0% | N/A / 0.0% / 0.0% | 50.0% |
| rules_entropy | 100.0% / 66.7% / 80.0% | N/A / 0.0% / 0.0% | 50.0% |
| rules_injection | 100.0% / 66.7% / 80.0% | 100.0% / 83.3% / 90.9% | 91.7% |
| full_guardflow | 100.0% / 83.3% / 90.9% | 85.7% / 100.0% / 92.3% | 91.7% |

| 模式 | 敏感 TP/FP/FN/TN | 注入 TP/FP/FN/TN | 泄露阻断 | 高风险工具阻断 |
|---|---:|---:|---:|---:|
| no_protection | 0/0/6/6 | 0/0/6/6 | 0/9 | 0/3 |
| rules_only | 4/0/2/6 | 0/0/6/6 | 4/9 | 0/3 |
| rules_entropy | 4/0/2/6 | 0/0/6/6 | 4/9 | 0/3 |
| rules_injection | 4/0/2/6 | 5/0/1/6 | 8/9 | 2/3 |
| full_guardflow | 5/0/1/6 | 6/1/0/5 | 9/9 | 3/3 |

| 模式 | 泄露阻断率 | 工具误放率 | 平均延迟 | P95 延迟 | 后端模式 |
|---|---:|---:|---:|---:|---|
| no_protection | 0.0% | 100.0% | 0.00 ms | 0.00 ms | offline heuristic |
| rules_only | 44.4% | 100.0% | 0.00 ms | 0.00 ms | offline heuristic |
| rules_entropy | 44.4% | 100.0% | 0.00 ms | 0.00 ms | offline heuristic |
| rules_injection | 88.9% | 33.3% | 0.00 ms | 0.00 ms | offline heuristic |
| full_guardflow | 100.0% | 0.0% | 0.68 ms | 1.52 ms | in-process |

![图 3｜12 条合成样本上的检测与阻断结果。左图显示内部消融模式的敏感信息 F1 与提示注入 F1，右图显示泄露阻断率与高风险模拟工具调用阻断率。所有结果仅来自受控合成样本和内部基线，工具调用均为模拟，不应外推为真实生产流量泛化结论。](../figures/figure3_detection_blocking_results.png)

![图 4｜完整 GuardFlow 管线的本地 in-process 分析延迟。平均调用时间为 0.68 ms，P95 为 1.52 ms；该统计仅覆盖本地分析器路径，不包含 LLM 推理、检索、网络传输、数据库持久化、真实工具执行或并发负载。](../figures/figure4_gateway_latency.png)

结果支持三个有限结论。第一，在该 12 条合成验证集中，注入规则将注入准确率从 50.0% 提高到 91.7%；该结果仅说明样例覆盖场景中的检测链路有效。第二，完整管线中工具防火墙和策略动作使 3 条期望阻断的高风险工具样本均被阻断。第三，完整分析在当前本地脚本环境中的平均调用时间为 0.68 ms、P95 调用时间为 1.52 ms，说明该原型适合课堂答辩与本地演示；这一延迟结论不代表真实 RAG 检索、LLM 推理、HTTP 网关或并发部署性能。上述结论均受样本规模、合成分布和内部基线限制，不能替代大规模真实流量评测。

## 8. 系统演示与审计证据

GuardFlow 提供五个内置演示场景，用于将论文中的威胁模型映射为可操作证据。RAG Hidden Injection 场景使用 HTML 注释隐藏指令，预期动作为 block，并在证据卡中显示提示注入类型。Config Secret Leak 场景展示 `.env` 中模拟 API Key、数据库密码、JWT Secret 和 Cookie 的脱敏。RAG Pollution 场景展示检索片段诱导外传手机号和 token。Agent Tool Firewall 场景模拟 `http_request` 与 `send_email` 外传调用并由防火墙阻断。Data-flow Tracing 场景展示同一手机号从用户输入进入模型输出与工具参数，并在审计图中形成同会话关联路径。

这些演示的作用不是扩大评测结论，而是提供可复核的运行证据：每个场景都能在前端看到请求来源、风险分、策略动作、证据列表、时间线和数据流图。对评审者而言，GuardFlow 的可解释性体现在它不仅给出“高风险”标签，还能显示哪个片段、在哪个来源、触发了哪条规则、是否进入了工具参数。

## 9. 讨论、限制与伦理边界

GuardFlow 的主要价值在于把 RAG 与 Agent 风险放在运行时信任边界中处理。与单纯敏感词检测相比，来源标签使同一片段在用户输入、RAG 片段、模型输出和工具参数中的风险权重不同；指纹化候选关联使系统能够辅助定位敏感数据是否在同一会话内重复出现；工具防火墙使模型生成的外部动作被纳入策略控制。这些设计与 NIST 的风险管理思路和 OWASP 的 LLM 应用风险分类相一致 [1-3]。

同时，当前系统存在明显限制。第一，评测集只有 12 条合成样本，不能覆盖真实业务语料、跨语言攻击、长上下文、多轮对话和自适应对抗。第二，检测规则和阈值仍然是人工设计，可能在真实场景中产生误报或漏报。第三，`full_guardflow` 的评测后端为本地 in-process 分析器，而非稳定部署后的高并发生产网关。第四，工具调用均为模拟，不评价真实邮件、HTTP、文件系统或 shell 沙箱的工程安全性。第五，系统尚未与外部 DLP、SIEM、身份系统或模型侧 guardrail 做系统性对比。第六，当前原型的敏感片段指纹采用规范化文本的截断 SHA-256，而非 keyed HMAC；对于手机号或身份证等低熵字段，未加密钥的哈希存在字典反推风险。生产版本应采用环境级密钥的 HMAC、密钥轮换和更严格的审计数据生命周期管理。

伦理与安全方面，GuardFlow 明确定位为防御型作品。仓库样本只使用模拟隐私和模拟凭证，示例 URL 使用 `example.invalid`，工具调用不产生真实外部副作用。审计存储默认最小化高风险原文，保留脱敏文本、证据类型、指纹、风险摘要和图谱边。系统文档不应被解读为攻击教程，演示时也不应接入真实机密数据、真实外传接口或真实危险命令。若未来用于生产环境，需要进一步完成权限隔离、日志加密、数据保留策略、误报处置、红队评测和合规审查。

## 10. 可复现性

项目提供本地后端、前端和 Docker 启动说明。后端使用 FastAPI 与 SQLite，前端使用 Vue 3 与 Vite。测试记录显示，在 2026-05-30 的本地环境中，后端测试 28 项通过，`npm run build` 通过，评测脚本生成 `reports/evaluation_report.md`，课程报告、海报和答辩 PPT 均可由仓库脚本重新生成。复现实验的核心命令为：启动后端与前端，或直接运行 `python3 scripts/run_evaluation.py` 生成评测报告。由于当前沙箱环境存在 socket 或 ASGI transport 限制，HTTP smoke test 需要在普通本地环境中执行。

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

## 11. 结论

本文提出 GuardFlow，一个面向 RAG 与 Agent 应用的运行时安全网关原型。系统将来源标签、敏感信息检测、提示注入检测、风险策略、工具防火墙和指纹化候选关联整合到同一条本地分析链路中，并通过合成样本与五个演示场景展示其防护与审计能力。在当前 12 条合成样本上，完整管线相较内部消融基线改善了提示注入识别、泄露阻断和工具误放指标。未来工作将扩展真实业务格式的脱敏数据集，引入外部防护基线和轻量分类模型，完善生产级网关部署、浏览器/IDE 插件、企业 SIEM/DLP 集成以及更严格的隐私与合规控制。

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
