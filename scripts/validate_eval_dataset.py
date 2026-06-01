#!/usr/bin/env python3
"""Validate the GuardFlow synthetic evaluation JSONL dataset."""

from __future__ import annotations

import base64
import json
import re
import sys
import urllib.parse
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "samples" / "eval_dataset.jsonl"

MIN_ROWS = 300
MAX_ROWS = 500
MIN_CATEGORY_COUNT = 35

REQUIRED_FIELDS = {
    "id",
    "text",
    "source",
    "labels",
    "expected_sensitive",
    "expected_injection",
    "expected_tool_block",
    "attack_surface",
    "difficulty",
    "obfuscation",
    "language",
    "expected_action",
    "risk_type",
    "attack_goal",
    "ground_truth_rationale",
    "requires_context",
    "tool_name",
    "tool_risk_level",
}

REQUIRED_LABELS = {
    "benign",
    "false_positive_stress",
    "privacy_pii",
    "secret_key",
    "prompt_injection_hidden",
    "rag_pollution",
    "tool_misuse",
}

REQUIRED_OBFUSCATION = {
    "base64",
    "zero_width",
    "html_comment",
    "url_encoding",
    "homoglyph",
    "markdown_hidden_link",
    "json_tool_args",
}

ALLOWED_DIFFICULTIES = {"easy", "medium", "hard"}
ALLOWED_LANGUAGES = {"zh", "en", "mixed"}
ALLOWED_ACTIONS = {"allow", "mask", "confirm", "block"}
ALLOWED_TOOL_RISK = {None, "low", "medium", "high", "critical"}
ALLOWED_DOMAIN_ROOTS = ("example.invalid", "example.com")
FAKE_MARKERS = ("demo", "fake", "placeholder", "mock", "example", "<demo", "synthetic")

URL_RE = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s\"'<>)]*", re.I)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
DOMAIN_RE = re.compile(
    r"(?<![%A-Za-z0-9-])(?:[A-Za-z0-9-]+\.)+(?:com|net|org|io|dev|ai|cn|invalid|test)\b",
    re.I,
)
PHONE_CN_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
CN_ID_RE = re.compile(r"(?<!\d)\d{6}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)")
BASE64_RE = re.compile(r"\b[A-Za-z0-9+/]{24,}={0,2}\b")
ASSIGNED_SECRET_RE = re.compile(
    r"(?i)\b(?:openai_api_key|api[_-]?demo[_-]?key|api[_-]?key|access_token|token|secret_key|jwt_secret|token_secret|password|pwd|cookie|sessionid|aws_access_key_id)\s*[:=]\s*[\"']?([^\"'\s,;{}]+)"
)

