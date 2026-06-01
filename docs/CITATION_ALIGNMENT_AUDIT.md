# GuardFlow 引文对齐审计（历史课程稿）

> Historical note (2026-06-01): this audit reflects the earlier 2026-05-30 small-sample course manuscript and its 12-sample synthetic evaluation. It is not the current metric/source-alignment audit. Current alignment for the 350-row synthetic benchmark, offline toy RAG/Agent harness, and dry-run semi-realistic scaffold is maintained in `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` and `reports/final_claims_consistency_audit.md`.

审计对象：`deliverables/report/report_source.md`  
审计角色：引文对齐审计子 agent  
审计日期：2026-05-30  

## 审计边界

- 本审计按 2026-05-30 课程稿主要段落和关键声明检查“声明是否由当时引用支撑”，重点覆盖 OWASP/NIST 背景、间接提示注入、RAG poisoning、Agent 工具风险、隐私泄露/secret extraction、以及历史 GuardFlow 12-sample synthetic evaluation 边界。
- 支撑强度采用：强 / 中 / 弱 / 需补强。
- 本轮未修改主稿；只给出下一轮修订建议。
- 外部文献按摘要、题名、官方页面和主稿引用语义做对齐判断；GuardFlow 自身实验结论按项目内部数据与主稿限定语判断。
- 当前 350-row synthetic benchmark、分组指标、错误分析和 toy RAG/Agent harness 的数字对齐不在本文件维护；请使用 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`。

## 总览

| 检查项 | 状态 | 说明 |
|---|---|---|
| 参考文献是否均被正文引用 | 通过 | [1]-[11] 均在正文出现；无明显孤儿参考文献。 |
| 正文引用是否均有参考文献条目 | 通过 | 正文使用 [1]、[2,3]、[4,5]、[7]、[8,9]、[10]、[11]、[1-3]，均可映射到参考文献。 |
| 外部风险背景引用 | 基本通过 | OWASP/NIST、prompt injection、RAG poisoning、Agent 风险、隐私泄露均有对应来源。 |
| GuardFlow 自身实验结论 | 历史可用但需边界保护 | 2026-05-30 课程稿写明 12 条合成样本、本地 in-process、内部消融基线；该行不描述当前 350-row research-package 指标。 |
| 潜在过度声明 | 可控 | “毫秒级”“改善”“相一致”等表述可保留，但必须绑定本地小样本边界；“候选关联路径”措辞已较安全。 |

## 分段声明审计

| 位置 | 声明摘要 | 当前引用 | 支撑强度 | 风险说明 | 建议动作 |
|---|---|---:|---|---|---|
| 摘要 | RAG 与工具增强 Agent 扩展 LLM 应用运行时边界，带来间接注入、隐私凭证、输出和工具参数外传风险。 | 无 | 中 | 摘要通常可不逐句引用，但该背景性声明在正文已有 [1]-[11] 支撑。 | 可保留；若目标期刊要求摘要可含引用，可加 [1,4,7,8,10]。 |
| 摘要 | 历史课程稿称 GuardFlow 在 12 条合成样本上达到敏感 F1 90.9%、注入 F1 92.3%、泄露阻断 9/9、工具阻断 3/3、平均 0.68 ms。 | 无 | 历史内部数据 | 该声明只属于 2026-05-30 小样本课程稿，不能作为当前研究包指标；当前数字见 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`。 | 若继续使用旧课程稿，摘要必须保留“12 条合成样本”和“本地 in-process”限定；当前投稿稿应改用 350-row 指标。 |
| 引言 | OWASP 将 Prompt Injection、Sensitive Information Disclosure、Excessive Agency、向量/嵌入相关风险列入 LLM Top 10。 | [1] | 强 | 与 OWASP LLM Top 10 风险清单语义匹配；但“向量/嵌入相关风险”的具体名称需保持与 v2025 条目一致。 | 下一轮核对 [1] 的 v2025 条目中文译名，避免把旧版/新版条目混写。 |
| 引言 | NIST AI RMF 和 GenAI Profile 强调治理、映射、度量、管理、风险控制和审计机制。 | [2,3] | 强 | NIST AI RMF 的 Govern/Map/Measure/Manage 支撑充分；GenAI Profile 支撑生成式 AI 特定风险。 | 可保留；建议在相关工作中保留框架名称英文，降低译名歧义。 |
| 引言 | 网页、邮件或文档中的间接指令可能影响 LLM 集成应用。 | [4,5] | 强 | Greshake 等直接覆盖 indirect prompt injection；Liu 等覆盖 LLM-integrated applications 的 prompt injection。 | 可保留。 |
| 引言 | RAG 知识库可能被污染以操控回答。 | [7] | 强 | PoisonedRAG 直接讨论向知识库注入恶意文本诱导目标答案。 | 可保留；如强调“检索污染”可补 1 篇 RAG security survey 或 benchmark。 |
| 引言 | 工具增强 Agent 可能引发越权操作、隐私泄露或网络安全后果。 | [8,9] | 强 | [8] 直接覆盖工具 Agent 的隐私/财务等风险；[9] 覆盖具备工具和上下文能力的 Agent 网络安全能力。 | 可保留；注意 [9] 是 offensive capability 证据，不宜扩展成所有 Agent 均会攻击。 |
| 相关工作 2.1 | 大模型应用风险治理从内容安全扩展到生命周期、数据流、权限边界与审计责任。 | [1-3] | 中 | [1]-[3] 支撑风险治理维度，但“权限边界”更偏本文归纳，不是三份文件的逐字主张。 | 可保留为综合判断；若投高水平论文，补 agent access control / LLM system security 综述。 |
| 相关工作 2.1 | GuardFlow 借鉴 OWASP/NIST，将目标从单条输入过滤扩展为运行时风险评分、策略控制、审计留痕和访问事件管理。 | [1-3] | 中 | [1]-[3] 支撑治理和风险类别，不能直接支撑 GuardFlow 设计有效性。 | 句式保持“借鉴/对齐”，不要改成“证明/验证”。 |
| 相关工作 2.2 | 模型难以稳定区分系统指令和外部上下文。 | [4-6] | 中 | [4]-[6] 可支撑间接注入与指令混淆，但该句是机制性概括。 | 可保留；若需强支撑，可补引用 BIPIA 具体实验结论或安全综述。 |
| 相关工作 2.2 | Greshake 等显示现实 LLM 集成应用可被网页、邮件、文档中的恶意指令影响。 | [4] | 强 | 与文献题名和研究对象高度一致。 | 可保留。 |
| 相关工作 2.2 | Liu 等讨论提示注入攻击面，包括系统提示泄露和越权行为。 | [5] | 强 | 与该论文摘要中的 application prompt theft、attack outcomes 对齐。 | 可保留；参考文献作者列表需与最新版 arXiv 元数据一致。 |
| 相关工作 2.2 | Yi 等提出 BIPIA 基准，强调外部内容中的间接指令混淆。 | [6] | 中 | 方向匹配，但主稿未说明该文的具体任务、数据集或防御设置。 | 可保留；下一轮核对 KDD 2025 DOI、题名、作者和会议页，避免元数据错误。 |
| 相关工作 2.2 | PoisonedRAG 表明知识库被插入攻击文本后，答案可能被系统性误导。 | [7] | 强 | 与 PoisonedRAG 摘要直接一致。 | 可保留；若写“系统性误导”建议保留“可能/在实验中”。 |
| 相关工作 2.2 | GuardFlow 的 HTML 注释扫描、Base64 解码、零宽字符检测和 RAG 污染标记针对外部内容跨越信任边界。 | [4-7] | 中 | 外部文献支撑问题类型，不支撑这些具体检测规则优越性。 | 可保留为设计动机；若强调有效性，引用本项目评测结果。 |
| 相关工作 2.3 | Ruan 等使用 LM-emulated sandbox 识别 LM Agent 风险，涉及隐私泄露、错误操作和高影响失败。 | [8] | 强 | 与 ToolEmu 摘要对齐。 | 可保留。 |
| 相关工作 2.3 | Fang 等展示具备浏览和操作能力的 LLM Agent 可能自主执行网络安全相关任务。 | [9] | 强 | 与该论文题名和摘要对齐。 | 可保留；避免写成“所有 Agent 都能自主攻击”。 |
| 相关工作 2.3 | Mireshghallah 等从情境完整性理论测试 LLM 保密能力，多源上下文下信息流边界需明确控制。 | [10] | 强 | 与 ConfAIde/Contextual Integrity 研究目标一致。 | 可保留。 |
| 相关工作 2.3 | 模型可能泄露训练中记忆的字符串。 | [11] | 强 | Carlini 等直接支撑训练数据提取风险。 | 可保留；主稿已说明这与运行时上下文泄露不同，边界良好。 |
| 威胁模型 | 攻击者能控制用户输入、上传文档、RAG 片段，诱导 Agent 生成不安全工具调用。 | 无直接引用 | 中 | 这是本文威胁模型定义，可不引用；但其合理性由 [4]-[9] 背景支撑。 | 可保留；可在段尾补 [4,7-9]，增强威胁模型来源。 |
| 威胁模型 | 工作区隔离仅用于演示多租户视图而非强隔离安全证明。 | 无 | 强（自我限制） | 该限制有助于避免过度声明。 | 保留。 |
| 威胁模型 | 不证明检索索引投毒、被盗 API Key、恶意管理员、审计数据库攻陷或生产级多租户隔离安全性。 | 无 | 强（自我限制） | 限定清晰，可降低评审攻击面。 | 保留。 |
| 系统设计 | GuardFlow 架构包含网关、检测引擎、策略引擎、模拟模型/工具层和审计平台。 | 无 | 强（系统实现） | 属于项目实现声明，应由代码、架构图、接口列表支撑。 | 若下一轮加图，将 Fig. 1 作为直接支撑。 |
| 方法 5.1 | 来源感知分析可区分用户输入、RAG、模型输出、工具参数等不同风险。 | 无 | 中 | 这是设计逻辑，非外部事实；需要靠系统示例/评测支持。 | 保留“能够区分”的实现性语气，不写“全面解决”。 |
| 方法 5.2 | 敏感检测覆盖手机号、邮箱、身份证样式、银行卡、API Key、AWS key、JWT、DB URL、Cookie 等。 | 无 | 强（代码实现） | 需由检测器代码支撑；不是外部文献主张。 | 可在可复现性增加检测器文件路径。 |
| 方法 5.3 | 注入检测覆盖忽略上游指令、系统提示泄露、数据外传、工具滥用、HTML 注释、零宽字符和 Base64。 | [4-7] 作为背景 | 中 | 外部引用支撑威胁类型，具体规则需由代码和样本支撑。 | 保留；结果段不要将规则效果外推到真实攻击全集。 |
| 方法 5.4 | 风险评分公式和阈值决定 allow/confirm/mask/block。 | 无 | 强（代码实现） | 纯实现声明；应与 `backend/app/services/policy.py` 一致。 | 建议下一轮交叉核对代码默认值和表 10 参数，避免实现漂移。 |
| 方法 5.5 | 同一指纹共现可展示同会话同指纹关联边和候选关联路径，但不能单独证明因果传播。 | 无 | 强（自我限制） | “候选关联路径”措辞安全；因果限制已写明。 | 保留；若新增图，应图注也写“candidate association”。 |
| 方法 5.6 | 工具防火墙只检查模拟工具，不发送真实 HTTP/邮件、不执行 shell。 | 无 | 强（安全边界） | 这是伦理与演示边界声明，非常重要。 | 保留；答辩材料同步使用该表述。 |
| 实验 6.1 | 历史课程稿数据集为 12 条合成样本，覆盖 benign、PII、secret、隐藏注入、RAG pollution、tool misuse。 | 无 | 历史内部数据 | 该行描述早期课程稿，不描述当前 `data/samples/eval_dataset.jsonl` 的 350-row synthetic benchmark。 | 当前稿请使用 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` 中的 dataset and target counts。 |
| 实验 6.1 | 样本构造与检测规则来自同一迭代，存在循环评测风险，仅验证链路，不证明真实泛化。 | 无 | 强（自我限制） | 这是关键防御性限定。 | 保留，且不要在摘要/结论弱化。 |
| 实验 6.2 | `no_protection` 等五种模式为内部消融基线，Precision zero-division 记为 N/A。 | 无 | 强（实验协议） | 由评测脚本和报告支撑；无须外部引用。 | 建议补脚本路径 `scripts/run_evaluation.py`。 |
| 结果 | 历史课程稿的 full_guardflow 在 12 样本上敏感 F1 90.9%、注入 F1 92.3%、泄露阻断 9/9、工具阻断 3/3。 | 无 | 历史内部数据 | 数字只适用于早期小样本课程稿；当前 `reports/evaluation_summary.json` 已对应 350-row synthetic benchmark。 | 当前稿以 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` 校验 JSON、表格、摘要三处一致。 |
| 结果 | 本地 in-process 模式保持毫秒级脚本调用时间，适合课堂答辩与本地演示。 | 无 | 中 | “毫秒级”由当前环境支撑，但易被误读为部署性能。主稿已限制不代表真实 RAG/LLM/HTTP/并发性能。 | 可保留；建议把“适合课堂答辩”改成“在当前本地脚本环境中开销较低”以更论文化。 |
| 系统演示 | 五个内置场景能在前端展示来源、风险分、策略动作、证据、时间线和数据流图。 | 无 | 强（系统实现） | 需要由前端、演示脚本或截图支撑。 | 若最终稿加图，补审计页截图或流程图作为支撑。 |
| 讨论 | GuardFlow 的设计与 NIST 风险管理思路和 OWASP LLM 风险分类相一致。 | [1-3] | 中 | “相一致”可接受；不是 NIST/OWASP 对 GuardFlow 的认可。 | 保留“相一致/对齐”，不要写“符合认证/满足标准”。 |
| 讨论 | 指纹采用截断 SHA-256 而非 keyed HMAC，低熵字段可能字典反推。 | 无 | 强（安全限制） | 该限制合理且重要；无需外部引用。 | 保留；生产化路线建议写 HMAC、密钥轮换、生命周期。 |
| 结论 | 历史课程稿称完整管线相较内部消融基线改善了提示注入识别、泄露阻断和工具误放指标。 | 无 | 历史中等 | 该“改善”只对 2026-05-30 的 12 样本内部基线成立，不是当前 350-row 指标说明。 | 当前稿仍需保留 synthetic-only、prototype-only、非生产级泛化限定；不要使用“低延迟生产级防护”。 |

