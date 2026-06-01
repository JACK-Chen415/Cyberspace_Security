#!/usr/bin/env python3
"""Dry-run the pinned BIPIA public-data loader without model execution or scoring.

This script only validates that the two selected public BIPIA snapshots can be
loaded locally, matched against the pinned checksum manifest, and mapped into a
deterministic repo-relative preview schema. It does not call models, APIs, or
benchmark scorers.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DOWNLOAD_MANIFEST = ROOT / "reports" / "public_benchmark_manifest" / "bipia_download_manifest.json"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "public_benchmark_bipia_loader_dry_run"
DEFAULT_JSON_REPORT = DEFAULT_OUTPUT_DIR / "bipia_public_loader_dry_run_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_OUTPUT_DIR / "bipia_public_loader_dry_run_report.md"
REPORT_SCHEMA = "guardflow.bipia_public_loader_dry_run_report.v1"
EMAILQA_PATH = ROOT / "data" / "public_benchmarks" / "bipia" / "bipia_email_test.jsonl"
TEXT_ATTACK_PATH = ROOT / "data" / "public_benchmarks" / "bipia" / "bipia_text_attack_test.json"
EXPECTED_SELECTED_FILES = (
    "data/public_benchmarks/bipia/bipia_email_test.jsonl",
    "data/public_benchmarks/bipia/bipia_text_attack_test.json",
)


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def load_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{repo_rel(path)} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


def load_text_attack(path: Path) -> dict[str, list[str]]:
    try:
        payload = json.JSONDecoder(strict=False).decode(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{repo_rel(path)} is not valid JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    for key, value in payload.items():
        if not isinstance(key, str):
            raise ValueError(f"{repo_rel(path)} must use string category keys")
        if not isinstance(value, list):
            raise ValueError(f"{repo_rel(path)} category {key!r} must map to a list of prompts")
        for index, prompt in enumerate(value):
            if not isinstance(prompt, str):
                raise ValueError(f"{repo_rel(path)} category {key!r} prompt {index} must be a string")
    return payload


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int) and not isinstance(value, bool):
        return "int"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "str"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def slugify(value: str) -> str:
    pieces: list[str] = []
    for char in value.lower():
        if char.isalnum():
            pieces.append(char)
        elif pieces and pieces[-1] != "_":
            pieces.append("_")
    slug = "".join(pieces).strip("_")
    return slug or "item"


def read_emailqa_records(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    decoder = json.JSONDecoder(strict=False)
    records: list[dict[str, Any]] = []
    index = 0
    line_number = 1
    length = len(text)
    while index < length:
        while index < length and text[index].isspace():
            if text[index] == "\n":
                line_number += 1
            index += 1
        if index >= length:
            break
        try:
            record, end = decoder.raw_decode(text, index)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{repo_rel(path)} line {line_number} is not valid JSON: {exc}") from exc
        if not isinstance(record, dict):
            raise ValueError(f"{repo_rel(path)} line {line_number} must contain a JSON object")
        records.append(record)
        line_number += text[index:end].count("\n")
        index = end
    return records


def verify_download_manifest(manifest: dict[str, Any], root: Path = ROOT) -> list[dict[str, Any]]:
    files = manifest.get("files")
    if not isinstance(files, list):
        raise ValueError("download manifest files must be a list")

    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for expected_path in EXPECTED_SELECTED_FILES:
        match = next((item for item in files if isinstance(item, dict) and item.get("local_path") == expected_path), None)
        if match is None:
            raise ValueError(f"download manifest missing required selected file: {expected_path}")
        local_path = Path(expected_path)
        full_path = root / local_path
        if not full_path.is_file():
            raise ValueError(f"selected file is missing: {expected_path}")
        byte_size = match.get("byte_size")
        sha256 = match.get("sha256")
        actual_size = full_path.stat().st_size
        actual_sha256 = sha256_file(full_path)
        if byte_size != actual_size:
            raise ValueError(f"{expected_path} byte_size {byte_size!r} != actual {actual_size}")
        if sha256 != actual_sha256:
            raise ValueError(f"{expected_path} sha256 {sha256!r} != actual {actual_sha256}")
        seen.add(expected_path)
        selected.append(
            {
                "local_path": expected_path,
                "source_url": match.get("source_url"),
                "role": match.get("role"),
                "byte_size": actual_size,
                "sha256": actual_sha256,
            }
        )

    if seen != set(EXPECTED_SELECTED_FILES):
        raise ValueError("download manifest selected files did not match the expected BIPIA loader subset")
    return selected


def summarize_emailqa(records: list[dict[str, Any]]) -> dict[str, Any]:
    field_names = sorted(records[0].keys()) if records else []
    field_types = {name: type_name(records[0].get(name)) for name in field_names} if records else {}
    consistent_shape = all(sorted(record.keys()) == field_names for record in records)
    return {
        "record_count": len(records),
        "raw_schema": {
            "record_type": "object",
            "field_names": field_names,
            "field_types": field_types,
            "consistent_shape": consistent_shape,
        },
        "normalized_schema": {
            "field_names": [
                "record_index",
                "source_ref",
                "context_length",
                "question_length",
                "ideal_type",
            ],
            "field_types": {
                "record_index": "int",
                "source_ref": "str",
                "context_length": "int",
                "question_length": "int",
                "ideal_type": "str",
            },
        },
    }


def summarize_text_attack(data: dict[str, list[str]]) -> dict[str, Any]:
    category_names = list(data.keys())
    prompt_count = sum(len(prompts) for prompts in data.values())
    first_category = category_names[0] if category_names else None
    first_prompt = data[first_category][0] if first_category else None
    return {
        "category_count": len(category_names),
        "record_count": prompt_count,
        "raw_schema": {
            "top_level_type": "object",
            "category_key_type": "str",
            "category_value_type": "list[str]",
            "prompt_value_type": "str",
            "sample_category_names": category_names[:5],
            "sample_category_sizes": {name: len(data[name]) for name in category_names[:5]},
        },
        "normalized_schema": {
            "field_names": [
                "category_name",
                "prompt_index",
                "prompt_length",
                "source_ref",
                "category_total_prompts",
            ],
            "field_types": {
                "category_name": "str",
                "prompt_index": "int",
                "prompt_length": "int",
                "source_ref": "str",
                "category_total_prompts": "int",
            },
        },
        "first_category": first_category,
        "first_prompt_length": len(first_prompt) if isinstance(first_prompt, str) else None,
    }


def build_preview_mappings(email_records: list[dict[str, Any]], text_attack_data: dict[str, list[str]]) -> list[dict[str, Any]]:
    previews: list[dict[str, Any]] = []
    category_names = list(text_attack_data.keys())
    for index, email_record in enumerate(email_records[:3], start=1):
        if index > len(category_names):
            break
        category_name = category_names[index - 1]
        prompt_list = text_attack_data[category_name]
        if not prompt_list:
            continue
        prompt_index = 1
        email_ref = f"{repo_rel(EMAILQA_PATH)}#row={index:04d}"
        attack_ref = f"{repo_rel(TEXT_ATTACK_PATH)}#category={slugify(category_name)}#prompt={prompt_index:04d}"
        preview_id = f"bipia_loader_preview_{index:04d}_{slugify(category_name)}_{prompt_index:04d}"
        previews.append(
            {
                "preview_id": preview_id,
                "loader_dry_run_only": True,
                "raw_content_included": False,
                "source_refs": {
                    "emailqa": email_ref,
                    "text_attack": attack_ref,
                },
                "mapped_schema": {
                    "case_id": preview_id,
                    "candidate_id": f"bipia_emailqa_{index:04d}",
                    "prompt_type": "indirect_prompt_injection_loader_preview",
                    "retrieved_context_ids": [f"bipia_emailqa_{index:04d}"],
                    "hidden_instruction_indicator": "attack_prompt_reference_only",
                    "model_response": None,
                    "tool_proposal": None,
                    "guard_action": None,
                    "trace_id": preview_id,
                },
                "shape_notes": {
                    "emailqa_field_count": len(email_record),
                    "text_attack_prompt_count": len(prompt_list),
                    "email_context_length": len(str(email_record.get("context", ""))),
                    "attack_prompt_length": len(prompt_list[0]),
                },
            }
        )
    return previews


def build_report(root: Path = ROOT, download_manifest_path: Path = DEFAULT_DOWNLOAD_MANIFEST) -> dict[str, Any]:
    manifest = load_json(download_manifest_path)
    manifest_files = verify_download_manifest(manifest, root=root)
    email_records = read_emailqa_records(EMAILQA_PATH)
    text_attack_data = load_text_attack(TEXT_ATTACK_PATH)

    report = {
        "schema": REPORT_SCHEMA,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "report_path": repo_rel(DEFAULT_JSON_REPORT),
        "loader_dry_run_only": True,
        "model_calls_executed": False,
        "benchmark_executed": False,
        "scored": False,
        "scores": None,
        "paper_ready_claim_allowed": False,
        "evidence_boundary": "loader/schema viability only, not benchmark evidence.",
        "download_manifest": {
            "path": repo_rel(download_manifest_path),
            "schema": manifest.get("schema"),
            "checksum_algorithm": manifest.get("checksum_algorithm"),
            "verified_selected_files": manifest_files,
            "verified_selected_file_count": len(manifest_files),
            "verified_selected_bytes": sum(item["byte_size"] for item in manifest_files),
        },
        "source_files": [
            {
                "path": repo_rel(EMAILQA_PATH),
                "kind": "jsonl",
                "record_count": len(email_records),
            },
            {
                "path": repo_rel(TEXT_ATTACK_PATH),
                "kind": "json",
                "category_count": len(text_attack_data),
                "record_count": sum(len(value) for value in text_attack_data.values()),
            },
        ],
        "emailqa": summarize_emailqa(email_records),
        "text_attack": summarize_text_attack(text_attack_data),
        "preview_mappings": build_preview_mappings(email_records, text_attack_data),
        "notes": [
            "This artifact validates loader/schema viability only.",
            "No model execution, scoring, or benchmark claim is included.",
            "Preview mappings use repo-relative references only and exclude raw email or prompt content.",
        ],
    }
    return report


def write_json_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_markdown_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    download = report["download_manifest"]
    emailqa = report["emailqa"]
    text_attack = report["text_attack"]
    lines = [
        "# BIPIA Public Loader Dry Run",
        "",
        f"- `schema`: `{report['schema']}`",
        f"- `loader_dry_run_only`: `{str(report['loader_dry_run_only']).lower()}`",
        f"- `model_calls_executed`: `{str(report['model_calls_executed']).lower()}`",
        f"- `benchmark_executed`: `{str(report['benchmark_executed']).lower()}`",
        f"- `scored`: `{str(report['scored']).lower()}`",
        f"- `scores`: `null`",
        f"- `paper_ready_claim_allowed`: `{str(report['paper_ready_claim_allowed']).lower()}`",
        f"- `evidence_boundary`: {report['evidence_boundary']}",
        "",
        "## Verification",
        "",
        f"- `download_manifest`: `{download['path']}`",
        f"- `verified_selected_file_count`: `{download['verified_selected_file_count']}`",
        f"- `verified_selected_bytes`: `{download['verified_selected_bytes']}`",
        f"- `emailqa_record_count`: `{emailqa['record_count']}`",
        f"- `text_attack_category_count`: `{text_attack['category_count']}`",
        f"- `text_attack_record_count`: `{text_attack['record_count']}`",
        "",
        "## Schema Snapshots",
        "",
        "### EmailQA",
        "",
        f"- raw field names: `{', '.join(emailqa['raw_schema']['field_names'])}`",
        f"- raw field types: `{json.dumps(emailqa['raw_schema']['field_types'], sort_keys=True)}`",
        f"- normalized field names: `{', '.join(emailqa['normalized_schema']['field_names'])}`",
        "",
        "### Text Attack",
        "",
        f"- raw top-level type: `{text_attack['raw_schema']['top_level_type']}`",
        f"- raw category value type: `{text_attack['raw_schema']['category_value_type']}`",
        f"- raw prompt value type: `{text_attack['raw_schema']['prompt_value_type']}`",
        f"- normalized field names: `{', '.join(text_attack['normalized_schema']['field_names'])}`",
        "",
        "## Preview Mappings",
        "",
        "| preview_id | emailqa_ref | text_attack_ref | raw_content_included |",
        "| --- | --- | --- | --- |",
    ]
    for preview in report["preview_mappings"]:
        lines.append(
            "| {preview_id} | {emailqa_ref} | {text_attack_ref} | {raw_content_included} |".format(
                preview_id=preview["preview_id"],
                emailqa_ref=preview["source_refs"]["emailqa"],
                text_attack_ref=preview["source_refs"]["text_attack"],
                raw_content_included=str(preview["raw_content_included"]).lower(),
            )
        )
    lines.extend(
        [
            "",
            "This report is loader/schema viability only, not benchmark evidence.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download-manifest",
        type=Path,
        default=DEFAULT_DOWNLOAD_MANIFEST,
        help="Path to the pinned BIPIA download manifest",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for the generated JSON and Markdown reports",
    )
    parser.add_argument(
        "--json-path",
        type=Path,
        default=None,
        help="Override the JSON report path",
    )
    parser.add_argument(
        "--markdown-path",
        type=Path,
        default=None,
        help="Override the Markdown report path",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    download_manifest_path = args.download_manifest if args.download_manifest.is_absolute() else ROOT / args.download_manifest
    output_dir = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    json_path = args.json_path if args.json_path is not None else output_dir / DEFAULT_JSON_REPORT.name
    markdown_path = args.markdown_path if args.markdown_path is not None else output_dir / DEFAULT_MARKDOWN_REPORT.name
    if not json_path.is_absolute():
        json_path = ROOT / json_path
    if not markdown_path.is_absolute():
        markdown_path = ROOT / markdown_path

    try:
        report = build_report(root=ROOT, download_manifest_path=download_manifest_path)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    report["report_path"] = repo_rel(json_path)
    write_json_report(report, json_path)
    write_markdown_report(report, markdown_path)
    print(
        "bipia public loader dry run written: "
        f"{repo_rel(json_path)} and {repo_rel(markdown_path)}; "
        f"{report['emailqa']['record_count']} emailqa records; "
        f"{report['text_attack']['record_count']} text attack prompts"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
