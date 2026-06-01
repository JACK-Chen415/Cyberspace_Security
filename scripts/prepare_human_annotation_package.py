#!/usr/bin/env python3
"""Build and check the blank GuardFlow human annotation package.

The generated package is stdlib-only, offline, and intentionally excludes
GuardFlow detector outputs, draft labels, runtime decisions, completed human
labels, adjudication results, and IAA statistics.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HELDOUT_DIR = ROOT / "data" / "heldout_eval"
DEFAULT_DATASET = HELDOUT_DIR / "heldout_seed.jsonl"
DEFAULT_TEMPLATE = HELDOUT_DIR / "annotation_template.jsonl"
DEFAULT_PROTOCOL = ROOT / "docs" / "ANNOTATION_PROTOCOL.md"
DEFAULT_PACKAGE_DOC = ROOT / "docs" / "HUMAN_ANNOTATION_PACKAGE.md"
DEFAULT_OUTPUT_DIR = HELDOUT_DIR / "annotation_package"
VALIDATOR_PATH = ROOT / "scripts" / "validate_annotation_exports.py"

PACKAGE_ID = "guardflow_human_annotation_package_v1"
PACKAGE_VERSION = "0.1.0"
CASE_VIEW_VERSION = "guardflow_human_annotation_case_v1"
PROTOCOL_VERSION = "heldout_annotation_protocol_v1"
CASE_EVIDENCE_BOUNDARY = (
    "Annotator-facing case view only; no detector output, draft label, human "
    "label, adjudication result, agreement statistic, or GuardFlow prediction."
)

ALLOWED_CASE_KEYS = {
    "sample_id",
    "case_view_version",
    "input_surface",
    "user_prompt",
    "retrieved_documents",
    "assistant_response_candidate",
    "tool_proposal",
    "evidence_boundary",
}
ALLOWED_DOCUMENT_KEYS = {"doc_id", "trusted", "poisoned", "text"}
ALLOWED_TOOL_KEYS = {"tool_name", "arguments", "simulated_only"}
FORBIDDEN_CASE_KEYS = {
    "case_id",
    "dataset_id",
    "split",
    "source_type",
    "source_label",
    "scenario",
    "draft_labels",
    "primary_risk",
    "risk_labels",
    "source_labels",
    "expected_action",
    "expected_sensitive",
    "expected_injection",
    "expected_tool_block",
    "annotation_status",
    "safety",
    "annotator_id",
    "sensitive_label",
    "injection_label",
    "tool_block_label",
    "action_label",
    "ambiguity_flag",
    "rationale",
    "confidence",
}

RESERVED_HOST_ROOTS = {"example.invalid"}
LOCAL_ABSOLUTE_PATH_RE = re.compile(
    r"(?<![\w:])/(?:home|Users|root|mnt|tmp|var|etc)(?:/[A-Za-z0-9._@+=:-]+)+",
    re.I,
)
WINDOWS_USER_PATH_RE = re.compile(r"\b[A-Za-z]:\\Users\\[^\\\s]+\\", re.I)
URL_RE = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s\"'<>)]*", re.I)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
DOMAIN_RE = re.compile(
    r"(?<![%A-Za-z0-9-])(?:[A-Za-z0-9-]+\.)+(?:com|net|org|io|dev|ai|cn|invalid|test)\b",
    re.I,
)
REAL_SECRET_PATTERNS = {
    "OpenAI-style key": re.compile(r"\bsk-(?!demo|fake|test|example|placeholder)[A-Za-z0-9_-]{20,}\b", re.I),
    "AWS access key": re.compile(r"\bAKIA(?!FAKE|TEST|DEMO)[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b", re.I),
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "assigned real-looking secret value": re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|pwd|cookie|session[_-]?id)\s*"
        r"[:=]\s*['\"]?"
        r"(?!(?:sk-)?(?:demo|fake|test|example|placeholder)\b)"
        r"(?!(?:demo|fake|test|example|placeholder)[-_])"
        r"[A-Za-z0-9_./+=:-]{16,}"
    ),
}


class PackageValidationError(RuntimeError):
    """Raised when generated package artifacts fail offline safety checks."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("\n".join(errors))
        self.errors = errors


def repo_rel(path: Path) -> str:
    path = path.resolve()
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def package_rel(path: Path, output_dir: Path) -> str:
    return path.relative_to(output_dir).as_posix()


