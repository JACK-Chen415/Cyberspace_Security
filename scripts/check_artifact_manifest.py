#!/usr/bin/env python3
"""Validate the GuardFlow reviewer-facing artifact manifest."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "configs" / "evaluation" / "artifact_manifest.json"

VALID_KINDS = {"file", "directory", "any"}
VALID_AVAILABILITY = {
    "committed",
    "generated_committed",
    "generated_ignored",
    "optional",
    "optional_generated",
}

UNC_WSL_PREFIX = r"\\\\" + r"wsl"

FORBIDDEN_LOCAL_PATH_PATTERNS = {
    "local Unix home path": re.compile(r"(?<![\w.-])/(?:home|Users)/[A-Za-z0-9._-]+/", re.I),
    "root home path": re.compile(r"(?<![\w.-])/root/"),
    "WSL mount user path": re.compile(r"(?<![\w.-])/mnt/[a-z]/Users/[A-Za-z0-9._-]+/", re.I),
    "Windows user path": re.compile(r"\b[A-Za-z]:\\Users\\[^\\\s]+\\", re.I),
    "UNC WSL path": re.compile(UNC_WSL_PREFIX + r"(?:\.localhost)?\\", re.I),
}

SECRET_PATTERNS = {
    "OpenAI-style key": re.compile(r"\bsk-(?!demo|fake|test|example|placeholder)[A-Za-z0-9_-]{20,}\b", re.I),
    "AWS access key": re.compile(r"\bAKIA(?!FAKE|TEST|DEMO)[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b", re.I),
    "JWT-like token": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "assigned secret value": re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|pwd|cookie|session[_-]?id)\s*[:=]\s*['\"]?"
        r"(?!demo\b|fake\b|test\b|example\b|placeholder\b|<)[A-Za-z0-9_./+=:-]{16,}"
    ),
}


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{repo_rel(path)} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


def _require_type(errors: list[str], value: Any, expected_type: type, field: str) -> bool:
    if not isinstance(value, expected_type):
        errors.append(f"{field} must be {expected_type.__name__}")
        return False
    return True


def validate_manifest_schema(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if manifest.get("schema") != "guardflow.artifact_manifest.v1":
        errors.append("schema must be guardflow.artifact_manifest.v1")
    _require_type(errors, manifest.get("guide"), str, "guide")
    _require_type(errors, manifest.get("evidence_boundary"), str, "evidence_boundary")
    if not _require_type(errors, manifest.get("categories"), list, "categories"):
        return errors

    seen_paths: set[str] = set()
    for category_index, category in enumerate(manifest["categories"]):
        category_ref = f"categories[{category_index}]"
        if not isinstance(category, dict):
            errors.append(f"{category_ref} must be object")
            continue
        _require_type(errors, category.get("name"), str, f"{category_ref}.name")
        _require_type(errors, category.get("description"), str, f"{category_ref}.description")
        artifacts = category.get("artifacts")
        if not _require_type(errors, artifacts, list, f"{category_ref}.artifacts"):
            continue
        if not artifacts:
            errors.append(f"{category_ref}.artifacts must not be empty")
        for artifact_index, artifact in enumerate(artifacts):
            artifact_ref = f"{category_ref}.artifacts[{artifact_index}]"
            if not isinstance(artifact, dict):
                errors.append(f"{artifact_ref} must be object")
                continue
            path_value = artifact.get("path")
            if not isinstance(path_value, str) or not path_value.strip():
                errors.append(f"{artifact_ref}.path must be a non-empty string")
            else:
                path = Path(path_value)
                if path.is_absolute():
                    errors.append(f"{artifact_ref}.path must be repo-relative: {path_value}")
                if ".." in path.parts:
                    errors.append(f"{artifact_ref}.path must not contain '..': {path_value}")
                if path_value in seen_paths:
                    errors.append(f"{artifact_ref}.path duplicates another manifest entry: {path_value}")
                seen_paths.add(path_value)
            kind = artifact.get("kind")
            if kind not in VALID_KINDS:
                errors.append(f"{artifact_ref}.kind must be one of {sorted(VALID_KINDS)}")
            if not isinstance(artifact.get("required"), bool):
                errors.append(f"{artifact_ref}.required must be bool")
            availability = artifact.get("availability")
            if availability not in VALID_AVAILABILITY:
                errors.append(f"{artifact_ref}.availability must be one of {sorted(VALID_AVAILABILITY)}")
            _require_type(errors, artifact.get("description"), str, f"{artifact_ref}.description")
    return errors


def validate_required_artifacts(manifest: dict[str, Any], root: Path) -> list[str]:
    errors: list[str] = []
    guide = root / str(manifest.get("guide", ""))
    if not guide.is_file():
        errors.append(f"guide is missing: {repo_rel(guide, root)}")

    for category in manifest.get("categories", []):
        if not isinstance(category, dict):
            continue
        for artifact in category.get("artifacts", []):
            if not isinstance(artifact, dict) or artifact.get("required") is not True:
                continue
            raw_path = artifact.get("path")
            if not isinstance(raw_path, str) or Path(raw_path).is_absolute() or ".." in Path(raw_path).parts:
                continue
            path = root / raw_path
            kind = artifact.get("kind")
            if kind == "file" and not path.is_file():
                errors.append(f"required file is missing: {raw_path}")
            elif kind == "directory" and not path.is_dir():
                errors.append(f"required directory is missing: {raw_path}")
            elif kind == "any" and not path.exists():
                errors.append(f"required artifact is missing: {raw_path}")
    return errors


def scan_text(label: str, text: str) -> list[str]:
    errors: list[str] = []
    for pattern_name, pattern in FORBIDDEN_LOCAL_PATH_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"{label} contains forbidden {pattern_name}")
    for pattern_name, pattern in SECRET_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"{label} contains secret-shaped string: {pattern_name}")
    return errors


def validate_safety_text(manifest_path: Path, guide_path: Path, manifest: dict[str, Any], root: Path) -> list[str]:
    errors: list[str] = []
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True)
    errors.extend(scan_text(repo_rel(manifest_path, root), manifest_text))
    if guide_path.exists():
        errors.extend(scan_text(repo_rel(guide_path, root), guide_path.read_text(encoding="utf-8")))
    else:
        errors.append(f"guide cannot be scanned because it is missing: {repo_rel(guide_path, root)}")
    return errors


def count_required(manifest: dict[str, Any]) -> int:
    total = 0
    for category in manifest.get("categories", []):
        if isinstance(category, dict):
            total += sum(1 for artifact in category.get("artifacts", []) if isinstance(artifact, dict) and artifact.get("required") is True)
    return total


def check_manifest(manifest_path: Path = DEFAULT_MANIFEST, root: Path = ROOT) -> list[str]:
    manifest = load_manifest(manifest_path)
    errors = validate_manifest_schema(manifest)
    if errors:
        return errors
    guide_path = root / manifest["guide"]
    return [
        *validate_required_artifacts(manifest, root),
        *validate_safety_text(manifest_path, guide_path, manifest, root),
    ]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Path to artifact_manifest.json")
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root for relative artifact paths")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    manifest_path = args.manifest if args.manifest.is_absolute() else root / args.manifest
    try:
        manifest = load_manifest(manifest_path)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    errors = validate_manifest_schema(manifest)
    if not errors:
        guide_path = root / manifest["guide"]
        errors.extend(validate_required_artifacts(manifest, root))
        errors.extend(validate_safety_text(manifest_path, guide_path, manifest, root))

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"artifact manifest check failed with {len(errors)} error(s)", file=sys.stderr)
        return 1

    print(
        "artifact manifest check passed: "
        f"{len(manifest['categories'])} categories, {count_required(manifest)} required artifacts"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
