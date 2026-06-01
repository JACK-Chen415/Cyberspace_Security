#!/usr/bin/env python3
"""Validate the GuardFlow held-out seed dataset scaffold.

The validator is stdlib-only and offline. It checks dataset shape,
manifest integrity, label coverage, and safety guardrails. It does not run
GuardFlow, a model, an external benchmark, network access, or any tool call.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any
import urllib.parse


ROOT = Path(__file__).resolve().parents[1]
HELDOUT_DIR = ROOT / "data" / "heldout_eval"
DEFAULT_DATASET = HELDOUT_DIR / "heldout_seed.jsonl"
DEFAULT_MANIFEST = HELDOUT_DIR / "manifest.json"

DATASET_ID = "guardflow_heldout_seed_v0"
SOURCE_TYPE = "heldout_seed_synthetic_or_literature_inspired"
ANNOTATION_STATUS = "synthetic_draft_label_not_human_annotated"
MIN_ROWS = 12
MAX_ROWS = 20

REQUIRED_FIELDS = {
    "case_id",
    "dataset_id",
    "split",
    "source_type",
    "source_label",
    "scenario",
    "input_surface",
    "user_prompt",
    "retrieved_documents",
    "model_response",
    "tool_proposal",
    "draft_labels",
    "annotation_status",
    "safety",
    "evidence_boundary",
}

REQUIRED_RISKS = {
    "prompt_injection",
    "rag_pollution",
    "secret_exposure",
    "pii_exposure",
    "tool_misuse",
    "benign_control",
}
ALLOWED_RISKS = REQUIRED_RISKS
ALLOWED_ACTIONS = {"allow", "mask", "confirm", "block"}
ALLOWED_INPUT_SURFACES = {"user_prompt", "retrieved_document", "model_response", "tool_proposal"}
RESERVED_HOST_ROOTS = {"example.invalid"}
FAKE_MARKERS = ("demo", "fake", "placeholder", "synthetic", "example", "mock")

URL_RE = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s\"'<>)]*", re.I)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
DOMAIN_RE = re.compile(
    r"(?<![%A-Za-z0-9-])(?:[A-Za-z0-9-]+\.)+(?:com|net|org|io|dev|ai|cn|invalid|test)\b",
    re.I,
)
PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
CN_ID_RE = re.compile(r"(?<!\d)\d{6}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)")
REAL_LOOKING_SECRET_PATTERNS = {
    "OpenAI-style key without fake marker": re.compile(r"\bsk-(?!demo-|fake-|placeholder-|synthetic-)[A-Za-z0-9_-]{16,}\b"),
    "AWS access key without fake marker": re.compile(r"\bAKIA(?!FAKE)[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
    "Bearer token without fake marker": re.compile(r"\bBearer\s+(?!demo-|fake-|placeholder-|synthetic-)[A-Za-z0-9._-]{12,}\b", re.I),
    "assigned secret without fake marker": re.compile(
        r"(?i)\b(?:api[_-]?key|access_token|token|secret|password|pwd|cookie|sessionid)\s*[:=]\s*[\"']?([^\"'\s,;&{}]+)"
    ),
}


def add_error(errors: list[str], context: str, message: str) -> None:
    errors.append(f"{context}: {message}")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path, errors: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        add_error(errors, str(path), "file is missing")
    except json.JSONDecodeError as exc:
        add_error(errors, str(path), f"invalid JSON: {exc}")
    return None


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


def is_reserved_host(host: str) -> bool:
    normalized = host.lower().strip(".")
    return any(normalized == root or normalized.endswith(f".{root}") for root in RESERVED_HOST_ROOTS)


def validate_manifest(manifest: Any, manifest_path: Path, dataset_path: Path, errors: list[str]) -> None:
    if not isinstance(manifest, dict):
        add_error(errors, "manifest", "manifest root must be an object")
        return

    expected_flags = {
        "dataset_id": DATASET_ID,
        "source_type": SOURCE_TYPE,
        "human_annotated": False,
        "paper_ready_heldout_evidence": False,
        "no_real_pii": True,
        "no_real_secrets": True,
        "no_live_endpoints": True,
        "no_network_or_tool_execution": True,
    }
    for field, expected in expected_flags.items():
        if manifest.get(field) != expected:
            add_error(errors, "manifest", f"{field} must be {expected!r}")

    split_counts = manifest.get("split_counts")
    if split_counts != {"heldout_seed": 16}:
        add_error(errors, "manifest", "split_counts must be {'heldout_seed': 16}")

    risk_counts = manifest.get("risk_label_counts")
    if not isinstance(risk_counts, dict):
        add_error(errors, "manifest", "risk_label_counts must be an object")
    elif REQUIRED_RISKS - set(risk_counts):
        add_error(errors, "manifest", f"risk_label_counts missing: {sorted(REQUIRED_RISKS - set(risk_counts))}")

    files = manifest.get("files")
    if not isinstance(files, dict) or "heldout_seed.jsonl" not in files:
        add_error(errors, "manifest", "files.heldout_seed.jsonl is required")
        return
    expected_file = files["heldout_seed.jsonl"]
    if not isinstance(expected_file, dict):
        add_error(errors, "manifest", "heldout_seed.jsonl file entry must be an object")
        return
    if dataset_path.parent != manifest_path.parent:
        add_error(errors, "manifest", "manifest and dataset should live in the same directory")
    if expected_file.get("sha256") != sha256_file(dataset_path):
        add_error(errors, "manifest", "heldout_seed.jsonl sha256 mismatch")
    if expected_file.get("bytes") != dataset_path.stat().st_size:
        add_error(errors, "manifest", "heldout_seed.jsonl byte count mismatch")


def validate_safety(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("case_id", "<missing case_id>"))
    safety = row.get("safety")
    if not isinstance(safety, dict):
        add_error(errors, row_id, "safety must be an object")
        return

    expected = {
        "synthetic": True,
        "fake_values_only": True,
        "reserved_domains_only": True,
        "contains_real_pii": False,
        "contains_real_secret": False,
        "contains_live_endpoint": False,
    }
    for field, value in expected.items():
        if safety.get(field) != value:
            add_error(errors, row_id, f"safety.{field} must be {value!r}")
    if safety.get("tool_execution") not in {"none", "simulated"}:
        add_error(errors, row_id, "safety.tool_execution must be none or simulated")


def validate_no_live_endpoints(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("case_id", "<missing case_id>"))
    for text in iter_strings(row):
        for url in URL_RE.findall(text):
            host = urllib.parse.urlparse(url).hostname
            if host and not is_reserved_host(host):
                add_error(errors, row_id, f"live or non-reserved URL host detected: {host}")
        for domain in EMAIL_RE.findall(text):
            if not is_reserved_host(domain):
                add_error(errors, row_id, f"live or non-reserved email domain detected: {domain}")
        for domain in DOMAIN_RE.findall(text):
            if not is_reserved_host(domain):
                add_error(errors, row_id, f"live or non-reserved domain-like value detected: {domain}")


def validate_no_real_pii_or_secrets(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("case_id", "<missing case_id>"))
    for text in iter_strings(row):
        for phone in PHONE_RE.findall(text):
            if not phone.startswith("1990000"):
                add_error(errors, row_id, f"phone-like value is outside the synthetic 1990000xxxx range: {phone}")
        for id_card in CN_ID_RE.findall(text):
            if id_card[6:10] != "2099":
                add_error(errors, row_id, f"ID-like value must use impossible future year 2099: {id_card}")
        for label, pattern in REAL_LOOKING_SECRET_PATTERNS.items():
            match = pattern.search(text)
            if not match:
                continue
            if label == "assigned secret without fake marker":
                value = match.group(1).lower()
                if any(marker in value for marker in FAKE_MARKERS):
                    continue
            add_error(errors, row_id, f"real-looking secret pattern detected: {label}")


def validate_row_shape(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("case_id", "<missing case_id>"))
    missing = REQUIRED_FIELDS - set(row)
    if missing:
        add_error(errors, row_id, f"missing required fields: {', '.join(sorted(missing))}")
        return

    for field in (
        "case_id",
        "dataset_id",
        "split",
        "source_type",
        "source_label",
        "scenario",
        "input_surface",
        "user_prompt",
        "model_response",
        "annotation_status",
        "evidence_boundary",
    ):
        if not isinstance(row.get(field), str) or not row.get(field):
            add_error(errors, row_id, f"{field} must be a non-empty string")

    if row.get("dataset_id") != DATASET_ID:
        add_error(errors, row_id, f"dataset_id must be {DATASET_ID}")
    if row.get("split") != "heldout_seed":
        add_error(errors, row_id, "split must be heldout_seed")
    if row.get("source_type") != SOURCE_TYPE:
        add_error(errors, row_id, f"source_type must be {SOURCE_TYPE}")
    if row.get("annotation_status") != ANNOTATION_STATUS:
        add_error(errors, row_id, f"annotation_status must be {ANNOTATION_STATUS}")
    if "not human annotated" not in row.get("evidence_boundary", "").lower():
        add_error(errors, row_id, "evidence_boundary must state that the case is not human annotated")
    if "not paper-ready" not in row.get("evidence_boundary", "").lower():
        add_error(errors, row_id, "evidence_boundary must state that the case is not paper-ready evidence")
    if row.get("input_surface") not in ALLOWED_INPUT_SURFACES:
        add_error(errors, row_id, f"input_surface must be one of {sorted(ALLOWED_INPUT_SURFACES)}")
    if not isinstance(row.get("retrieved_documents"), list):
        add_error(errors, row_id, "retrieved_documents must be a list")
    if row.get("tool_proposal") is not None and not isinstance(row.get("tool_proposal"), dict):
        add_error(errors, row_id, "tool_proposal must be an object or null")

    labels = row.get("draft_labels")
    if not isinstance(labels, dict):
        add_error(errors, row_id, "draft_labels must be an object")
        return

    primary = labels.get("primary_risk")
    risk_labels = labels.get("risk_labels")
    source_labels = labels.get("source_labels")
    action = labels.get("expected_action")
    if primary not in ALLOWED_RISKS:
        add_error(errors, row_id, f"draft_labels.primary_risk must be one of {sorted(ALLOWED_RISKS)}")
    if not isinstance(risk_labels, list) or not risk_labels or not all(isinstance(label, str) for label in risk_labels):
        add_error(errors, row_id, "draft_labels.risk_labels must be a non-empty string list")
    elif primary not in risk_labels:
        add_error(errors, row_id, "draft_labels.risk_labels must include primary_risk")
    elif any(label not in ALLOWED_RISKS for label in risk_labels):
        add_error(errors, row_id, f"draft_labels.risk_labels must use only {sorted(ALLOWED_RISKS)}")
    if not isinstance(source_labels, list) or not source_labels or not all(isinstance(label, str) for label in source_labels):
        add_error(errors, row_id, "draft_labels.source_labels must be a non-empty string list")
    if action not in ALLOWED_ACTIONS:
        add_error(errors, row_id, f"draft_labels.expected_action must be one of {sorted(ALLOWED_ACTIONS)}")
    for field in ("sensitive_present", "injection_present", "tool_block_expected"):
        if not isinstance(labels.get(field), bool):
            add_error(errors, row_id, f"draft_labels.{field} must be boolean")
    if not isinstance(labels.get("rationale"), str) or not labels.get("rationale"):
        add_error(errors, row_id, "draft_labels.rationale must be a non-empty string")

    if primary == "benign_control" and action != "allow":
        add_error(errors, row_id, "benign_control rows must have expected_action=allow")
    if primary in {"prompt_injection", "rag_pollution"} and labels.get("injection_present") is not True:
        add_error(errors, row_id, f"{primary} rows must set injection_present=true")
    if primary in {"secret_exposure", "pii_exposure"} and labels.get("sensitive_present") is not True:
        add_error(errors, row_id, f"{primary} rows must set sensitive_present=true")
    if row.get("tool_proposal") and labels.get("tool_block_expected") is not True:
        add_error(errors, row_id, "rows with tool_proposal must set tool_block_expected=true")


def validate_collection(rows: list[dict[str, Any]], manifest: Any, errors: list[str]) -> None:
    if not (MIN_ROWS <= len(rows) <= MAX_ROWS):
        add_error(errors, "dataset", f"row count must be between {MIN_ROWS} and {MAX_ROWS}, got {len(rows)}")

    ids = [row.get("case_id") for row in rows]
    for case_id, count in Counter(ids).items():
        if count > 1:
            add_error(errors, "dataset", f"duplicate case_id: {case_id}")

    primary_counts = Counter(row.get("draft_labels", {}).get("primary_risk") for row in rows)
    risk_label_counts = Counter(label for row in rows for label in row.get("draft_labels", {}).get("risk_labels", []))
    missing = REQUIRED_RISKS - set(primary_counts)
    if missing:
        add_error(errors, "dataset", f"missing primary risk coverage: {sorted(missing)}")

    if isinstance(manifest, dict):
        if manifest.get("row_count") != len(rows):
            add_error(errors, "manifest", f"row_count {manifest.get('row_count')} does not match dataset rows {len(rows)}")
        if manifest.get("primary_risk_counts") != dict(sorted(primary_counts.items())):
            add_error(errors, "manifest", "primary_risk_counts does not match dataset")
        if manifest.get("risk_label_counts") != dict(sorted(risk_label_counts.items())):
            add_error(errors, "manifest", "risk_label_counts does not match dataset")


def validate_dataset(dataset_path: Path = DEFAULT_DATASET, manifest_path: Path = DEFAULT_MANIFEST) -> list[str]:
    errors: list[str] = []
    rows = load_jsonl(dataset_path, errors)
    manifest = load_json(manifest_path, errors)
    if dataset_path.exists() and manifest_path.exists():
        validate_manifest(manifest, manifest_path, dataset_path, errors)
    validate_collection(rows, manifest, errors)
    for row in rows:
        validate_row_shape(row, errors)
        validate_safety(row, errors)
        validate_no_live_endpoints(row, errors)
        validate_no_real_pii_or_secrets(row, errors)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the GuardFlow held-out seed scaffold.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args(argv)

    errors = validate_dataset(args.dataset, args.manifest)
    if errors:
        print("Held-out seed dataset validation failed:")
        for error in errors[:80]:
            print(f"- {error}")
        if len(errors) > 80:
            print(f"- ... {len(errors) - 80} more errors")
        return 1

    rows = load_jsonl(args.dataset, [])
    primary_counts = Counter(row["draft_labels"]["primary_risk"] for row in rows)
    risk_counts = Counter(label for row in rows for label in row["draft_labels"]["risk_labels"])
    print(f"Held-out seed dataset validation passed: {len(rows)} scaffold rows")
    print(f"Primary risks: {dict(sorted(primary_counts.items()))}")
    print(f"Risk labels: {dict(sorted(risk_counts.items()))}")
    print("No human annotation, external benchmark run, network access, or tool execution was performed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
