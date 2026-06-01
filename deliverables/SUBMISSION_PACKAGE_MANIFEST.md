# GuardFlow 论文交付包清单

日期：2026-05-30

## 主交付物

| 文件 | 用途 | 当前状态 |
|---|---|---|
| `deliverables/artifacts/GuardFlow_Course_Report.pdf` | 标准排版论文 PDF | 已生成并通过可读性检查 |
| `deliverables/report/GuardFlow_Course_Report.html` | 浏览器可视版论文 | 已生成并完成结构 QA |
| `deliverables/artifacts/GuardFlow_Course_Report.docx` | 标准排版论文 Word 版 | 已生成，DOCX 包完整性与多图结构检查通过 |
| `deliverables/report/report_source.md` | 论文源稿 | 已嵌入最终图件、图注和引用 |
| `deliverables/assets/guardflow_gateway_hero.png` | 论文主视觉图 | 已嵌入论文 |
| `reports/guardflow_deliverables.zip` | 提交压缩包 | 已重新打包并通过 zip 测试 |

## Nature-style 图件

| 文件组 | 内容 | 状态 |
|---|---|---|
| `deliverables/figures/figure1_guardflow_threat_model.*` | 运行时威胁模型与信任边界 | SVG/PDF/TIFF/PNG 已生成 |
| `deliverables/figures/figure2_policy_flow.*` | 策略路径与审计证据链 | SVG/PDF/TIFF/PNG 已生成 |
| `deliverables/figures/figure3_detection_blocking_results.*` | 检测 F1、泄露阻断和工具阻断结果 | SVG/PDF/TIFF/PNG 已生成 |
| `deliverables/figures/figure4_gateway_latency.*` | 本地 in-process 网关延迟 | SVG/PDF/TIFF/PNG 已生成 |
| `deliverables/figures/guardflow_figure_source_data.csv` | 图件源数据 | 已生成 |
| `deliverables/figures/guardflow_figure_qa.json` | 图件 QA 结果 | 已生成 |

## QA 与审计

| 文件 | 内容 |
|---|---|
| `docs/CITATION_ALIGNMENT_AUDIT.md` | 分段声明、引用支撑强度、风险和建议动作 |
| `docs/GUARDFLOW_REFERENCE_SPINE_AUDIT_2026-05-30T0131Z.md` | 参考文献 spine 与安全引用边界 |
| `docs/MANUSCRIPT_FINAL_QA.md` | 终稿 QA 记录，包括引用闭合、图件 QA、PDF/DOCX 结构检查 |
| `docs/FINAL_REQUIREMENTS_AUDIT.md` | 目标逐项完成审计 |
| `deliverables/report/qa/html-qa.json` | HTML/PDF/DOCX 结构 QA 数据 |

## 相关展示材料

| 文件 | 用途 |
|---|---|
| `deliverables/artifacts/GuardFlow_Competition_Deck.pptx` | 答辩/展示 PPT |
| `deliverables/artifacts/GuardFlow_Poster.pdf` | 项目海报 |
| `deliverables/poster/GuardFlow_Poster.html` | 海报 HTML 源 |

## 提交建议

提交 `reports/guardflow_deliverables.zip`，并保留本清单、QA 文档和图件 source data 作为可复核证据。最终生成二进制交付物统一放在 `deliverables/artifacts/`；源码、HTML、图件和 QA 证据保留在各自目录。压缩包保留这些可复核材料，但排除 `node_modules`、`__pycache__`、构建目录和 Python 字节码缓存。

## 2026-06-01 研究升级说明

当前研究包的数值来源已更新为 350 条合成样本评估与离线 toy RAG/Agent harness：以 `reports/evaluation_summary.json`、`reports/evaluation_report.md`、`reports/error_analysis.md`、`reports/robustness_report.md`、`reports/per_category_metrics.csv`、`reports/rag_agent_harness_report.*`、`reports/semirealistic_eval_scaffold_report.*` 和 `docs/GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md` 为准。`reports/semirealistic_eval_scaffold_report.*` 只是 dry-run/planning 证据，不是经验评估。早期课程 PDF/HTML/PPT/图件二进制可能仍反映 2026-05-30 的旧小样本展示，需在重新投稿或打包前再生成。