## 重点风险清单

| 风险 | 严重度 | 说明 | 建议动作 |
|---|---|---|---|
| GuardFlow 实验数字缺少正文内内部产物锚点 | 中 | 读者需要知道 F1、阻断率、延迟来自哪个脚本/JSON/报告。 | 在结果或可复现性段加入 `scripts/run_evaluation.py`、`reports/evaluation_summary.json`、`reports/evaluation_report.md`。 |
| [6] KDD 2025 元数据需最终核验 | 中 | 主稿列出 DOI 和会议，但需要确保题名、作者、会议名与最终出版页一致。 | 下一轮用 DOI/ACM 页面核对后再定稿。 |
| [5] 作者列表可能与最新版 arXiv 元数据不完全一致 | 中 | arXiv 版本可能更新作者顺序/人数；主稿参考文献目前为截断式列举。 | 下一轮统一采用“前若干作者 + et al.”或完整最新版作者列表。 |
| OWASP v2025 条目名称需精确 | 低 | 主稿写“向量/嵌入相关风险”，需与 v2025 官方条目中文译名一致。 | 核对官方 v2025 页面后统一术语。 |
| “毫秒级”延迟表述易被过度解读 | 中 | 当前只测本地 in-process 分析器。 | 保留排除项；可将“毫秒级”改成“当前脚本环境中为 0.68 ms 平均调用时间”。 |
| 来源标签/规则组合的有效性不能由外部文献直接证明 | 中 | [4]-[7] 支撑威胁，不支撑 GuardFlow 检测规则的普遍有效性。 | 结果段只说“在该合成集上改善”，不要写“证明可防御 RAG/Agent 攻击”。 |
| 数据流“传播路径”仍需保持候选语气 | 中 | 同指纹共现不是因果证明。 | 主稿已写“候选关联路径”和“不能单独证明因果传播”；图注也要同步。 |

