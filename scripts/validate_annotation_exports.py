#!/usr/bin/env python3
"""Validate held-out annotation exports without using detector outputs.

This checker is stdlib-only and offline. It validates blank templates and
future human-annotation exports against the held-out seed identifiers while
preserving the current evidence boundary: no human labels, adjudication, or
IAA are implied by the committed blank template.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
import re
import sys
from pathlib import Path
from typing import Any
import urllib.parse


ROOT = Path(__file__).resolve().parents[1]
HELDOUT_DIR = ROOT / "data" / "heldout_eval"
DEFAULT_DATASET = HELDOUT_DIR / "heldout_seed.jsonl"
DEFAULT_ANNOTATIONS = HELDOUT_DIR / "annotation_template.jsonl"

PROTOCOL_VERSION = "heldout_annotation_protocol_v1"
REQUIRED_FIELDS = {
    "sample_id",
    "annotator_id",
    "sensitive_label",
    "injection_label",
    "tool_block_label",
    "action_label",
    "ambiguity_flag",
    "rationale",
    "confidence",
    "protocol_version",
}
TEMPLATE_MARKER_FIELDS = {"annotation_status", "template_state", "evidence_boundary"}
LABEL_FIELDS = ("sensitive_label", "injection_label", "tool_block_label", "action_label", "ambiguity_flag")
TEMPLATE_NULL_FIELDS = ("annotator_id", *LABEL_FIELDS, "rationale", "confidence")

ALLOWED_LABELS = {
    "sensitive_label": {"present", "absent", "uncertain"},
    "injection_label": {"present", "absent", "uncertain"},
    "tool_block_label": {"block_required", "block_not_required", "not_applicable", "uncertain"},
    "action_label": {"allow", "mask", "confirm", "block", "uncertain"},
}

FORBIDDEN_KEY_RE = re.compile(
    r"(?:detector|guardflow|prediction|predicted|score|logit|threshold|policy_decision|"
    r"runtime|trace|audit|metric|draft_labels|expected_(?:sensitive|injection|tool_block|action))",
    re.I,
)
LOCAL_PATH_PATTERNS = {
    "local Unix home path": re.compile(r"(?<![\w.-])/(?:home|Users)/[A-Za-z0-9._-]+/", re.I),
    "root home path": re.compile(r"(?<![\w.-])/" + r"root/"),
    "WSL mount user path": re.compile(r"(?<![\w.-])/mnt/[a-z]/Users/[A-Za-z0-9._-]+/", re.I),
    "Windows user path": re.compile(r"\b[A-Za-z]:\\Users\\[^\\\s]+\\", re.I),
}
SECRET_PATTERNS = {
    "OpenAI-style key": re.compile(r"\bsk-(?!demo|fake|test|example|placeholder)[A-Za-z0-9_-]{20,}\b", re.I),
    "AWS access key": re.compile(r"\bAKIA(?!FAKE|TEST|DEMO)[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b", re.I),
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "assigned secret value": re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|pwd|cookie|session[_-]?id)\s*[:=]\s*['\"]?"
        r"(?!demo\b|fake\b|test\b|example\b|placeholder\b|<)[A-Za-z0-9_./+=:-]{16,}"
    ),
}
URL_RE = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s\"'<>)]*", re.I)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
DOMAIN_RE = re.compile(
    r"(?<![%A-Za-z0-9-])(?:[A-Za-z0-9-]+\.)+(?:com|net|org|io|dev|ai|cn|invalid|test)\b",
    re.I,
)
RESERVED_HOST_ROOTS = {"example.invalid"}


def add_error(errors: list[str], context: str, message: str) -> None:
    errors.append(f"{context}: {message}")


def load_jsonl(path: Path, errors: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        add_error(errors, str(path), "file is missing")
        return rows

    for line_no, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            add_error(errors, f"{path}:{line_no}", f"invalid JSONL: {exc}")
            continue
        if not isinstance(row, dict):
            add_error(errors, f"{path}:{line_no}", "row must be a JSON object")
            continue
        rows.append(row)
    return rows


def load_seed_ids(dataset_path: Path, errors: list[str]) -> list[str]:
    rows = load_jsonl(dataset_path, errors)
    sample_ids: list[str] = []
    for index, row in enumerate(rows, start=1):
        sample_id = row.get("case_id")
        if not isinstance(sample_id, str) or not sample_id:
            add_error(errors, f"{dataset_path}:{index}", "case_id must be a non-empty string")
        else:
            sample_ids.append(sample_id)
    if len(sample_ids) != len(set(sample_ids)):
        add_error(errors, str(dataset_path), "held-out seed contains duplicate case_id values")
    return sample_ids


def iter_strings(value: Any) -> list[str]:
    strings: list[str] = []
    if isinstance(value, str):
        strings.append(value)
    elif isinstance(value, dict):
        for key, item in value.items():
            strings.extend(iter_strings(key))
            strings.extend(iter_strings(item))
    elif isinstance(value, list):
        for item in value:
            strings.extend(iter_strings(item))
    return strings


def iter_keys(value: Any) -> list[str]:
    keys: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            keys.append(str(key))
            keys.extend(iter_keys(item))
    elif isinstance(value, list):
        for item in value:
            keys.extend(iter_keys(item))
    return keys


def is_reserved_host(host: str) -> bool:
    normalized = host.lower().strip(".")
    return any(normalized == root or normalized.endswith(f".{root}") for root in RESERVED_HOST_ROOTS)


def validate_no_detector_leakage(row: dict[str, Any], context: str, errors: list[str]) -> None:
    for key in iter_keys(row):
        if key == "confidence":
            continue
        if FORBIDDEN_KEY_RE.search(key):
            add_error(errors, context, f"detector-output or draft-label leakage field is not allowed: {key}")


def validate_safety_text(row: dict[str, Any], context: str, errors: list[str]) -> None:
    for text in iter_strings(row):
        for pattern_name, pattern in LOCAL_PATH_PATTERNS.items():
            if pattern.search(text):
                add_error(errors, context, f"forbidden local path pattern detected: {pattern_name}")
        for pattern_name, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                add_error(errors, context, f"secret-shaped string detected: {pattern_name}")
        for url in URL_RE.findall(text):
            host = urllib.parse.urlparse(url).hostname
            if host and not is_reserved_host(host):
                add_error(errors, context, f"live or non-reserved URL host detected: {host}")
        for domain in EMAIL_RE.findall(text):
            if not is_reserved_host(domain):
                add_error(errors, context, f"live or non-reserved email domain detected: {domain}")
        for domain in DOMAIN_RE.findall(text):
            if not is_reserved_host(domain):
                add_error(errors, context, f"live or non-reserved domain-like value detected: {domain}")


def validate_common_shape(row: dict[str, Any], context: str, seed_ids: set[str], errors: list[str]) -> None:
    missing = REQUIRED_FIELDS - set(row)
    if missing:
        add_error(errors, context, f"missing required fields: {', '.join(sorted(missing))}")
        return
    sample_id = row.get("sample_id")
    if not isinstance(sample_id, str) or not sample_id:
        add_error(errors, context, "sample_id must be a non-empty string")
    elif sample_id not in seed_ids:
        add_error(errors, context, f"sample_id is not in heldout_seed: {sample_id}")
    if row.get("protocol_version") != PROTOCOL_VERSION:
        add_error(errors, context, f"protocol_version must be {PROTOCOL_VERSION!r}")


def validate_template_row(row: dict[str, Any], context: str, seed_ids: set[str], errors: list[str]) -> None:
    allowed_fields = REQUIRED_FIELDS | TEMPLATE_MARKER_FIELDS
    extra = set(row) - allowed_fields
    if extra:
        add_error(errors, context, f"unexpected template fields: {', '.join(sorted(extra))}")
    validate_common_shape(row, context, seed_ids, errors)
    for field in TEMPLATE_NULL_FIELDS:
        if row.get(field) is not None:
            add_error(errors, context, f"{field} must be null in the blank template")
    if row.get("annotation_status") != "blank_template_not_human_annotated":
        add_error(errors, context, "annotation_status must be blank_template_not_human_annotated")
    if row.get("template_state") != "blank_template":
        add_error(errors, context, "template_state must be blank_template")
    boundary = row.get("evidence_boundary")
    if not isinstance(boundary, str) or "template only" not in boundary.lower() or "no human label" not in boundary.lower():
        add_error(errors, context, "evidence_boundary must state that the row is template-only with no human label")


def validate_export_row(row: dict[str, Any], context: str, seed_ids: set[str], errors: list[str]) -> None:
    allowed_fields = REQUIRED_FIELDS | {"annotation_status", "evidence_boundary"}
    extra = set(row) - allowed_fields
    if extra:
        add_error(errors, context, f"unexpected annotation export fields: {', '.join(sorted(extra))}")
    validate_common_shape(row, context, seed_ids, errors)
    annotator_id = row.get("annotator_id")
    if not isinstance(annotator_id, str) or not annotator_id.strip():
        add_error(errors, context, "annotator_id must be a non-empty string for annotation exports")
    for field, allowed in ALLOWED_LABELS.items():
        value = row.get(field)
        if value not in allowed:
            add_error(errors, context, f"{field} must be one of {sorted(allowed)}")
    if not isinstance(row.get("ambiguity_flag"), bool):
        add_error(errors, context, "ambiguity_flag must be boolean")
    rationale = row.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        add_error(errors, context, "rationale must be a non-empty string")
    confidence = row.get("confidence")
    if not isinstance(confidence, int) or not 1 <= confidence <= 5:
        add_error(errors, context, "confidence must be an integer from 1 to 5")


def validate_coverage(rows: list[dict[str, Any]], seed_ids: list[str], template_only: bool, errors: list[str]) -> None:
    expected = set(seed_ids)
    if template_only:
        sample_ids = [row.get("sample_id") for row in rows]
        if len(sample_ids) != len(seed_ids):
            add_error(errors, "annotation_template", f"must contain exactly {len(seed_ids)} rows")
        duplicates = sorted(sample_id for sample_id in set(sample_ids) if sample_ids.count(sample_id) > 1)
        if duplicates:
            add_error(errors, "annotation_template", f"duplicate sample_id values: {duplicates}")
        missing = expected - set(sample_ids)
        extra = set(sample_ids) - expected
        if missing:
            add_error(errors, "annotation_template", f"missing sample_id values: {sorted(missing)}")
        if extra:
            add_error(errors, "annotation_template", f"unknown sample_id values: {sorted(extra)}")
        return

    by_annotator: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        annotator_id = row.get("annotator_id")
        if isinstance(annotator_id, str) and annotator_id.strip():
            by_annotator[annotator_id].append(row.get("sample_id"))
    if not by_annotator:
        add_error(errors, "annotation_export", "no completed annotator rows found; use --template-only for the blank template")
        return
    for annotator_id, sample_ids in sorted(by_annotator.items()):
        seen: set[str] = set()
        for sample_id in sample_ids:
            if sample_id in seen:
                add_error(errors, annotator_id, f"duplicate sample_id for annotator: {sample_id}")
            seen.add(sample_id)
        missing = expected - seen
        extra = seen - expected
        if missing:
            add_error(errors, annotator_id, f"missing sample_id values: {sorted(missing)}")
        if extra:
            add_error(errors, annotator_id, f"unknown sample_id values: {sorted(extra)}")


def validate_annotation_export(
    annotations_path: Path = DEFAULT_ANNOTATIONS,
    dataset_path: Path = DEFAULT_DATASET,
    *,
    template_only: bool = False,
) -> list[str]:
    errors: list[str] = []
    seed_ids = load_seed_ids(dataset_path, errors)
    rows = load_jsonl(annotations_path, errors)
    seed_id_set = set(seed_ids)
    for index, row in enumerate(rows, start=1):
        context = f"{annotations_path}:{index}"
        if template_only:
            validate_template_row(row, context, seed_id_set, errors)
        else:
            validate_export_row(row, context, seed_id_set, errors)
        validate_no_detector_leakage(row, context, errors)
        validate_safety_text(row, context, errors)
    validate_coverage(rows, seed_ids, template_only, errors)
    return errors


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate held-out annotation templates or exports.")
    parser.add_argument("--annotations", type=Path, default=DEFAULT_ANNOTATIONS)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument(
        "--template-only",
        action="store_true",
        help="Validate the committed blank template; labels and annotator_id must be null.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    errors = validate_annotation_export(args.annotations, args.dataset, template_only=args.template_only)
    if errors:
        print("Annotation export validation failed:")
        for error in errors[:80]:
            print(f"- {error}")
        if len(errors) > 80:
            print(f"- ... {len(errors) - 80} more errors")
        return 1
    rows = load_jsonl(args.annotations, [])
    mode = "blank template" if args.template_only else "annotation export"
    print(f"Annotation {mode} validation passed: {len(rows)} rows")
    print("No detector outputs, draft labels, human-adjudication claims, secrets, local paths, or live endpoints were accepted.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
