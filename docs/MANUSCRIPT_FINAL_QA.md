# GuardFlow 论文终稿 QA 记录（历史课程稿）

> Historical note (2026-06-01): this QA record reflects the earlier 2026-05-30 course-report binary/figure generation and its 12-sample synthetic evaluation. It is not the current source for GuardFlow metrics. Current research-package metrics and manuscript alignment are tracked in `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` and use the 350-row synthetic benchmark plus the offline toy RAG/Agent harness.

日期：2026-05-30  
对象：`deliverables/report/report_source.md`、`deliverables/report/GuardFlow_Course_Report.html`、`deliverables/artifacts/GuardFlow_Course_Report.pdf`、`deliverables/artifacts/GuardFlow_Course_Report.docx`、`deliverables/figures/*`

## 历史修订内容（2026-05-30）

- 在主稿中嵌入 4 张 Python/matplotlib 生成的 Nature-style 论文图：威胁模型、策略路径、检测/阻断结果和网关延迟。
- 每张图同时导出 SVG、PDF、TIFF 和 PNG，并写入 source data 与 QA JSON。
- 当时的图注明确保留关键边界：12 条合成样本、模拟工具调用、候选同会话关联而非因果传播、延迟仅覆盖本地 in-process 分析器。该限制仅描述未重新生成的历史课程稿图件，不适用于当前 350-row research-package 评估。
- 重新生成 HTML、PDF 与 DOCX 终稿；DOCX 已支持多图关系和唯一图片对象 ID。
- 复核正文引用闭环、图件输出、PDF 可读性和 Word 包结构。

## 自动检查

| 检查项 | 结果 |
|---|---|
| 正文引用号 -> 参考文献条目 | 通过；正文引用 [1]-[11] 均存在 |
| 参考文献条目 -> 正文引用号 | 通过；无孤儿参考文献 |
| 图件导出 | 通过；4 张图均有 SVG/PDF/TIFF/PNG；SVG 均含可编辑 text；TIFF/PNG 尺寸非零 |
| 图件数据 | 历史通过；当时的 `deliverables/figures/guardflow_figure_source_data.csv` 与当时的 `reports/evaluation_summary.json` 指标一致。当前 350-row 指标以 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md` 和重新生成的 `reports/` 为准 |
| HTML/PDF 重新生成 | 历史通过；PDF 可读，共 14 页，包含图 1-图 4 图注和当时课程稿的 0.68 ms / 1.52 ms 指标 |
| DOCX 包完整性与结构检查 | 历史通过；zip 测试成功，94 个段落、6 个表格、5 个 inline shapes、5 个媒体文件、5 个 image relationships、图片对象 ID 唯一 |
| 高风险夸大表述扫描 | 历史通过；课程稿关键结果限定为 12 条合成样本、本地 in-process、内部消融基线和非生产级泛化。当前稿应限定为 350-row synthetic benchmark、toy harness、prototype-only 和非生产级泛化 |
| 旧指标残留扫描 | 历史通过；当时未在主稿/HTML/docs/reports 中发现更旧延迟 1.04 ms 或 2.78 ms |
| 后端测试 | 历史通过；`PYTHONPATH=backend ... pytest -q -s -p no:cacheprovider backend/tests` 结果为 28 passed |
| 脚本语法检查 | 历史通过；Python 脚本 `py_compile` 成功，`scripts/package_deliverables.sh` 通过 `bash -n` |

## QA 产物

- 图件 QA：`deliverables/figures/guardflow_figure_qa.json`
- 图件 source data：`deliverables/figures/guardflow_figure_source_data.csv`
- HTML/PDF/DOCX 结构 QA：`deliverables/report/qa/html-qa.json`
- 引文对齐审计：`docs/CITATION_ALIGNMENT_AUDIT.md`
- 参考文献 spine 审计：`docs/GUARDFLOW_REFERENCE_SPINE_AUDIT_2026-05-30T0131Z.md`

## 当前使用说明

- 不要将本文件中的 12 条合成样本、0.68 ms / 1.52 ms 或历史图件 QA 视为当前研究包指标。
- 当前 350-row synthetic benchmark、分组指标、错误分析、robustness 报告、toy RAG/Agent harness denominators 和 dry-run semi-realistic scaffold 边界以 `docs/MANUSCRIPT_METRIC_CONSISTENCY_AUDIT.md`、`reports/final_claims_consistency_audit.md`、`reports/evaluation_report.md`、`reports/evaluation_summary.json`、`reports/rag_agent_harness_report.*` 和 `reports/semirealistic_eval_scaffold_report.*` 为准。
- 旧课程报告 PDF/HTML/DOCX/PPT/图件二进制未在 2026-06-01 研究升级中重新生成；重新投稿或打包前需按当前 350-row 指标重建。

## 环境说明

- 2026-05-30 环境缺少 `chromium/playwright`、`soffice` 和 `pdftoppm`，因此没有重新生成浏览器截图或 DOCX 逐页渲染图。
- 当时使用 PDF 渲染输出、pypdf 文本抽取、python-docx 结构读取、DOCX zip 校验和图像像素/尺寸检查作为可用 QA 证据。
