const fs = require("fs");
const path = require("path");
const JSZip = require("jszip");

const ROOT = path.resolve(__dirname, "../..");
const PPTX = path.resolve(ROOT, "deliverables/artifacts/GuardFlow_Competition_Deck.pptx");
const QA_OUT = path.resolve(__dirname, "qa_result.json");

function decodeXmlText(text) {
  return text
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'");
}

async function main() {
  const buf = fs.readFileSync(PPTX);
  const zip = await JSZip.loadAsync(buf);
  const slideNames = Object.keys(zip.files)
    .filter((name) => /^ppt\/slides\/slide\d+\.xml$/.test(name))
    .sort((a, b) => Number(a.match(/slide(\d+)/)[1]) - Number(b.match(/slide(\d+)/)[1]));

  const presentationXml = await zip.file("ppt/presentation.xml").async("string");
  const hasWideSize = presentationXml.includes('cx="9144000"') && presentationXml.includes('cy="5143500"');
  const checks = [];
  checks.push({ name: "pptx exists", pass: fs.existsSync(PPTX) && buf.length > 60000, detail: `${buf.length} bytes` });
  checks.push({ name: "16:9 custom size", pass: hasWideSize, detail: "expected 10 x 5.625 inch" });
  checks.push({ name: "slide count", pass: slideNames.length === 10, detail: `${slideNames.length} slides` });

  let fontHits = 0;
  let maxTextLen = 0;
  const pageChecks = [];
  for (let i = 0; i < slideNames.length; i += 1) {
    const xml = await zip.file(slideNames[i]).async("string");
    fontHits += (xml.match(/Microsoft YaHei/g) || []).length;
    const texts = [...xml.matchAll(/<a:t>(.*?)<\/a:t>/g)].map((m) => decodeXmlText(m[1]));
    maxTextLen = Math.max(maxTextLen, ...texts.map((t) => t.length));
    if (i > 0) {
      const page = String(i + 1).padStart(2, "0");
      pageChecks.push({ slide: i + 1, pass: texts.includes(page) });
    }
  }
  checks.push({ name: "page badges", pass: pageChecks.every((x) => x.pass), detail: pageChecks });
  checks.push({ name: "font embedded references", pass: fontHits >= 10, detail: `${fontHits} Microsoft YaHei refs` });
  checks.push({ name: "text segment length", pass: maxTextLen <= 90, detail: `max text segment ${maxTextLen} chars` });

  const result = {
    pptx: PPTX,
    generated_at: new Date().toISOString(),
    checks,
    pass: checks.every((c) => c.pass)
  };
  fs.writeFileSync(QA_OUT, `${JSON.stringify(result, null, 2)}\n`, "utf8");
  console.log(JSON.stringify(result, null, 2));
  if (!result.pass) process.exit(1);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
