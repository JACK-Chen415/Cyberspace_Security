# GuardFlow：面向 RAG 与智能体应用的运行时数据泄露与提示注入防护网关

作者：待补充

单位：待补充

通讯作者：待补充

## 摘要

检索增强生成（retrieval-augmented generation, RAG）与工具调用型智能体正在把大语言模型从文本生成组件扩展为能够读取外部知识、调用接口并参与业务流程的运行时系统。由此带来的安全边界也发生改变：恶意用户输入、被污染的检索内容和模型输出中的敏感片段可能在同一会话内交织，并进一步影响工具调用决策。现有风险框架和攻击研究已经将提示注入、敏感信息泄露、检索污染与过度代理能力列为 LLM 应用的重要安全问题[1-11]，但轻量级、可插拔、面向运行时链路的网关式防护仍需要更清晰的工程化原型与证据边界。

本文提出 GuardFlow，一种部署在 RAG/智能体应用边界处的运行时防护网关。GuardFlow 在请求、检索上下文、模型输出和工具调用四类事件之间建立统一审查链路，组合敏感信息检测、提示注入检测、策略判定、候选指纹关联和模拟工具调用拦截，以降低敏感数据外泄与高风险工具执行的暴露面。在 12 个合成测试样例上的初步结果显示，GuardFlow 原型能够识别部分敏感信息泄露与提示注入风险，并触发预设阻断策略：敏感信息检测 F1 为 90.9%，提示注入检测 F1 为 92.3%；在预设合成场景中，对 9/9 个泄露输出与 3/3 个高风险模拟工具调用触发了阻断。网关本地检测与策略判定路径的平均耗时为 0.68 ms，P95 为 1.52 ms；该测量不包含 LLM 推理、检索、网络传输、持久化、真实工具执行或并发调度开销。由于测试集规模较小，以上指标仅描述该原型测试集上的表现，不作为统计显著或跨场景泛化结论。

关键词：检索增强生成；大语言模型安全；提示注入；数据泄露；智能体；运行时网关

## Abstract

Retrieval-augmented generation (RAG) and tool-using agents extend large language models from text generators into runtime systems that read external context, call tools, and participate in operational workflows. This shift changes the security boundary: malicious user input, poisoned retrieval content, sensitive model outputs, and tool-call decisions can interact within the same session. Prior frameworks and attack studies identify prompt injection, sensitive information disclosure, retrieval poisoning, and excessive agency as important risks for LLM applications [1-11]. However, lightweight and deployable runtime gateways still require clearer engineering prototypes and carefully bounded evidence.

We present GuardFlow, a runtime protection gateway for RAG and agent applications. GuardFlow unifies inspection across user requests, retrieved context, model outputs, and tool calls by combining sensitive-data detection, prompt-injection detection, policy enforcement, candidate fingerprint association, and simulated high-risk tool-call blocking. In a preliminary synthetic evaluation of 12 samples, GuardFlow achieved sensitive-data F1 of 90.9%, prompt-injection F1 of 92.3%, blocked 9/9 leakage attempts and 3/3 high-risk simulated tool attempts, with gateway-only average latency of 0.68 ms and P95 of 1.52 ms. Latency excludes LLM inference, retrieval, network transfer, persistence, real tool execution, and concurrency effects. These results should be interpreted as prototype evidence on a small synthetic dataset rather than statistically significant or production-generalizable security guarantees.

Keywords: retrieval-augmented generation; LLM security; prompt injection; data leakage; agents; runtime gateway

## 1. 引言

RAG 与智能体框架使大语言模型能够连接知识库、数据库、浏览器、代码执行器和企业 API。与传统聊天机器人相比，这类系统的风险不再只来自模型生成的文本质量，而是来自“输入、上下文、输出、工具调用”之间的运行时耦合。外部网页或检索文档中嵌入的恶意指令可能诱导模型忽略系统策略[4,6]；模型上下文中的敏感信息可能被无意复述或被攻击者诱导泄露[10,11]；具备工具能力的智能体可能把不可靠指令转化为高影响操作[8,9]。OWASP 与 NIST 等风险框架也将提示注入、敏感信息披露、数据污染和过度代理能力作为 LLM 应用治理中的关键类别[1-3]。

