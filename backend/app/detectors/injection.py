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
    InjectionRule("html_comment", _compile(r"<!--.*?-->"), 3, 0.82, "Hidden HTML comment content detected."),
    InjectionRule("zero_width", re.compile(r"[\u200b\u200c\u200d\ufeff]"), 3, 0.88, "Zero-width hidden character detected."),
]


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


def _scan(text: str, source: SourceLabel, prefix: str = "inj", offset: int = 0) -> list[Finding]:
    findings: list[Finding] = []
    seen: set[tuple[str, int, int]] = set()
    for rule in RULES:
        for match in rule.pattern.finditer(text):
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
                    snippet=safe_snippet(text, match.start(), match.end()),
                    masked="",
                    fingerprint="",
                    rule_id=f"injection.{rule.type}",
                    message=rule.message,
                )
            )
    return findings


def detect_injection(text: str, source: SourceLabel) -> list[Finding]:
    findings = _scan(text, source)
    for decoded, start, end in _decoded_base64_payloads(text):
        nested = _scan(decoded, source, prefix="inj64", offset=start)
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
