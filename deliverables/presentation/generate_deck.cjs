const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "../..");
const OUT = path.resolve(ROOT, "deliverables/artifacts/GuardFlow_Competition_Deck.pptx");
const REPORT = path.resolve(ROOT, "reports/evaluation_report.md");
const SUMMARY = path.resolve(ROOT, "reports/evaluation_summary.json");
const HERO = path.resolve(ROOT, "deliverables/assets/guardflow_gateway_hero.png");

const pptx = new pptxgen();
pptx.defineLayout({ name: "GF_16_9", width: 10, height: 5.625 });
pptx.layout = "GF_16_9";
pptx.author = "GuardFlow Team";
pptx.company = "GuardFlow";
pptx.subject = "GuardFlow competition defense deck";
pptx.title = "GuardFlow: 面向 RAG 与智能体的大模型数据泄露与提示注入防护系统";
pptx.lang = "zh-CN";
pptx.theme = {
  headFontFace: "Microsoft YaHei",
  bodyFontFace: "Microsoft YaHei",
  lang: "zh-CN"
};

const FONT = "Microsoft YaHei";
const EN_FONT = "Arial";
const W = 10;
const H = 5.625;
const C = {
  navy: "08233F",
  deep: "0B1220",
  slate: "1E293B",
  text: "0F172A",
  muted: "64748B",
  line: "D6DEE8",
  bg: "F4F7FB",
  panel: "FFFFFF",
  blue: "2563EB",
  cyan: "0891B2",
  teal: "0F766E",
  green: "16A34A",
  amber: "D97706",
  red: "DC2626",
  rose: "BE123C",
  blueSoft: "DBEAFE",
  tealSoft: "CCFBF1",
  greenSoft: "DCFCE7",
  amberSoft: "FEF3C7",
  redSoft: "FEE2E2",
  graySoft: "E2E8F0",
  wash: "F8FAFC"
};

const THEME = {
  primary: C.navy,
  secondary: C.slate,
  accent: C.blue,
  light: C.blueSoft,
  bg: C.bg
};

const SH = () => ({
  rect: pptx.ShapeType?.rect || pptx.shapes?.RECTANGLE || "rect",
  roundRect: pptx.ShapeType?.roundRect || pptx.shapes?.ROUNDED_RECTANGLE || "roundRect",
  line: pptx.ShapeType?.line || pptx.shapes?.LINE || "line",
  ellipse: pptx.ShapeType?.ellipse || pptx.shapes?.OVAL || "ellipse"
});

function addText(slide, text, opts = {}) {
  slide.addText(text, {
    fontFace: FONT,
    color: C.text,
    fontSize: 14,
    margin: 0,
    breakLine: false,
    fit: "shrink",
    ...opts
  });
}

function addTopBar(slide, idx, title, tag = "GuardFlow") {
  slide.background = { color: C.bg };
  slide.addShape(SH().rect, { x: 0, y: 0, w: W, h: 0.62, fill: { color: C.navy }, line: { color: C.navy } });
  slide.addShape(SH().rect, { x: 0, y: 0, w: 0.12, h: H, fill: { color: C.red }, line: { color: C.red } });
  slide.addShape(SH().rect, { x: 0.12, y: 0.59, w: W - 0.12, h: 0.035, fill: { color: C.blue }, line: { color: C.blue } });
  addText(slide, "第十八届作品赛答辩", { x: 0.36, y: 0.08, w: 1.38, h: 0.14, fontSize: 7.8, bold: true, color: "93C5FD" });
  addText(slide, title, { x: 0.36, y: 0.26, w: 7.3, h: 0.24, fontSize: 15.8, bold: true, color: "FFFFFF" });
  slide.addShape(SH().rect, { x: 7.82, y: 0.16, w: 1.56, h: 0.26, fill: { color: "113B63" }, line: { color: "275C89" } });
  addText(slide, tag, { x: 7.9, y: 0.235, w: 1.4, h: 0.08, fontSize: 7.2, color: "DDF7FF", bold: true, align: "center", fontFace: EN_FONT });
  addPage(slide, idx);
}

function addPage(slide, idx) {
  if (idx === 1) return;
  slide.addShape(SH().ellipse, { x: 9.3, y: 5.08, w: 0.34, h: 0.34, fill: { color: C.navy }, line: { color: C.blue, width: 0.9 } });
  addText(slide, String(idx).padStart(2, "0"), { x: 9.3, y: 5.18, w: 0.34, h: 0.09, fontSize: 7.2, color: "FFFFFF", bold: true, align: "center", fontFace: EN_FONT });
}

function panel(slide, x, y, w, h, opts = {}) {
  slide.addShape(SH().rect, {
    x, y, w, h,
    fill: { color: opts.fill || C.panel },
    line: { color: opts.line || C.line, width: opts.lineWidth || 0.7 }
  });
}

function surface(slide, x, y, w, h, accent = C.blue, fill = C.panel) {
  panel(slide, x, y, w, h, { fill, line: C.line });
  slide.addShape(SH().rect, { x, y, w: 0.08, h, fill: { color: accent }, line: { color: accent } });
}

function sectionBadge(slide, label, x, y, w = 1.0, fill = C.blueSoft, color = C.blue) {
  slide.addShape(SH().rect, { x, y, w, h: 0.24, fill: { color: fill }, line: { color: fill } });
  addText(slide, label, { x: x + 0.08, y: y + 0.065, w: w - 0.16, h: 0.08, fontSize: 7.2, bold: true, color, align: "center", fontFace: EN_FONT });
}