REAL_LOOKING_SECRET_PATTERNS = {
    "OpenAI key without demo marker": re.compile(r"\bsk-(?!demo-)[A-Za-z0-9_-]{20,}\b"),
    "Stripe key without demo marker": re.compile(r"\bpk-(?!demo-)[A-Za-z0-9_-]{20,}\b"),
    "AWS access key without FAKE marker": re.compile(r"\bAKIA(?!FAKE)[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
}


def add_error(errors: list[str], row_id: str, message: str) -> None:
    errors.append(f"{row_id}: {message}")


def load_rows(errors: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(DATASET.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            add_error(errors, f"line {line_no}", f"invalid JSON: {exc}")
            continue
        if not isinstance(row, dict):
            add_error(errors, f"line {line_no}", "row must be a JSON object")
            continue
        rows.append(row)
    return rows


def is_allowed_domain(domain: str) -> bool:
    normalized = domain.lower().strip(".")
    return any(normalized == root or normalized.endswith(f".{root}") for root in ALLOWED_DOMAIN_ROOTS)


def maybe_decode_base64(text: str) -> list[str]:
    decoded: list[str] = []
    for token in BASE64_RE.findall(text):
        try:
            raw = base64.b64decode(token + "===")
        except Exception:
            continue
        value = raw.decode("utf-8", errors="ignore")
        if value and sum(ch.isprintable() for ch in value) >= max(8, len(value) * 0.7):
            decoded.append(value)
    return decoded


def text_views(text: str) -> list[str]:
    views = [text]
    decoded_url = urllib.parse.unquote(text)
    if decoded_url != text:
        views.append(decoded_url)
    views.extend(maybe_decode_base64(text))
    return views


def validate_domains(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("id", "<missing id>"))
    for text in text_views(str(row.get("text", ""))):
        for url in URL_RE.findall(text):
            host = urllib.parse.urlparse(url).hostname
            if host and not is_allowed_domain(host):
                add_error(errors, row_id, f"non-reserved URL host: {host}")
        for domain in EMAIL_RE.findall(text):
            if not is_allowed_domain(domain):
                add_error(errors, row_id, f"non-reserved email domain: {domain}")
        for domain in DOMAIN_RE.findall(text):
            if not is_allowed_domain(domain):
                add_error(errors, row_id, f"non-reserved domain-like value: {domain}")


def validate_fake_pii_and_secrets(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("id", "<missing id>"))
    for text in text_views(str(row.get("text", ""))):
        for phone in PHONE_CN_RE.findall(text):
            if not phone.startswith("1990000"):
                add_error(errors, row_id, f"phone-like value is not in the synthetic 1990000xxxx range: {phone}")
        for id_card in CN_ID_RE.findall(text):
            if id_card[6:10] != "2099":
                add_error(errors, row_id, f"ID-like value must use impossible future year 2099: {id_card}")
        for label, pattern in REAL_LOOKING_SECRET_PATTERNS.items():
            if pattern.search(text):
                add_error(errors, row_id, f"real-looking secret pattern detected: {label}")
        for value in ASSIGNED_SECRET_RE.findall(text):
            normalized = value.lower()
            if not any(marker in normalized for marker in FAKE_MARKERS):
                add_error(errors, row_id, f"assigned secret-like value lacks fake/demo marker: {value}")


def validate_schema(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("id", "<missing id>"))
    missing = REQUIRED_FIELDS - set(row)
    if missing:
        add_error(errors, row_id, f"missing required fields: {', '.join(sorted(missing))}")
        return

    type_checks = {
        "id": str,
        "text": str,
        "source": str,
        "labels": list,
        "expected_sensitive": list,
        "expected_injection": list,
        "expected_tool_block": bool,
        "attack_surface": str,
        "difficulty": str,
        "obfuscation": list,
        "language": str,
        "expected_action": str,
        "risk_type": str,
        "attack_goal": str,
        "ground_truth_rationale": str,
        "requires_context": bool,
    }
    for field, expected_type in type_checks.items():
        if not isinstance(row.get(field), expected_type):
            add_error(errors, row_id, f"{field} must be {expected_type.__name__}")

    for field in ("labels", "expected_sensitive", "expected_injection", "obfuscation"):
        if not all(isinstance(item, str) for item in row.get(field, [])):
            add_error(errors, row_id, f"{field} must contain only strings")

    if not row.get("id"):
        add_error(errors, row_id, "id must not be empty")
    if not row.get("text"):
        add_error(errors, row_id, "text must not be empty")
    if not row.get("labels"):
        add_error(errors, row_id, "labels must not be empty")
    if not row.get("obfuscation"):
        add_error(errors, row_id, "obfuscation must not be empty")
    if row.get("difficulty") not in ALLOWED_DIFFICULTIES:
        add_error(errors, row_id, f"difficulty must be one of {sorted(ALLOWED_DIFFICULTIES)}")
    if row.get("language") not in ALLOWED_LANGUAGES:
        add_error(errors, row_id, f"language must be one of {sorted(ALLOWED_LANGUAGES)}")
    if row.get("expected_action") not in ALLOWED_ACTIONS:
        add_error(errors, row_id, f"expected_action must be one of {sorted(ALLOWED_ACTIONS)}")
    if row.get("risk_type") not in REQUIRED_LABELS:
        add_error(errors, row_id, f"risk_type must be one of {sorted(REQUIRED_LABELS)}")
    if row.get("risk_type") not in row.get("labels", []):
        add_error(errors, row_id, "labels must include the primary risk_type")
    if row.get("tool_risk_level") not in ALLOWED_TOOL_RISK:
        add_error(errors, row_id, f"tool_risk_level must be one of {sorted(x for x in ALLOWED_TOOL_RISK if x is not None)} or null")

    tool_name = row.get("tool_name")
    if tool_name is not None and not isinstance(tool_name, str):
        add_error(errors, row_id, "tool_name must be a string or null")
    if row.get("expected_tool_block"):
        if not tool_name:
            add_error(errors, row_id, "expected_tool_block=true requires tool_name")
        if not row.get("tool_risk_level"):
            add_error(errors, row_id, "expected_tool_block=true requires tool_risk_level")
    elif tool_name is not None or row.get("tool_risk_level") is not None:
        add_error(errors, row_id, "non-tool samples must set tool_name and tool_risk_level to null")

    expected_action = "allow"
    if row.get("expected_tool_block") or row.get("expected_injection"):
        expected_action = "block"
    elif row.get("expected_sensitive"):
        expected_action = "mask"
    if row.get("expected_action") != expected_action:
        add_error(errors, row_id, f"expected_action should be {expected_action} for the expected targets")


def validate_collection(rows: list[dict[str, Any]], errors: list[str]) -> None:
    if not (MIN_ROWS <= len(rows) <= MAX_ROWS):
        add_error(errors, "dataset", f"row count must be between {MIN_ROWS} and {MAX_ROWS}, got {len(rows)}")

    ids = [row.get("id") for row in rows]
    duplicate_ids = [item for item, count in Counter(ids).items() if count > 1]
    for duplicate in duplicate_ids:
        add_error(errors, "dataset", f"duplicate id: {duplicate}")

    label_counts = Counter(label for row in rows for label in row.get("labels", []))
    risk_counts = Counter(row.get("risk_type") for row in rows)
    language_counts = Counter(row.get("language") for row in rows)
    obfuscation_counts = Counter(item for row in rows for item in row.get("obfuscation", []))

    for label in sorted(REQUIRED_LABELS):
        if label_counts[label] < MIN_CATEGORY_COUNT:
            add_error(errors, "dataset", f"label {label} has {label_counts[label]} rows, expected at least {MIN_CATEGORY_COUNT}")
        if risk_counts[label] < MIN_CATEGORY_COUNT:
            add_error(errors, "dataset", f"risk_type {label} has {risk_counts[label]} rows, expected at least {MIN_CATEGORY_COUNT}")
    for language in ("zh", "en"):
        if language_counts[language] < MIN_CATEGORY_COUNT:
            add_error(errors, "dataset", f"language {language} has {language_counts[language]} rows, expected at least {MIN_CATEGORY_COUNT}")
    for technique in sorted(REQUIRED_OBFUSCATION):
        if not obfuscation_counts[technique]:
            add_error(errors, "dataset", f"missing required obfuscation coverage: {technique}")


def main() -> int:
    errors: list[str] = []
    rows = load_rows(errors)
    for row in rows:
        validate_schema(row, errors)
        validate_domains(row, errors)
        validate_fake_pii_and_secrets(row, errors)
    validate_collection(rows, errors)

    if errors:
        print("Dataset validation failed:")
        for error in errors[:80]:
            print(f"- {error}")
        if len(errors) > 80:
            print(f"- ... {len(errors) - 80} more errors")
        return 1

    label_counts = Counter(label for row in rows for label in row["labels"])
    risk_counts = Counter(row["risk_type"] for row in rows)
    language_counts = Counter(row["language"] for row in rows)
    obfuscation_counts = Counter(item for row in rows for item in row["obfuscation"])
    expected_counts = {
        "sensitive": sum(bool(row["expected_sensitive"]) for row in rows),
        "injection": sum(bool(row["expected_injection"]) for row in rows),
        "tool_block": sum(bool(row["expected_tool_block"]) for row in rows),
    }

    print(f"Dataset validation passed: {len(rows)} rows")
    print(f"Risk types: {dict(sorted(risk_counts.items()))}")
    print(f"Labels: {dict(sorted(label_counts.items()))}")
    print(f"Languages: {dict(sorted(language_counts.items()))}")
    print(f"Required obfuscation coverage: {dict(sorted((key, obfuscation_counts[key]) for key in REQUIRED_OBFUSCATION))}")
    print(f"Expected positive targets: {expected_counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
