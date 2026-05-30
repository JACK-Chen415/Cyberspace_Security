from __future__ import annotations

from pathlib import Path
import html
import re

import pydyf
from weasyprint import HTML


ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "deliverables" / "report" / "report_source.md"
HTML_OUT = ROOT / "deliverables" / "report" / "GuardFlow_Course_Report.html"
PDF_OUT = ROOT / "deliverables" / "artifacts" / "GuardFlow_Course_Report.pdf"

if not hasattr(pydyf.Stream, "transform"):
    pydyf.Stream.transform = pydyf.Stream.set_matrix
if not hasattr(pydyf.Stream, "text_matrix"):
    pydyf.Stream.text_matrix = pydyf.Stream.set_text_matrix


STYLE = """
@page {
  size: A4;
  margin: 22mm 20mm 20mm;
  @bottom-center { content: counter(page); font-size: 9pt; color: #6a7b82; }
}
body {
  font-family: "Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC", Arial, sans-serif;
  color: #16232b;
  line-height: 1.72;
  font-size: 10.8pt;
}
h1 {
  font-size: 22pt;
  line-height: 1.25;
  margin: 0 0 12pt;
  color: #08233f;
  border-bottom: 4pt solid #0b64b1;
  padding-bottom: 10pt;
}
h2 {
  break-after: avoid;
  font-size: 16pt;
  margin: 20pt 0 8pt;
  color: #08233f;
  border-left: 5pt solid #0b64b1;
  padding-left: 8pt;
}
h3 {
  break-after: avoid;
  font-size: 12.5pt;
  margin: 14pt 0 6pt;
  color: #20343e;
}
p { margin: 0 0 8pt; text-align: justify; }
ul, ol { margin: 4pt 0 10pt 18pt; padding: 0; }
li { margin: 3pt 0; }
table {
  width: 100%;
  border-collapse: collapse;
  margin: 8pt 0 13pt;
  font-size: 9.5pt;
}
th {
  background: #08233f;
  color: #fff;
  text-align: left;
}
th, td {
  border: 0.5pt solid #cddbd8;
  padding: 5pt 6pt;
  vertical-align: top;
}
tr:nth-child(even) td { background: #f4f8fc; }
code {
  font-family: "Consolas", "Courier New", monospace;
  background: #eef6ff;
  padding: 1pt 3pt;
  border-radius: 2pt;
}
.meta {
  color: #60747c;
  font-size: 10pt;
  margin-bottom: 14pt;
}
.cover-note {
  background: #eef6ff;
  border-left: 5pt solid #0b64b1;
  padding: 9pt 11pt;
  margin: 12pt 0 16pt;
}
figure {
  margin: 12pt 0 15pt;
  break-inside: avoid;
}
figure img {
  display: block;
  width: 100%;
  border: 0.8pt solid #cbd7e4;
  border-radius: 5pt;
}
figcaption {
  margin-top: 5pt;
  color: #60747c;
  font-size: 8.8pt;
  text-align: center;
}
blockquote {
  margin: 12pt 0;
  padding: 9pt 12pt;
  background: #f7fbff;
  border-left: 5pt solid #0b64b1;
  color: #243746;
}
"""


def inline(value: str) -> str:
    value = html.escape(value)
    value = re.sub(r"`([^`]+)`", r"<code>\1</code>", value)
    return value


def flush_paragraph(out: list[str], paragraph: list[str]) -> None:
    if not paragraph:
        return
    out.append(f"<p>{inline(' '.join(paragraph))}</p>")
    paragraph.clear()


def render_markdown(markdown: str) -> str:
    out: list[str] = []
    paragraph: list[str] = []
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()

        if not stripped:
            flush_paragraph(out, paragraph)
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].strip()) <= {"|", "-", ":", " "}:
            flush_paragraph(out, paragraph)
            headers = [cell.strip() for cell in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([cell.strip() for cell in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append("<table><thead><tr>")
            out.extend(f"<th>{inline(cell)}</th>" for cell in headers)
            out.append("</tr></thead><tbody>")
            for row in rows:
                out.append("<tr>")
                out.extend(f"<td>{inline(cell)}</td>" for cell in row)
                out.append("</tr>")
            out.append("</tbody></table>")
            continue

        image_match = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if image_match:
            flush_paragraph(out, paragraph)
            caption = inline(image_match.group(1))
            src = html.escape(image_match.group(2), quote=True)
            out.append(f'<figure><img src="{src}" alt="{caption}" />')
            if caption:
                out.append(f"<figcaption>{caption}</figcaption>")
            out.append("</figure>")
            i += 1
            continue

        if stripped.startswith("# "):
            flush_paragraph(out, paragraph)
            out.append(f"<h1>{inline(stripped[2:])}</h1>")
        elif stripped.startswith("## "):
            flush_paragraph(out, paragraph)
            out.append(f"<h2>{inline(stripped[3:])}</h2>")
        elif stripped.startswith("### "):
            flush_paragraph(out, paragraph)
            out.append(f"<h3>{inline(stripped[4:])}</h3>")
        elif stripped.startswith("- "):
            flush_paragraph(out, paragraph)
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:])
                i += 1
            out.append("<ul>")
            out.extend(f"<li>{inline(item)}</li>" for item in items)
            out.append("</ul>")
            continue
        elif re.match(r"^\d+\. ", stripped):
            flush_paragraph(out, paragraph)
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i].strip()):
                items.append(re.sub(r"^\d+\. ", "", lines[i].strip()))
                i += 1
            out.append("<ol>")
            out.extend(f"<li>{inline(item)}</li>" for item in items)
            out.append("</ol>")
            continue
        elif stripped.startswith("> "):
            flush_paragraph(out, paragraph)
            quotes = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                quotes.append(lines[i].strip()[2:])
                i += 1
            out.append(f"<blockquote>{inline(' '.join(quotes))}</blockquote>")
            continue
        else:
            paragraph.append(stripped)
        i += 1

    flush_paragraph(out, paragraph)
    return "\n".join(out)


def main() -> None:
    body = render_markdown(SRC.read_text(encoding="utf-8"))
    html_doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>GuardFlow Course Report</title>
  <style>{STYLE}</style>
</head>
<body>
{body}
</body>
</html>
"""
    PDF_OUT.parent.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(html_doc, encoding="utf-8")
    HTML(filename=str(HTML_OUT)).write_pdf(str(PDF_OUT))
    print(PDF_OUT)


if __name__ == "__main__":
    main()