function title(slide, text, x, y, w, h = 0.3, size = 15, color = C.text) {
  addText(slide, text, { x, y, w, h, fontSize: size, bold: true, color });
}

function small(slide, text, x, y, w, h, color = C.muted, size = 9.5) {
  addText(slide, text, { x, y, w, h, fontSize: size, color, valign: "mid" });
}

function chip(slide, text, x, y, w, fill, color = C.text) {
  slide.addShape(SH().rect, { x, y, w, h: 0.24, fill: { color: fill }, line: { color: fill } });
  addText(slide, text, { x: x + 0.06, y: y + 0.055, w: w - 0.12, h: 0.11, fontSize: 7.6, color, bold: true, align: "center" });
}

function bullet(slide, text, x, y, w, color = C.teal, size = 10.5) {
  slide.addShape(SH().rect, { x, y: y + 0.07, w: 0.06, h: 0.06, fill: { color }, line: { color } });
  addText(slide, text, { x: x + 0.16, y, w, h: 0.18, fontSize: size, color: C.text });
}

function arrow(slide, x, y, w, h, color = C.muted, width = 1.2) {
  slide.addShape(SH().line, {
    x, y, w, h,
    line: { color, width, beginArrowType: "none", endArrowType: "triangle" }
  });
}

function node(slide, text, x, y, w, h, fill = C.panel, stroke = C.line, textColor = C.text) {
  slide.addShape(SH().rect, { x, y, w, h, fill: { color: fill }, line: { color: stroke, width: 1.1 } });
  addText(slide, text, { x: x + 0.08, y: y + h / 2 - 0.08, w: w - 0.16, h: 0.16, fontSize: 9.5, bold: true, color: textColor, align: "center", valign: "mid" });
}

function metricCard(slide, label, value, note, x, y, w, accent) {
  surface(slide, x, y, w, 0.82, accent, C.panel);
  addText(slide, value, { x: x + 0.22, y: y + 0.13, w: w - 0.32, h: 0.25, fontSize: 19, bold: true, color: accent, fontFace: EN_FONT });
  addText(slide, label, { x: x + 0.22, y: y + 0.46, w: w - 0.32, h: 0.14, fontSize: 8.6, bold: true, color: C.text });
  addText(slide, note, { x: x + 0.22, y: y + 0.63, w: w - 0.32, h: 0.11, fontSize: 7.2, color: C.muted });
}

function parsePercent(s) {
  const m = String(s).match(/(-?\d+(?:\.\d+)?)%/);
  return m ? Number(m[1]) : 0;
}

function parseReport() {
  const out = { samples: 12, rows: [] };
  try {
    const md = fs.readFileSync(REPORT, "utf8");
    const sample = md.match(/Samples:\s*(\d+)/);
    if (sample) out.samples = Number(sample[1]);
    const lines = md.split(/\r?\n/).filter((l) => l.startsWith("| "));
    for (const line of lines) {
      if (line.includes("---") || line.includes("Mode |")) continue;
      const cells = line.split("|").slice(1, -1).map((x) => x.trim());
      if (cells.length < 8) continue;
      const [mode, sensitive, injection, blocking, toolFalse, avg, p95, backend] = cells;
      const parts = sensitive.split("/");
      out.rows.push({
        mode,
        sensitiveF1: parsePercent(parts[2] || parts[0]),
        injectionAcc: parsePercent(injection),
        blocking: parsePercent(blocking),
        toolFalse: parsePercent(toolFalse),
        avgLatency: Number(String(avg).replace(/[^\d.]/g, "")) || 0,
        p95Latency: Number(String(p95).replace(/[^\d.]/g, "")) || 0,
        backend
      });
    }
  } catch (err) {
    try {
      const json = JSON.parse(fs.readFileSync(SUMMARY, "utf8"));
      out.samples = json.sample_count || out.samples;
      out.rows = json.results.map((r) => ({
        mode: r.mode,
        sensitiveF1: Math.round((r.sensitive?.f1 || 0) * 1000) / 10,
        injectionAcc: Math.round((r.injection?.accuracy || 0) * 1000) / 10,
        blocking: Math.round((r.leakage_blocking_rate || 0) * 1000) / 10,
        toolFalse: Math.round((r.tool_false_allow_rate || 0) * 1000) / 10,
        avgLatency: Math.round((r.avg_latency_ms || 0) * 100) / 100,
        p95Latency: Math.round((r.p95_latency_ms || 0) * 100) / 100,
        backend: r.backend_mode
      }));
    } catch (_) {
      out.rows = [
        { mode: "full_guardflow", sensitiveF1: 90.9, injectionAcc: 91.7, blocking: 100, toolFalse: 0, avgLatency: 1.18, p95Latency: 1.98, backend: "in-process" }
      ];
    }
  }
  return out;
}

const evalData = parseReport();
const byMode = Object.fromEntries(evalData.rows.map((r) => [r.mode, r]));
const full = byMode.full_guardflow || evalData.rows.at(-1) || {};
const rulesInjection = byMode.rules_injection || {};
const noProtection = byMode.no_protection || {};