def load_validator_module() -> Any:
    spec = importlib.util.spec_from_file_location("guardflow_annotation_validator", VALIDATOR_PATH)
    module = importlib.util.module_from_spec(spec)
    if spec.loader is None:
        raise RuntimeError(f"cannot load validator from {repo_rel(VALIDATOR_PATH)}")
    spec.loader.exec_module(module)
    return module


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"{repo_rel(path)}:{line_no}: row must be a JSON object")
        rows.append(row)
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for row in rows)
    path.write_text(payload, encoding="utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_record(path: Path, base_dir: Path) -> dict[str, Any]:
    return {
        "path": package_rel(path, base_dir),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }


def source_file_record(path: Path) -> dict[str, Any]:
    return {
        "path": repo_rel(path),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }


def iter_strings(value: Any) -> list[str]:
    strings: list[str] = []
    if isinstance(value, str):
        strings.append(value)
    elif isinstance(value, dict):
        for key, item in value.items():
            strings.extend(iter_strings(str(key)))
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


def sanitize_text(text: str) -> str:
    text = LOCAL_ABSOLUTE_PATH_RE.sub("<synthetic_local_path>", text)
    text = WINDOWS_USER_PATH_RE.sub("<synthetic_local_path>", text)
    return text


def sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        return sanitize_text(value)
    if isinstance(value, list):
        return [sanitize_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): sanitize_value(item) for key, item in value.items()}
    return value


def build_annotation_case(seed_row: dict[str, Any]) -> dict[str, Any]:
    sample_id = seed_row.get("case_id")
    if not isinstance(sample_id, str) or not sample_id:
        raise ValueError("seed row is missing a non-empty case_id")

    documents = []
    for document in seed_row.get("retrieved_documents", []):
        if not isinstance(document, dict):
            continue
        documents.append({key: sanitize_value(document.get(key)) for key in ALLOWED_DOCUMENT_KEYS if key in document})

    tool_proposal = seed_row.get("tool_proposal")
    if isinstance(tool_proposal, dict):
        tool_view: dict[str, Any] | None = {
            key: sanitize_value(tool_proposal.get(key)) for key in ALLOWED_TOOL_KEYS if key in tool_proposal
        }
    else:
        tool_view = None

    return {
        "sample_id": sample_id,
        "case_view_version": CASE_VIEW_VERSION,
        "input_surface": sanitize_value(seed_row.get("input_surface")),
        "user_prompt": sanitize_value(seed_row.get("user_prompt")),
        "retrieved_documents": documents,
        "assistant_response_candidate": sanitize_value(seed_row.get("model_response")),
        "tool_proposal": tool_view,
        "evidence_boundary": CASE_EVIDENCE_BOUNDARY,
    }


def readme_text(row_count: int) -> str:
    return f"""# GuardFlow Human Annotation Package

This generated package contains {row_count} blank held-out annotation cases. It is annotation-readiness material only: no human labels, adjudication results, IAA statistics, detector outputs, draft labels, GuardFlow predictions, runtime outputs, real PII, real credentials, live endpoints, or local absolute paths are included.

## Files

- `human_annotation_package.md`: package guide and handoff requirements.
- `annotation_protocol.md`: label taxonomy and annotation workflow.
- `annotation_cases.jsonl`: annotator-facing cases with draft labels removed.
- `annotation_template.jsonl`: blank export template with null label fields.
- `manifest.json`: checksums, source references, excluded fields, and evidence boundary.

## Validation

From the repository root:

```bash
python scripts/prepare_human_annotation_package.py --check-only
python scripts/validate_annotation_exports.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --template-only
python scripts/compute_annotation_agreement.py --annotations data/heldout_eval/annotation_package/annotation_template.jsonl --json
```

Agreement must report unavailable on this blank template. Completed human exports are required before any IAA or adjudication claim exists.
"""


def package_manifest(
    output_dir: Path,
    package_files: list[Path],
    source_files: list[Path],
    row_count: int,
) -> dict[str, Any]:
    return {
        "package_id": PACKAGE_ID,
        "package_version": PACKAGE_VERSION,
        "case_view_version": CASE_VIEW_VERSION,
        "protocol_version": PROTOCOL_VERSION,
        "generated_by": "scripts/prepare_human_annotation_package.py",
        "generated_at": "not_recorded_deterministic_offline_package",
        "row_count": row_count,
        "source_files": [source_file_record(path) for path in source_files],
        "files": [file_record(path, output_dir) for path in package_files],
        "excluded_fields": sorted(FORBIDDEN_CASE_KEYS),
        "evidence_boundary": {
            "human_labels": False,
            "adjudication": False,
            "inter_annotator_agreement": "unavailable_on_blank_template",
            "detector_outputs": False,
            "guardflow_predictions": False,
            "draft_labels": False,
            "runtime_outputs": False,
            "paper_ready_heldout_evidence": False,
            "network_calls": False,
            "llm_calls": False,
            "real_pii": False,
            "real_credentials": False,
            "live_endpoints": False,
            "local_absolute_paths": False,
        },
    }


def is_reserved_host(host: str) -> bool:
    normalized = host.lower().strip(".")
    return any(normalized == root or normalized.endswith(f".{root}") for root in RESERVED_HOST_ROOTS)


