# GuardFlow 用户授权行动包

日期：2026-06-02

给 Hermes 的一句话结论：当前只能主张 bounded prototype，不要主张 production safety、paper-ready external validity、solved BIPIA、completed IAA 或 real-LLM benchmark。

## 需要用户补齐的资源

1. 人工标注 / IAA

- 提供两份完整且相互独立的 annotator exports。
- 先验证两份导出，再计算 pre-adjudication agreement。
- 分歧裁决必须单独记录，不能覆盖原始导出。
- 明确是否需要伦理/IRB 审批，以及谁负责最终 adjudication。

2. Real-LLM benchmark

- 明确 provider/model，或批准本地 model server。
- 密钥、endpoint、账号信息必须留在仓库外。
- 批准 network/API 使用、成本上限、token 上限和最小运行规模。
- 批准 dataset manifest、license/provenance/checksum、label mapping。
- 批准 raw trace 保留与脱敏规则。

3. 外部基线工具

- 授权安装或使用缺失工具：`gitleaks`、`trufflehog`、`semgrep`、`ggshield`。
- 如果要扩大 baseline set，再授权：`presidio-analyzer`、`promptguard`、`llm-guard`、`guardrails-ai`。

4. 依赖锁 / 容器验证

- 当前只有 reviewer bootstrap seed、`backend/requirements.txt` 和 `backend/Dockerfile`，还不是 transitive lockfile 或 clean-machine proof。
- 需要用户批准生成/验证依赖锁，或批准 clean container build/verification。

## 推荐执行顺序

1. 先完成人工标注、IAA、分歧裁决和伦理/IRB 判断。
2. 再批准 real-LLM benchmark 的模型、凭证、网络、成本、trace 和数据集边界。
3. 再授权缺失 baseline 工具安装/使用，并只在批准的输入范围内运行。
4. 再做依赖锁或 clean-container verification。
5. 最后根据新增证据更新 evidence matrix 和 manuscript wording。

## 当前禁止写法

- 不写 production-ready / production safety。
- 不写 broad external validity。
- 不写 solved BIPIA。
- 不写 paper-ready external metrics。
- 不写 completed human annotation / completed IAA。
- 不写 real-LLM benchmark result。