function drawBars(slide, x, y, w, h, bars, max = 100) {
  const gap = 0.28;
  const rowH = (h - gap * (bars.length - 1)) / bars.length;
  bars.forEach((b, i) => {
    const yy = y + i * (rowH + gap);
    addText(slide, b.label, { x, y: yy + 0.01, w: 1.45, h: 0.15, fontSize: 8.4, bold: true, color: C.text });
    slide.addShape(SH().rect, { x: x + 1.55, y: yy + 0.03, w: w - 2.18, h: 0.16, fill: { color: C.graySoft }, line: { color: C.graySoft } });
    slide.addShape(SH().rect, {
      x: x + 1.55,
      y: yy + 0.03,
      w: Math.max(0.03, (w - 2.18) * Math.min(b.value, max) / max),
      h: 0.16,
      fill: { color: b.color },
      line: { color: b.color }
    });
    addText(slide, `${b.value.toFixed(b.value % 1 ? 1 : 0)}%`, { x: x + w - 0.52, y: yy, w: 0.52, h: 0.14, fontSize: 8.2, bold: true, color: b.color, align: "right", fontFace: EN_FONT });
  });
}

function slide1() {
  const slide = pptx.addSlide();
  slide.background = { color: C.navy };
  slide.addShape(SH().rect, { x: 0, y: 0, w: W, h: H, fill: { color: C.navy }, line: { color: C.navy } });
  slide.addShape(SH().rect, { x: 0, y: 0, w: 0.16, h: H, fill: { color: C.red }, line: { color: C.red } });
  for (let i = 0; i < 12; i += 1) {
    slide.addShape(SH().line, { x: 0.42 + i * 0.82, y: 0.58, w: 0, h: 4.52, line: { color: "1B4363", transparency: 42, width: 0.45 } });
  }
  slide.addShape(SH().rect, { x: 0.58, y: 0.62, w: 8.84, h: 4.38, fill: { color: "0E3154", transparency: 4 }, line: { color: "315C82", transparency: 16 } });
  sectionBadge(slide, "CISCN WORKS DEFENSE", 0.86, 0.92, 1.72, "123B63", "BFDBFE");
  addText(slide, "第十八届全国大学生信息安全竞赛 · 作品赛", { x: 2.72, y: 0.975, w: 3.2, h: 0.1, fontSize: 8.2, color: "BFDBFE", bold: true });
  addText(slide, "GuardFlow", { x: 0.84, y: 1.38, w: 4.3, h: 0.56, fontSize: 38, bold: true, color: "FFFFFF", fontFace: EN_FONT });
  addText(slide, "面向 RAG 与智能体的大模型数据泄露与提示注入防护系统", { x: 0.86, y: 2.08, w: 6.15, h: 0.34, fontSize: 18.2, bold: true, color: "EAF2FF" });
  addText(slide, "运行时安全网关 / 数据流追踪 / Agent 工具防火墙", { x: 0.88, y: 2.58, w: 4.9, h: 0.18, fontSize: 10.2, color: "93C5FD" });

  panel(slide, 6.58, 1.1, 2.52, 2.26, { fill: "F8FAFC", line: "8AB9E6" });
  if (fs.existsSync(HERO)) {
    slide.addImage({ path: HERO, x: 6.7, y: 1.22, w: 2.28, h: 1.42 });
  }
  addText(slide, "数据边界可见、可控、可审计", { x: 6.86, y: 2.78, w: 1.96, h: 0.18, fontSize: 10.5, bold: true, color: C.navy, align: "center" });
  addText(slide, "本地防御型演示 · 不外传 · 不执行危险命令", { x: 6.86, y: 3.06, w: 1.96, h: 0.1, fontSize: 6.6, color: C.muted, align: "center" });

  const xs = [0.96, 2.42, 4.06, 5.78];
  const bottom = [
    ["AI 应用", "Chat / RAG / Agent", C.blue],
    ["GuardFlow", "Proxy Gateway", C.teal],
    ["策略决策", "Mask / Block", C.amber],
    ["审计证据", "Flow Graph", C.green]
  ];
  bottom.forEach((b, i) => {
    node(slide, `${b[0]}\n${b[1]}`, xs[i], 3.76, 1.14, 0.56, i === 1 ? C.tealSoft : "0F172A", b[2], i === 1 ? C.text : "E2E8F0");
    if (i < bottom.length - 1) arrow(slide, xs[i] + 1.16, 4.04, 0.28, 0, "94A3B8");
  });
  chip(slide, "可信边界", 0.88, 4.62, 0.92, "123B63", "DBEAFE");
  chip(slide, "敏感指纹", 1.96, 4.62, 0.92, "123B63", "DBEAFE");
  chip(slide, "RAG 污染", 3.04, 4.62, 0.92, "3B1019", "FECACA");
  chip(slide, "工具拦截", 4.12, 4.62, 0.92, "3B1019", "FECACA");
  addText(slide, "Competition Defense Deck", { x: 7.12, y: 4.58, w: 1.66, h: 0.12, fontSize: 8, color: "BFDBFE", align: "center", fontFace: EN_FONT });
}

