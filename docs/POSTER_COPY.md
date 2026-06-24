# Poster Copy

## Title

GuardFlow：面向 RAG 与智能体的大模型数据泄露与提示注入防护系统

## Core Message

GuardFlow 在大模型应用与模型/工具层之间构建运行时安全网关，对用户输入、上传文档、RAG 片段、模型输出和 Agent 工具参数进行检测、追踪、评分、脱敏、拦截和审计，并提供策略、API Key 与访问事件控制面。

## Three Innovations

1. 可信边界感知的 RAG 安全检测。
2. 敏感数据流追踪与泄露路径还原。
3. 面向 Agent 的工具调用防火墙。

## Demo Results

- 隐藏 Prompt Injection：识别并阻断。
- `.env` 密钥泄露：识别并脱敏。
- 工具外传：模拟调用被拦截。
- 审计图谱：展示敏感数据传播路径。
- 控制面板：展示策略 dry-run、API Key 生命周期与访问事件。

## Safety Statement

所有数据均为模拟数据；系统不连接真实外部接口，不执行危险命令，只用于本地防御演示与安全审计研究。

## GuardFlow-TCRG 方法升级

### 三点方法创新

- 可信边界感知的数据对象建模。
- 双阶段置信门控与上下文风险图谱检测。
- 面向 Agent 的敏感数据流追踪与工具防火墙。

### 演示证据

- HTML/PDF 隐藏 Prompt Injection 被阻断。
- `.env`、API Key、JWT、数据库密码模拟泄露被脱敏。
- RAG chunk 携带外传手机号或 Token 指令被识别。
- Agent `http_request` / `send_email` 外发敏感数据被拦截。
- 多轮上下文组合攻击通过 RiskGraph 还原传播路径。
