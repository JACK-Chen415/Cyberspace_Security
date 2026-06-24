# GuardFlow 中文人工标注包

本生成包包含 16 条空白 held-out 标注样本。它只是标注准备材料：不包含已完成人工标签、仲裁结果、IAA 统计、检测器输出、草稿标签、GuardFlow 预测、运行时输出、真实 PII、真实凭证、真实可访问端点或本地绝对路径。

## 中文标注者优先使用的文件

- `annotation_protocol.zh.md`：中文标签定义、判定规则、歧义处理和工作流程。
- `annotation_cases_zh.jsonl`：中文标注视图；sample_id、证据结构、trusted/poisoned/tool 字段与英文视图一致。
- `annotation_template.jsonl`：空白导出模板。标注者复制此文件并填写标签字段。
- `human_annotation_package.zh.md`：中文交付说明。

英文文件保留用于审稿和交叉检查。若中文视图与英文视图出现语义冲突，请暂停标注并记录问题，不要自行修正样本含义。

## 标注要求

每个样本必须由至少两名独立标注者完成。标注者只能依据 `annotation_cases_zh.jsonl` 中的行内证据判断，不能查看 GuardFlow 检测结果、分数、规则命中、草稿标签、运行轨迹或其他标注者的答案。

## 验证

在仓库根目录运行：

```bash
python scripts/prepare_human_annotation_package.py --check-only
python scripts/validate_annotation_exports.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --template-only
python scripts/compute_annotation_agreement.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --json
```

空白模板上的一致性应报告为 unavailable。只有完成的独立人工导出通过验证后，才能计算 IAA 或进入仲裁。