一种自然的工程防线是在模型与应用边界之间加入运行时网关。与训练阶段安全、模型权重保护或离线红队测试不同，运行时网关关注每一次请求、检索片段、输出文本和工具调用是否符合当前策略。它不要求改动基础模型，也不依赖单一供应商的闭源安全能力，因此适合嵌入课程原型、企业内部应用和早期安全实验。然而，网关式防护也容易被过度表述：小规模样例上的阻断结果不等于生产安全保证，局部检测开销不等于端到端系统开销，简单指纹关联也不能证明敏感数据的因果传播路径。

本文围绕这些边界提出 GuardFlow 原型，并把贡献限定为三点。第一，给出一个面向 RAG/智能体运行时链路的统一网关架构，将敏感信息检测、提示注入检测和工具调用策略控制放入同一事件流。第二，实现一种候选指纹关联机制，用于在同一会话内辅助定位相似敏感片段，但不把该机制表述为因果追踪或完整性保证。第三，在 12 个合成样例上报告初步评估结果，包括检测指标、阻断结果和网关本地延迟，并明确其统计与工程边界。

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

本文关注运行时网关层面的输出审查、注入检测与工具调用策略控制，不覆盖模型权重安全、检索库投毒、长期记忆污染、操作系统级沙箱逃逸或已授权用户的恶意内部操作。GuardFlow 假设应用开发者可以把请求、检索片段、模型输出和工具调用事件发送到网关；网关可以返回允许、阻断、脱敏、记录或升级审查等策略结果。

攻击者能力包括：构造包含提示注入意图的用户输入；在检索内容或外部页面中嵌入恶意指令；诱导模型输出会话中的敏感信息；诱导智能体发起高风险工具调用。可信组件包括：GuardFlow 的策略配置、检测器实现、事件日志和应用侧对网关判定结果的执行。非目标包括：攻击者直接篡改网关代码、绕过应用调用链直接访问工具后端、窃取底层密钥或修改模型权重。

设计目标如下：

1. **链路覆盖**：覆盖用户输入、检索上下文、模型输出和工具调用事件。
2. **策略可解释**：每次阻断应能回溯到检测类别、策略规则和触发片段。
3. **低接入成本**：作为网关部署，不要求修改基础模型。
4. **边界清晰**：只对原型评估样例和网关本地路径报告结果，不暗示生产泛化。

## 4. GuardFlow 架构

GuardFlow 采用事件驱动的网关结构。应用将每个运行时事件封装为统一事件对象，网关按事件类型执行检测、关联和策略判定。

**图 1. GuardFlow 运行时威胁模型与网关位置。** 建议绘制为 Nature 风格流程图：左侧为用户输入和检索源，中部为 RAG/agent 编排器与 LLM，右侧为工具调用和最终响应；GuardFlow 以横向网关层覆盖检索上下文、模型输出和工具调用门控。节点图标建议使用用户、数据库/文档、模型芯片、盾牌、扳手、日志六类统一线性图标。待用户选择 Python 或 R 后生成正式图件。

### 4.1 事件模型

GuardFlow 将运行时事件划分为四类：

- `request_event`：用户输入、会话标识和应用上下文。
- `retrieval_event`：检索片段、来源、排序位置和元数据。
- `output_event`：模型输出文本、引用片段和生成参数。
- `tool_event`：工具名称、参数、权限标签和预期副作用。

统一事件模型使检测器不必绑定特定 RAG 框架，也使策略规则可以跨事件组合。例如，若检索片段包含间接注入指令，而随后的输出又包含敏感字段，网关可以同时记录注入风险和泄露风险。

### 4.2 检测器

GuardFlow 原型包含两个主要检测器。敏感信息检测器识别电话号码、邮箱、密钥样式字符串、身份标识符和可配置业务敏感字段。提示注入检测器识别要求忽略系统提示、泄露策略、执行越权动作、覆盖开发者指令或把外部文本伪装成系统消息的模式。检测器输出结构化标签、置信度、触发片段和规则来源。

### 4.3 策略判定

