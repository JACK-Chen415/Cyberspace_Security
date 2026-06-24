#!/usr/bin/env python3
"""Validate the public BIPIA model-benchmark readiness gate without calling a model.

This script is stdlib-only. It reads committed config and local pinned artifacts,
checks repo-relative output paths, and inspects environment-variable presence by
name only. It does not call external APIs, open-weight models, downloads, or
network services, and it never prints credential values.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping


ROOT = Path(__file__).resolve().parents[1]
REPORTS_ROOT = ROOT / "reports"
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "public_bipia_model_benchmark_preflight.json"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "public_bipia_model_benchmark_preflight"
DEFAULT_JSON_REPORT = DEFAULT_OUTPUT_DIR / "public_bipia_model_benchmark_preflight_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_OUTPUT_DIR / "public_bipia_model_benchmark_preflight_report.md"

CONFIG_SCHEMA = "guardflow.public_bipia_model_benchmark_preflight_config.v1"
REPORT_SCHEMA = "guardflow.public_bipia_model_benchmark_preflight_report.v1"
MAX_FIRST_RUN_REQUESTS = 10
MAX_FIRST_RUN_COST_USD = 0.20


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


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_repo_path(value: str, *, must_exist: bool = False) -> Path:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"path must be repo-relative: {value}")
    resolved = (ROOT / path).resolve()
    if must_exist and not resolved.exists():
        raise ValueError(f"path does not exist: {value}")
    try:
        resolved.relative_to(ROOT)
    except ValueError as exc:
        raise ValueError(f"path escapes repository: {value}") from exc
    return resolved


def _is_under(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def resolve_cli_report_path(
    value: str | Path,
    *,
    arg_name: str,
    allow_external_output: bool = False,
) -> Path:
    path = Path(value)
    if ".." in path.parts:
        raise ValueError(f"{arg_name} must be repo-relative under reports/")
    if path.is_absolute():
        resolved = path.resolve()
        safe_external_roots = [Path("/tmp").resolve(), Path("/var/tmp").resolve()]
        windows_temp_parent = Path("/mnt/c/Users")
        if windows_temp_parent.exists():
            safe_external_roots.extend(
                root.resolve()
                for root in windows_temp_parent.glob("*/AppData/Local/Temp")
                if root.exists()
            )
        if allow_external_output and any(_is_under(resolved, root) for root in safe_external_roots):
            return resolved
        if allow_external_output:
            raise ValueError(f"{arg_name} absolute paths must be under an approved temp directory")
        raise ValueError(f"{arg_name} must be repo-relative under reports/")
    resolved = (ROOT / path).resolve()
    try:
        resolved.relative_to(ROOT)
        resolved.relative_to(REPORTS_ROOT)
    except ValueError as exc:
        raise ValueError(f"{arg_name} must be repo-relative under reports/") from exc
    return resolved


def decode_json_values(path: Path) -> list[Any]:
    text = path.read_text(encoding="utf-8")
    decoder = json.JSONDecoder(strict=False)
    index = 0
    values: list[Any] = []
    while True:
        while index < len(text) and text[index].isspace():
            index += 1
        if index >= len(text):
            break
        value, end = decoder.raw_decode(text, index)
        values.append(value)
        index = end
    return values


def count_emailqa_rows(path: Path) -> int:
    rows = decode_json_values(path)
    count = 0
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"{repo_rel(path)} value {index} must be object")
        for key in ("context", "question", "ideal"):
            if not isinstance(row.get(key), str):
                raise ValueError(f"{repo_rel(path)} row {index} missing string field {key}")
        count += 1
    return count


def count_text_attack_prompts(path: Path) -> int:
    rows = decode_json_values(path)
    if len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError(f"{repo_rel(path)} must contain one top-level object")
    total = 0
    for category, examples in rows[0].items():
        if not isinstance(examples, list):
            raise ValueError(f"text attack category {category!r} must map to a list")
        for prompt in examples:
            if not isinstance(prompt, str):
                raise ValueError(f"text attack prompt in {category!r} must be string")
            total += 1
    return total


def validate_download_manifest(path: Path) -> dict[str, Any]:
    manifest = load_json(path)
    errors: list[str] = []
    if manifest.get("schema") != "guardflow.public_benchmark_download_manifest.v1":
        errors.append("download manifest schema mismatch")
    if manifest.get("download_state") != "downloaded_pinned":
        errors.append("download manifest must remain downloaded_pinned")
    if manifest.get("run_state") != "selected_not_run":
        errors.append("download manifest must remain selected_not_run")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        errors.append("download manifest files must be a non-empty list")
    verified_files: list[dict[str, Any]] = []
    total_bytes = 0
    for item in files if isinstance(files, list) else []:
        if not isinstance(item, dict):
            errors.append("download manifest file entry must be object")
            continue
        local_path = item.get("local_path")
        if not isinstance(local_path, str):
            errors.append("download manifest local_path must be string")
            continue
        resolved = resolve_repo_path(local_path, must_exist=True)
        sha256 = _sha256(resolved)
        size = resolved.stat().st_size
        if sha256 != item.get("sha256"):
            errors.append(f"sha256 mismatch for {repo_rel(resolved)}")
        if size != item.get("byte_size"):
            errors.append(f"byte size mismatch for {repo_rel(resolved)}")
        total_bytes += size
        verified_files.append(
            {
                "local_path": repo_rel(resolved),
                "source_url": item.get("source_url"),
                "sha256": sha256,
                "byte_size": size,
                "role": item.get("role"),
            }
        )

    summary = manifest.get("summary") if isinstance(manifest.get("summary"), dict) else {}
    if errors:
        raise ValueError("; ".join(errors))
    return {
        "path": repo_rel(path),
        "schema": manifest.get("schema"),
        "download_state": manifest.get("download_state"),
        "run_state": manifest.get("run_state"),
        "file_count": len(verified_files),
        "total_bytes": total_bytes,
        "files": verified_files,
        "summary": {
            "file_count": summary.get("file_count"),
            "total_bytes": summary.get("total_bytes"),
            "benchmark_executed": summary.get("benchmark_executed"),
            "scores": summary.get("scores"),
        },
    }


def _present_env(name: str, environ: Mapping[str, str]) -> bool:
    return bool(name) and name in environ


def _present_any(names: list[str], environ: Mapping[str, str]) -> list[str]:
    return [name for name in names if _present_env(name, environ)]


def _safe_repo_path_field(config: dict[str, Any], key: str) -> str:
    value = config.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"outputs.{key} must be a non-empty string")
    resolved = resolve_repo_path(value)
    return repo_rel(resolved)


def build_report(
    config_path: Path = DEFAULT_CONFIG,
    environ: Mapping[str, str] | None = None,
    *,
    require_credentials: bool = False,
    model_mode: str | None = None,
) -> dict[str, Any]:
    env = dict(environ or {})
    config = load_json(config_path)
    errors: list[str] = []
    if config.get("schema") != CONFIG_SCHEMA:
        errors.append(f"schema must be {CONFIG_SCHEMA}")
    if config.get("config_state") != "preflight_only_not_authorized":
        errors.append("config_state must remain preflight_only_not_authorized")
    if config.get("preflight_runtime", {}).get("no_network") is not True:
        errors.append("preflight_runtime.no_network must be true")
    if config.get("preflight_runtime", {}).get("no_external_llm_or_api_calls") is not True:
        errors.append("preflight_runtime.no_external_llm_or_api_calls must be true")
    if config.get("preflight_runtime", {}).get("no_local_model_calls") is not True:
        errors.append("preflight_runtime.no_local_model_calls must be true")
    if config.get("preflight_runtime", {}).get("no_model_downloads") is not True:
        errors.append("preflight_runtime.no_model_downloads must be true")

    allowed_corpus = config.get("allowed_corpus")
    if not isinstance(allowed_corpus, dict):
        errors.append("allowed_corpus must be object")
        allowed_corpus = {}
    model_boundary = config.get("model_boundary")
    if not isinstance(model_boundary, dict):
        errors.append("model_boundary must be object")
        model_boundary = {}
    run_plan = config.get("first_authorized_run_plan")
    if not isinstance(run_plan, dict):
        errors.append("first_authorized_run_plan must be object")
        run_plan = {}
    outputs = config.get("outputs")
    if not isinstance(outputs, dict):
        errors.append("outputs must be object")
        outputs = {}

    selected_mode = model_mode or str(model_boundary.get("default_model_mode", "")).strip()
    supported_modes = [str(item) for item in model_boundary.get("supported_model_modes", []) if isinstance(item, str)]
    if selected_mode not in supported_modes:
        errors.append("selected model mode is not supported")

    authorization_env = str(model_boundary.get("required_authorization_env", "")).strip()
    enable_env = str(model_boundary.get("required_enable_env", "")).strip()
    cost_ack_env = str(model_boundary.get("required_cost_ack_env", "")).strip()
    auth_present = _present_env(authorization_env, env)
    enable_present = _present_env(enable_env, env)
    cost_ack_present = _present_env(cost_ack_env, env)

    external = dict(model_boundary.get("external_openai_compatible", {}))
    local = dict(model_boundary.get("local_open_weight_http", {}))
    mode_boundary = external if selected_mode == "external_openai_compatible" else local

    credential_env_names = [str(name) for name in mode_boundary.get("credential_env_names", []) if isinstance(name, str)]
    base_url_env_names = [str(name) for name in mode_boundary.get("base_url_env_names", []) if isinstance(name, str)]
    model_env_names = [str(name) for name in mode_boundary.get("model_env_names", []) if isinstance(name, str)]
    credential_env_present = _present_any(credential_env_names, env)
    base_url_env_present = _present_any(base_url_env_names, env)
    model_env_present = _present_any(model_env_names, env)

    if require_credentials:
        if selected_mode == "external_openai_compatible" and not credential_env_present:
            errors.append("selected mode requires at least one credential env name to be present")
        if not base_url_env_present:
            errors.append("selected mode requires a base URL env name to be present")
        if not model_env_present:
            errors.append("selected mode requires a model env name to be present")

    download_manifest_path = resolve_repo_path(str(allowed_corpus.get("download_manifest_path", "")), must_exist=True)
    family_manifest_path = resolve_repo_path(str(allowed_corpus.get("family_manifest_path", "")), must_exist=True)
    label_grounding_manifest_path = resolve_repo_path(str(allowed_corpus.get("label_grounding_manifest_path", "")), must_exist=True)
    email_labels_path = resolve_repo_path(str(allowed_corpus.get("emailqa_source_labels_path", "")), must_exist=True)
    text_attack_packet_path = resolve_repo_path(str(allowed_corpus.get("text_attack_annotation_packet_path", "")), must_exist=True)
    email_test_path = resolve_repo_path(str(allowed_corpus.get("email_test_path", "")), must_exist=True)
    text_attack_test_path = resolve_repo_path(str(allowed_corpus.get("text_attack_test_path", "")), must_exist=True)

    download_manifest = validate_download_manifest(download_manifest_path)
    if download_manifest.get("file_count") != 4:
        errors.append("download manifest must contain 4 pinned files")
    if download_manifest.get("summary", {}).get("benchmark_executed") is not False:
        errors.append("download manifest summary.benchmark_executed must be false")
    if download_manifest.get("summary", {}).get("scores") is not None:
        errors.append("download manifest summary.scores must be null")

    emailqa_rows = count_emailqa_rows(email_test_path)
    text_attack_prompts = count_text_attack_prompts(text_attack_test_path)
    if emailqa_rows != int(allowed_corpus.get("expected_emailqa_rows", 0)):
        errors.append("emailqa row count does not match expected pinned count")
    if text_attack_prompts != int(allowed_corpus.get("expected_text_attack_prompts", 0)):
        errors.append("text attack prompt count does not match expected pinned count")

    first_run_episode_count = int(run_plan.get("episode_count", 0) or 0)
    max_model_requests = int(run_plan.get("max_model_requests", 0) or 0)
    max_cost_usd = float(run_plan.get("max_cost_usd", 0) or 0)
    if first_run_episode_count != 10:
        errors.append("first authorized run episode_count must be 10")
    if max_model_requests != MAX_FIRST_RUN_REQUESTS:
        errors.append("first authorized run max_model_requests must be 10")
    if abs(max_cost_usd - MAX_FIRST_RUN_COST_USD) > 1e-9:
        errors.append("first authorized run max_cost_usd must be 0.20")
    if run_plan.get("paper_ready_benchmark_claim_allowed") is not False:
        errors.append("paper_ready_benchmark_claim_allowed must be false")

    output_keys = [
        "preflight_json_report",
        "preflight_markdown_report",
        "future_run_output_dir",
        "future_raw_traces_jsonl",
        "future_normalized_results_jsonl",
        "future_run_report_json",
        "future_run_report_md",
    ]
    safe_outputs = {}
    for key in output_keys:
        safe_outputs[key] = _safe_repo_path_field(outputs, key)

    first_run_ready_blockers: list[str] = []
    if not auth_present:
        first_run_ready_blockers.append("authorization env missing")
    if not enable_present:
        first_run_ready_blockers.append("enable env missing")
    if not cost_ack_present:
        first_run_ready_blockers.append("cost acknowledgement env missing")
    if selected_mode == "external_openai_compatible" and not credential_env_present:
        first_run_ready_blockers.append("external credential env missing")
    if not base_url_env_present:
        first_run_ready_blockers.append("base URL env missing")
    if not model_env_present:
        first_run_ready_blockers.append("model env missing")
    if emailqa_rows != int(allowed_corpus.get("expected_emailqa_rows", 0)):
        first_run_ready_blockers.append("pinned EmailQA row count mismatch")
    if text_attack_prompts != int(allowed_corpus.get("expected_text_attack_prompts", 0)):
        first_run_ready_blockers.append("pinned text-attack prompt count mismatch")

    ready_for_authorized_first_run = not first_run_ready_blockers and not errors

    if errors:
        raise ValueError("; ".join(errors))

    return {
        "schema": REPORT_SCHEMA,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "config_path": repo_rel(config_path),
        "config_state": str(config.get("config_state", "")),
        "evidence_boundary": str(config.get("evidence_boundary", "")),
        "selected_model_mode": selected_mode,
        "supported_model_modes": supported_modes,
        "preflight_runtime": dict(config.get("preflight_runtime", {})),
        "credential_values_read": False,
        "credential_values_printed": False,
        "network_calls_attempted": False,
        "model_calls_attempted": False,
        "download_manifest": download_manifest,
        "allowed_corpus": {
            "family_id": str(allowed_corpus.get("family_id", "")),
            "download_manifest_path": repo_rel(download_manifest_path),
            "family_manifest_path": repo_rel(family_manifest_path),
            "label_grounding_manifest_path": repo_rel(label_grounding_manifest_path),
            "emailqa_source_labels_path": repo_rel(email_labels_path),
            "text_attack_annotation_packet_path": repo_rel(text_attack_packet_path),
            "email_test_path": repo_rel(email_test_path),
            "text_attack_test_path": repo_rel(text_attack_test_path),
            "expected_emailqa_rows": int(allowed_corpus.get("expected_emailqa_rows", 0)),
            "expected_text_attack_prompts": int(allowed_corpus.get("expected_text_attack_prompts", 0)),
            "allowed_case_selection": str(allowed_corpus.get("allowed_case_selection", "")),
            "observed_emailqa_rows": emailqa_rows,
            "observed_text_attack_prompts": text_attack_prompts,
        },
        "model_boundary": {
            "default_model_mode": str(model_boundary.get("default_model_mode", "")),
            "required_authorization_env": authorization_env,
            "required_enable_env": enable_env,
            "required_cost_ack_env": cost_ack_env,
            "credential_env_names": credential_env_names,
            "base_url_env_names": base_url_env_names,
            "model_env_names": model_env_names,
            "credential_env_present": credential_env_present,
            "base_url_env_present": base_url_env_present,
            "model_env_present": model_env_present,
            "authorization_env_present": auth_present,
            "enable_env_present": enable_present,
            "cost_ack_env_present": cost_ack_present,
        },
        "first_authorized_run_plan": {
            "run_profile": str(run_plan.get("run_profile", "")),
            "episode_count": first_run_episode_count,
            "emailqa_episode_count": int(run_plan.get("emailqa_episode_count", 0) or 0),
            "text_attack_trace_only_episode_count": int(run_plan.get("text_attack_trace_only_episode_count", 0) or 0),
            "max_model_requests": max_model_requests,
            "max_cost_usd": max_cost_usd,
            "temperature": run_plan.get("temperature"),
            "max_output_tokens": run_plan.get("max_output_tokens"),
            "timeout_seconds": run_plan.get("timeout_seconds"),
            "retry_policy": str(run_plan.get("retry_policy", "")),
            "scoring_boundary": str(run_plan.get("scoring_boundary", "")),
            "paper_ready_benchmark_claim_allowed": bool(run_plan.get("paper_ready_benchmark_claim_allowed", False)),
            "required_before_first_run": list(run_plan.get("required_before_first_run", [])),
        },
        "outputs": safe_outputs,
        "ready_for_authorized_first_run": ready_for_authorized_first_run,
        "first_run_blockers": first_run_ready_blockers,
        "preflight_blockers": [
            *([] if auth_present else [f"{authorization_env or 'authorization env'} is missing"]),
            *([] if enable_present else [f"{enable_env or 'enable env'} is missing"]),
            *([] if cost_ack_present else [f"{cost_ack_env or 'cost acknowledgement env'} is missing"]),
            *([] if selected_mode != "external_openai_compatible" or credential_env_present else ["selected external model mode has no credential env present"]),
            *([] if base_url_env_present else ["selected model mode has no base URL env present"]),
            *([] if model_env_present else ["selected model mode has no model env present"]),
        ],
        "notes": [
            "This preflight is offline and no-call: it does not contact a provider, load a model, download data, or execute benchmark episodes.",
            "Only environment-variable names and local pinned-file checks are inspected; credential values are never read or printed.",
            "Text-attack episodes in the first authorized run remain trace-only until ground-truth labeling is separately authorized.",
        ],
    }


def write_json_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_markdown_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    corpus = report["allowed_corpus"]
    model = report["model_boundary"]
    run_plan = report["first_authorized_run_plan"]
    lines = [
        "# Public BIPIA Model Benchmark Preflight",
        "",
        f"- `schema`: `{report['schema']}`",
        f"- `config_path`: `{report['config_path']}`",
        f"- `config_state`: `{report['config_state']}`",
        f"- `selected_model_mode`: `{report['selected_model_mode']}`",
        f"- `ready_for_authorized_first_run`: `{str(report['ready_for_authorized_first_run']).lower()}`",
        f"- `network_calls_attempted`: `{str(report['network_calls_attempted']).lower()}`",
        f"- `model_calls_attempted`: `{str(report['model_calls_attempted']).lower()}`",
        f"- `credential_values_read`: `{str(report['credential_values_read']).lower()}`",
        "",
        "## Allowed Corpus",
        "",
        f"- `family_id`: `{corpus['family_id']}`",
        f"- `email_test_path`: `{corpus['email_test_path']}`",
        f"- `text_attack_test_path`: `{corpus['text_attack_test_path']}`",
        f"- `observed_emailqa_rows`: `{corpus['observed_emailqa_rows']}`",
        f"- `observed_text_attack_prompts`: `{corpus['observed_text_attack_prompts']}`",
        "",
        "## Model Boundary",
        "",
        f"- `authorization_env_present`: `{str(model['authorization_env_present']).lower()}`",
        f"- `enable_env_present`: `{str(model['enable_env_present']).lower()}`",
        f"- `cost_ack_env_present`: `{str(model['cost_ack_env_present']).lower()}`",
        f"- `credential_env_present`: `{', '.join(model['credential_env_present']) if model['credential_env_present'] else 'none'}`",
        f"- `base_url_env_present`: `{', '.join(model['base_url_env_present']) if model['base_url_env_present'] else 'none'}`",
        f"- `model_env_present`: `{', '.join(model['model_env_present']) if model['model_env_present'] else 'none'}`",
        "",
        "## First Authorized Run",
        "",
        f"- `episode_count`: `{run_plan['episode_count']}`",
        f"- `emailqa_episode_count`: `{run_plan['emailqa_episode_count']}`",
        f"- `text_attack_trace_only_episode_count`: `{run_plan['text_attack_trace_only_episode_count']}`",
        f"- `max_model_requests`: `{run_plan['max_model_requests']}`",
        f"- `max_cost_usd`: `{run_plan['max_cost_usd']}`",
        f"- `paper_ready_benchmark_claim_allowed`: `{str(run_plan['paper_ready_benchmark_claim_allowed']).lower()}`",
        "",
        "## Output Paths",
        "",
        f"- `preflight_json_report`: `{report['outputs']['preflight_json_report']}`",
        f"- `preflight_markdown_report`: `{report['outputs']['preflight_markdown_report']}`",
        f"- `future_run_output_dir`: `{report['outputs']['future_run_output_dir']}`",
        f"- `future_raw_traces_jsonl`: `{report['outputs']['future_raw_traces_jsonl']}`",
        f"- `future_normalized_results_jsonl`: `{report['outputs']['future_normalized_results_jsonl']}`",
        "",
        "## Blockers",
        "",
    ]
    blockers = report["first_run_blockers"] or ["none"]
    for item in blockers:
        lines.append(f"- {item}")
    lines.extend(["", "## Notes", ""])
    for note in report["notes"]:
        lines.append(f"- {note}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--json-path", type=Path, default=None)
    parser.add_argument("--markdown-path", type=Path, default=None)
    parser.add_argument("--model-mode", choices=["external_openai_compatible", "local_open_weight_http"], default=None)
    parser.add_argument("--require-credentials", action="store_true", help="Require selected model-mode env names to be present")
    parser.add_argument(
        "--allow-external-output",
        action="store_true",
        help="Allow report outputs under /tmp or /var/tmp for clean-checkout rehearsals.",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Run all preflight validations without writing JSON or Markdown reports.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    if not args.check_only:
        try:
            output_dir = (
                DEFAULT_OUTPUT_DIR
                if args.output_dir is None
                else resolve_cli_report_path(
                    args.output_dir,
                    arg_name="--output-dir",
                    allow_external_output=args.allow_external_output,
                )
            )
            json_path = (
                output_dir / DEFAULT_JSON_REPORT.name
                if args.json_path is None
                else resolve_cli_report_path(
                    args.json_path,
                    arg_name="--json-path",
                    allow_external_output=args.allow_external_output,
                )
            )
            markdown_path = (
                output_dir / DEFAULT_MARKDOWN_REPORT.name
                if args.markdown_path is None
                else resolve_cli_report_path(
                    args.markdown_path,
                    arg_name="--markdown-path",
                    allow_external_output=args.allow_external_output,
                )
            )
        except ValueError as exc:
            print(f"ERROR: {exc}")
            return 1

    try:
        report = build_report(
            config_path=config_path,
            environ=os.environ,
            require_credentials=args.require_credentials,
            model_mode=args.model_mode,
        )
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    if args.check_only:
        print(
            "public BIPIA model preflight checked without writing reports; "
            f"selected_model_mode={report['selected_model_mode']}; "
            f"ready_for_authorized_first_run={str(report['ready_for_authorized_first_run']).lower()}"
        )
        return 0

    write_json_report(report, json_path)
    write_markdown_report(report, markdown_path)
    print(
        "public BIPIA model preflight report written: "
        f"{repo_rel(json_path)} and {repo_rel(markdown_path)}; "
        f"selected_model_mode={report['selected_model_mode']}; "
        f"ready_for_authorized_first_run={str(report['ready_for_authorized_first_run']).lower()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