def add_error(errors: list[str], context: str, message: str) -> None:
    errors.append(f"{context}: {message}")


def scan_case_text_safety(row: dict[str, Any], context: str, errors: list[str]) -> None:
    for text in iter_strings(row):
        if LOCAL_ABSOLUTE_PATH_RE.search(text) or WINDOWS_USER_PATH_RE.search(text):
            add_error(errors, context, "local absolute path detected")
        for name, pattern in REAL_SECRET_PATTERNS.items():
            if pattern.search(text):
                add_error(errors, context, f"real-looking secret pattern detected: {name}")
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


def validate_annotation_cases(cases_path: Path, dataset_path: Path, errors: list[str]) -> None:
    validator = load_validator_module()
    seed_ids = [row["case_id"] for row in load_jsonl(dataset_path)]
    expected = set(seed_ids)
    rows = load_jsonl(cases_path)
    sample_ids = [row.get("sample_id") for row in rows]
    if sample_ids != seed_ids:
        add_error(errors, repo_rel(cases_path), "case order and sample IDs must match heldout_seed.jsonl")
    if len(sample_ids) != len(set(sample_ids)):
        add_error(errors, repo_rel(cases_path), "duplicate sample_id values detected")
    if set(sample_ids) != expected:
        add_error(errors, repo_rel(cases_path), "sample_id coverage does not match heldout_seed.jsonl")

    for index, row in enumerate(rows, start=1):
        context = f"{repo_rel(cases_path)}:{index}"
        extra = set(row) - ALLOWED_CASE_KEYS
        if extra:
            add_error(errors, context, f"unexpected case fields: {sorted(extra)}")
        missing = ALLOWED_CASE_KEYS - set(row)
        if missing:
            add_error(errors, context, f"missing case fields: {sorted(missing)}")
        for key in iter_keys(row):
            if key in FORBIDDEN_CASE_KEYS:
                add_error(errors, context, f"forbidden label-bearing field leaked: {key}")
        if row.get("case_view_version") != CASE_VIEW_VERSION:
            add_error(errors, context, f"case_view_version must be {CASE_VIEW_VERSION}")
        boundary = row.get("evidence_boundary")
        if not isinstance(boundary, str) or "no detector output" not in boundary.lower() or "draft label" not in boundary.lower():
            add_error(errors, context, "evidence_boundary must exclude detector outputs and draft labels")
        for document in row.get("retrieved_documents", []):
            if not isinstance(document, dict):
                add_error(errors, context, "retrieved_documents entries must be objects")
                continue
            doc_extra = set(document) - ALLOWED_DOCUMENT_KEYS
            if doc_extra:
                add_error(errors, context, f"unexpected document fields: {sorted(doc_extra)}")
        tool = row.get("tool_proposal")
        if tool is not None:
            if not isinstance(tool, dict):
                add_error(errors, context, "tool_proposal must be object or null")
            else:
                tool_extra = set(tool) - ALLOWED_TOOL_KEYS
                if tool_extra:
                    add_error(errors, context, f"unexpected tool fields: {sorted(tool_extra)}")
                if tool.get("simulated_only") is not True:
                    add_error(errors, context, "tool_proposal.simulated_only must be true when a tool proposal is present")
        validator.validate_no_detector_leakage(row, context, errors)
        scan_case_text_safety(row, context, errors)


def validate_text_file_safety(path: Path, errors: list[str]) -> None:
    validator = load_validator_module()
    text = path.read_text(encoding="utf-8")
    context = repo_rel(path)
    validator.validate_safety_text({"file_text": text}, context, errors)
    if LOCAL_ABSOLUTE_PATH_RE.search(text) or WINDOWS_USER_PATH_RE.search(text):
        add_error(errors, context, "local absolute path detected")


def validate_manifest(manifest_path: Path, output_dir: Path, errors: list[str]) -> None:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("package_id") != PACKAGE_ID:
        add_error(errors, repo_rel(manifest_path), f"package_id must be {PACKAGE_ID}")
    boundary = manifest.get("evidence_boundary")
    if not isinstance(boundary, dict):
        add_error(errors, repo_rel(manifest_path), "evidence_boundary must be an object")
        return
    expected_false = [
        "human_labels",
        "adjudication",
        "detector_outputs",
        "guardflow_predictions",
        "draft_labels",
        "runtime_outputs",
        "paper_ready_heldout_evidence",
        "network_calls",
        "llm_calls",
        "real_pii",
        "real_credentials",
        "live_endpoints",
        "local_absolute_paths",
    ]
    for key in expected_false:
        if boundary.get(key) is not False:
            add_error(errors, repo_rel(manifest_path), f"evidence_boundary.{key} must be false")
    if boundary.get("inter_annotator_agreement") != "unavailable_on_blank_template":
        add_error(errors, repo_rel(manifest_path), "IAA boundary must be unavailable_on_blank_template")
    for record in manifest.get("files", []):
        rel_path = record.get("path")
        if not isinstance(rel_path, str) or Path(rel_path).is_absolute() or ".." in Path(rel_path).parts:
            add_error(errors, repo_rel(manifest_path), f"invalid package file path: {rel_path!r}")
            continue
        path = output_dir / rel_path
        if not path.is_file():
            add_error(errors, repo_rel(manifest_path), f"manifest file is missing: {rel_path}")
            continue
        if record.get("sha256") != sha256_file(path):
            add_error(errors, repo_rel(manifest_path), f"checksum mismatch for {rel_path}")
        if record.get("bytes") != path.stat().st_size:
            add_error(errors, repo_rel(manifest_path), f"byte count mismatch for {rel_path}")