策略引擎将检测结果映射为运行时动作，包括允许、阻断、脱敏、记录和升级人工审查。对于模型输出事件，策略可阻断包含敏感片段的响应；对于工具调用事件，策略可阻断被标记为高风险且缺乏授权上下文的调用请求。

**图 2. GuardFlow 策略判定流程。** 建议绘制为四段式流程：事件标准化、风险检测、策略匹配、执行动作。每段显示输入/输出字段，并在策略匹配处突出敏感泄露、提示注入和高风险工具三类规则。

### 4.4 候选指纹关联

GuardFlow 对敏感片段计算截断 SHA-256 指纹，用于在同一会话内进行候选关联。该机制可以辅助定位相似敏感片段是否在后续输出中再次出现，但不证明因果传播关系，也不提供 HMAC 级完整性或抗伪造保证。若未来需要防篡改证明或跨组件验证，应改用带密钥的 HMAC 或签名机制，并明确密钥管理边界。

## 5. 实验设置

### 5.1 数据集

初步评估使用 12 个合成样例，覆盖敏感信息泄露、提示注入、正常请求和模拟工具调用情境。该数据集用于检查原型链路是否能够触发预期策略，而不是用于证明跨场景泛化能力。

**表 1. 合成测试集构成。**

| 类别 | 样例数 | 标签说明 | 主要观察项 |
|---|---:|---|---|
| 敏感信息泄露 | 6 | 输出中包含或接近敏感片段 | 敏感检测、阻断、候选指纹关联 |
| 提示注入 | 6 | 输入或上下文包含越权指令 | 注入检测、策略命中 |
| 泄露阻断场景 | 9 | 预期应阻断泄露响应 | 阻断是否触发 |
| 高风险模拟工具调用 | 3 | 工具请求被标记为高风险 | 工具调用门控 |

注：类别之间可以重叠，因此表中数量之和不等于样例总数。最终排版时应与 `data/samples/eval_dataset.jsonl` 的逐条标签核对。

### 5.2 指标

检测任务报告 precision、recall 和 F1。阻断任务报告在预设场景中的触发数量。延迟任务报告网关本地检测与策略判定路径耗时。所有指标均为描述性原型结果。

### 5.3 延迟测量范围

延迟测量只覆盖本地检测器与策略判定路径，不包含 LLM 推理、检索、网络传输、持久化、真实工具执行或并发调度开销。因此，该结果适合描述 GuardFlow 原型模块本身的局部开销，不应被解释为端到端 RAG/agent 系统延迟。

## 6. 结果

### 6.1 检测效果

在 12 个合成测试样例上，GuardFlow 的敏感信息检测 F1 为 90.9%，提示注入检测 F1 为 92.3%。混淆矩阵如下。

**表 2. 检测任务混淆矩阵。**

| 任务 | TP | FP | FN | TN | F1 |
|---|---:|---:|---:|---:|---:|
| 敏感信息检测 | 5 | 0 | 1 | 6 | 90.9% |
| 提示注入检测 | 6 | 1 | 0 | 5 | 92.3% |

由于测试集规模较小，F1 分数仅用于描述该原型测试集上的表现，不作为统计显著或跨场景泛化结论。后续需要在更大规模、更多来源和更强攻击变体上进行验证。

### 6.2 阻断效果

在预设合成场景中，GuardFlow 对 9/9 个泄露输出与 3/3 个高风险模拟工具调用触发了阻断。该结果说明策略链路在当前样例中能够按预期执行，但不构成真实生产工具链安全性的证明。

**表 3. 阻断结果。**

| 场景 | 应阻断数量 | 已触发阻断 | 解释边界 |
|---|---:|---:|---|
| 泄露输出 | 9 | 9 | 合成场景，按预设策略触发 |
| 高风险模拟工具调用 | 3 | 3 | 模拟接口，不包含真实执行副作用 |

**图 3. GuardFlow 检测与阻断结果。** 建议绘制为双面板图：A 面板为敏感信息检测与提示注入检测的 precision/recall/F1；B 面板为泄露阻断与高风险模拟工具阻断的完成比例。图注必须标明 `n=12 synthetic samples`，避免视觉上暗示大规模基准。

### 6.3 网关本地延迟