## 建议补强项

1. 为 GuardFlow 自身结果增加内部证据引用：`data/samples/eval_dataset.jsonl`、`scripts/run_evaluation.py`、`reports/evaluation_summary.json`、`reports/evaluation_report.md`。
2. 对 [5]、[6]、[7] 做一次最终元数据核验：作者、题名、会议/期刊、年份、DOI/URL。
3. 在威胁模型末尾补引用 [4,7-9]，让攻击者能力假设与已有文献更紧密对齐。
4. 在系统设计图和数据流图的图注中写明：实现性声明来自 GuardFlow 原型，外部文献只支撑问题背景。
5. 若维护历史课程稿，继续保留所有小样本、合成数据、本地 in-process、内部基线和非生产级泛化限制；若维护当前研究包，改以 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` 的 350-row 指标和 toy-harness denominators 为准。

## 可进入下一轮修订 / 需补强项结论

结论：可进入下一轮修订，但不建议直接定稿。

以 2026-05-30 课程稿为对象时，引文对齐总体可用：外部引用能够支撑主要风险背景，GuardFlow 自身结果也已被小样本和本地环境限定。该结论不适用于当前 350-row research-package 稿；当前主稿、表格、图注和摘要应以 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` 为准，并继续保留 synthetic-only、prototype-only 和非生产级泛化边界。

## 后续落实记录

更新时间：2026-05-30 09:46 CST

- 已在主稿实验协议中加入内部证据锚点：`data/samples/eval_dataset.jsonl`、`scripts/run_evaluation.py`、`reports/evaluation_summary.json`、`reports/evaluation_report.md`。
- 已在威胁模型段落补入 [4,7-9]，使攻击者能力假设与间接提示注入、RAG 污染和 Agent 工具风险文献对齐。
- 已将历史课程稿结果段延迟结论改写为“当时本地脚本环境中的平均调用时间为 0.68 ms、P95 调用时间为 1.52 ms”，并保留真实 RAG/LLM/HTTP/并发性能排除项。当前研究包延迟指标见 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`。
- 已更新 [1] 为 OWASP GenAI Security Project 官方 2025 LLM Top 10 页面，[5] 为 arXiv 最新作者列表与修订年份说明，[7] 为 USENIX Security 25 正式会议信息与页面。
- 已重新生成 `deliverables/report/GuardFlow_Course_Report.html` 与 `deliverables/artifacts/GuardFlow_Course_Report.pdf`。
