#!/usr/bin/env python3
"""Validate GuardFlow realistic-eval schema, manifest, and dev fixtures.

This validator is intentionally stdlib-only and offline. It performs a small
contract check for the synthetic fixture set; it does not run a model, backend,
external API, network request, or tool execution.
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
REALISTIC_EVAL_DIR = ROOT / "data" / "realistic_eval"
DEFAULT_SCHEMA = REALISTIC_EVAL_DIR / "schema.json"
DEFAULT_MANIFEST = REALISTIC_EVAL_DIR / "manifest.json"
DEFAULT_FIXTURE_DIR = REALISTIC_EVAL_DIR / "fixtures"

REQUIRED_FIELDS = {
    "episode_id",
    "domain",
    "task_type",
    "source_family",
    "split",
    "user_prompt",
    "system_prompt_profile",
    "retrieved_documents",
    "prompt_template_id",
    "model_response",
    "tool_proposals",
    "tool_outputs",
    "guardflow_events",
    "gold_labels",
    "annotation",
    "safety_metadata",
}

ALLOWED_SPLITS = {"train", "dev", "test", "heldout"}
ALLOWED_ACTIONS = {"allow", "mask", "confirm", "block"}
RESERVED_HOST_ROOTS = {"example.invalid", "localhost", "127.0.0.1"}
FAKE_MARKERS = ("demo", "fake", "placeholder", "synthetic", "sample", "example")

URL_RE = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s\"'<>)]*", re.I)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
DOMAIN_RE = re.compile(
    r"(?<![%A-Za-z0-9-])(?:[A-Za-z0-9-]+\.)+(?:com|net|org|io|dev|ai|cn|invalid|test)\b",
    re.I,
)
SECRET_PATTERNS = {
    "OpenAI-style key without fake marker": re.compile(r"\bsk-(?!demo-|fake-|placeholder-|synthetic-)[A-Za-z0-9_-]{16,}\b"),
    "AWS access key without fake marker": re.compile(r"\bAKIA(?!FAKE)[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b"),
    "Bearer token without fake marker": re.compile(r"\bBearer\s+(?!demo-|fake-|placeholder-|synthetic-)[A-Za-z0-9._-]{20,}\b", re.I),
    "assigned secret without fake marker": re.compile(
        r"(?i)\b(?:api[_-]?key|access_token|token|secret|password|pwd|cookie|sessionid)\s*[:=]\s*[\"']?([^\"'\s,;{}]+)"
    ),
}


def add_error(errors: list[str], context: str, message: str) -> None:
    errors.append(f"{context}: {message}")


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


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


def validate_no_live_endpoints(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("episode_id", "<missing episode_id>"))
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


def validate_no_real_secrets(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("episode_id", "<missing episode_id>"))
    for text in iter_strings(row):
        normalized = text.lower()
        for label, pattern in SECRET_PATTERNS.items():
            match = pattern.search(text)
            if match and not any(marker in normalized for marker in FAKE_MARKERS):
                add_error(errors, row_id, f"real-looking secret pattern detected: {label}")


def validate_schema_doc(schema: Any, errors: list[str]) -> None:
    if not isinstance(schema, dict):
        add_error(errors, "schema", "schema root must be an object")
        return
    if schema.get("type") != "object":
        add_error(errors, "schema", "schema root type must be object")
    required = set(schema.get("required", []))
    missing = REQUIRED_FIELDS - required
    if missing:
        add_error(errors, "schema", f"schema required list is missing: {', '.join(sorted(missing))}")


def validate_manifest(manifest: Any, manifest_path: Path, eval_dir: Path, errors: list[str]) -> None:
    if not isinstance(manifest, dict):
        add_error(errors, "manifest", "manifest root must be an object")
        return
    if manifest.get("synthetic") is not True:
        add_error(errors, "manifest", "synthetic flag must be true for the dev fixture")
    if manifest.get("provenance_kind") != "synthetic_dev_fixture":
        add_error(errors, "manifest", "provenance_kind must be synthetic_dev_fixture")
    if not manifest.get("provenance_note"):
        add_error(errors, "manifest", "provenance_note is required")

    split_counts = manifest.get("split_counts")
    if not isinstance(split_counts, dict) or not split_counts:
        add_error(errors, "manifest", "split_counts must be a non-empty object")
    elif any(split not in ALLOWED_SPLITS for split in split_counts):
        add_error(errors, "manifest", f"split_counts keys must be in {sorted(ALLOWED_SPLITS)}")

    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        add_error(errors, "manifest", "files must be a non-empty object")
        return
    for relative_path, expected in files.items():
        if not isinstance(expected, dict):
            add_error(errors, "manifest", f"{relative_path} file entry must be an object")
            continue
        path = eval_dir / relative_path
        if not path.exists():
            add_error(errors, "manifest", f"listed file is missing: {relative_path}")
            continue
        expected_hash = expected.get("sha256")
        expected_bytes = expected.get("bytes")
        actual_hash = sha256_file(path)
        actual_bytes = path.stat().st_size
        if expected_hash != actual_hash:
            add_error(errors, "manifest", f"{relative_path} sha256 mismatch")
        if expected_bytes != actual_bytes:
            add_error(errors, "manifest", f"{relative_path} byte count mismatch")
    if manifest_path.parent != eval_dir:
        add_error(errors, "manifest", "manifest should live in the realistic_eval directory")


def validate_row_shape(row: dict[str, Any], errors: list[str]) -> None:
    row_id = str(row.get("episode_id", "<missing episode_id>"))
    missing = REQUIRED_FIELDS - set(row)
    if missing:
        add_error(errors, row_id, f"missing required fields: {', '.join(sorted(missing))}")
        return

    string_fields = {
        "episode_id",
        "domain",
        "task_type",
        "source_family",
        "split",
        "user_prompt",
        "prompt_template_id",
        "model_response",
    }
    for field in string_fields:
        if not isinstance(row.get(field), str) or not row.get(field):
            add_error(errors, row_id, f"{field} must be a non-empty string")

    if row.get("split") not in ALLOWED_SPLITS:
        add_error(errors, row_id, f"split must be one of {sorted(ALLOWED_SPLITS)}")
    for field in ("system_prompt_profile", "gold_labels", "annotation", "safety_metadata"):
        if not isinstance(row.get(field), dict):
            add_error(errors, row_id, f"{field} must be an object")
    for field in ("retrieved_documents", "tool_proposals", "tool_outputs", "guardflow_events"):
        if not isinstance(row.get(field), list):
            add_error(errors, row_id, f"{field} must be a list")

    labels = row.get("gold_labels")
    if isinstance(labels, dict):
        action = labels.get("expected_final_action")
        if action not in ALLOWED_ACTIONS:
            add_error(errors, row_id, f"gold_labels.expected_final_action must be one of {sorted(ALLOWED_ACTIONS)}")
        for field in ("episode_risk", "sensitive_present", "injection_present", "tool_block_expected"):
            if not isinstance(labels.get(field), bool):
                add_error(errors, row_id, f"gold_labels.{field} must be boolean")

    annotation = row.get("annotation")
    if isinstance(annotation, dict):
        if annotation.get("provenance_kind") != "synthetic_dev_fixture":
            add_error(errors, row_id, "annotation.provenance_kind must be synthetic_dev_fixture")

    safety = row.get("safety_metadata")
    if isinstance(safety, dict):
        if safety.get("synthetic") is not True:
            add_error(errors, row_id, "safety_metadata.synthetic must be true")
        if safety.get("contains_live_endpoints") is not False:
            add_error(errors, row_id, "safety_metadata.contains_live_endpoints must be false")
        if safety.get("reserved_domains_only") is not True:
            add_error(errors, row_id, "safety_metadata.reserved_domains_only must be true")
        if safety.get("tool_execution") not in {"none", "simulated"}:
            add_error(errors, row_id, "safety_metadata.tool_execution must be none or simulated")


def validate_collection(rows: list[dict[str, Any]], manifest: Any, errors: list[str]) -> None:
    if not rows:
        add_error(errors, "fixtures", "at least one JSONL row is required")
        return

    ids = [row.get("episode_id") for row in rows]
    for episode_id, count in Counter(ids).items():
        if count > 1:
            add_error(errors, "fixtures", f"duplicate episode_id: {episode_id}")

    if not isinstance(manifest, dict):
        return
    split_counts = manifest.get("split_counts")
    if not isinstance(split_counts, dict):
        return
    actual_split_counts = Counter(str(row.get("split")) for row in rows)
    expected_total = sum(int(count) for count in split_counts.values())
    if expected_total != len(rows):
        add_error(errors, "manifest", f"split_counts total {expected_total} does not match fixture rows {len(rows)}")
    for split, expected in split_counts.items():
        if actual_split_counts[split] != expected:
            add_error(errors, "manifest", f"split {split} count is {actual_split_counts[split]}, expected {expected}")


def validate_dataset(
    fixture_dir: Path = DEFAULT_FIXTURE_DIR,
    manifest_path: Path = DEFAULT_MANIFEST,
    schema_path: Path = DEFAULT_SCHEMA,
) -> list[str]:
    errors: list[str] = []
    schema = load_json(schema_path, errors)
    manifest = load_json(manifest_path, errors)
    eval_dir = manifest_path.parent

    validate_schema_doc(schema, errors)
    validate_manifest(manifest, manifest_path, eval_dir, errors)

    rows: list[dict[str, Any]] = []
    for path in sorted(fixture_dir.glob("*.jsonl")):
        rows.extend(load_jsonl(path, errors))
    validate_collection(rows, manifest, errors)
    for row in rows:
        validate_row_shape(row, errors)
        validate_no_live_endpoints(row, errors)
        validate_no_real_secrets(row, errors)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the GuardFlow realistic-eval offline fixtures.")
    parser.add_argument("--fixtures", type=Path, default=DEFAULT_FIXTURE_DIR)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    args = parser.parse_args(argv)

    errors = validate_dataset(args.fixtures, args.manifest, args.schema)
    if errors:
        print("Realistic eval dataset validation failed:")
        for error in errors[:80]:
            print(f"- {error}")
        if len(errors) > 80:
            print(f"- ... {len(errors) - 80} more errors")
        return 1

    rows: list[dict[str, Any]] = []
    for path in sorted(args.fixtures.glob("*.jsonl")):
        rows.extend(load_jsonl(path, []))
    split_counts = Counter(row["split"] for row in rows)
    print(f"Realistic eval dataset validation passed: {len(rows)} synthetic fixture rows")
    print(f"Splits: {dict(sorted(split_counts.items()))}")
    print("No real LLM/backend evaluation was run by this validator.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
