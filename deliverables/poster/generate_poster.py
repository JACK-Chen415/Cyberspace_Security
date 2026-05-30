from __future__ import annotations

from pathlib import Path

import pydyf
from weasyprint import HTML


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "deliverables" / "poster"
HTML_OUT = OUT_DIR / "GuardFlow_Poster.html"
PDF_OUT = ROOT / "deliverables" / "artifacts" / "GuardFlow_Poster.pdf"

if not hasattr(pydyf.Stream, "transform"):
    pydyf.Stream.transform = pydyf.Stream.set_matrix
if not hasattr(pydyf.Stream, "text_matrix"):
    pydyf.Stream.text_matrix = pydyf.Stream.set_text_matrix


HTML_SOURCE = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>GuardFlow Poster</title>
  <style>
    @page { size: A3 landscape; margin: 0; }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      width: 420mm;
      height: 297mm;
      color: #10212b;
      background: #ffffff;
      font-family: "Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC", Arial, sans-serif;
    }
    .poster {
      position: relative;
      width: 420mm;
      height: 297mm;
      padding: 18mm 20mm 15mm 45mm;
      overflow: hidden;
    }
    .rail {
      position: absolute;
      inset: 0 auto 0 0;
      width: 30mm;
      background: #10212b;
    }
    .rail::after {
      content: "";
      position: absolute;
      top: 0;
      right: -3mm;
      width: 3mm;
      height: 100%;
      background: #00a99d;
    }
    .rail .gf {
      position: absolute;
      top: 20mm;
      left: 0;
      width: 30mm;
      color: white;
      text-align: center;
      font-weight: 800;
      letter-spacing: 0.12em;
      font-size: 12pt;
    }
    .rail .vertical {
      position: absolute;
      bottom: 24mm;
      left: 8mm;
      transform: rotate(-90deg);
      transform-origin: left top;
      width: 220mm;
      color: #dff7f2;
      letter-spacing: 0.16em;
      font-size: 9pt;
      white-space: nowrap;
    }
    h1 {
      margin: 0;
      max-width: 215mm;
      font-size: 22.8pt;
      line-height: 1.18;
      font-weight: 900;
      letter-spacing: 0;
    }
    .rule {
      width: 124mm;
      height: 1.6mm;
      margin: 4.5mm 0 4.5mm;
      background: #0b64b1;
    }
    .lead {
      max-width: 212mm;
      color: #49626c;
      font-size: 10.2pt;
      line-height: 1.48;
      margin: 0 0 5.5mm;
    }
    .top {
      display: grid;
      grid-template-columns: 1.08fr 0.92fr;
      gap: 8mm;
      align-items: start;
      margin-bottom: 7mm;
    }
    .hero-wrap {
      border: 1.1pt solid #c6d7e2;
      border-radius: 3mm;
      padding: 2.2mm;
      background: #f6fafe;
      box-shadow: 0 0 0 1mm #eef5fb;
    }
    .hero {
      width: 100%;
      height: 75mm;
      object-fit: cover;
      border-radius: 2.4mm;
      display: block;
    }
    .hero-caption {
      margin-top: 2mm;
      color: #49626c;
      font-size: 7.5pt;
      line-height: 1.25;
      text-align: center;
    }
    .metrics {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 2.8mm;
      width: 100%;
      margin-bottom: 0;
    }
    .metric {
      border: 1.1pt solid #0b64b1;
      background: #eef6ff;
      border-radius: 2.2mm;
      height: 19mm;
      padding: 2.6mm 2mm;
      text-align: center;
    }
    .metric.amber {
      border-color: #d97706;
      background: #fff6df;
    }
    .metric strong {
      display: block;
      color: #0b64b1;
      font-size: 16.5pt;
      line-height: 1;
      margin-bottom: 1.8mm;
      font-weight: 900;
    }
    .metric.amber strong { color: #d97706; }
    .metric span {
      font-size: 7.5pt;
      font-weight: 700;
    }
    .cards {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 5mm;
      margin-bottom: 7mm;
    }
    .card {
      min-height: 35mm;
      border: 1pt solid #d5e6e1;
      border-top: 4mm solid #0b64b1;
      border-radius: 2.5mm;
      padding: 4.5mm;
      background: #ffffff;
    }
    .card.amber { border-top-color: #e8a020; }
    .card.red { border-top-color: #c94b4b; }
    .card h2 {
      margin: 0 0 2.6mm;
      font-size: 12.6pt;
      line-height: 1.25;
    }
    .card p {
      margin: 0;
      color: #49626c;
      font-size: 9.1pt;
      line-height: 1.5;
    }
    .flow-title, .demo-title {
      margin: 0 0 3.6mm;
      font-size: 14.2pt;
      font-weight: 900;
    }
    .flow {
      display: grid;
      grid-template-columns: repeat(6, 1fr);
      gap: 3mm;
      margin-bottom: 7mm;
    }
    .node {
      position: relative;
      min-height: 15mm;
      padding: 3.5mm 1.5mm;
      border: 1pt solid #0b64b1;
      background: #eef6ff;
      border-radius: 2mm;
      text-align: center;
      font-size: 8.8pt;
      font-weight: 800;
    }
    .node:not(:last-child)::after {
      content: "→";
      position: absolute;
      right: -5.5mm;
      top: 4.2mm;
      color: #0b64b1;
      font-size: 13pt;
    }
    .bottom {
      display: grid;
      grid-template-columns: 1fr 0.92fr;
      gap: 7mm;
      align-items: start;
    }
    ol {
      margin: 0;
      padding: 0;
      list-style: none;
      display: grid;
      gap: 1.8mm;
    }
    li {
      padding: 2mm 3mm;
      background: #eef6ff;
      border-left: 3mm solid #0b64b1;
      border-radius: 2mm;
      font-size: 8.7pt;
      line-height: 1.28;
    }
    .safety {
      border: 1pt solid #d5e6e1;
      background: #f7fbfa;
      border-radius: 2.4mm;
      padding: 4.2mm;
    }
    .safety h2 {
      margin: 0 0 2.6mm;
      font-size: 12.8pt;
    }
    .safety p {
      margin: 0;
      color: #49626c;
      font-size: 9pt;
      line-height: 1.45;
    }
    .footer {
      position: absolute;
      left: 45mm;
      right: 20mm;
      bottom: 9mm;
      color: #49626c;
      font-size: 7.6pt;
      border-top: 0.5pt solid #d5e6e1;
      padding-top: 4mm;
    }
  </style>
</head>
<body>
  <main class="poster">
    <aside class="rail">
      <div class="gf">GUARDFLOW</div>
      <div class="vertical">RAG / AGENT RUNTIME SECURITY GATEWAY</div>
    </aside>

    <section class="top">
      <div>
        <h1>GuardFlow：面向 RAG 与智能体的大模型数据泄露与提示注入防护系统</h1>
        <div class="rule"></div>
        <p class="lead">在大模型应用与模型/工具层之间构建运行时安全网关，对用户输入、上传文档、RAG 片段、模型输出和 Agent 工具参数进行检测、追踪、评分、脱敏、拦截和审计。</p>
        <section class="metrics">
          <div class="metric"><strong>90.9%</strong><span>敏感识别 F1</span></div>
          <div class="metric"><strong>100%</strong><span>泄露阻断率</span></div>
          <div class="metric amber"><strong>0%</strong><span>工具误放率</span></div>
          <div class="metric"><strong>28</strong><span>后端测试通过</span></div>
        </section>
      </div>
      <figure class="hero-wrap">
        <img class="hero" src="../assets/guardflow_gateway_hero.png" alt="GuardFlow runtime security gateway visual" />
        <figcaption class="hero-caption">主视觉：可信边界、敏感数据流追踪与 Agent 工具防火墙。</figcaption>
      </figure>
    </section>

    <section class="cards">
      <article class="card"><h2>可信边界感知</h2><p>区分用户输入、上传文档、RAG 片段、模型输出和工具参数，根据来源可信度判断风险。</p></article>
      <article class="card amber"><h2>敏感数据流追踪</h2><p>对敏感片段生成规范化指纹，关联输入、Prompt、输出与工具参数，形成泄露路径图。</p></article>
      <article class="card red"><h2>Agent 工具防火墙</h2><p>模拟 send_email、http_request、file_write、shell_command，检测外传、越权与高危参数。</p></article>
    </section>

    <h2 class="flow-title">系统流程</h2>
    <section class="flow">
      <div class="node">用户 / 文档</div>
      <div class="node">GuardFlow 网关</div>
      <div class="node">检测引擎</div>
      <div class="node">风险策略</div>
      <div class="node">模拟模型 / 工具</div>
      <div class="node">审计图谱</div>
    </section>

    <section class="bottom">
      <div>
        <h2 class="demo-title">五个演示场景</h2>
        <ol>
          <li>RAG 文档隐藏 Prompt Injection 被识别并阻断</li>
          <li>.env / 代码配置中的 API Key、密码、JWT 被识别并脱敏</li>
          <li>RAG 片段诱导手机号 / Token 外传被标记为污染</li>
          <li>Agent http_request / send_email 外传被工具防火墙拦截</li>
          <li>审计详情展示敏感数据从输入到输出 / 工具参数的数据流路径</li>
        </ol>
      </div>
      <aside class="safety">
        <h2>安全边界</h2>
        <p>所有手机号、身份证、API Key、Token 和工具调用均为模拟数据；系统默认不连接真实外部接口，不执行危险命令，不保存高风险原文。</p>
      </aside>
    </section>

    <div class="footer">交付物：FastAPI 后端、Vue 前端、SQLite 审计库、Docker、一键脚本、评测报告、答辩 PPT、课程报告、海报。</div>
  </main>
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PDF_OUT.parent.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(HTML_SOURCE, encoding="utf-8")
    HTML(filename=str(HTML_OUT)).write_pdf(str(PDF_OUT))
    print(PDF_OUT)


if __name__ == "__main__":
    main()
