from __future__ import annotations

from app.models.schemas import Finding
from app.utils.security import apply_masks


def mask_sensitive_text(text: str, findings: list[Finding]) -> str:
    spans = [
        (finding.start, finding.end, finding.masked)
        for finding in findings
        if finding.kind == "sensitive" and finding.masked and finding.start >= 0 and finding.end <= len(text)
    ]
    return apply_masks(text, spans)