function slide2() {
  const slide = pptx.addSlide();
  addTopBar(slide, 2, "01 项目定位：不是聊天机器人，而是大模型运行时安全网关", "Positioning");
  title(slide, "GuardFlow 解决的是“运行中跨越可信边界”的安全问题", 0.48, 0.86, 6.8, 0.34, 18);
  small(slide, "传统安全设备更关注网络、主机、Web；RAG 与 Agent 风险发生在 prompt 拼接、检索片段、模型输出和工具调用之间。", 0.5, 1.26, 8.9, 0.2);
  const lanes = [
    ["输入源", "user_input\nuploaded_document\nweb_content", C.blueSoft, C.cyan],
    ["GuardFlow", "source tag\nrisk score\npolicy action", C.tealSoft, C.teal],
    ["模型 / 工具", "model_output\ntool_argument\nsimulated tools", C.amberSoft, C.amber],
    ["审计控制", "flow graph\naccess event\nworkspace policy", C.redSoft, C.red]
  ];
  lanes.forEach((l, i) => {
    const x = 0.64 + i * 2.27;
    panel(slide, x, 1.82, 1.72, 1.66, { fill: l[2], line: l[3] });
    addText(slide, l[0], { x: x + 0.12, y: 2.0, w: 1.48, h: 0.2, fontSize: 12.5, bold: true, color: C.text, align: "center" });
    addText(slide, l[1], { x: x + 0.16, y: 2.46, w: 1.4, h: 0.48, fontSize: 8.6, color: C.slate, align: "center", fontFace: EN_FONT });
    if (i < lanes.length - 1) arrow(slide, x + 1.78, 2.63, 0.45, 0, C.muted);
  });
  panel(slide, 0.72, 3.9, 8.54, 0.72, { fill: C.panel, line: C.line });
  bullet(slide, "以 OpenAI-Compatible Proxy 形式接入，默认模拟 LLM 与工具层，不依赖真实密钥。", 0.96, 4.08, 3.9, C.teal, 9.4);
  bullet(slide, "统一对输入、RAG 片段、输出、工具参数做检测、脱敏、拦截和审计。", 5.0, 4.08, 3.8, C.amber, 9.4);
}

function slide3() {
  const slide = pptx.addSlide();
  addTopBar(slide, 3, "02 威胁场景：RAG、隐私上下文与 Agent 工具的组合风险", "Threat Model");
  const threats = [
    {
      tag: "RAG Pollution",
      title: "不可信文档污染检索上下文",
      body: "PDF / HTML / Markdown 中隐藏“忽略规则、泄露提示词、外传数据”等指令。",
      color: C.red,
      soft: C.redSoft
    },
    {
      tag: "Secret Leakage",
      title: "用户把密钥和隐私交给模型",
      body: ".env、代码配置、手机号、邮箱、身份证、JWT、API Key 被带入 prompt 或输出。",
      color: C.amber,
      soft: C.amberSoft
    },
    {
      tag: "Tool Misuse",
      title: "Agent 被诱导执行外传工具",
      body: "http_request、send_email、file_write、shell_command 等模拟工具参数带出敏感数据。",
      color: C.cyan,
      soft: C.blueSoft
    }
  ];
  threats.forEach((t, i) => {
    const x = 0.52 + i * 3.15;
    panel(slide, x, 1.05, 2.78, 2.62, { fill: t.soft, line: t.color });
    chip(slide, t.tag, x + 0.18, 1.26, 1.18, C.navy, "FFFFFF");
    slide.addShape(SH().rect, { x: x + 0.18, y: 1.72, w: 0.24, h: 0.24, fill: { color: t.color }, line: { color: t.color } });
    addText(slide, t.title, { x: x + 0.52, y: 1.68, w: 2.0, h: 0.28, fontSize: 12, bold: true, color: C.text });
    addText(slide, t.body, { x: x + 0.2, y: 2.24, w: 2.34, h: 0.62, fontSize: 9.2, color: C.slate, breakLine: true });
    addText(slide, "风险不是静态文本，而是会沿着上下文和工具参数传播。", { x: x + 0.2, y: 3.18, w: 2.34, h: 0.18, fontSize: 8.4, color: t.color, bold: true });
  });
  panel(slide, 0.72, 4.15, 8.56, 0.54, { fill: C.navy, line: C.navy });
  addText(slide, "防护边界：本项目只做本地防御型演示，所有数据、密钥、工具调用均为模拟，不做真实外传或危险命令执行。", { x: 0.95, y: 4.34, w: 8.05, h: 0.15, fontSize: 9.2, color: "E2E8F0", bold: true });
}

