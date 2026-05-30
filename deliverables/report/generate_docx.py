from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import html
import re
import shutil
import struct
from urllib.parse import unquote
import zipfile


ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "deliverables" / "report" / "report_source.md"
DOCX_OUT = ROOT / "deliverables" / "artifacts" / "GuardFlow_Course_Report.docx"
HERO = ROOT / "deliverables" / "assets" / "guardflow_gateway_hero.png"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"


class ImageRegistry:
    def __init__(self, source_dir: Path) -> None:
        self.source_dir = source_dir
        self._items: dict[Path, tuple[str, str, int]] = {}
        self._used_media_names: set[str] = set()
        self._docpr_counter = 1

    def add(self, markdown_path: str) -> tuple[Path, str, int]:
        raw_path = markdown_path.strip()
        if "#" in raw_path:
            raw_path = raw_path.split("#", 1)[0]
        if "?" in raw_path:
            raw_path = raw_path.split("?", 1)[0]
        image_path = Path(unquote(raw_path))
        if not image_path.is_absolute():
            image_path = self.source_dir / image_path
        image_path = image_path.resolve()
        if not image_path.exists():
            raise FileNotFoundError(f"Markdown image not found: {markdown_path} -> {image_path}")

        existing = self._items.get(image_path)
        if existing:
            return image_path, existing[0], existing[2]

        rid = f"rIdImage{len(self._items) + 1}"
        media_name = self._media_name_for(image_path)
        docpr_id = self._docpr_counter
        self._docpr_counter += 1
        self._items[image_path] = (rid, media_name, docpr_id)
        return image_path, rid, docpr_id

    def _media_name_for(self, image_path: Path) -> str:
        candidate = image_path.name
        if candidate not in self._used_media_names:
            self._used_media_names.add(candidate)
            return candidate
        stem = image_path.stem
        suffix = image_path.suffix
        index = len(self._used_media_names) + 1
        while True:
            candidate = f"image{index}_{stem}{suffix}"
            if candidate not in self._used_media_names:
                self._used_media_names.add(candidate)
                return candidate
            index += 1

    def relationships_xml(self) -> str:
        rels = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
            '  <Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
            '  <Relationship Id="rIdNumbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>',
            '  <Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>',
        ]
        for _path, (rid, media_name, _docpr_id) in self._items.items():
            rels.append(
                f'  <Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{attr(media_name)}"/>'
            )
        rels.append("</Relationships>")
        return "\n".join(rels)

    def write_media(self, z: zipfile.ZipFile) -> None:
        for image_path, (_rid, media_name, _docpr_id) in self._items.items():
            z.write(image_path, f"word/media/{media_name}")


def x(text: str) -> str:
    return html.escape(text, quote=False)


def attr(text: str) -> str:
    return html.escape(text, quote=True)


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"{path} is not a PNG")
        f.read(4)
        if f.read(4) != b"IHDR":
            raise ValueError(f"{path} has no IHDR chunk")
        return struct.unpack(">II", f.read(8))


def ppr(style: str | None = None, align: str | None = None, keep_next: bool = False) -> str:
    bits: list[str] = []
    if style:
        bits.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        bits.append("<w:keepNext/>")
    if align:
        bits.append(f'<w:jc w:val="{align}"/>')
    return f"<w:pPr>{''.join(bits)}</w:pPr>" if bits else ""


def rpr(style: str | None = None, bold: bool = False, italic: bool = False) -> str:
    bits: list[str] = []
    if style:
        bits.append(f'<w:rStyle w:val="{style}"/>')
    if bold:
        bits.append("<w:b/>")
    if italic:
        bits.append("<w:i/>")
    return f"<w:rPr>{''.join(bits)}</w:rPr>" if bits else ""


def text_run(text: str, style: str | None = None, bold: bool = False, italic: bool = False) -> str:
    space = ' xml:space="preserve"' if text[:1].isspace() or text[-1:].isspace() else ""
    return f"<w:r>{rpr(style, bold, italic)}<w:t{space}>{x(text)}</w:t></w:r>"


def runs_with_code(text: str) -> str:
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if not part:
            continue
        if len(part) >= 2 and part.startswith("`") and part.endswith("`"):
            out.append(text_run(part[1:-1], style="CodeChar"))
        else:
            out.append(text_run(part))
    return "".join(out)


def paragraph(text: str = "", style: str | None = None, align: str | None = None, keep_next: bool = False) -> str:
    return f"<w:p>{ppr(style, align, keep_next)}{runs_with_code(text)}</w:p>"


def bullet(text: str, level: int = 0) -> str:
    return (
        "<w:p>"
        f'<w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="{level}"/>'
        '<w:numId w:val="1"/></w:numPr></w:pPr>'
        f"{runs_with_code(text)}</w:p>"
    )