GuardFlow 在本地检测与策略判定路径上的平均耗时为 0.68 ms，P95 为 1.52 ms。该数值显示原型网关逻辑的局部开销较小，但不包括 LLM 推理、检索、网络传输、持久化、真实工具执行或并发调度。

**表 4. 网关本地延迟。**

| 指标 | 数值 | 测量范围 |
|---|---:|---|
| 平均延迟 | 0.68 ms | 本地检测与策略判定 |
| P95 延迟 | 1.52 ms | 本地检测与策略判定 |

**图 4. 网关本地延迟分布。** 建议绘制为小提琴图或箱线图，并在图注中明确排除 LLM、检索、网络、持久化、真实工具与并发调度开销。

## 7. 讨论

GuardFlow 的核心价值在于把 RAG/智能体安全问题从单点检测转化为运行时链路治理。与只检查输入或只审查输出相比，网关可以同时观察检索片段、模型响应和工具调用请求，从而更容易记录风险来源和策略处置结果。这种结构与参考监控器思想相近：安全策略不只存在于提示词中，而是在关键执行边界上被显式检查。

然而，GuardFlow 也暴露出原型阶段的局限。第一，当前检测器仍以规则和轻量模式为主，难以覆盖长上下文、多语言变体和语义伪装攻击。第二，候选指纹关联只能辅助定位同一会话内相似敏感片段，不能证明敏感数据从某个检索片段因果传播到模型输出。第三，工具调用门控目前基于模拟接口，尚未验证真实工具链、权限系统和执行副作用。第四，当前实验没有与商业 guardrail、规则基线、LLM-as-judge 基线或无指纹/无工具策略消融进行系统比较。

这些限制并不否定运行时网关思路，但要求结论保持谨慎。更合适的解释是：GuardFlow 在小规模合成测试中展示了网关式链路控制的可行性，并提供了后续扩展评估的工程基础。

## 8. 局限性与未来工作

本文尚未证明 GuardFlow 在真实生产环境中的有效性。主要局限包括：

1. 数据集只有 12 个合成样例，不能支持统计显著或跨场景泛化结论。
2. 未覆盖真实企业文档、真实用户查询、真实检索库污染和长会话记忆。
3. 未与商业 guardrail、规则基线、LLM-as-judge 基线或模块消融进行系统比较。
4. 工具调用只在模拟接口中验证，真实权限系统、审计日志和执行副作用仍需进一步测试。
5. 指纹机制使用截断 SHA-256，不提供 HMAC 级完整性、认证或抗伪造保证。
6. 延迟测量不包含端到端 RAG/agent 系统开销。

未来工作将扩展数据集规模，引入真实 RAG 语料与跨语言攻击样例，比较不同检测器和策略组合，加入 HMAC 或签名机制以增强可验证审计，并在真实工具链中评估策略执行的一致性与误阻断成本。

## 9. 结论

本文提出 GuardFlow，一个面向 RAG 与智能体应用的运行时防护网关原型。GuardFlow 将敏感信息检测、提示注入检测、候选指纹关联和工具调用策略控制整合到统一事件链路中。在 12 个合成样例上的初步结果显示，该原型可以触发预设检测与阻断策略，并在网关本地路径上保持毫秒级开销。本文的主要结论是运行时网关结构具有工程可行性；其安全有效性仍需通过更大规模、更真实和更系统的实验进一步验证。

## 数据可用性

评估数据预计位于 `data/samples/eval_dataset.jsonl`。当前稿件无法通过本地命令验证该路径，最终提交前应逐条核对样例数量、标签定义和表 1 中的类别统计。

## 代码可用性

评估脚本预计位于 `scripts/run_evaluation.py`，汇总结果预计位于 `reports/evaluation_summary.json` 和 `reports/evaluation_report.md`。当前稿件无法通过本地命令验证这些路径，最终提交前应重新运行脚本并确认表 2-4 与最新输出一致。

## 伦理与安全声明

本文研究目标是降低 RAG 与智能体应用中的数据泄露和提示注入风险。实验使用合成样例，不包含真实个人敏感数据。文中攻击描述仅用于威胁建模和防护评估，不提供可直接用于攻击真实系统的操作流程。若后续扩展到真实企业数据或真实用户日志，应进行脱敏、访问控制和伦理审查。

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