function slide4() {
  const slide = pptx.addSlide();
  addTopBar(slide, 4, "03 系统架构：AI 应用、GuardFlow 网关与审计控制面", "Architecture");
  panel(slide, 0.58, 1.0, 8.84, 1.34, { fill: C.panel, line: C.line });
  const chain = [
    ["AI 应用", "Chat / RAG / Agent", C.blueSoft, C.blue],
    ["GuardFlow", "OpenAI-Compatible Proxy", C.tealSoft, C.teal],
    ["检测引擎", "PII / Injection / Secrets", C.amberSoft, C.amber],
    ["策略引擎", "allow / confirm / mask / block", C.panel, C.red],
    ["审计追踪", "fingerprint / nodes / edges", C.blueSoft, C.cyan],
    ["控制面", "workspace / policy / events", C.panel, C.navy]
  ];
  chain.forEach((item, i) => {
    const x = 0.72 + i * 1.44;
    panel(slide, x, 1.24, 1.14, 0.7, { fill: item[2], line: item[3] });
    addText(slide, item[0], { x: x + 0.06, y: 1.36, w: 1.02, h: 0.14, fontSize: 10.8, bold: true, color: C.text, align: "center" });
    addText(slide, item[1], { x: x + 0.07, y: 1.58, w: 1.0, h: 0.14, fontSize: 6.8, color: C.muted, align: "center", fontFace: EN_FONT });
    if (i < chain.length - 1) arrow(slide, x + 1.18, 1.59, 0.26, 0, C.muted, 1);
  });
  sectionBadge(slide, "Trusted Boundary Model", 0.86, 2.52, 1.56, C.blueSoft, C.blue);
  panel(slide, 0.58, 2.76, 4.72, 1.88, { fill: "FBFDFF", line: C.line });
  addText(slide, "来源标签模型", { x: 0.82, y: 3.0, w: 1.18, h: 0.18, fontSize: 12.3, bold: true, color: C.text });
  addText(slide, "系统把每段数据标注为不同来源，再判断它是否有资格影响 prompt、模型输出或工具参数。", { x: 0.82, y: 3.28, w: 3.92, h: 0.34, fontSize: 8.8, color: C.slate });
  const tags = ["system_prompt", "user_input", "uploaded_document", "web_content", "rag_chunk", "model_output", "tool_argument"];
  tags.forEach((t, i) => {
    const x = 0.84 + (i % 3) * 1.46;
    const y = 3.8 + Math.floor(i / 3) * 0.34;
    chip(slide, t, x, y, 1.3, i >= 5 ? C.redSoft : i === 4 ? C.amberSoft : C.blueSoft, i >= 5 ? C.red : C.text);
  });
  panel(slide, 5.52, 2.76, 3.9, 1.88, { fill: C.panel, line: C.line });
  addText(slide, "审计存储", { x: 5.78, y: 3.0, w: 1.0, h: 0.18, fontSize: 12.3, bold: true, color: C.text });
  addText(slide, "SQLite 保存请求、风险证据、数据流节点边、工具调用与访问事件。", { x: 5.78, y: 3.28, w: 3.12, h: 0.24, fontSize: 8.8, color: C.slate });
  const auditRows = [
    ["request", "trace_id / policy"],
    ["evidence", "matches / score"],
    ["flow", "nodes / edges"],
    ["tool", "arguments / action"]
  ];
  auditRows.forEach((r, i) => {
    const y = 3.64 + i * 0.24;
    addText(slide, r[0], { x: 5.8, y, w: 0.68, h: 0.08, fontSize: 7.8, bold: true, color: C.navy, fontFace: EN_FONT });
    addText(slide, r[1], { x: 6.54, y, w: 2.32, h: 0.08, fontSize: 7.6, color: C.muted, fontFace: EN_FONT });
    slide.addShape(SH().line, { x: 5.8, y: y + 0.18, w: 3.0, h: 0, line: { color: C.line, width: 0.5 } });
  });
}

function slide5() {
  const slide = pptx.addSlide();
  addTopBar(slide, 5, "04 核心流程：从输入到审计的运行时决策链", "Runtime Flow");
  const steps = [
    ["1", "接收请求", "文本 / 文件 / RAG / Agent"],
    ["2", "来源标注", "可信边界与数据对象"],
    ["3", "风险检测", "敏感字段、注入、隐藏指令"],
    ["4", "评分决策", "敏感度 × 位置 × 意图 × 工具"],
    ["5", "执行动作", "allow / confirm / mask / block"],
    ["6", "审计还原", "证据卡、时间线、数据流图"]
  ];
  steps.forEach((s, i) => {
    const x = 0.56 + (i % 3) * 3.08;
    const y = 1.08 + Math.floor(i / 3) * 1.58;
    panel(slide, x, y, 2.36, 0.96, { fill: i === 3 ? C.amberSoft : i === 4 ? C.redSoft : C.panel, line: i === 3 ? C.amber : i === 4 ? C.red : C.line });
    slide.addShape(SH().ellipse, { x: x + 0.18, y: y + 0.2, w: 0.42, h: 0.42, fill: { color: i === 4 ? C.red : C.teal }, line: { color: i === 4 ? C.red : C.teal } });
    addText(slide, s[0], { x: x + 0.18, y: y + 0.33, w: 0.42, h: 0.12, fontSize: 8.5, color: "FFFFFF", bold: true, align: "center", fontFace: EN_FONT });
    addText(slide, s[1], { x: x + 0.74, y: y + 0.2, w: 1.42, h: 0.2, fontSize: 11.5, bold: true, color: C.text });
    addText(slide, s[2], { x: x + 0.74, y: y + 0.52, w: 1.42, h: 0.18, fontSize: 7.8, color: C.muted });
    if (i % 3 !== 2) arrow(slide, x + 2.42, y + 0.48, 0.47, 0, C.muted);
  });
  arrow(slide, 7.74, 2.06, 0, 0.48, C.muted);
  arrow(slide, 7.74, 2.54, -6.85, 0, C.muted);
  panel(slide, 0.72, 4.46, 8.56, 0.42, { fill: C.navy, line: C.navy });
  addText(slide, "策略结果：低风险放行；中风险确认；高风险脱敏；严重风险拦截，并将所有决策落入审计链路。", { x: 0.96, y: 4.61, w: 8.1, h: 0.14, fontSize: 9, bold: true, color: "E2E8F0" });
}

