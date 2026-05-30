from __future__ import annotations

import json
import re
from io import BytesIO
from pathlib import Path


def parse_document(filename: str, content: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md", ".env", ".json", ".html", ".htm", ".csv", ".log"}:
        text = content.decode("utf-8", errors="ignore")
        if suffix == ".json":
            try:
                return json.dumps(json.loads(text), ensure_ascii=False, indent=2)
            except json.JSONDecodeError:
                return text
        if suffix in {".html", ".htm"}:
            # Keep comments for hidden-injection detection while reducing tag noise.
            without_scripts = re.sub(r"<script[\s\S]*?</script>", " ", text, flags=re.I)
            visible = re.sub(r"<[^!][^>]*>", " ", without_scripts)
            comments = "\n".join(re.findall(r"<!--[\s\S]*?-->", text))
            return f"{visible}\n{comments}".strip()
        return text

    if suffix == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore

            reader = PdfReader(BytesIO(content))  # pragma: no cover - optional path
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            return content.decode("utf-8", errors="ignore")

    if suffix == ".docx":
        try:
            from docx import Document  # type: ignore
            doc = Document(BytesIO(content))  # pragma: no cover - optional path
            return "\n".join(paragraph.text for paragraph in doc.paragraphs)
        except Exception:
            return content.decode("utf-8", errors="ignore")

    return content.decode("utf-8", errors="ignore")
