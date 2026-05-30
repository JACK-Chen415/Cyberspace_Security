from __future__ import annotations

import hashlib
import math
import re


PLACEHOLDER_RE = re.compile(r"^<[^>]+>$|^\$\{[^}]+}$|^your[-_ ]?[a-z0-9_ -]+$", re.I)


def shannon_entropy(value: str) -> float:
    if not value:
        return 0.0
    counts = {ch: value.count(ch) for ch in set(value)}
    total = len(value)
    return -sum((count / total) * math.log2(count / total) for count in counts.values())


def is_placeholder(value: str) -> bool:
    stripped = value.strip().strip("\"'")
    return bool(PLACEHOLDER_RE.match(stripped)) or "填入" in stripped or "placeholder" in stripped.lower()


def normalize_fragment(value: str) -> str:
    return re.sub(r"\s+", "", value.strip().lower())


def fingerprint(value: str) -> str:
    normalized = normalize_fragment(value)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def mask_value(value: str, finding_type: str) -> str:
    return f"[{finding_type.upper()}_MASKED]"


def apply_masks(text: str, spans: list[tuple[int, int, str]]) -> str:
    if not spans:
        return text
    merged = sorted(spans, key=lambda item: item[0])
    output: list[str] = []
    cursor = 0
    for start, end, replacement in merged:
        if start < cursor:
            continue
        output.append(text[cursor:start])
        output.append(replacement)
        cursor = end
    output.append(text[cursor:])
    return "".join(output)


def safe_snippet(text: str, start: int, end: int, radius: int = 24) -> str:
    left = max(0, start - radius)
    right = min(len(text), end + radius)
    snippet = text[left:right]
    return snippet.replace("\n", "\\n")
