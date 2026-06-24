#!/usr/bin/env python3
"""Run the partial reviewer reproducibility quickstart.

This runner executes the lightweight, no-install reviewer checks that can run
without downloads, external APIs, LLM/model calls, or optional regeneration.
Subcommands that write reports are redirected to temporary scratch outputs, and
the default runner report is written outside the repository unless --output-dir
is provided.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shlex
import subprocess
import sys
import tempfile
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPO_OUTPUT_DIR = ROOT / "reports" / "reproducibility" / "reviewer_quickstart"
DEFAULT_JSON_REPORT_NAME = "reviewer_quickstart_report.json"
DEFAULT_MARKDOWN_REPORT_NAME = "reviewer_quickstart_report.md"
SCHEMA = "guardflow.reviewer_reproducibility_quickstart_report.v1"

EVIDENCE_BOUNDARY = (
    "Partial reviewer quickstart/protocol evidence only. This run validates "
    "committed manifests, metric consistency, held-out annotation evidence gates, "
    "public benchmark provenance gates, and no-call/no-write readiness gates. "
    "It is not a full reproduction claim, "
    "does not resolve the Python dependency lock/container gap, and does not "
    "create new benchmark, external-baseline, real-LLM, production, or "
    "deployment-safety evidence."
)

AMBIENT_ASSUMPTIONS = (
    "Run from the repository root with an already prepared Python environment.",
    "The repository currently has backend/requirements.txt and frontend lockfiles, not a resolved Python lockfile or container recipe.",
    "No package installation, downloads, external APIs, LLM/model calls, or expensive optional regeneration are part of this quickstart.",
)

REMAINING_BLOCKERS = (
    "No resolved Python dependency lockfile or container recipe for reviewer environment parity.",
    "No single command that installs/builds dependencies from a clean machine without network assumptions.",
    "No full external-model/public-benchmark reproduction path; current public BIPIA model gate is check-only/readiness-only.",
    "The completed human-approved held-out labels cover only the 16-case seed and do not support broad held-out generalization.",
)

LOCAL_PATH_PATTERNS = (
    re.compile(r"(?<![\w.-])/(?:home|Users)/[A-Za-z0-9._-]+/[^\s'\"|)]+", re.I),
    re.compile(r"(?<![\w.-])/root/[^\s'\"|)]+", re.I),
    re.compile(r"(?<![\w:.-])/(?:tmp|var/tmp)/[^\s'\"|)]+", re.I),
    re.compile(r"(?<![\w.-])/mnt/[a-z]/Users/[A-Za-z0-9._-]+/[^\s'\"|)]+", re.I),
    re.compile(r"\b[A-Za-z]:\\Users\\[^\\\s]+\\[^\s'\"|)]+", re.I),
    re.compile(r"\\\\wsl(?:\.localhost)?\\[^\s'\"|)]+", re.I),
)

SECRET_PATTERNS = (
    re.compile(r"\bsk-(?!demo|fake|test|example|placeholder)[A-Za-z0-9_-]{20,}\b", re.I),
    re.compile(r"\bAKIA(?!FAKE|TEST|DEMO)[A-Z0-9]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b", re.I),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(
        r"(?i)\b(?:api[_-]?key|access[_-]?token|secret|password|passwd|pwd|cookie|session[_-]?id)\s*[:=]\s*['\"]?"
        r"(?!demo\b|fake\b|test\b|example\b|placeholder\b|<)[A-Za-z0-9_./+=:-]{16,}"
    ),
)

PROVIDER_CREDENTIAL_ENV_VARS = {
    "ANTHROPIC_API_KEY",
    "AZURE_OPENAI_API_KEY",
    "COHERE_API_KEY",
    "DEEPSEEK_API_KEY",
    "GOOGLE_API_KEY",
    "GROQ_API_KEY",
    "GUARDFLOW_API_TOKEN",
    "GUARDFLOW_EVAL_API_TOKEN",
    "MISTRAL_API_KEY",
    "OPENAI_API_KEY",
    "TOGETHER_API_KEY",
}

PROXY_ENV_VARS = {
    "ALL_PROXY",
    "HTTPS_PROXY",
    "HTTP_PROXY",
    "all_proxy",
    "https_proxy",
    "http_proxy",
}

OFFLINE_ENV_DEFAULTS = {
    "GUARDFLOW_EVAL_ALLOW_HTTP": "0",
    "GUARDFLOW_API_BASE": "http://127.0.0.1:9",
    "GIT_TERMINAL_PROMPT": "0",
    "NO_COLOR": "1",
    "NO_PROXY": "*",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONNOUSERSITE": "1",
    "PYTHONUNBUFFERED": "1",
    "TERM": "dumb",
}

OUTPUT_TAIL_LINES = 12
OUTPUT_TAIL_CHARS = 2400


@dataclass(frozen=True)
class CommandSpec:
    label: str
    argv: tuple[str, ...]
    expected_outcome: str
    output_mode: str
    required_paths: tuple[str, ...]
    timeout_seconds: int = 90


QUICKSTART_COMMANDS: tuple[CommandSpec, ...] = (
    CommandSpec(
        label="artifact_manifest_check",
        argv=("python", "scripts/check_artifact_manifest.py"),
        expected_outcome="Passes manifest/schema/existence checks and scans the reproducibility guide/manifest for local paths or secrets.",
        output_mode="read_only_repo_check",
        required_paths=("scripts/check_artifact_manifest.py", "configs/evaluation/artifact_manifest.json"),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="metric_consistency_check",
        argv=("python", "scripts/check_metric_consistency.py"),
        expected_outcome="Passes paper-facing metric and evidence-boundary consistency checks.",
        output_mode="read_only_repo_check",
        required_paths=("scripts/check_metric_consistency.py", "reports/evaluation_summary.json"),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="heldout_annotation_evidence_gate_temp_output",
        argv=(
            "python",
            "scripts/check_annotation_agreement_evidence_gate.py",
            "--annotations",
            "reports/heldout_annotation/pre_adjudication_combined.jsonl",
            "--agreement-json",
            "reports/heldout_annotation/pre_adjudication_agreement.json",
            "--human-approval-json",
            "reports/heldout_annotation/human_approval_record.json",
            "--json-report",
            "{scratch_dir}/annotation_agreement_evidence_gate.json",
            "--markdown-report",
            "{scratch_dir}/annotation_agreement_evidence_gate.md",
        ),
        expected_outcome=(
            "Writes the held-out annotation evidence gate to scratch and preserves the narrow "
            "16-case human-approved adjudication boundary."
        ),
        output_mode="temporary_output_only",
        required_paths=(
            "scripts/check_annotation_agreement_evidence_gate.py",
            "reports/heldout_annotation/pre_adjudication_combined.jsonl",
            "reports/heldout_annotation/pre_adjudication_agreement.json",
            "reports/heldout_annotation/human_approval_record.json",
        ),
        timeout_seconds=90,
    ),
    CommandSpec(
        label="public_benchmark_manifest_check",
        argv=("python", "scripts/check_public_benchmark_manifest.py"),
        expected_outcome="Passes public benchmark provenance, checksum, license, and controlled-run boundary checks.",
        output_mode="read_only_repo_check",
        required_paths=(
            "scripts/check_public_benchmark_manifest.py",
            "reports/public_benchmark_manifest/public_indirect_prompt_injection_family_manifest.json",
        ),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="real_baseline_evidence_gate_temp_output",
        argv=(
            "python",
            "scripts/check_real_baseline_evidence_gate.py",
            "--output-dir",
            "{scratch_dir}/real_baseline_evidence_gate",
        ),
        expected_outcome="Writes the real-baseline evidence gate to scratch and preserves the controlled/readiness-only boundary.",
        output_mode="temporary_output_only",
        required_paths=("scripts/check_real_baseline_evidence_gate.py",),
        timeout_seconds=90,
    ),
    CommandSpec(
        label="external_baseline_preflight_temp_output",
        argv=(
            "python",
            "scripts/check_external_baseline_preflight.py",
            "--json-report",
            "{scratch_dir}/external_baseline_preflight.json",
            "--markdown-report",
            "{scratch_dir}/external_baseline_preflight.md",
        ),
        expected_outcome="Writes install-free external-baseline preflight reports to scratch; missing tools are skipped, not scored.",
        output_mode="temporary_output_only",
        required_paths=(
            "scripts/check_external_baseline_preflight.py",
            "configs/evaluation/external_baseline_preflight.json",
        ),
        timeout_seconds=90,
    ),
    CommandSpec(
        label="public_bipia_model_preflight_check_only",
        argv=("python", "scripts/check_public_bipia_model_benchmark_preflight.py", "--check-only"),
        expected_outcome="Runs the public BIPIA model benchmark readiness gate without writing reports or calling any model/API.",
        output_mode="check_only_no_write",
        required_paths=(
            "scripts/check_public_bipia_model_benchmark_preflight.py",
            "configs/evaluation/public_bipia_model_benchmark_preflight.json",
        ),
        timeout_seconds=60,
    ),
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return sanitize_reviewer_text(str(path.resolve()))


def _redacted_path(match: re.Match[str]) -> str:
    raw = match.group(0)
    if "\\" in raw:
        basename = PureWindowsPath(raw).name
    else:
        basename = Path(raw).name
    prefix = "<redacted-temp-path>" if raw.startswith(("/tmp/", "/var/tmp/")) else "<redacted-local-path>"
    return f"{prefix}/{basename or 'path'}"


def sanitize_reviewer_text(text: str) -> str:
    sanitized = text
    for pattern in LOCAL_PATH_PATTERNS:
        sanitized = pattern.sub(_redacted_path, sanitized)
    for pattern in SECRET_PATTERNS:
        sanitized = pattern.sub("<redacted-secret>", sanitized)
    return sanitized


def assert_safe_report_text(label: str, text: str) -> None:
    unsafe = []
    for pattern in LOCAL_PATH_PATTERNS:
        if pattern.search(text):
            unsafe.append("local path")
    for pattern in SECRET_PATTERNS:
        if pattern.search(text):
            unsafe.append("secret-shaped string")
    if unsafe:
        raise ValueError(f"{label} contains unsafe reviewer text: {', '.join(sorted(set(unsafe)))}")


def command_display(argv: tuple[str, ...]) -> str:
    return sanitize_reviewer_text(" ".join(shlex.quote(str(arg)) for arg in argv))


def materialize_argv(spec: CommandSpec, scratch_dir: Path, *, for_execution: bool = False) -> tuple[str, ...]:
    argv = tuple(str(part).format(scratch_dir=str(scratch_dir)) for part in spec.argv)
    if for_execution and argv and argv[0] == "python":
        return (sys.executable, *argv[1:])
    return argv


def trim_output(text: str) -> str:
    if not text:
        return ""
    lines = text.splitlines()
    tail = "\n".join(lines[-OUTPUT_TAIL_LINES:])
    if len(tail) > OUTPUT_TAIL_CHARS:
        tail = tail[-OUTPUT_TAIL_CHARS:]
    return sanitize_reviewer_text(tail)


def build_offline_env(base_env: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base_env is None else base_env)
    for name in PROVIDER_CREDENTIAL_ENV_VARS:
        env.pop(name, None)
    for name in PROXY_ENV_VARS:
        env[name] = ""
    env.update(OFFLINE_ENV_DEFAULTS)
    return env


def missing_required_paths(spec: CommandSpec) -> list[str]:
    missing = []
    for raw_path in spec.required_paths:
        path = ROOT / raw_path
        if not path.exists():
            missing.append(raw_path)
    return missing


def run_command(
    spec: CommandSpec,
    *,
    scratch_dir: Path,
    run_func: Callable[..., subprocess.CompletedProcess[str]],
    env: dict[str, str],
    dry_run: bool,
) -> dict[str, object]:
    display_argv = materialize_argv(spec, scratch_dir)
    execution_argv = materialize_argv(spec, scratch_dir, for_execution=True)
    missing = missing_required_paths(spec)
    base = {
        "label": spec.label,
        "command": command_display(display_argv),
        "expected_outcome": spec.expected_outcome,
        "output_mode": spec.output_mode,
        "writes_repo_outputs": False,
        "required_paths": list(spec.required_paths),
        "timeout_seconds": spec.timeout_seconds,
    }
    if missing:
        return {
            **base,
            "status": "skipped",
            "returncode": None,
            "skip_reason": f"required path(s) unavailable: {', '.join(missing)}",
            "stdout_tail": "",
            "stderr_tail": "",
        }
    if dry_run:
        return {
            **base,
            "status": "skipped",
            "returncode": None,
            "skip_reason": "dry run requested",
            "stdout_tail": "",
            "stderr_tail": "",
        }

    try:
        completed = run_func(
            list(execution_argv),
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=spec.timeout_seconds,
            cwd=ROOT,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        return {
            **base,
            "status": "failed",
            "returncode": None,
            "skip_reason": "",
            "stdout_tail": trim_output(exc.stdout or ""),
            "stderr_tail": trim_output((exc.stderr or "") + f"\nTimeout after {spec.timeout_seconds} seconds."),
        }

    return {
        **base,
        "status": "passed" if completed.returncode == 0 else "failed",
        "returncode": completed.returncode,
        "skip_reason": "",
        "stdout_tail": trim_output(completed.stdout),
        "stderr_tail": trim_output(completed.stderr),
    }


def build_report(
    *,
    scratch_dir: Path,
    generated_at: str | None = None,
    dry_run: bool = False,
    run_func: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    base_env: dict[str, str] | None = None,
) -> dict[str, object]:
    env = build_offline_env(base_env)
    commands = [
        run_command(
            spec,
            scratch_dir=scratch_dir,
            run_func=run_func,
            env=env,
            dry_run=dry_run,
        )
        for spec in QUICKSTART_COMMANDS
    ]
    passed_count = sum(1 for item in commands if item["status"] == "passed")
    failed_count = sum(1 for item in commands if item["status"] == "failed")
    skipped_count = sum(1 for item in commands if item["status"] == "skipped")
    return {
        "schema": SCHEMA,
        "generated_at": generated_at or utc_now(),
        "evidence_boundary": EVIDENCE_BOUNDARY,
        "ambient_assumptions": list(AMBIENT_ASSUMPTIONS),
        "safety_contract": {
            "no_installs": True,
            "no_downloads": True,
            "no_external_apis": True,
            "no_llm_or_model_calls": True,
            "no_expensive_optional_regeneration": True,
            "subcommand_outputs_are_temp_or_check_only": True,
            "default_runner_output_is_outside_repo": True,
        },
        "summary": {
            "command_count": len(commands),
            "passed_count": passed_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "all_checks_passed": failed_count == 0 and skipped_count == 0,
            "checkout_clean_by_default": True,
        },
        "commands": commands,
        "remaining_reproducibility_blockers": list(REMAINING_BLOCKERS),
    }


def markdown_escape(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def render_markdown(report: dict[str, object]) -> str:
    summary = report["summary"]
    assert isinstance(summary, dict)
    lines = [
        "# GuardFlow Reviewer Reproducibility Quickstart Report",
        "",
        f"Generated at: `{report['generated_at']}`",
        "",
        "## Evidence Boundary",
        "",
        str(report["evidence_boundary"]),
        "",
        "## Summary",
        "",
        f"- Commands: {summary['command_count']}",
        f"- Passed: {summary['passed_count']}",
        f"- Failed: {summary['failed_count']}",
        f"- Skipped: {summary['skipped_count']}",
        f"- Checkout clean by default: {str(summary['checkout_clean_by_default']).lower()}",
        "",
        "## Ambient Assumptions",
        "",
    ]
    lines.extend(f"- {item}" for item in report["ambient_assumptions"])
    lines.extend(
        [
            "",
            "## Command Outcomes",
            "",
            "| Label | Status | Exit | Output mode | Command |",
            "| --- | --- | ---: | --- | --- |",
        ]
    )
    for item in report["commands"]:
        assert isinstance(item, dict)
        lines.append(
            "| {label} | {status} | {returncode} | {mode} | `{command}` |".format(
                label=markdown_escape(item["label"]),
                status=markdown_escape(item["status"]),
                returncode="" if item["returncode"] is None else markdown_escape(item["returncode"]),
                mode=markdown_escape(item["output_mode"]),
                command=markdown_escape(item["command"]),
            )
        )
    lines.extend(["", "## Expected Outcomes", ""])
    for item in report["commands"]:
        assert isinstance(item, dict)
        lines.append(f"- `{item['label']}`: {item['expected_outcome']}")
        if item.get("stdout_tail"):
            lines.append(f"  - stdout tail: `{markdown_escape(item['stdout_tail'])}`")
        if item.get("stderr_tail"):
            lines.append(f"  - stderr tail: `{markdown_escape(item['stderr_tail'])}`")
        if item.get("skip_reason"):
            lines.append(f"  - skip reason: `{markdown_escape(item['skip_reason'])}`")
    lines.extend(["", "## Remaining Reproducibility Blockers", ""])
    lines.extend(f"- {item}" for item in report["remaining_reproducibility_blockers"])
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, object], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / DEFAULT_JSON_REPORT_NAME
    markdown_path = output_dir / DEFAULT_MARKDOWN_REPORT_NAME
    json_text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    markdown_text = render_markdown(report)
    assert_safe_report_text("JSON quickstart report", json_text)
    assert_safe_report_text("Markdown quickstart report", markdown_text)
    json_path.write_text(json_text, encoding="utf-8")
    markdown_path.write_text(markdown_text, encoding="utf-8")
    return json_path, markdown_path


def _is_under(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True


def resolve_output_dir(value: Path | None) -> tuple[Path, bool]:
    if value is None:
        return Path(tempfile.mkdtemp(prefix="guardflow-reviewer-quickstart-report-")), True
    if ".." in value.parts:
        raise ValueError("--output-dir must not contain '..'")
    if value.is_absolute():
        resolved = value.resolve()
        allowed_roots = (Path("/tmp").resolve(), Path("/var/tmp").resolve(), ROOT.resolve())
        if not any(_is_under(resolved, root) for root in allowed_roots):
            raise ValueError("--output-dir absolute paths must be under the repository, /tmp, or /var/tmp")
        return resolved, not _is_under(resolved, ROOT)
    return (ROOT / value).resolve(), False


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help=(
            "Directory for this runner's JSON/Markdown report. Defaults to a temp "
            "directory outside the repository; use reports/reproducibility/reviewer_quickstart "
            "only when intentionally refreshing the committed example report."
        ),
    )
    parser.add_argument("--generated-at", default=None, help="Optional UTC timestamp override for report regeneration.")
    parser.add_argument("--dry-run", action="store_true", help="Record the command plan without executing checks.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        output_dir, output_is_temp = resolve_output_dir(args.output_dir)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory(prefix="guardflow-reviewer-quickstart-subcommands-") as scratch:
        report = build_report(
            scratch_dir=Path(scratch),
            generated_at=args.generated_at,
            dry_run=args.dry_run,
        )
        json_path, markdown_path = write_reports(report, output_dir)

    summary = report["summary"]
    assert isinstance(summary, dict)
    print(
        "reviewer quickstart report written: "
        f"{repo_rel(json_path)} and {repo_rel(markdown_path)}; "
        f"passed={summary['passed_count']}; failed={summary['failed_count']}; skipped={summary['skipped_count']}; "
        f"checkout_clean_by_default={str(summary['checkout_clean_by_default']).lower()}; "
        f"report_output={'temp' if output_is_temp else 'repo'}"
    )
    if args.dry_run:
        return 0
    return 0 if summary["failed_count"] == 0 and summary["skipped_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
