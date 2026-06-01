#!/usr/bin/env python3
"""Install-free external-baseline environment readiness probe.

This probe only performs safe PATH discovery and version checks for a small
candidate list. It does not install packages, scan the repository, or execute
benchmark/baseline runs.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT_DIR = ROOT / "reports" / "external_baselines" / "environment_probe"
DEFAULT_JSON_REPORT = DEFAULT_REPORT_DIR / "external_baseline_environment_probe_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_REPORT_DIR / "external_baseline_environment_probe_report.md"
EVIDENCE_BOUNDARY = (
    "Install-free environment readiness probe only; no external baseline metric, "
    "no benchmark comparison, no repository scan, no dataset scan."
)

LOCAL_PATH_PATTERNS = (
    re.compile(r"(?<![\w.-])/(?:home|Users)/[A-Za-z0-9._-]+/[^\s'\"|)]+", re.I),
    re.compile(r"(?<![\w.-])/mnt/[a-z]/Users/[A-Za-z0-9._-]+/[^\s'\"|)]+", re.I),
    re.compile(r"\b[A-Za-z]:\\Users\\[^\\\s]+\\[^\s'\"|)]+", re.I),
)


@dataclass(frozen=True)
class CandidateSpec:
    tool_name: str
    candidate_family: str
    executable_name: str
    version_args: tuple[str, ...]
    missing_reason: str


CANDIDATE_SPECS: tuple[CandidateSpec, ...] = (
    CandidateSpec(
        tool_name="detect-secrets",
        candidate_family="local_secret_scanner",
        executable_name="detect-secrets",
        version_args=("--version",),
        missing_reason="not found on PATH by install-free local probe",
    ),
    CandidateSpec(
        tool_name="gitleaks",
        candidate_family="local_secret_scanner",
        executable_name="gitleaks",
        version_args=("version",),
        missing_reason="not found on PATH by install-free local probe",
    ),
    CandidateSpec(
        tool_name="trufflehog",
        candidate_family="local_secret_scanner",
        executable_name="trufflehog",
        version_args=("--version",),
        missing_reason="not found on PATH by install-free local probe",
    ),
    CandidateSpec(
        tool_name="semgrep",
        candidate_family="local_static_analysis",
        executable_name="semgrep",
        version_args=("--version",),
        missing_reason="not found on PATH by install-free local probe",
    ),
    CandidateSpec(
        tool_name="ggshield",
        candidate_family="local_secret_scanner",
        executable_name="ggshield",
        version_args=("--version",),
        missing_reason="not found on PATH by install-free local probe",
    ),
)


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


def first_nonempty_line(*texts: str) -> str:
    for text in texts:
        for line in text.splitlines():
            stripped = sanitize_local_paths(line.strip())
            if stripped:
                return stripped
    return ""


def command_display(executable_name: str, version_args: tuple[str, ...]) -> str:
    return " ".join([executable_name, *version_args]).strip()


def readiness_state(installed: bool, version_probe_executed: bool, version_returncode: int | None) -> str:
    if not installed:
        return "skipped_missing_tool"
    if version_probe_executed and version_returncode not in (None, 0):
        return "version_probe_failed"
    return "readiness_only"


def run_candidate_probe(
    spec: CandidateSpec,
    *,
    which_func: Callable[[str], str | None] = shutil.which,
    run_func: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    timeout_seconds: int = 30,
) -> dict[str, object]:
    executable_path = which_func(spec.executable_name)
    installed = executable_path is not None
    record: dict[str, object] = {
        "tool_name": spec.tool_name,
        "candidate_family": spec.candidate_family,
        "command": command_display(spec.executable_name, spec.version_args),
        "installed": installed,
        "executable_path": safe_display_path(executable_path),
        "status": "pending",
        "state": "pending",
        "score": None,
        "version": "",
        "version_probe_executed": False,
        "execution_status": "pending",
        "skip_reason": "",
        "external_tools_executed": False,
    }

    if not installed:
        record["status"] = "skipped_missing_tool"
        record["state"] = "skipped_missing_tool"
        record["execution_status"] = "skipped_missing_tool"
        record["skip_reason"] = spec.missing_reason
        return record

    version_command = [executable_path, *spec.version_args]
    record["version_probe_executed"] = True
    try:
        completed = run_func(
            version_command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        record["status"] = "version_probe_failed"
        record["state"] = "version_probe_failed"
        record["execution_status"] = "version_probe_failed"
        record["skip_reason"] = sanitize_local_paths(f"safe version/help probe failed: {exc}")
        return record

    record["version"] = first_nonempty_line(completed.stdout, completed.stderr)
    if completed.returncode == 0:
        record["status"] = "version_checked"
        record["state"] = readiness_state(True, True, completed.returncode)
        record["execution_status"] = "version_checked"
        record["skip_reason"] = ""
    else:
        record["status"] = "version_probe_failed"
        record["state"] = readiness_state(True, True, completed.returncode)
        record["execution_status"] = "version_probe_failed"
        failure_detail = record["version"] or f"return code {completed.returncode}"
        record["skip_reason"] = sanitize_local_paths(
            f"safe version/help probe returned non-zero exit status: {failure_detail}"
        )
    return record


def build_report(
    *,
    specs: tuple[CandidateSpec, ...] = CANDIDATE_SPECS,
    which_func: Callable[[str], str | None] = shutil.which,
    run_func: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    timeout_seconds: int = 30,
) -> dict[str, object]:
    candidates = [
        run_candidate_probe(
            spec,
            which_func=which_func,
            run_func=run_func,
            timeout_seconds=timeout_seconds,
        )
        for spec in specs
    ]
    summary = {
        "candidate_count": len(candidates),
        "installed_count": sum(1 for item in candidates if item["installed"] is True),
        "executed_count": sum(1 for item in candidates if item["version_probe_executed"] is True),
        "readiness_only_count": sum(1 for item in candidates if item.get("state") == "readiness_only"),
        "skipped_missing_tool_count": sum(1 for item in candidates if item.get("state") == "skipped_missing_tool"),
        "score_policy": "null_for_all_candidates",
        "external_tools_executed": False,
        "no_installs": True,
        "no_network": True,
        "repository_scan_executed": False,
        "dataset_scan_executed": False,
        "benchmark_comparison_executed": False,
        "evidence_boundary": EVIDENCE_BOUNDARY,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    return {
        "schema": "guardflow.external_baseline_environment_probe_report.v1",
        "summary": summary,
        "candidates": candidates,
    }


def render_markdown(report: dict[str, object]) -> str:
    summary = report["summary"]
    candidates = report["candidates"]
    lines = [
        "# GuardFlow External Baseline Environment Readiness Probe",
        "",
        f"- `generated_at`: `{summary['generated_at']}`",
        f"- `candidate_count`: `{summary['candidate_count']}`",
        f"- `installed_count`: `{summary['installed_count']}`",
        f"- `executed_count` (version checks only): `{summary['executed_count']}`",
        f"- `readiness_only_count`: `{summary['readiness_only_count']}`",
        f"- `skipped_missing_tool_count`: `{summary['skipped_missing_tool_count']}`",
        f"- `score_policy`: `{summary['score_policy']}`",
        f"- `external_tools_executed`: `{str(summary['external_tools_executed']).lower()}`",
        f"- `no_installs`: `{str(summary['no_installs']).lower()}`",
        f"- `no_network`: `{str(summary['no_network']).lower()}`",
        f"- `repository_scan_executed`: `{str(summary['repository_scan_executed']).lower()}`",
        f"- `dataset_scan_executed`: `{str(summary['dataset_scan_executed']).lower()}`",
        f"- `benchmark_comparison_executed`: `{str(summary['benchmark_comparison_executed']).lower()}`",
        f"- `evidence_boundary`: {summary['evidence_boundary']}",
        "",
        "This report is readiness-only. It does not claim external-baseline scores, "
        "comparative performance, benchmark evidence, or any scan of repository, user, "
        "dataset, or secret-bearing files.",
        "The score policy is null for every candidate so missing tools cannot collapse into a zero-score baseline.",
        "",
        "## Candidate Table",
        "",
        "| Tool | Family | Command | Installed | Executable Path | State | Status | Score | Version | Version Probe Executed | Skip Reason | External Tools Executed |",
        "|---|---|---|---:|---|---|---|---|---|---:|---|---:|",
    ]
    for candidate in candidates:
        lines.append(
            "| {tool_name} | {candidate_family} | {command} | {installed} | {executable_path} | {state} | {status} | {score} | {version} | {version_probe_executed} | {skip_reason} | {external_tools_executed} |".format(
                tool_name=markdown_cell(candidate["tool_name"]),
                candidate_family=markdown_cell(candidate["candidate_family"]),
                command=markdown_cell(candidate["command"]),
                installed=str(candidate["installed"]).lower(),
                executable_path=markdown_cell(candidate["executable_path"] or ""),
                state=markdown_cell(candidate.get("state", "")),
                status=markdown_cell(candidate["status"]),
                score=markdown_cell(candidate["score"] if candidate.get("score") is not None else "null"),
                version=markdown_cell(candidate["version"] or ""),
                version_probe_executed=str(candidate["version_probe_executed"]).lower(),
                skip_reason=markdown_cell(candidate["skip_reason"] or ""),
                external_tools_executed=str(candidate["external_tools_executed"]).lower(),
            )
        )
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Missing tools are reported as skipped, not as zero-result baselines.",
            "- Readiness-only rows and skipped-missing-tool rows always carry a null score.",
            "- `executed_count` counts version-check commands only; no benchmark scan or comparison run is performed here.",
            "- Executable paths are redacted to the binary name so the committed report does not expose local machine paths.",
            "- Version output and error text are sanitized for local user paths before being written.",
        ]
    )
    return "\n".join(lines) + "\n"


def markdown_cell(value: object) -> str:
    return sanitize_local_paths(str(value)).replace("\n", " ").replace("|", r"\|")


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
    parser.add_argument("--json-report", type=Path, default=DEFAULT_JSON_REPORT, help="Path to the JSON report")
    parser.add_argument(
        "--markdown-report",
        type=Path,
        default=DEFAULT_MARKDOWN_REPORT,
        help="Path to the Markdown report",
    )
    parser.add_argument("--timeout-seconds", type=int, default=30, help="Timeout for each version command")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = build_report(timeout_seconds=args.timeout_seconds)
    json_path = write_json_report(report, args.json_report)
    md_path = write_markdown_report(report, args.markdown_report)
    print(
        f"wrote {repo_rel(json_path)} and {repo_rel(md_path)}; "
        f"installed={report['summary']['installed_count']}; executed={report['summary']['executed_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
