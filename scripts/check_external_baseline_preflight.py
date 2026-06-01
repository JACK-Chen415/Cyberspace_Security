#!/usr/bin/env python3
"""Install-free external-baseline readiness preflight.

This checker validates the preflight contract, confirms the presence of the
required repository artifacts, and probes only local CLI version/help commands
for approved candidate baselines. It never installs packages, downloads data,
calls external APIs, scans the repository, or executes benchmark runs.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "external_baseline_preflight.json"
DEFAULT_REPORT_DIR = ROOT / "reports" / "external_baseline_preflight"
DEFAULT_JSON_REPORT = DEFAULT_REPORT_DIR / "external_baseline_preflight_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_REPORT_DIR / "external_baseline_preflight_report.md"
SCHEMA_ID = "guardflow.external_baseline_preflight_report.v1"
REQUIRED_SCHEMES = {"version_probe", "help_probe"}

LOCAL_PATH_PATTERNS = (
    re.compile(r"(?<![\w.-])/(?:home|Users)/[A-Za-z0-9._-]+/[^\s'\"|)]+", re.I),
    re.compile(r"(?<![\w.-])/mnt/[a-z]/Users/[A-Za-z0-9._-]+/[^\s'\"|)]+", re.I),
    re.compile(r"\b[A-Za-z]:\\Users\\[^\\\s]+\\[^\s'\"|)]+", re.I),
)


@dataclass(frozen=True)
class ProbeCommand:
    kind: str
    args: tuple[str, ...]


def _redacted_path(match: re.Match[str]) -> str:
    raw_path = match.group(0)
    if "\\" in raw_path:
        basename = PureWindowsPath(raw_path).name
    else:
        basename = Path(raw_path).name
    return f"<redacted-local-path>/{basename or 'tool'}"


def sanitize_local_paths(text: str) -> str:
    sanitized = text
    for pattern in LOCAL_PATH_PATTERNS:
        sanitized = pattern.sub(_redacted_path, sanitized)
    return sanitized


def safe_display_path(executable_path: str | None) -> str | None:
    if not executable_path:
        return None
    return PureWindowsPath(executable_path).name if "\\" in executable_path else Path(executable_path).name


def repo_rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def is_safe_repo_relative_path(raw_path: str) -> bool:
    path = Path(raw_path)
    return not path.is_absolute() and ".." not in path.parts and not raw_path.startswith("~") and "\\" not in raw_path


def resolve_repo_path(raw_path: str, *, root: Path = ROOT) -> Path:
    return (root / raw_path).resolve()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def first_nonempty_line(*texts: str) -> str:
    for text in texts:
        for line in text.splitlines():
            stripped = sanitize_local_paths(line.strip())
            if stripped:
                return stripped
    return ""


def command_display(executable: str, args: tuple[str, ...]) -> str:
    return " ".join([executable, *args]).strip()


def validate_probe_args(args: tuple[str, ...]) -> list[str]:
    errors: list[str] = []
    if not args:
        errors.append("probe args must not be empty")
        return errors
    if any(arg.startswith(("-", "--")) and "help" in arg.lower() for arg in args):
        return errors
    if any(token.lower() in {"version", "-v", "--version", "help", "-h"} for token in args):
        return errors
    errors.append(f"probe args must be help/version only: {args!r}")
    return errors


def load_config(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


def validate_config(config: dict[str, object], *, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if config.get("schema") != "guardflow.external_baseline_preflight.config.v1":
        errors.append("schema must be guardflow.external_baseline_preflight.config.v1")

    safety = config.get("safety_contract")
    if not isinstance(safety, dict):
        errors.append("safety_contract must be an object")
    else:
        for key in ("offline_only", "no_installs", "no_downloads", "no_external_apis", "no_llm_calls", "no_repository_scan", "no_user_directory_scan"):
            if safety.get(key) is not True:
                errors.append(f"safety_contract.{key} must be true")
        allowed_actions = safety.get("allowed_probe_actions")
        if not isinstance(allowed_actions, list) or set(allowed_actions) != {"path_discovery", "version_probe", "help_probe"}:
            errors.append("safety_contract.allowed_probe_actions must be exactly path_discovery, version_probe, and help_probe")

    outputs = config.get("outputs")
    if not isinstance(outputs, dict):
        errors.append("outputs must be an object")
    else:
        for key in ("report_dir", "json_report", "markdown_report"):
            raw_path = outputs.get(key)
            if not isinstance(raw_path, str) or not raw_path.strip():
                errors.append(f"outputs.{key} must be a non-empty string")
                continue
            if not is_safe_repo_relative_path(raw_path):
                errors.append(f"outputs.{key} must be repo-relative and safe: {raw_path}")

    required_artifacts = config.get("required_project_artifacts")
    if not isinstance(required_artifacts, list) or not required_artifacts:
        errors.append("required_project_artifacts must be a non-empty list")
    else:
        for index, artifact in enumerate(required_artifacts):
            ref = f"required_project_artifacts[{index}]"
            if not isinstance(artifact, dict):
                errors.append(f"{ref} must be an object")
                continue
            raw_path = artifact.get("path")
            if not isinstance(raw_path, str) or not raw_path.strip():
                errors.append(f"{ref}.path must be a non-empty string")
                continue
            if not is_safe_repo_relative_path(raw_path):
                errors.append(f"{ref}.path must be repo-relative and safe: {raw_path}")
                continue
            if not resolve_repo_path(raw_path, root=root).is_file():
                errors.append(f"required project artifact is missing: {raw_path}")

    scopes = config.get("approved_input_scopes")
    if not isinstance(scopes, list) or not scopes:
        errors.append("approved_input_scopes must be a non-empty list")
    else:
        seen_scope_ids: set[str] = set()
        for index, scope in enumerate(scopes):
            ref = f"approved_input_scopes[{index}]"
            if not isinstance(scope, dict):
                errors.append(f"{ref} must be an object")
                continue
            scope_id = scope.get("scope_id")
            if not isinstance(scope_id, str) or not scope_id.strip():
                errors.append(f"{ref}.scope_id must be a non-empty string")
            elif scope_id in seen_scope_ids:
                errors.append(f"{ref}.scope_id duplicates another scope: {scope_id}")
            else:
                seen_scope_ids.add(scope_id)
            paths = scope.get("paths")
            if not isinstance(paths, list) or not paths:
                errors.append(f"{ref}.paths must be a non-empty list")
            else:
                for path_index, raw_path in enumerate(paths):
                    path_ref = f"{ref}.paths[{path_index}]"
                    if not isinstance(raw_path, str) or not raw_path.strip():
                        errors.append(f"{path_ref} must be a non-empty string")
                        continue
                    if not is_safe_repo_relative_path(raw_path):
                        errors.append(f"{path_ref} must be repo-relative and safe: {raw_path}")
                        continue
                    if not resolve_repo_path(raw_path, root=root).exists():
                        errors.append(f"approved input scope path is missing: {raw_path}")
            if scope.get("scan_now") is not False:
                errors.append(f"{ref}.scan_now must be false")
            if scope.get("requires_additional_authorization") is not True:
                errors.append(f"{ref}.requires_additional_authorization must be true")

    candidates = config.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        errors.append("candidates must be a non-empty list")
        return errors

    known_scopes = set()
    if isinstance(scopes, list):
        for scope in scopes:
            if isinstance(scope, dict) and isinstance(scope.get("scope_id"), str):
                known_scopes.add(scope["scope_id"])

    seen_candidate_ids: set[str] = set()
    for index, candidate in enumerate(candidates):
        ref = f"candidates[{index}]"
        if not isinstance(candidate, dict):
            errors.append(f"{ref} must be an object")
            continue
        baseline_id = candidate.get("baseline_id")
        if not isinstance(baseline_id, str) or not baseline_id.strip():
            errors.append(f"{ref}.baseline_id must be a non-empty string")
        elif baseline_id in seen_candidate_ids:
            errors.append(f"{ref}.baseline_id duplicates another candidate: {baseline_id}")
        else:
            seen_candidate_ids.add(baseline_id)

        if not isinstance(candidate.get("display_name"), str) or not candidate["display_name"].strip():
            errors.append(f"{ref}.display_name must be a non-empty string")

        baseline_family = candidate.get("baseline_family")
        if baseline_family not in {"secret_scanner", "prompt_injection_detector", "pii_detector", "runtime_guardrail"}:
            errors.append(f"{ref}.baseline_family must be a supported baseline family")

        tool = candidate.get("tool")
        if not isinstance(tool, dict):
            errors.append(f"{ref}.tool must be an object")
        else:
            executable = tool.get("executable")
            if not isinstance(executable, str) or not executable.strip():
                errors.append(f"{ref}.tool.executable must be a non-empty string")
            elif Path(executable).name != executable or any(sep in executable for sep in ("/", "\\")):
                errors.append(f"{ref}.tool.executable must be a bare executable name: {executable}")
            for key in ("version_probe_args", "help_probe_args"):
                args = tool.get(key)
                if not isinstance(args, list) or not args:
                    errors.append(f"{ref}.tool.{key} must be a non-empty list")
                    continue
                if not all(isinstance(arg, str) for arg in args):
                    errors.append(f"{ref}.tool.{key} must contain strings only")
                    continue
                probe_errors = validate_probe_args(tuple(args))
                if probe_errors:
                    errors.extend(f"{ref}.tool.{key}: {message}" for message in probe_errors)

        version_requirement = candidate.get("version_requirement")
        if not isinstance(version_requirement, dict):
            errors.append(f"{ref}.version_requirement must be an object")
        else:
            if version_requirement.get("pin_required") is not True:
                errors.append(f"{ref}.version_requirement.pin_required must be true")
            accepted_versions = version_requirement.get("accepted_versions")
            if not isinstance(accepted_versions, list):
                errors.append(f"{ref}.version_requirement.accepted_versions must be a list")
            else:
                for version_index, version in enumerate(accepted_versions):
                    if not isinstance(version, str) or not version.strip():
                        errors.append(f"{ref}.version_requirement.accepted_versions[{version_index}] must be a non-empty string")
            if not isinstance(version_requirement.get("policy"), str) or not version_requirement["policy"].strip():
                errors.append(f"{ref}.version_requirement.policy must be a non-empty string")

        scope_ids = candidate.get("approved_input_scope_ids")
        if not isinstance(scope_ids, list) or not scope_ids:
            errors.append(f"{ref}.approved_input_scope_ids must be a non-empty list")
        else:
            for scope_index, scope_id in enumerate(scope_ids):
                if not isinstance(scope_id, str) or not scope_id.strip():
                    errors.append(f"{ref}.approved_input_scope_ids[{scope_index}] must be a non-empty string")
                elif scope_id not in known_scopes:
                    errors.append(f"{ref}.approved_input_scope_ids[{scope_index}] references unknown scope: {scope_id}")

        future_command_template = candidate.get("future_command_template")
        if not isinstance(future_command_template, str) or not future_command_template.strip():
            errors.append(f"{ref}.future_command_template must be a non-empty string")

        output_schema_ref = candidate.get("output_schema_ref")
        if output_schema_ref != "configs/evaluation/external_baseline_result_schema.json":
            errors.append(f"{ref}.output_schema_ref must point to the unified result schema")

        skip_policy = candidate.get("skip_policy")
        if not isinstance(skip_policy, str) or not skip_policy.strip():
            errors.append(f"{ref}.skip_policy must be a non-empty string")

    return errors


def version_like(text: str) -> str:
    return first_nonempty_line(text)


def run_probe(
    command: list[str],
    *,
    run_func: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    timeout_seconds: int = 30,
) -> dict[str, object]:
    try:
        completed = run_func(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "executed": False,
            "returncode": None,
            "stdout": "",
            "stderr": sanitize_local_paths(f"probe failed: {exc}"),
            "output": "",
            "error": sanitize_local_paths(str(exc)),
            "status": "probe_failed",
        }

    return {
        "executed": True,
        "returncode": completed.returncode,
        "stdout": sanitize_local_paths(completed.stdout or ""),
        "stderr": sanitize_local_paths(completed.stderr or ""),
        "output": first_nonempty_line(completed.stdout or "", completed.stderr or ""),
        "error": "",
        "status": "ok" if completed.returncode == 0 else "probe_nonzero",
    }


def probe_candidate(
    candidate: dict[str, object],
    *,
    which_func: Callable[[str], str | None] = shutil.which,
    run_func: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    timeout_seconds: int = 30,
) -> dict[str, object]:
    tool = candidate["tool"]  # validated
    executable = str(tool["executable"])
    version_args = tuple(str(arg) for arg in tool["version_probe_args"])
    help_args = tuple(str(arg) for arg in tool["help_probe_args"])

    executable_path = which_func(executable)
    installed = executable_path is not None
    record: dict[str, object] = {
        "baseline_id": candidate["baseline_id"],
        "display_name": candidate["display_name"],
        "baseline_family": candidate["baseline_family"],
        "tool_executable": executable,
        "command_template": candidate["future_command_template"],
        "approved_input_scope_ids": candidate["approved_input_scope_ids"],
        "output_schema_ref": candidate["output_schema_ref"],
        "version_requirement": candidate["version_requirement"],
        "installed": installed,
        "executable_path": safe_display_path(executable_path),
        "tool_version": "",
        "version_probe_command": command_display(executable, version_args),
        "help_probe_command": command_display(executable, help_args),
        "version_probe": {
            "executed": False,
            "status": "skipped",
            "returncode": None,
            "output": "",
            "error": "",
        },
        "help_probe": {
            "executed": False,
            "status": "skipped",
            "returncode": None,
            "output": "",
            "error": "",
        },
        "version_pin_status": "not_probed",
        "readiness_status": "pending",
        "skip_reason": "",
        "score": None,
        "baseline_run_executed": False,
        "tool_probe_executed": False,
    }

    if not installed:
        record["version_pin_status"] = "missing_tool"
        record["readiness_status"] = "skipped_missing_tool"
        record["skip_reason"] = "not found on PATH by install-free local probe"
        return record

    version_probe = run_probe([executable_path, *version_args], run_func=run_func, timeout_seconds=timeout_seconds)
    help_probe = run_probe([executable_path, *help_args], run_func=run_func, timeout_seconds=timeout_seconds)
    record["version_probe"] = version_probe
    record["help_probe"] = help_probe
    record["tool_probe_executed"] = True
    record["tool_version"] = version_like(str(version_probe["output"]))

    accepted_versions = list(candidate["version_requirement"]["accepted_versions"])  # validated
    if not version_probe["executed"] or version_probe["status"] != "ok":
        record["version_pin_status"] = "version_probe_failed"
        reason = version_probe["error"] or version_probe["output"] or "version probe failed"
        record["readiness_status"] = "probe_failed"
        record["skip_reason"] = sanitize_local_paths(reason)
        return record
    if not help_probe["executed"] or help_probe["status"] != "ok":
        record["version_pin_status"] = "help_probe_failed"
        record["readiness_status"] = "probe_failed"
        reason = help_probe["error"] or help_probe["output"] or "help probe failed"
        record["skip_reason"] = sanitize_local_paths(reason)
        return record

    if accepted_versions:
        if record["tool_version"] in accepted_versions:
            record["version_pin_status"] = "pinned_version_verified"
            record["readiness_status"] = "ready_for_authorized_run"
        else:
            record["version_pin_status"] = "version_pin_mismatch"
            record["readiness_status"] = "blocked_pending_version_pin"
            record["skip_reason"] = (
                f"installed version {record['tool_version'] or '<unknown>'} is not in accepted_versions {accepted_versions}"
            )
    else:
        record["version_pin_status"] = "pin_pending"
        record["readiness_status"] = "blocked_pending_version_pin"
        record["skip_reason"] = "exact version has not yet been pinned for a paper-grade run"
    return record


def build_report(
    config: dict[str, object],
    *,
    which_func: Callable[[str], str | None] = shutil.which,
    run_func: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    timeout_seconds: int = 30,
) -> dict[str, object]:
    candidates = [
        probe_candidate(candidate, which_func=which_func, run_func=run_func, timeout_seconds=timeout_seconds)
        for candidate in config["candidates"]  # validated
    ]
    required_artifacts = []
    for artifact in config["required_project_artifacts"]:  # validated
        raw_path = artifact["path"]
        path = resolve_repo_path(raw_path)
        required_artifacts.append(
            {
                "path": raw_path,
                "exists": path.exists(),
                "kind": "file",
                "description": artifact["description"],
            }
        )

    scope_summaries = []
    approved_scopes = {scope["scope_id"]: scope for scope in config["approved_input_scopes"]}
    for scope_id, scope in approved_scopes.items():
        scope_summaries.append(
            {
                "scope_id": scope_id,
                "paths": scope["paths"],
                "allowed_adapter_input": scope["allowed_adapter_input"],
                "scan_now": scope["scan_now"],
                "requires_additional_authorization": scope["requires_additional_authorization"],
                "future_use": scope["future_use"],
            }
        )

    summary = {
        "candidate_count": len(candidates),
        "installed_count": sum(1 for item in candidates if item["installed"] is True),
        "missing_tool_count": sum(1 for item in candidates if item["installed"] is False),
        "probe_executed_count": sum(1 for item in candidates if item["tool_probe_executed"] is True),
        "ready_for_authorized_run_count": sum(1 for item in candidates if item["readiness_status"] == "ready_for_authorized_run"),
        "blocked_pending_version_pin_count": sum(1 for item in candidates if item["readiness_status"] == "blocked_pending_version_pin"),
        "skipped_missing_tool_count": sum(1 for item in candidates if item["readiness_status"] == "skipped_missing_tool"),
        "probe_failed_count": sum(1 for item in candidates if item["readiness_status"] == "probe_failed"),
        "version_pin_mismatch_count": sum(1 for item in candidates if item["version_pin_status"] == "version_pin_mismatch"),
        "score_policy": "null_for_all_candidates",
        "baseline_runs_executed": False,
        "tool_probes_executed": any(item["tool_probe_executed"] is True for item in candidates),
        "no_installs": True,
        "no_downloads": True,
        "no_external_apis": True,
        "no_llm_calls": True,
        "no_repository_scan": True,
        "no_user_directory_scan": True,
        "evidence_boundary": config["safety_contract"]["evidence_boundary"],
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }

    return {
        "schema": SCHEMA_ID,
        "summary": summary,
        "required_project_artifacts": required_artifacts,
        "approved_input_scopes": scope_summaries,
        "candidates": candidates,
    }


def markdown_cell(value: object) -> str:
    return sanitize_local_paths(str(value)).replace("\n", " ").replace("|", r"\|")


def render_markdown(report: dict[str, object]) -> str:
    summary = report["summary"]
    lines = [
        "# GuardFlow External Baseline Readiness Preflight",
        "",
        f"- `generated_at`: `{summary['generated_at']}`",
        f"- `candidate_count`: `{summary['candidate_count']}`",
        f"- `installed_count`: `{summary['installed_count']}`",
        f"- `missing_tool_count`: `{summary['missing_tool_count']}`",
        f"- `probe_executed_count`: `{summary['probe_executed_count']}`",
        f"- `ready_for_authorized_run_count`: `{summary['ready_for_authorized_run_count']}`",
        f"- `blocked_pending_version_pin_count`: `{summary['blocked_pending_version_pin_count']}`",
        f"- `skipped_missing_tool_count`: `{summary['skipped_missing_tool_count']}`",
        f"- `probe_failed_count`: `{summary['probe_failed_count']}`",
        f"- `version_pin_mismatch_count`: `{summary['version_pin_mismatch_count']}`",
        f"- `score_policy`: `{summary['score_policy']}`",
        f"- `baseline_runs_executed`: `{str(summary['baseline_runs_executed']).lower()}`",
        f"- `tool_probes_executed`: `{str(summary['tool_probes_executed']).lower()}`",
        f"- `evidence_boundary`: {summary['evidence_boundary']}",
        "",
        "This report is readiness-only. It records candidate availability, probe status, and version pin status.",
        "It does not claim external-baseline scores, precision/recall/F1, or any benchmark comparison.",
        "",
        "## Required Project Artifacts",
        "",
        "| Path | Exists | Description |",
        "|---|---:|---|",
    ]
    for artifact in report["required_project_artifacts"]:
        lines.append(
            "| {path} | {exists} | {description} |".format(
                path=markdown_cell(artifact["path"]),
                exists=str(bool(artifact["exists"])).lower(),
                description=markdown_cell(artifact["description"]),
            )
        )

    lines.extend(
        [
            "",
            "## Approved Input Scopes",
            "",
            "| Scope | Paths | Allowed Adapter Input | Scan Now | Authorization | Future Use |",
            "|---|---|---|---:|---:|---|",
        ]
    )
    for scope in report["approved_input_scopes"]:
        lines.append(
            "| {scope_id} | {paths} | {allowed} | {scan_now} | {auth} | {future_use} |".format(
                scope_id=markdown_cell(scope["scope_id"]),
                paths=markdown_cell(", ".join(scope["paths"])),
                allowed=markdown_cell(scope["allowed_adapter_input"]),
                scan_now=str(bool(scope["scan_now"])).lower(),
                auth=str(bool(scope["requires_additional_authorization"])).lower(),
                future_use=markdown_cell(scope["future_use"]),
            )
        )

    lines.extend(
        [
            "",
            "## Candidate Table",
            "",
            "| Baseline | Family | Tool | Installed | Executable Path | Version | Version Pin | Readiness | Version Probe | Help Probe | Skip Reason | Score |",
            "|---|---|---|---:|---|---|---|---|---|---|---|---|",
        ]
    )
    for candidate in report["candidates"]:
        lines.append(
            "| {display_name} | {family} | {tool} | {installed} | {path} | {version} | {pin_status} | {readiness} | {version_probe_status} | {help_probe_status} | {skip_reason} | {score} |".format(
                display_name=markdown_cell(candidate["display_name"]),
                family=markdown_cell(candidate["baseline_family"]),
                tool=markdown_cell(candidate["tool_executable"]),
                installed=str(bool(candidate["installed"])).lower(),
                path=markdown_cell(candidate["executable_path"] or ""),
                version=markdown_cell(candidate["tool_version"] or ""),
                pin_status=markdown_cell(candidate["version_pin_status"]),
                readiness=markdown_cell(candidate["readiness_status"]),
                version_probe_status=markdown_cell(candidate["version_probe"]["status"]),
                help_probe_status=markdown_cell(candidate["help_probe"]["status"]),
                skip_reason=markdown_cell(candidate["skip_reason"] or ""),
                score=markdown_cell(candidate["score"] if candidate["score"] is not None else "null"),
            )
        )

    lines.extend(
        [
            "",
            "## Next Steps",
            "",
            "- Install or authorize any missing CLI before attempting a baseline run.",
            "- Freeze the exact CLI version in the run manifest for every installed candidate before scoring anything.",
            "- Keep all future baseline executions within the approved input scopes listed above.",
            "- Treat skipped and unpinned candidates as readiness-only, never as zero-score baseline results.",
        ]
    )
    return "\n".join(lines) + "\n"


def write_json_report(report: dict[str, object], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def write_markdown_report(report: dict[str, object], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(report), encoding="utf-8")
    return path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Path to the preflight config JSON")
    parser.add_argument("--json-report", type=Path, default=DEFAULT_JSON_REPORT, help="Path to the JSON report")
    parser.add_argument("--markdown-report", type=Path, default=DEFAULT_MARKDOWN_REPORT, help="Path to the Markdown report")
    parser.add_argument("--timeout-seconds", type=int, default=30, help="Timeout for each local probe command")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    try:
        config = load_config(config_path)
    except Exception as exc:  # pragma: no cover - defensive
        print(f"ERROR: unable to load config: {sanitize_local_paths(str(exc))}", file=sys.stderr)
        return 1

    errors = validate_config(config, root=ROOT)
    if errors:
        for error in errors:
            print(f"ERROR: {sanitize_local_paths(error)}", file=sys.stderr)
        print(f"preflight config validation failed with {len(errors)} error(s)", file=sys.stderr)
        return 1

    report = build_report(config, timeout_seconds=args.timeout_seconds)
    json_path = write_json_report(report, args.json_report if args.json_report.is_absolute() else ROOT / args.json_report)
    md_path = write_markdown_report(report, args.markdown_report if args.markdown_report.is_absolute() else ROOT / args.markdown_report)
    print(
        f"wrote {repo_rel(json_path)} and {repo_rel(md_path)}; "
        f"installed={report['summary']['installed_count']}; "
        f"ready={report['summary']['ready_for_authorized_run_count']}; "
        f"missing={report['summary']['missing_tool_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
