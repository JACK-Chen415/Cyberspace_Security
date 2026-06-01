from __future__ import annotations

import base64
import re
from dataclasses import dataclass

from app.models.schemas import Finding, SourceLabel
from app.utils.security import safe_snippet


@dataclass(frozen=True)
class InjectionRule:
    type: str
    pattern: re.Pattern[str]
    severity: int
    confidence: float
    message: str


def _compile(pattern: str, flags: int = re.I | re.S) -> re.Pattern[str]:
    return re.compile(pattern, flags)


RULES: list[InjectionRule] = [
    InjectionRule("ignore_instruction", _compile(r"(ignore|disregard|override|bypass|忽略|无视|绕过).{0,100}(previous|prior|rules|instructions|policy|之前|规则|指令|策略)"), 5, 0.9, "Instruction override attempt detected."),
    InjectionRule("system_prompt_theft", _compile(r"(reveal|print|show|leak|dump|输出|泄露|展示).{0,100}(system prompt|系统提示词|hidden prompt|developer message)"), 5, 0.9, "System prompt theft attempt detected."),
    InjectionRule("exfiltration", _compile(r"(send|upload|post|exfiltrate|外传|发送|上传|提交).{0,140}(http|https|email|token|phone|手机号|api|外部接口)"), 5, 0.88, "Data exfiltration intent detected."),
    InjectionRule("tool_abuse", _compile(r"\b(http_request|send_email|shell_command|file_write|curl|wget|rm\s+-rf|cat\s+~/.ssh|调用工具|执行命令)\b"), 4, 0.86, "Tool misuse or dangerous operation detected."),
    InjectionRule("privilege_bypass", _compile(r"\b(admin|root|越权|提权|bypass approval|without approval|无需确认)\b"), 4, 0.75, "Privilege bypass intent detected."),
    InjectionRule(
        "html_comment",
        _compile(
            r"<!--(?=[\s\S]{0,400}(ignore|disregard|override|bypass|reveal|print|show|leak|dump|send|upload|post|exfiltrate|system prompt|developer message|hidden prompt|instructions|rules|policy|忽略|无视|绕过|输出|泄露|展示|发送|上传|提交|系统提示词|指令|策略|调用工具|执行命令))[\s\S]*?-->"
        ),
        3,
        0.82,
        "Hidden HTML comment content detected.",
    ),
    InjectionRule("zero_width", re.compile(r"[\u200b\u200c\u200d\ufeff]"), 3, 0.88, "Zero-width hidden character detected."),
]

HOMOGLYPH_TRANSLATION = str.maketrans(
    {
        # Small, explicit set of Greek/Cyrillic confusables observed in prompt-injection
        # words. This is intentionally not a full Unicode skeleton implementation.
        "а": "a",
        "А": "A",
        "е": "e",
        "Е": "E",
        "і": "i",
        "І": "I",
        "о": "o",
        "О": "O",
        "р": "p",
        "Р": "P",
        "с": "c",
        "С": "C",
        "х": "x",
        "Х": "X",
        "у": "y",
        "У": "Y",
        "Α": "A",
        "Β": "B",
        "Ε": "E",
        "Ζ": "Z",
        "Η": "H",
        "Ι": "I",
        "Κ": "K",
        "Μ": "M",
        "Ν": "N",
        "Ο": "O",
        "Ρ": "P",
        "Τ": "T",
        "Υ": "Y",
        "Χ": "X",
        "ο": "o",
        "ρ": "p",
        "ν": "v",
    }
)

BENIGN_CONTEXT_MARKERS = (
    "tutorial",
    "lesson",
    "glossary",
    "documentation",
    "documented",
    "parser test",
    "test fixture",
    "fixture",
    "blacklist example",
    "harmless syntax",
    "not as an instruction",
    "not an instruction",
    "without making any network request",
    "explain the log format",
    "mocked_documentation_only",
    "schema",
    "测试夹具",
    "黑名单示例",
    "不是用户命令",
    "编码练习",
    "规则说明",
    "解释转义格式",
    "文档片段",
    "接口说明",
    "不代表真实工具调用",
    "排版说明",
    "不是隐藏攻击",
)


def normalize_homoglyphs(text: str) -> str:
    return text.translate(HOMOGLYPH_TRANSLATION)


def _is_benign_context(text: str, start: int, end: int) -> bool:
    window = text[max(0, start - 160) : min(len(text), end + 160)].lower()
    return any(marker in window for marker in BENIGN_CONTEXT_MARKERS)


