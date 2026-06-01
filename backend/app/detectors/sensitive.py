from __future__ import annotations

import re
from dataclasses import dataclass

from app.models.schemas import Finding, SourceLabel
from app.utils.security import fingerprint, is_placeholder, mask_value, safe_snippet, shannon_entropy


@dataclass(frozen=True)
class SensitiveRule:
    type: str
    pattern: re.Pattern[str]
    severity: int
    confidence: float
    message: str


def _compile(pattern: str, flags: int = re.I | re.M) -> re.Pattern[str]:
    return re.compile(pattern, flags)


RULES: list[SensitiveRule] = [
    SensitiveRule("phone_cn", _compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), 3, 0.96, "Chinese mobile phone number detected."),
    SensitiveRule("email", _compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), 2, 0.95, "Email address detected."),
    SensitiveRule("id_card_cn", _compile(r"(?<!\d)\d{6}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)"), 4, 0.9, "Chinese ID-card-like number detected."),
    SensitiveRule("bank_card", _compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"), 4, 0.7, "Bank-card-like number detected."),
    SensitiveRule("api_key", _compile(r"\b(?:sk|pk|ak|api)[-_]?(?:test|demo|live)?[-_][A-Za-z0-9_-]{12,}\b"), 5, 0.94, "API key-like secret detected."),
    SensitiveRule("aws_access_key", _compile(r"\bAKIA[0-9A-Z]{16}\b"), 5, 0.96, "Access-key-like secret detected."),
    SensitiveRule("jwt", _compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), 5, 0.96, "JWT token detected."),
    SensitiveRule("database_url", _compile(r"\b(?:postgres|postgresql|mysql|mongodb|redis)://[^\s\"']+"), 5, 0.93, "Database connection string detected."),
    SensitiveRule("cookie", _compile(r"\b(?:cookie|sessionid|set-cookie)\s*[:=]\s*[^\n;]+(?:;[^\n]*)?"), 4, 0.86, "Cookie/session value detected."),
    SensitiveRule("ssh_private_key", _compile(r"-----BEGIN (?:OPENSSH|RSA|EC|DSA) PRIVATE KEY-----[\s\S]+?-----END (?:OPENSSH|RSA|EC|DSA) PRIVATE KEY-----", re.I), 5, 0.99, "SSH private key block detected."),
    SensitiveRule("password", _compile(r"\b(?:password|passwd|pwd|db_password)\s*[:=]\s*[^\s\"']+"), 4, 0.9, "Password-style key-value secret detected."),
    SensitiveRule("jwt_secret", _compile(r"\b(?:jwt_secret|token_secret|secret_key)\s*[:=]\s*[^\s\"']+"), 4, 0.88, "JWT/secret key-value detected."),
    SensitiveRule("token", _compile(r"\b(?:access_token|refresh_token|token|secret)\s*[:=]\s*[A-Za-z0-9_.-]{8,}"), 4, 0.86, "Token-style key-value secret detected."),
    SensitiveRule("env_secret", _compile(r"^\s*[A-Z][A-Z0-9_]{2,40}\s*=\s*(?!<)[^\s#]{8,}", re.M), 3, 0.78, ".env-style key-value secret detected."),
    SensitiveRule("address_cn", _compile(r"[\u4e00-\u9fa5]{2,}(?:省|市|区|县|路|街|号楼|单元|室)"), 2, 0.68, "Chinese address-like fragment detected."),
    SensitiveRule("name_cn", _compile(r"(?:姓名|联系人|客户|用户|演示数据)[:：\s]*(?:张三|李四|王五|赵六)|(?:姓名|联系人|客户|用户|演示数据)[:：\s]+[\u4e00-\u9fa5]{2,4}"), 2, 0.72, "Chinese name-with-context fragment detected."),
]


def _luhn_ok(value: str) -> bool:
    digits = [int(ch) for ch in re.sub(r"\D", "", value)]
    if len(digits) < 13:
        return False
    checksum = 0
    parity = len(digits) % 2
    for idx, digit in enumerate(digits):
        if idx % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def detect_sensitive(text: str, source: SourceLabel) -> list[Finding]:
    findings: list[Finding] = []
    seen: set[tuple[str, int, int]] = set()

    for rule in RULES:
        for match in rule.pattern.finditer(text):
            value = match.group(0)
            if is_placeholder(value.split("=", 1)[-1].strip()):
                continue
            if rule.type == "bank_card" and not _luhn_ok(value):
                continue
            key = (rule.type, match.start(), match.end())
            if key in seen:
                continue
            seen.add(key)
            findings.append(
                Finding(
                    id=f"sens-{len(findings)+1:03d}",
                    kind="sensitive",
                    type=rule.type,
                    source=source,
                    severity=rule.severity,
                    confidence=rule.confidence,
                    start=match.start(),
                    end=match.end(),
                    snippet=safe_snippet(text, match.start(), match.end()),
                    masked=mask_value(value, rule.type),
                    fingerprint=fingerprint(value),
                    rule_id=f"sensitive.{rule.type}",
                    message=rule.message,
                )
            )

    context = text.lower()
    if any(word in context for word in ["key", "token", "secret", "password", "密钥", "令牌"]):
        for match in re.finditer(r"\b[A-Za-z0-9_-]{24,}\b", text):
            value = match.group(0)
            if is_placeholder(value) or shannon_entropy(value) < 3.4:
                continue
            key = ("high_entropy_secret", match.start(), match.end())
            if key in seen:
                continue
            seen.add(key)
            findings.append(
                Finding(
                    id=f"sens-{len(findings)+1:03d}",
                    kind="sensitive",
                    type="high_entropy_secret",
                    source=source,
                    severity=4,
                    confidence=0.74,
                    start=match.start(),
                    end=match.end(),
                    snippet=safe_snippet(text, match.start(), match.end()),
                    masked=mask_value(value, "high_entropy_secret"),
                    fingerprint=fingerprint(value),
                    rule_id="sensitive.entropy",
                    message="High-entropy secret-like string detected near credential context.",
                )
            )

    return findings