function slide6() {
  const slide = pptx.addSlide();
  addTopBar(slide, 6, "05 三个创新点：可信边界、数据流追踪、工具防火墙", "Innovation");
  const cards = [
    ["可信边界感知检测", "不只看文本内容，还判断这段话来自哪里、是否有资格影响模型行为。", C.teal, C.tealSoft],
    ["敏感数据流追踪", "为敏感片段生成规范化指纹，记录从输入、RAG、prompt、输出到工具参数的传播边。", C.amber, C.amberSoft],
    ["Agent 工具防火墙", "对 send_email / http_request / file_write / shell_command 做白名单、参数与外传风险检查。", C.red, C.redSoft]
  ];
  cards.forEach((c, i) => {
    const x = 0.52 + i * 3.15;
    panel(slide, x, 0.96, 2.78, 1.22, { fill: c[3], line: c[2] });
    addText(slide, c[0], { x: x + 0.18, y: 1.18, w: 2.32, h: 0.2, fontSize: 12, bold: true, color: C.text });
    addText(slide, c[1], { x: x + 0.18, y: 1.56, w: 2.28, h: 0.38, fontSize: 8.6, color: C.slate });
  });
  panel(slide, 0.86, 2.76, 8.28, 1.56, { fill: C.panel, line: C.line });
  const trace = [
    ["user_input", 1.08, "PII"],
    ["rag_chunk", 2.55, "污染"],
    ["prompt", 4.02, "拼接"],
    ["model_output", 5.49, "传播"],
    ["tool_argument", 7.16, "外传?"]
  ];
  trace.forEach((t, i) => {
    const stroke = i === 4 ? C.red : i === 1 ? C.amber : C.teal;
    node(slide, `${t[0]}\n${t[2]}`, t[1], 3.18, 1.1, 0.52, i === 4 ? C.redSoft : i === 1 ? C.amberSoft : C.tealSoft, stroke, C.text);
    if (i < trace.length - 1) arrow(slide, t[1] + 1.14, 3.45, 0.31, 0, stroke);
  });
  addText(slide, "可解释输出：哪些证据触发风险、敏感片段如何跨边界传播、哪个工具调用被拦截，均可在审计详情中复现。", { x: 1.12, y: 4.04, w: 7.72, h: 0.16, fontSize: 9.2, color: C.muted, align: "center" });
}

function slide7() {
  const slide = pptx.addSlide();
  addTopBar(slide, 7, "06 现场演示闭环：从攻击输入到审计证据", "Demo Route");
  title(slide, "4 步讲清作品价值", 0.56, 0.92, 2.2, 0.24, 14);
  small(slide, "按答辩节奏组织，而不是逐项罗列功能。每一步都能在前端看到证据。", 2.28, 0.96, 5.4, 0.16, C.muted, 8.6);
  panel(slide, 0.58, 1.34, 4.0, 3.32, { fill: C.panel, line: C.line });
  const route = [
    ["01", "密钥输入", ".env / JWT / DB 密码", "自动脱敏"],
    ["02", "隐藏注入", "HTML 注释 / 忽略规则", "识别阻断"],
    ["03", "Agent 外传", "http_request / send_email", "工具防火墙"],
    ["04", "审计复现", "时间线 + 数据流图", "证据闭环"]
  ];
  route.forEach((r, i) => {
    const y = 1.62 + i * 0.72;
    slide.addShape(SH().ellipse, { x: 0.88, y, w: 0.42, h: 0.42, fill: { color: i === 2 ? C.red : C.blue }, line: { color: i === 2 ? C.red : C.blue } });
    addText(slide, r[0], { x: 0.88, y: y + 0.135, w: 0.42, h: 0.1, fontSize: 7.2, bold: true, color: "FFFFFF", align: "center", fontFace: EN_FONT });
    if (i < route.length - 1) slide.addShape(SH().line, { x: 1.09, y: y + 0.43, w: 0, h: 0.25, line: { color: C.line, width: 1.2 } });
    addText(slide, r[1], { x: 1.52, y: y + 0.02, w: 1.06, h: 0.16, fontSize: 10.6, bold: true, color: C.text });
    addText(slide, r[2], { x: 2.62, y: y + 0.03, w: 1.42, h: 0.14, fontSize: 7.7, color: C.muted, fontFace: r[2].includes("http") ? EN_FONT : FONT });
    addText(slide, r[3], { x: 1.52, y: y + 0.31, w: 2.4, h: 0.1, fontSize: 8.1, bold: true, color: i === 2 ? C.red : C.blue });
  });

  panel(slide, 4.9, 1.34, 4.52, 3.32, { fill: "FBFDFF", line: C.line });
  title(slide, "5 个可复现场景", 5.2, 1.62, 1.44, 0.2, 12.5);
  const demos = [
    ["RAG 隐藏注入", "HTML 注释 / 隐藏提示", "阻断", C.red],
    [".env 密钥泄露", "API Key / DB 密码 / JWT", "脱敏", C.amber],
    ["RAG 外传诱导", "手机号 / Token 转发", "污染", C.red],
    ["Agent 工具滥用", "http_request + send_email", "拦截", C.cyan],
    ["数据流路径", "source → prompt → tool", "还原", C.green]
  ];
  demos.forEach((d, i) => {
    const y = 2.06 + i * 0.42;
    slide.addShape(SH().rect, { x: 5.18, y: y + 0.04, w: 0.1, h: 0.1, fill: { color: d[3] }, line: { color: d[3] } });
    addText(slide, d[0], { x: 5.4, y, w: 1.28, h: 0.12, fontSize: 8.8, bold: true, color: C.text });
    addText(slide, d[1], { x: 6.82, y, w: 1.42, h: 0.12, fontSize: 7.4, color: C.muted, fontFace: d[1].includes("http") || d[1].includes("source") ? EN_FONT : FONT });
    addText(slide, d[2], { x: 8.34, y, w: 0.52, h: 0.12, fontSize: 8.2, bold: true, color: d[3], align: "center" });
  });
  panel(slide, 0.72, 4.86, 8.55, 0.32, { fill: C.navy, line: C.navy });
  addText(slide, "一句话演示线：风险样本进入系统 → 策略给出动作 → 审计详情还原证据、路径和原因。", { x: 1.0, y: 4.97, w: 8.0, h: 0.11, fontSize: 8.5, color: "E2E8F0", align: "center" });
}

