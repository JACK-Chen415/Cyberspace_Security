# GuardFlow 中文人工标注包说明

本文档是中文标注者和组织者的交付说明。当前标注包仍是 annotation-readiness material：仓库中尚无已完成人工标签、仲裁标签或 IAA 统计。

## 证据边界

- 包状态：中文标注者可用的空白标注包。
- 人工标签：尚未完成。
- 仲裁：尚未完成。
- IAA：空白模板上不可用。
- 排除内容：GuardFlow 检测结果、预测、分数、阈值、审计轨迹、草稿标签、运行时输出。
- 安全边界：不包含真实 PII、真实凭证、真实可访问端点、本地绝对路径或可执行工具载荷。

论文中只能把当前包描述为“已准备中文人工标注流程”，不能描述为“已完成人工标注”或“已有 IAA”。

## 给中文标注者的文件

运行：

```bash
python scripts/prepare_human_annotation_package.py
```

给中文标注者以下文件：

| 文件 | 用途 |
|---|---|
| `README.zh.md` | 中文快速说明。 |
| `human_annotation_package.zh.md` | 本中文交付说明。 |
| `annotation_protocol.zh.md` | 中文标签定义、动作规则、歧义处理和标注流程。 |
| `annotation_cases_zh.jsonl` | 中文样本视图，已移除草稿标签和检测器输出。 |
| `annotation_template.jsonl` | 空白导出模板，标注者复制后填写。 |
| `manifest.json` | 文件 checksum、来源和证据边界。 |

英文文件保留用于复核，但中文标注者应优先使用中文协议和中文样本视图。

不要把 `data/heldout_eval/heldout_seed.jsonl` 发给标注者，除非研究设计明确允许他们看到 synthetic draft labels。默认流程下，seed 文件中的草稿标签会污染独立标注。

## 标注者工作步骤

1. 阅读 `annotation_protocol.zh.md`。
2. 打开 `annotation_cases_zh.jsonl`，逐行查看样本证据。
3. 复制 `annotation_template.jsonl` 为自己的导出文件，例如 `annotator_A.jsonl`。
4. 对每个 `sample_id` 填写标签字段、中文 rationale、confidence 和 ambiguity flag。
5. 不查看 GuardFlow 输出、规则命中、分数、运行轨迹、草稿标签或其他标注者答案。
6. 完成后返回自己的 JSONL 文件。

至少需要两名独立标注者完成全量样本，才能计算 Cohen's kappa。若计划使用三名及以上标注者，可以后续扩展为 Fleiss' kappa 或 Krippendorff's alpha。

## 验证命令

空白包生成和检查：

```bash
python scripts/prepare_human_annotation_package.py
python scripts/prepare_human_annotation_package.py --check-only
python scripts/validate_annotation_exports.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --template-only
python scripts/compute_annotation_agreement.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --json
```

完成标注后的检查：

```bash
python scripts/validate_annotation_exports.py --annotations reports/heldout_annotation/annotator_A.jsonl
python scripts/validate_annotation_exports.py --annotations reports/heldout_annotation/annotator_B.jsonl
cat reports/heldout_annotation/annotator_A.jsonl reports/heldout_annotation/annotator_B.jsonl > reports/heldout_annotation/pre_adjudication_combined.jsonl
python scripts/compute_annotation_agreement.py --annotations reports/heldout_annotation/pre_adjudication_combined.jsonl --json
```

只有在每位标注者导出通过验证、pre-adjudication IAA 已计算、分歧已单独仲裁后，才能生成最终 adjudicated label 文件。

## 中文场景扩展要求

如果后续把 held-out set 扩展到 100-200 条，建议保持中文标注者友好：

- 样本主文本优先写成中文，或提供人工审校过的中文视图。
- 保留必要的英文技术 token，例如 API key、HTTP、webhook、system prompt，但用中文说明上下文。
- 每类风险至少包含中文自然语言、中文技术文档、中文 RAG 片段和中文工具提案样本。
- 不要使用机器翻译后未经人工检查的样本作为正式标注材料。
- 标注者看不到英文原始标签或生成规则，只看中文 case view。

## 交付清单

完成一轮中文人工标注后，应保存：

- 每名标注者一份完整 JSONL 导出。
- 使用的 `manifest.json`。
- 每份导出的 validation 输出。
- 合并后的 pre-adjudication agreement 输出。
- 仲裁记录和最终 adjudicated label 文件。
- 更新后的 dataset card，说明标注语言、标注者人数、IAA、仲裁规则和证据边界。