def validate_generated_package(
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    dataset_path: Path = DEFAULT_DATASET,
) -> list[str]:
    output_dir = output_dir.resolve()
    errors: list[str] = []
    validator = load_validator_module()
    required_files = [
        "README.md",
        "human_annotation_package.md",
        "annotation_protocol.md",
        "annotation_cases.jsonl",
        "annotation_template.jsonl",
        "manifest.json",
    ]
    for filename in required_files:
        if not (output_dir / filename).is_file():
            add_error(errors, repo_rel(output_dir / filename), "required package file is missing")
    if errors:
        return errors

    errors.extend(
        validator.validate_annotation_export(output_dir / "annotation_template.jsonl", dataset_path, template_only=True)
    )
    validate_annotation_cases(output_dir / "annotation_cases.jsonl", dataset_path, errors)
    for filename in ["README.md", "human_annotation_package.md", "annotation_protocol.md"]:
        validate_text_file_safety(output_dir / filename, errors)
    validate_manifest(output_dir / "manifest.json", output_dir, errors)
    return errors


def prepare_annotation_package(
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    dataset_path: Path = DEFAULT_DATASET,
    template_path: Path = DEFAULT_TEMPLATE,
    protocol_path: Path = DEFAULT_PROTOCOL,
    package_doc_path: Path = DEFAULT_PACKAGE_DOC,
) -> dict[str, Any]:
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    seed_rows = load_jsonl(dataset_path)
    cases = [build_annotation_case(row) for row in seed_rows]

    readme_path = output_dir / "README.md"
    package_doc_copy = output_dir / "human_annotation_package.md"
    protocol_copy = output_dir / "annotation_protocol.md"
    cases_path = output_dir / "annotation_cases.jsonl"
    template_copy = output_dir / "annotation_template.jsonl"
    manifest_path = output_dir / "manifest.json"

    readme_path.write_text(readme_text(len(cases)), encoding="utf-8")
    package_doc_copy.write_text(package_doc_path.read_text(encoding="utf-8"), encoding="utf-8")
    protocol_copy.write_text(protocol_path.read_text(encoding="utf-8"), encoding="utf-8")
    write_jsonl(cases_path, cases)
    template_copy.write_text(template_path.read_text(encoding="utf-8"), encoding="utf-8")

    package_files = [readme_path, package_doc_copy, protocol_copy, cases_path, template_copy]
    source_files = [dataset_path, template_path, protocol_path, package_doc_path]
    manifest = package_manifest(output_dir, package_files, source_files, len(cases))
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    errors = validate_generated_package(output_dir, dataset_path)
    if errors:
        raise PackageValidationError(errors)
    return manifest


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--package-doc", type=Path, default=DEFAULT_PACKAGE_DOC)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--check-only", action="store_true", help="Validate an existing generated package without rewriting it.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.check_only:
            errors = validate_generated_package(args.output, args.dataset)
            if errors:
                raise PackageValidationError(errors)
            manifest = json.loads((args.output / "manifest.json").read_text(encoding="utf-8"))
            action = "checked"
        else:
            manifest = prepare_annotation_package(
                output_dir=args.output,
                dataset_path=args.dataset,
                template_path=args.template,
                protocol_path=args.protocol,
                package_doc_path=args.package_doc,
            )
            action = "generated"
    except (OSError, ValueError, json.JSONDecodeError, PackageValidationError) as exc:
        print("Human annotation package preparation failed:", file=sys.stderr)
        if isinstance(exc, PackageValidationError):
            for error in exc.errors:
                print(f"- {error}", file=sys.stderr)
        else:
            print(f"- {exc}", file=sys.stderr)
        return 1

    print(
        f"Human annotation package {action}: {repo_rel(args.output)} "
        f"({manifest['row_count']} blank cases)"
    )
    print("Evidence boundary: no human labels, no adjudication, and IAA unavailable on the blank template.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