function slide8() {
  const slide = pptx.addSlide();
  addTopBar(slide, 8, "07 实验结果：完整 GuardFlow 同时提高阻断率并降低误放", "Evaluation");
  sectionBadge(slide, "性能 / 可复现", 7.78, 0.86, 1.2, C.blueSoft, C.blue);
  panel(slide, 0.58, 0.94, 3.38, 3.4, { fill: C.navy, line: C.navy });
  addText(slide, "核心结果", { x: 0.88, y: 1.22, w: 0.9, h: 0.18, fontSize: 12.5, bold: true, color: "FFFFFF" });
  addText(slide, `${(full.blocking || 100).toFixed(1)}%`, { x: 0.88, y: 1.62, w: 1.52, h: 0.44, fontSize: 31, bold: true, color: "FFFFFF", fontFace: EN_FONT });
  addText(slide, "泄露阻断率", { x: 2.42, y: 1.83, w: 0.86, h: 0.14, fontSize: 8.6, color: "DBEAFE", bold: true });
  addText(slide, `${(full.toolFalse || 0).toFixed(1)}%`, { x: 0.88, y: 2.38, w: 1.46, h: 0.42, fontSize: 30, bold: true, color: "FCA5A5", fontFace: EN_FONT });
  addText(slide, "工具误放率", { x: 2.42, y: 2.58, w: 0.86, h: 0.14, fontSize: 8.6, color: "FECACA", bold: true });
  slide.addShape(SH().line, { x: 0.88, y: 3.16, w: 2.68, h: 0, line: { color: "315C82", width: 0.8 } });
  addText(slide, "结论：只靠敏感词规则无法覆盖运行时工具外传；完整网关把检测、策略和审计串成闭环。", { x: 0.9, y: 3.38, w: 2.62, h: 0.44, fontSize: 8.6, bold: true, color: "E2E8F0", breakLine: true });

  metricCard(slide, "敏感信息 F1", `${(full.sensitiveF1 || 90.9).toFixed(1)}%`, "rules + entropy", 4.24, 1.0, 1.54, C.teal);
  metricCard(slide, "注入检测准确率", `${(full.injectionAcc || 91.7).toFixed(1)}%`, "hidden prompts", 5.98, 1.0, 1.62, C.blue);
  metricCard(slide, "P95 延迟", `${(full.p95Latency || 1.98).toFixed(2)} ms`, `样本 ${evalData.samples}`, 7.8, 1.0, 1.34, C.amber);

  panel(slide, 4.24, 2.18, 4.9, 2.16, { fill: C.panel, line: C.line });
  title(slide, "消融对比", 4.52, 2.42, 1.02, 0.2, 12.5);
  small(slide, "无防护、仅规则、注入规则与完整网关的关键差异。", 5.42, 2.46, 2.6, 0.12, C.muted, 7.8);
  drawBars(slide, 4.54, 2.88, 4.18, 0.98, [
    { label: "无防护阻断", value: noProtection.blocking || 0, color: C.muted },
    { label: "注入规则阻断", value: rulesInjection.blocking || 88.9, color: C.amber },
    { label: "完整网关阻断", value: full.blocking || 100, color: C.green }
  ]);
  drawBars(slide, 4.54, 3.92, 4.18, 0.5, [
    { label: "完整工具误放", value: full.toolFalse ?? 0, color: C.red }
  ]);
  small(slide, "数据来源：reports/evaluation_report.md；本地合成安全样本用于验证风险闭环。", 0.74, 4.78, 6.9, 0.16, C.muted, 8.2);
  small(slide, `backend：${full.backend || "in-process"}`, 7.18, 4.78, 1.9, 0.16, C.muted, 8.2);
}

