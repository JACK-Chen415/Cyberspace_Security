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
