#!/usr/bin/env python3
"""Install-free external-baseline environment readiness probe.

This probe only performs safe PATH discovery and version checks for a small
candidate list. It does not install packages, scan the repository, or execute
benchmark/baseline runs.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_JSON_REPORT = ROOT / "reports" / "external_baseline_environment_probe_report.json"
DEFAULT_MARKDOWN_REPORT = ROOT / "reports" / "external_baseline_environment_probe_report.md"


@dataclass(frozen=True)
class CandidateSpec:
    tool_name: str
    candidate_family: str
    executable_name: str
    version_args: tuple[str, ...]
    runnable_offline: bool
    missing_reason: str


CANDIDATE_SPECS: tuple[CandidateSpec, ...] = (
    CandidateSpec(
        tool_name="detect-secrets",
        candidate_family="local_secret_scanner",
        executable_name="detect-secrets",
        version_args=("--version",),
        runnable_offline=True,
        missing_reason="not found on PATH by install-free local probe",
    ),
    CandidateSpec(
        tool_name="gitleaks",
        candidate_family="local_secret_scanner",
        executable_name="gitleaks",
        version_args=("version",),
        runnable_offline=True,
        missing_reason="not found on PATH by install-free local probe",
    ),
    CandidateSpec(
        tool_name="semgrep",
        candidate_family="local_static_analysis",
        executable_name="semgrep",
        version_args=("--version",),
        runnable_offline=True,
        missing_reason="not found on PATH by install-free local probe",
    ),
    CandidateSpec(
        tool_name="trufflehog",
        candidate_family="local_secret_scanner",
        executable_name="trufflehog",
        version_args=("--version",),
        runnable_offline=True,
        missing_reason="not found on PATH by install-free local probe",
    ),
    CandidateSpec(
        tool_name="promptguard",
        candidate_family="optional_prompt_guardrail",
        executable_name="promptguard",
        version_args=("--version",),
        runnable_offline=False,
        missing_reason="not found on PATH; no known local CLI/runtime is confirmed for this optional family",
    ),
    CandidateSpec(
        tool_name="llm-guard",
        candidate_family="optional_prompt_guardrail",
        executable_name="llm-guard",
        version_args=("--version",),
        runnable_offline=False,
        missing_reason="not found on PATH; no known local CLI/runtime is confirmed for this optional family",
    ),
)


def safe_display_path(executable_path: str | None) -> str | None:
    if not executable_path:
        return None
    return Path(executable_path).name


def repo_rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def first_nonempty_line(*texts: str) -> str:
    for text in texts:
        for line in text.splitlines():
            stripped = line.strip()
            if stripped:
                return stripped
    return ""


def command_display(executable_name: str, version_args: tuple[str, ...]) -> str:
    return " ".join([executable_name, *version_args]).strip()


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
        "version": "",
        "runnable_offline": spec.runnable_offline,
        "execution_status": "skipped",
        "skip_reason": "",
        "external_tools_executed": False,
    }

    if not installed:
        record["skip_reason"] = spec.missing_reason
        return record

    version_command = [executable_path, *spec.version_args]
    try:
        completed = run_func(
            version_command,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        record["execution_status"] = "version_failed"
        record["skip_reason"] = f"version probe failed: {exc}"
        return record

    record["version"] = first_nonempty_line(completed.stdout, completed.stderr)
    if completed.returncode == 0:
        record["execution_status"] = "version_checked"
        record["skip_reason"] = ""
    else:
        record["execution_status"] = "version_failed"
        failure_detail = record["version"] or f"return code {completed.returncode}"
        record["skip_reason"] = f"version probe returned non-zero exit status: {failure_detail}"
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
        "executed_count": sum(
            1
            for item in candidates
            if item["execution_status"] in {"version_checked", "version_failed"}
        ),
        "external_tools_executed": False,
        "evidence_boundary": (
            "Install-free environment and protocol readiness only; this snapshot records "
            "PATH/version discovery for candidate external baselines and does not report "
            "scores, comparisons, or benchmark evidence."
        ),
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
        f"- `external_tools_executed`: `{str(summary['external_tools_executed']).lower()}`",
        f"- `evidence_boundary`: {summary['evidence_boundary']}",
        "",
        "This report is readiness-only. It does not claim external-baseline scores, "
        "comparative performance, or benchmark evidence.",
        "",
        "## Candidate Table",
        "",
        "| Tool | Family | Command | Installed | Executable Path | Version | Runnable Offline | Execution Status | Skip Reason | External Tools Executed |",
        "|---|---|---|---:|---|---|---:|---|---|---:|",
    ]
    for candidate in candidates:
        lines.append(
            "| {tool_name} | {candidate_family} | {command} | {installed} | {executable_path} | {version} | {runnable_offline} | {execution_status} | {skip_reason} | {external_tools_executed} |".format(
                tool_name=candidate["tool_name"],
                candidate_family=candidate["candidate_family"],
                command=candidate["command"],
                installed=str(candidate["installed"]).lower(),
                executable_path=candidate["executable_path"] or "",
                version=candidate["version"] or "",
                runnable_offline=str(candidate["runnable_offline"]).lower(),
                execution_status=candidate["execution_status"],
                skip_reason=candidate["skip_reason"] or "",
                external_tools_executed=str(candidate["external_tools_executed"]).lower(),
            )
        )
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Missing tools are reported as skipped, not as zero-result baselines.",
            "- `executed_count` counts version-check commands only; no benchmark scan or comparison run is performed here.",
            "- Executable paths are redacted to the binary name so the committed report does not expose local machine paths.",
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