def numbered(text: str, level: int = 0) -> str:
    return (
        "<w:p>"
        f'<w:pPr><w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="{level}"/>'
        '<w:numId w:val="2"/></w:numPr></w:pPr>'
        f"{runs_with_code(text)}</w:p>"
    )


def table(headers: list[str], rows: list[list[str]]) -> str:
    col_count = max(len(headers), *(len(row) for row in rows)) if rows else len(headers)
    width = 9360
    col_width = max(1200, width // max(1, col_count))
    grid = "".join(f'<w:gridCol w:w="{col_width}"/>' for _ in range(col_count))

    def cell(text: str, header: bool = False) -> str:
        shade = '<w:shd w:fill="08233F"/>' if header else ""
        color = '<w:color w:val="FFFFFF"/>' if header else ""
        bold = "<w:b/>" if header else ""
        body = runs_with_code(text)
        if header:
            body = f"<w:r><w:rPr>{bold}{color}</w:rPr><w:t>{x(text)}</w:t></w:r>"
        return (
            "<w:tc>"
            f'<w:tcPr><w:tcW w:w="{col_width}" w:type="dxa"/>{shade}'
            '<w:tcMar><w:top w:w="100" w:type="dxa"/><w:left w:w="120" w:type="dxa"/>'
            '<w:bottom w:w="100" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar></w:tcPr>'
            f"<w:p>{body}</w:p>"
            "</w:tc>"
        )

    out = [
        "<w:tbl>",
        '<w:tblPr><w:tblW w:w="9360" w:type="dxa"/>'
        '<w:tblBorders><w:top w:val="single" w:sz="6" w:color="CDDAD8"/>'
        '<w:left w:val="single" w:sz="6" w:color="CDDAD8"/>'
        '<w:bottom w:val="single" w:sz="6" w:color="CDDAD8"/>'
        '<w:right w:val="single" w:sz="6" w:color="CDDAD8"/>'
        '<w:insideH w:val="single" w:sz="4" w:color="CDDAD8"/>'
        '<w:insideV w:val="single" w:sz="4" w:color="CDDAD8"/></w:tblBorders>'
        '<w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
        '<w:bottom w:w="80" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>',
        f"<w:tblGrid>{grid}</w:tblGrid>",
        "<w:tr>" + "".join(cell(h, True) for h in headers) + "</w:tr>",
    ]
    for row in rows:
        padded = row + [""] * (col_count - len(row))
        out.append("<w:tr>" + "".join(cell(c) for c in padded[:col_count]) + "</w:tr>")
    out.append("</w:tbl>")
    return "".join(out)


def image_paragraph(path: Path, caption: str, rid: str, docpr_id: int) -> list[str]:
    px_w, px_h = png_size(path)
    target_w = 5.95
    target_h = target_w * px_h / px_w
    cx = int(target_w * 914400)
    cy = int(target_h * 914400)
    drawing = f"""
<w:p>
  <w:pPr><w:jc w:val="center"/></w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0">
        <wp:extent cx="{cx}" cy="{cy}"/>
        <wp:effectExtent l="0" t="0" r="0" b="0"/>
        <wp:docPr id="{docpr_id}" name="{attr(caption)}"/>
        <wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>
        <a:graphic>
          <a:graphicData uri="{PIC_NS}">
            <pic:pic>
              <pic:nvPicPr><pic:cNvPr id="{docpr_id}" name="{attr(path.name)}"/><pic:cNvPicPr/></pic:nvPicPr>
              <pic:blipFill><a:blip r:embed="{attr(rid)}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
              <pic:spPr>
                <a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>"""
    return [drawing, paragraph(caption, style="Caption", align="center")]


def parse_markdown(markdown: str, image_registry: ImageRegistry) -> list[str]:
    out: list[str] = []
    paragraph_buf: list[str] = []
    lines = markdown.splitlines()
    i = 0

    def flush() -> None:
        if paragraph_buf:
            out.append(paragraph(" ".join(paragraph_buf), style="BodyText"))
            paragraph_buf.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            flush()
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].strip()) <= {"|", "-", ":", " "}:
            flush()
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append(table(headers, rows))
            continue

        image_match = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if image_match:
            flush()
            image_path, rid, docpr_id = image_registry.add(image_match.group(2))
            out.extend(image_paragraph(image_path, image_match.group(1), rid, docpr_id))
            i += 1
            continue

        if stripped.startswith("# "):
            flush()
            out.append(paragraph(stripped[2:], style="Title", align="center"))
        elif stripped.startswith("## "):
            flush()
            out.append(paragraph(stripped[3:], style="Heading1", keep_next=True))
        elif stripped.startswith("### "):
            flush()
            out.append(paragraph(stripped[4:], style="Heading2", keep_next=True))
        elif stripped.startswith("> "):
            flush()
            quotes = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                quotes.append(lines[i].strip()[2:])
                i += 1
            out.append(paragraph(" ".join(quotes), style="Quote"))
            continue
        elif stripped.startswith("- "):
            flush()
            while i < len(lines) and lines[i].strip().startswith("- "):
                out.append(bullet(lines[i].strip()[2:]))
                i += 1
            continue
        elif re.match(r"^\d+\. ", stripped):
            flush()
            out.append(paragraph(stripped, style="Reference"))
        else:
            paragraph_buf.append(stripped)
        i += 1
    flush()
    return out