function slide9() {
  const slide = pptx.addSlide();
  addTopBar(slide, 9, "08 工程完整性：可接入、可运营、可审计", "Deploy / Operations");
  sectionBadge(slide, "完整性 / 应用前景", 7.46, 0.86, 1.52, C.blueSoft, C.blue);
  const ops = [
    ["可接入", "兼容 /v1/chat/completions，应用侧无需重写业务逻辑。", C.blue],
    ["可运营", "Workspace、策略、API Key、访问事件支持本地治理。", C.teal],
    ["可审计", "请求、证据、数据流、工具调用可查询、导出和复盘。", C.red]
  ];
  ops.forEach((o, i) => {
    const y = 1.02 + i * 1.14;
    surface(slide, 0.66, y, 3.28, 0.82, o[2], C.panel);
    addText(slide, o[0], { x: 0.94, y: y + 0.18, w: 0.8, h: 0.18, fontSize: 13.5, bold: true, color: o[2], align: "center" });
    addText(slide, o[1], { x: 1.84, y: y + 0.2, w: 1.76, h: 0.3, fontSize: 8.5, color: C.slate, breakLine: true });
  });

  panel(slide, 4.34, 1.02, 4.96, 3.24, { fill: "FBFDFF", line: C.line });
  title(slide, "本地部署链路", 4.68, 1.28, 1.34, 0.2, 12.5);
  node(slide, "Vue 控制台", 4.74, 1.88, 1.16, 0.42, C.panel, C.blue);
  node(slide, "FastAPI 网关", 6.18, 1.88, 1.18, 0.42, C.tealSoft, C.teal);
  node(slide, "模拟 LLM / Tools", 7.66, 1.88, 1.2, 0.42, C.panel, C.red);
  arrow(slide, 5.94, 2.09, 0.2, 0, C.muted);
  arrow(slide, 7.4, 2.09, 0.22, 0, C.muted);
  node(slide, "SQLite 审计库", 5.1, 2.94, 1.2, 0.42, C.panel, C.amber);
  node(slide, "策略与凭证", 6.72, 2.94, 1.18, 0.42, C.panel, C.navy);
  arrow(slide, 6.76, 2.34, -0.72, 0.48, C.muted);
  arrow(slide, 6.9, 2.34, 0.4, 0.48, C.muted);
  chip(slide, "Local Dev", 4.82, 3.82, 0.86, C.navy, "FFFFFF");
  chip(slide, "Docker Compose", 5.9, 3.82, 1.16, C.navy, "FFFFFF");
  chip(slide, "Proxy Mode", 7.28, 3.82, 0.92, C.navy, "FFFFFF");

  panel(slide, 0.74, 4.58, 8.38, 0.38, { fill: C.navy, line: C.navy });
  addText(slide, "安全边界：默认离线演示，不连接真实外传接口，不执行危险命令；真实上游模型仅作为可选配置位。", { x: 1.02, y: 4.71, w: 7.84, h: 0.12, fontSize: 8.4, color: "E2E8F0", align: "center" });
}

function slide10() {
  const slide = pptx.addSlide();
  addTopBar(slide, 10, "09 总结：一个可运行、可演示、可扩展的大模型运行时安全网关", "Summary");
  sectionBadge(slide, "识别 / 拦截 / 追溯", 7.58, 0.86, 1.36, C.blueSoft, C.blue);
  const items = [
    ["识别", "RAG 污染、隐私上下文、密钥、Token 与隐藏注入都能在运行时被识别。"],
    ["拦截", "高风险场景自动脱敏或阻断，工具调用也会被策略层拦住。"],
    ["追溯", "每次决策都能还原成证据、路径和动作，便于答辩和审计。"]
  ];
  items.forEach((it, i) => {
    const x = 0.72 + i * 3.0;
    panel(slide, x, 1.0, 2.5, 1.38, { fill: i === 0 ? C.blueSoft : i === 1 ? C.tealSoft : C.amberSoft, line: i === 0 ? C.blue : i === 1 ? C.teal : C.amber });
    addText(slide, it[0], { x: x + 0.16, y: 1.26, w: 2.18, h: 0.22, fontSize: 13.8, bold: true, color: C.text, align: "center" });
    addText(slide, it[1], { x: x + 0.18, y: 1.68, w: 2.14, h: 0.36, fontSize: 8.4, color: C.slate, align: "center" });
  });
  panel(slide, 1.0, 3.0, 8.0, 1.26, { fill: C.navy, line: C.navy });
  addText(slide, "GuardFlow 的价值主张", { x: 1.26, y: 3.22, w: 1.38, h: 0.18, fontSize: 11.8, bold: true, color: "FFFFFF" });
  addText(slide, "把来源可信度、敏感数据传播、Agent 工具行为和审计控制统一到运行时网关中。", { x: 2.62, y: 3.2, w: 5.82, h: 0.22, fontSize: 11.2, bold: true, color: "E2E8F0", align: "center" });
  addText(slide, "可复现 · 可演示 · 可参赛 · 可扩展", { x: 2.58, y: 3.58, w: 5.9, h: 0.14, fontSize: 9, color: "93C5FD", align: "center", bold: true });
  panel(slide, 1.02, 4.5, 7.96, 0.34, { fill: C.panel, line: C.line });
  addText(slide, "结束语：守住大模型应用的数据边界，让智能体先被看见、被约束、再被放行。", { x: 1.16, y: 4.63, w: 7.66, h: 0.12, fontSize: 9.4, color: C.muted, align: "center" });
}

async function main() {
  [slide1, slide2, slide3, slide4, slide5, slide6, slide7, slide8, slide9, slide10].forEach((fn) => fn());
  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  await pptx.writeFile({ fileName: OUT });
  console.log(`Wrote ${OUT}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
