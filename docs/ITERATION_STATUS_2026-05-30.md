# GuardFlow 论文迭代状态记录

日期：2026-05-30  
目标：在 12 小时持续迭代中产出标准论文格式、标准排版、专业图示与专业引用的最终稿。

## 已完成并有证据的部分

| 要求 | 当前证据 | 状态 |
|---|---|---|
| 使用 academic-research-suite / awesome-ai-research-writing / Nature 系列技能推进论文 | 主稿、引文审计、参考 spine 审计、Nature figure 脚本和 QA 记录 | 已完成 |
| 形成完整论文正文 | `deliverables/report/report_source.md` | 已完成 |
| 生成标准排版 PDF | `deliverables/artifacts/GuardFlow_Course_Report.pdf`，pypdf 读取 14 页 | 已完成 |
| 生成 HTML 可视版 | `deliverables/report/GuardFlow_Course_Report.html` | 已完成 |
| 生成 Word 版 | `deliverables/artifacts/GuardFlow_Course_Report.docx`，94 段、6 表、5 图 | 已完成 |
| 加入专业主视觉图 | `deliverables/assets/guardflow_gateway_hero.png` 已嵌入主稿 | 已完成 |
| 生成专业论文图件 | `deliverables/figures/figure1-4_*`，每图 SVG/PDF/TIFF/PNG | 已完成 |
| 引文对齐与支撑强度审计 | `docs/CITATION_ALIGNMENT_AUDIT.md` 与 `docs/GUARDFLOW_REFERENCE_SPINE_AUDIT_2026-05-30T0131Z.md` | 已完成 |
| 终稿 QA 记录 | `docs/MANUSCRIPT_FINAL_QA.md`、`deliverables/report/qa/html-qa.json`、`deliverables/figures/guardflow_figure_qa.json` | 已完成 |

## 本轮最终补强

- 用户选择 Python 后，按 `nature-figure` 后端约束只使用 Python/matplotlib 生成图件。
- 生成 4 张论文图：威胁模型、策略路径、检测/阻断结果、网关延迟。
- 修复 DOCX 多图关系，确保 Word 包内 5 张图片、5 个 image relationships 和唯一图片对象 ID。
- 重新导出 PDF/HTML/DOCX，并更新 QA、manifest 和最终需求审计。

## 环境限制

当前环境缺少 `chromium/playwright`、`soffice` 和 `pdftoppm`，无法重新生成浏览器截图和 DOCX 逐页渲染图。已用 PDF 可读性、HTML 图片解析、DOCX 包结构、图像尺寸/像素和引用闭环检查替代。