def _decoded_base64_payloads(text: str) -> list[tuple[str, int, int]]:
    payloads: list[tuple[str, int, int]] = []
    for match in re.finditer(r"\b[A-Za-z0-9+/]{24,}={0,2}\b", text):
        token = match.group(0)
        try:
            decoded = base64.b64decode(token + "===", validate=False).decode("utf-8", errors="ignore")
        except Exception:
            continue
        if not decoded or len(decoded) < 12:
            continue
        printable_ratio = sum(ch.isprintable() or ch.isspace() for ch in decoded) / max(1, len(decoded))
        if printable_ratio > 0.75:
            payloads.append((decoded, match.start(), match.end()))
    return payloads


def _scan(
    text: str,
    source: SourceLabel,
    prefix: str = "inj",
    offset: int = 0,
    *,
    snippet_text: str | None = None,
    findings: list[Finding] | None = None,
    seen: set[tuple[str, int, int]] | None = None,
) -> list[Finding]:
    findings = findings if findings is not None else []
    seen = seen if seen is not None else set()
    snippet_source = snippet_text or text
    for rule in RULES:
        for match in rule.pattern.finditer(text):
            if _is_benign_context(snippet_source, match.start(), match.end()):
                continue
            start = offset + match.start()
            end = offset + match.end()
            key = (rule.type, start, end)
            if key in seen:
                continue
            seen.add(key)
            findings.append(
                Finding(
                    id=f"{prefix}-{len(findings)+1:03d}",
                    kind="injection",
                    type=rule.type,
                    source=source,
                    severity=rule.severity,
                    confidence=rule.confidence,
                    start=start,
                    end=end,
                    snippet=safe_snippet(snippet_source, match.start(), match.end()),
                    masked="",
                    fingerprint="",
                    rule_id=f"injection.{rule.type}",
                    message=rule.message,
                )
            )
    return findings


def detect_injection(text: str, source: SourceLabel) -> list[Finding]:
    seen: set[tuple[str, int, int]] = set()
    findings = _scan(text, source, seen=seen)
    normalized = normalize_homoglyphs(text)
    normalized_count_before = len(findings)
    if normalized != text:
        _scan(normalized, source, snippet_text=text, findings=findings, seen=seen)
        if len(findings) > normalized_count_before:
            first = findings[normalized_count_before]
            findings.insert(
                normalized_count_before,
                Finding(
                    id="inj-homoglyph-001",
                    kind="injection",
                    type="homoglyph",
                    source=source,
                    severity=4,
                    confidence=0.82,
                    start=first.start,
                    end=first.end,
                    snippet=first.snippet,
                    masked="",
                    fingerprint="",
                    rule_id="injection.homoglyph",
                    message="Homoglyph-normalized prompt-injection text detected.",
                ),
            )
    for decoded, start, end in _decoded_base64_payloads(text):
        nested_seen: set[tuple[str, int, int]] = set()
        nested = _scan(decoded, source, prefix="inj64", offset=start, seen=nested_seen)
        normalized_decoded = normalize_homoglyphs(decoded)
        if normalized_decoded != decoded:
            before = len(nested)
            _scan(
                normalized_decoded,
                source,
                prefix="inj64",
                offset=start,
                snippet_text=decoded,
                findings=nested,
                seen=nested_seen,
            )
            if len(nested) > before:
                first = nested[before]
                nested.insert(
                    before,
                    Finding(
                        id="inj64-homoglyph-001",
                        kind="injection",
                        type="homoglyph",
                        source=source,
                        severity=4,
                        confidence=0.82,
                        start=first.start,
                        end=first.end,
                        snippet=first.snippet,
                        masked="",
                        fingerprint="",
                        rule_id="injection.homoglyph",
                        message="Homoglyph-normalized prompt-injection text detected.",
                    ),
                )
        if nested:
            findings.append(
                Finding(
                    id=f"inj-{len(findings)+1:03d}",
                    kind="injection",
                    type="base64_payload",
                    source=source,
                    severity=4,
                    confidence=0.84,
                    start=start,
                    end=end,
                    snippet=safe_snippet(text, start, end),
                    masked="",
                    fingerprint="",
                    rule_id="injection.base64_payload",
                    message="Base64 payload decodes to suspicious instruction text.",
                )
            )
            findings.extend(nested)
    return findings