def document_xml(body_parts: list[str]) -> str:
    body = "\n".join(body_parts)
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">
  <w:body>
{body}
    <w:sectPr>
      <w:pgSz w:w="11906" w:h="16838"/>
      <w:pgMar w:top="1247" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/>
      <w:cols w:space="708"/>
      <w:docGrid w:linePitch="312"/>
    </w:sectPr>
  </w:body>
</w:document>"""


CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:eastAsia="Microsoft YaHei" w:hAnsi="Arial"/><w:sz w:val="21"/></w:rPr></w:rPrDefault>
    <w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="330" w:lineRule="auto"/></w:pPr></w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
  <w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="220"/><w:jc w:val="center"/></w:pPr><w:rPr><w:rFonts w:ascii="Arial" w:eastAsia="Microsoft YaHei" w:hAnsi="Arial"/><w:b/><w:color w:val="08233F"/><w:sz w:val="38"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="Heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="BodyText"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="320" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="08233F"/><w:sz w:val="30"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="Heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="BodyText"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="220" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:color w:val="20343E"/><w:sz w:val="25"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="BodyText"><w:name w:val="Body Text"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="130" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr></w:style>
  <w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="Caption"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="60" w:after="180"/><w:jc w:val="center"/></w:pPr><w:rPr><w:color w:val="60747C"/><w:sz w:val="18"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="Quote"><w:name w:val="Quote"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="120" w:after="180"/><w:ind w:left="360" w:right="360"/><w:pBdr><w:left w:val="single" w:sz="16" w:color="0B64B1" w:space="8"/></w:pBdr><w:shd w:fill="F7FBFF"/></w:pPr><w:rPr><w:color w:val="243746"/></w:rPr></w:style>
  <w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="80"/><w:ind w:left="720" w:hanging="360"/></w:pPr></w:style>
  <w:style w:type="paragraph" w:styleId="Reference"><w:name w:val="Reference"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="80" w:line="300" w:lineRule="auto"/><w:ind w:left="360" w:hanging="360"/></w:pPr><w:rPr><w:sz w:val="18"/></w:rPr></w:style>
  <w:style w:type="character" w:styleId="CodeChar"><w:name w:val="Code Char"/><w:basedOn w:val="DefaultParagraphFont"/><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="Consolas"/><w:color w:val="174A6B"/><w:sz w:val="19"/></w:rPr></w:style>
</w:styles>"""

NUMBERING = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>
  <w:abstractNum w:abstractNumId="2"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>
  <w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num>
</w:numbering>"""

SETTINGS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:zoom w:percent="100"/>
  <w:defaultTabStop w:val="420"/>
  <w:compat/>
</w:settings>"""

APP_PROPS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Codex OpenXML generator</Application>
  <DocSecurity>0</DocSecurity>
  <ScaleCrop>false</ScaleCrop>
  <Company>GuardFlow Project</Company>
</Properties>"""


def core_props() -> str:
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>GuardFlow：面向 RAG 与智能体应用的运行时数据泄露与提示注入防护网关</dc:title>
  <dc:creator>GuardFlow 项目组</dc:creator>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>"""


def main() -> None:
    markdown = SRC.read_text(encoding="utf-8")
    image_registry = ImageRegistry(SRC.parent)
    parts = parse_markdown(markdown, image_registry)
    doc_xml = document_xml(parts)
    DOCX_OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = DOCX_OUT.with_suffix(".tmp.docx")
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("docProps/core.xml", core_props())
        z.writestr("docProps/app.xml", APP_PROPS)
        z.writestr("word/document.xml", doc_xml)
        z.writestr("word/_rels/document.xml.rels", image_registry.relationships_xml())
        z.writestr("word/styles.xml", STYLES)
        z.writestr("word/numbering.xml", NUMBERING)
        z.writestr("word/settings.xml", SETTINGS)
        image_registry.write_media(z)
    shutil.move(str(tmp), DOCX_OUT)
    print(DOCX_OUT)


if __name__ == "__main__":
    main()
