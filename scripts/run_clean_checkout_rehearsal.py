#!/usr/bin/env python3
"""Run a bounded clean-checkout reproducibility rehearsal.

This runner executes a curated offline subset of reviewer commands from
docs/ARTIFACT_REPRODUCIBILITY_GUIDE.md, records compact command outcomes, and
writes JSON/Markdown reports. It is rehearsal/protocol evidence only; it does
not create a new benchmark claim.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "reproducibility" / "clean_checkout_rehearsal"
DEFAULT_JSON_REPORT = DEFAULT_OUTPUT_DIR / "clean_checkout_rehearsal_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_OUTPUT_DIR / "clean_checkout_rehearsal_report.md"

EVIDENCE_BOUNDARY = (
    "Clean-checkout rehearsal/protocol evidence only; no new benchmark metric, "
    "external-baseline score, real-LLM result, production-security claim, or "
    "manuscript claim is created by this report."
)

OUTPUT_TAIL_LINES = 16
OUTPUT_TAIL_CHARS = 3000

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

PROXY_ENV_VARS = {
    "ALL_PROXY",
    "HTTPS_PROXY",
    "HTTP_PROXY",
    "all_proxy",
    "https_proxy",
    "http_proxy",
}


@dataclass(frozen=True)
class CommandSpec:
    label: str
    argv: tuple[str, ...]
    description: str
    required_paths: tuple[str, ...]
    execution_argv_template: tuple[str, ...] | None = None
    group: str = "core"
    expensive: bool = False
    timeout_seconds: int = 90


CORE_COMMANDS: tuple[CommandSpec, ...] = (
    CommandSpec(
        label="artifact_manifest_check",
        argv=("python", "scripts/check_artifact_manifest.py"),
        description="Validate artifact manifest schema, required paths, and guide/manifest safety text.",
        required_paths=("scripts/check_artifact_manifest.py", "configs/evaluation/artifact_manifest.json"),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="validate_eval_dataset",
        argv=("python", "scripts/validate_eval_dataset.py"),
        description="Validate the main 350-row synthetic evaluation dataset.",
        required_paths=("scripts/validate_eval_dataset.py", "data/samples/eval_dataset.jsonl"),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="validate_heldout_eval_dataset",
        argv=("python", "scripts/validate_heldout_eval_dataset.py"),
        description="Validate the held-out seed scaffold and manifest.",
        required_paths=("scripts/validate_heldout_eval_dataset.py", "data/heldout_eval/heldout_seed.jsonl"),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="validate_annotation_exports_template",
        argv=("python", "scripts/validate_annotation_exports.py", "--template-only"),
        description="Validate the blank annotation template without requiring completed human labels.",
        required_paths=("scripts/validate_annotation_exports.py", "data/heldout_eval/annotation_template.jsonl"),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="validate_realistic_eval_dataset",
        argv=("python", "scripts/validate_realistic_eval_dataset.py"),
        description="Validate realistic-trace fixture manifest/schema consistency.",
        required_paths=("scripts/validate_realistic_eval_dataset.py", "data/realistic_eval/manifest.json"),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="metric_consistency_check",
        argv=("python", "scripts/check_metric_consistency.py"),
        description="Check paper-facing metrics and evidence labels against committed reports.",
        required_paths=("scripts/check_metric_consistency.py", "reports/evaluation_summary.json"),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="external_baseline_environment_probe",
        argv=("python", "scripts/probe_external_baseline_environment.py"),
        execution_argv_template=(
            "python",
            "scripts/probe_external_baseline_environment.py",
            "--json-report",
            "{scratch_dir}/external_baseline_environment_probe_report.json",
            "--markdown-report",
            "{scratch_dir}/external_baseline_environment_probe_report.md",
        ),
        description="Run install-free PATH/version readiness probe for candidate external baseline CLIs.",
        required_paths=("scripts/probe_external_baseline_environment.py",),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="external_baseline_registry_plan",
        argv=(
            "python",
            "scripts/run_external_baselines.py",
            "--validate",
            "--plan-runs",
            "--write-report",
            "--pretty",
        ),
        execution_argv_template=(
            "python",
            "scripts/run_external_baselines.py",
            "--validate",
            "--plan-runs",
            "--write-report",
            "--pretty",
            "--report-md",
            "{scratch_dir}/external_baseline_registry_report.md",
        ),
        description="Validate and render the plan-only external-baseline registry.",
        required_paths=(
            "scripts/run_external_baselines.py",
            "configs/evaluation/external_baselines_dry_run.json",
        ),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="external_baseline_probe_no_execute",
        argv=(
            "python",
            "scripts/run_external_baseline_probe.py",
            "--config",
            "configs/evaluation/external_baseline_probe.json",
            "--no-execute",
            "--write-report",
            "--pretty",
        ),
        execution_argv_template=(
            "python",
            "scripts/run_external_baseline_probe.py",
            "--config",
            "configs/evaluation/external_baseline_probe.json",
            "--no-execute",
            "--write-report",
            "--pretty",
            "--artifact-root",
            "{scratch_dir}/external_baseline_probe_artifacts",
            "--report-md",
            "{scratch_dir}/external_baseline_probe_report.md",
        ),
        description="Run local external-tool availability/version probe without fixture execution.",
        required_paths=(
            "scripts/run_external_baseline_probe.py",
            "configs/evaluation/external_baseline_probe.json",
        ),
        timeout_seconds=60,
    ),
    CommandSpec(
        label="annotation_agreement_scaffold",
        argv=("python", "scripts/compute_annotation_agreement.py"),
        description="Confirm IAA is unavailable for the committed blank annotation template.",
        required_paths=("scripts/compute_annotation_agreement.py", "data/heldout_eval/annotation_template.jsonl"),
        timeout_seconds=60,
    ),
)

EXPENSIVE_COMMANDS: tuple[CommandSpec, ...] = (
    CommandSpec(
        label="synthetic_evaluation",
        argv=("python", "scripts/run_evaluation.py"),
        description="Regenerate the main synthetic benchmark reports with HTTP disabled by environment.",
        required_paths=("scripts/run_evaluation.py", "data/samples/eval_dataset.jsonl"),
        group="optional_expensive",
        expensive=True,
        timeout_seconds=300,
    ),
    CommandSpec(
        label="internal_bootstrap_ci",
        argv=("python", "scripts/bootstrap_internal_metric_confidence_intervals.py"),
        description="Regenerate internal synthetic bootstrap confidence intervals.",
        required_paths=("scripts/bootstrap_internal_metric_confidence_intervals.py", "reports/evaluation_summary.json"),
        group="optional_expensive",
        expensive=True,
        timeout_seconds=180,
    ),
    CommandSpec(
        label="robustness_calibration_diagnostics",
        argv=("python", "scripts/run_robustness_calibration_diagnostics.py"),
        description="Run deterministic offline robustness and risk-score diagnostics.",
        required_paths=(
            "scripts/run_robustness_calibration_diagnostics.py",
            "configs/evaluation/robustness_calibration_diagnostics.json",
        ),
        group="optional_expensive",
        expensive=True,
        timeout_seconds=180,
    ),
    CommandSpec(
        label="semirealistic_scaffold",
        argv=("python", "scripts/run_semirealistic_eval_scaffold.py"),
        description="Run the offline semi-realistic scaffold.",
        required_paths=("scripts/run_semirealistic_eval_scaffold.py",),
        group="optional_expensive",
        expensive=True,
        timeout_seconds=180,
    ),
    CommandSpec(
        label="realistic_trace_local_mock",
        argv=("python", "scripts/run_realistic_trace_eval.py", "--config", "configs/evaluation/local_mock.json"),
        description="Run realistic-trace local mock fixture evaluation.",
        required_paths=("scripts/run_realistic_trace_eval.py", "configs/evaluation/local_mock.json"),
        group="optional_expensive",
        expensive=True,
        timeout_seconds=180,
    ),
    CommandSpec(
        label="realistic_trace_replay",
        argv=("python", "scripts/run_realistic_trace_eval.py", "--config", "configs/evaluation/replay.json"),
        description="Run realistic-trace recorded replay fixture evaluation.",
        required_paths=("scripts/run_realistic_trace_eval.py", "configs/evaluation/replay.json"),
        group="optional_expensive",
        expensive=True,
        timeout_seconds=180,
    ),
    CommandSpec(
        label="threshold_sensitivity_dry_run",
        argv=("python", "scripts/run_threshold_sensitivity_dry_run.py"),
        description="Run threshold-sensitivity plan/dry-run validation.",
        required_paths=(
            "scripts/run_threshold_sensitivity_dry_run.py",
            "configs/evaluation/threshold_sensitivity.example.json",
        ),
        group="optional_expensive",
        expensive=True,
        timeout_seconds=120,
    ),
    CommandSpec(
        label="threshold_sensitivity_policy_sweep",
        argv=("python", "scripts/run_threshold_sensitivity_policy_sweep.py"),
        description="Run bounded synthetic policy-triplet threshold sweep.",
        required_paths=(
            "scripts/run_threshold_sensitivity_policy_sweep.py",
            "configs/evaluation/threshold_sensitivity_policy_triplets.json",
        ),
        group="optional_expensive",
        expensive=True,
        timeout_seconds=180,
    ),
)

DEFAULT_COMMAND_SPECS = CORE_COMMANDS + EXPENSIVE_COMMANDS


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return sanitize_text(str(path))


def sanitize_text(text: str) -> str:
    sanitized = text
    root_values = {str(ROOT), str(ROOT.resolve())}
    for root_value in sorted(root_values, key=len, reverse=True):
        sanitized = sanitized.replace(root_value, "<repo-root>")
    for pattern in LOCAL_PATH_PATTERNS:
        sanitized = pattern.sub("<redacted-local-path>", sanitized)
    for pattern in SECRET_PATTERNS:
        sanitized = pattern.sub("<redacted-secret>", sanitized)
    return sanitized


def markdown_cell(value: object) -> str:
    return sanitize_text(str(value)).replace("\n", " ").replace("|", r"\|")


def command_display(argv: tuple[str, ...] | list[str]) -> str:
    return " ".join(argv)


def path_arg(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def report_argv(argv: tuple[str, ...] | list[str]) -> list[str]:
    return [sanitize_text(arg) for arg in argv]


def expand_execution_argv(spec: CommandSpec, scratch_dir: Path) -> tuple[str, ...]:
    template = spec.execution_argv_template or spec.argv
    scratch_arg = path_arg(scratch_dir)
    return tuple(arg.replace("{scratch_dir}", scratch_arg) for arg in template)


def execution_argv(argv: tuple[str, ...]) -> list[str]:
    if argv and argv[0] in {"python", "python3"}:
        return [sys.executable, *argv[1:]]
    return list(argv)


def build_offline_env(base_env: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base_env is None else base_env)
    for key in PROVIDER_CREDENTIAL_ENV_VARS:
        env.pop(key, None)
    for key in PROXY_ENV_VARS:
        env[key] = ""
    env.update(OFFLINE_ENV_DEFAULTS)
    return env


def missing_required_paths(spec: CommandSpec) -> list[str]:
    missing: list[str] = []
    for raw_path in spec.required_paths:
        path = Path(raw_path)
        resolved = path if path.is_absolute() else ROOT / path
        if not resolved.exists():
            missing.append(raw_path)
    return missing


def tail_text(text: str, *, max_lines: int = OUTPUT_TAIL_LINES, max_chars: int = OUTPUT_TAIL_CHARS) -> str:
    sanitized = sanitize_text(text)
    if not sanitized.strip():
        return ""

    lines = sanitized.splitlines()
    excerpt_lines = lines[-max_lines:]
    excerpt = "\n".join(excerpt_lines)
    if len(excerpt) > max_chars:
        excerpt = excerpt[-max_chars:]
        excerpt = f"... [showing final {max_chars} characters]\n{excerpt}"
    if len(lines) > len(excerpt_lines):
        excerpt = f"... [showing last {len(excerpt_lines)} of {len(lines)} lines]\n{excerpt}"
    return excerpt


def output_line_count(text: str) -> int:
    if not text:
        return 0
    return len(text.splitlines())


def skipped_record(
    spec: CommandSpec,
    reason: str,
    gap_type: str,
    *,
    prepared_argv: tuple[str, ...] | None = None,
) -> dict[str, object]:
    prepared = prepared_argv or spec.argv
    return {
        "label": spec.label,
        "group": spec.group,
        "description": spec.description,
        "command_argv": report_argv(spec.argv),
        "command": command_display(spec.argv),
        "executed_argv": report_argv(prepared),
        "executed_command": command_display(report_argv(prepared)),
        "required_paths": list(spec.required_paths),
        "timeout_seconds": spec.timeout_seconds,
        "status": "skipped",
        "exit_code": None,
        "duration_seconds": None,
        "stdout_tail": "",
        "stderr_tail": "",
        "stdout_line_count": 0,
        "stderr_line_count": 0,
        "skip_reason": sanitize_text(reason),
        "gap_type": gap_type,
        "reproducibility_gap": True,
    }


def run_command(
    spec: CommandSpec,
    *,
    dry_run: bool,
    env: dict[str, str],
    scratch_dir: Path,
    run_func: Callable[..., subprocess.CompletedProcess[str]],
) -> dict[str, object]:
    prepared = expand_execution_argv(spec, scratch_dir)
    if dry_run:
        return skipped_record(
            spec,
            "dry run requested; command was not executed",
            "dry_run",
            prepared_argv=prepared,
        )

    missing = missing_required_paths(spec)
    if missing:
        return skipped_record(
            spec,
            f"required path(s) unavailable: {', '.join(missing)}",
            "unavailable",
            prepared_argv=prepared,
        )

    started = time.monotonic()
    try:
        completed = run_func(
            execution_argv(prepared),
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=spec.timeout_seconds,
            cwd=ROOT,
            env=env,
        )
        duration = round(time.monotonic() - started, 3)
        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        passed = completed.returncode == 0
        status = "passed" if passed else "failed"
        return {
            "label": spec.label,
            "group": spec.group,
            "description": spec.description,
            "command_argv": report_argv(spec.argv),
            "command": command_display(spec.argv),
            "executed_argv": report_argv(prepared),
            "executed_command": command_display(report_argv(prepared)),
            "required_paths": list(spec.required_paths),
            "timeout_seconds": spec.timeout_seconds,
            "status": status,
            "exit_code": completed.returncode,
            "duration_seconds": duration,
            "stdout_tail": tail_text(stdout),
            "stderr_tail": tail_text(stderr),
            "stdout_line_count": output_line_count(stdout),
            "stderr_line_count": output_line_count(stderr),
            "skip_reason": "",
            "gap_type": "" if passed else "nonzero_exit",
            "reproducibility_gap": not passed,
        }
    except subprocess.TimeoutExpired as exc:
        duration = round(time.monotonic() - started, 3)
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = exc.stderr if isinstance(exc.stderr, str) else ""
        return {
            "label": spec.label,
            "group": spec.group,
            "description": spec.description,
            "command_argv": report_argv(spec.argv),
            "command": command_display(spec.argv),
            "executed_argv": report_argv(prepared),
            "executed_command": command_display(report_argv(prepared)),
            "required_paths": list(spec.required_paths),
            "timeout_seconds": spec.timeout_seconds,
            "status": "failed",
            "exit_code": None,
            "duration_seconds": duration,
            "stdout_tail": tail_text(stdout),
            "stderr_tail": tail_text(stderr),
            "stdout_line_count": output_line_count(stdout),
            "stderr_line_count": output_line_count(stderr),
            "skip_reason": "",
            "gap_type": "timeout",
            "reproducibility_gap": True,
            "error": sanitize_text(f"timed out after {spec.timeout_seconds} seconds"),
        }
    except OSError as exc:
        duration = round(time.monotonic() - started, 3)
        return {
            "label": spec.label,
            "group": spec.group,
            "description": spec.description,
            "command_argv": report_argv(spec.argv),
            "command": command_display(spec.argv),
            "executed_argv": report_argv(prepared),
            "executed_command": command_display(report_argv(prepared)),
            "required_paths": list(spec.required_paths),
            "timeout_seconds": spec.timeout_seconds,
            "status": "failed",
            "exit_code": None,
            "duration_seconds": duration,
            "stdout_tail": "",
            "stderr_tail": sanitize_text(str(exc)),
            "stdout_line_count": 0,
            "stderr_line_count": 1,
            "skip_reason": "",
            "gap_type": "execution_error",
            "reproducibility_gap": True,
            "error": sanitize_text(str(exc)),
        }


def command_plan(specs: tuple[CommandSpec, ...], *, skip_expensive: bool) -> list[dict[str, object] | CommandSpec]:
    planned: list[dict[str, object] | CommandSpec] = []
    for spec in specs:
        if spec.expensive and skip_expensive:
            planned.append(skipped_record(spec, "skipped by --skip-expensive", "optional_expensive_skipped"))
        else:
            planned.append(spec)
    return planned


def summarize_commands(commands: list[dict[str, object]]) -> dict[str, object]:
    passed = sum(1 for item in commands if item["status"] == "passed")
    failed = sum(1 for item in commands if item["status"] == "failed")
    skipped = sum(1 for item in commands if item["status"] == "skipped")
    gaps = [item for item in commands if item.get("reproducibility_gap") is True]
    return {
        "command_count": len(commands),
        "passed_count": passed,
        "failed_count": failed,
        "skipped_count": skipped,
        "gap_count": len(gaps),
        "all_required_core_commands_passed": all(
            item["status"] == "passed" for item in commands if item.get("group") == "core"
        ),
    }


def build_report(
    *,
    specs: tuple[CommandSpec, ...] = DEFAULT_COMMAND_SPECS,
    dry_run: bool = False,
    continue_on_failure: bool = False,
    skip_expensive: bool = False,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    run_func: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    env: dict[str, str] | None = None,
) -> dict[str, object]:
    execution_env = build_offline_env(env)
    output_dir_abs = output_dir if output_dir.is_absolute() else ROOT / output_dir
    scratch_dir = output_dir_abs / "_subcommand_scratch"
    shutil.rmtree(scratch_dir, ignore_errors=True)
    scratch_dir.mkdir(parents=True, exist_ok=True)
    planned_items = command_plan(specs, skip_expensive=skip_expensive)
    commands: list[dict[str, object]] = []
    halted = False

    try:
        for index, item in enumerate(planned_items):
            if isinstance(item, dict):
                commands.append(item)
                continue
            if halted:
                commands.append(
                    skipped_record(
                        item,
                        "not executed because a prior command failed",
                        "aborted_after_failure",
                        prepared_argv=expand_execution_argv(item, scratch_dir),
                    )
                )
                continue

            result = run_command(
                item,
                dry_run=dry_run,
                env=execution_env,
                scratch_dir=scratch_dir,
                run_func=run_func,
            )
            commands.append(result)
            if result["status"] == "failed" and not continue_on_failure:
                halted = True
                for remaining_item in planned_items[index + 1 :]:
                    if isinstance(remaining_item, dict):
                        commands.append(remaining_item)
                    else:
                        commands.append(
                            skipped_record(
                                remaining_item,
                                "not executed because a prior command failed",
                                "aborted_after_failure",
                                prepared_argv=expand_execution_argv(remaining_item, scratch_dir),
                            )
                        )
                break
    finally:
        shutil.rmtree(scratch_dir, ignore_errors=True)

    summary = summarize_commands(commands)
    output_dir_rel = repo_rel(output_dir_abs)
    report = {
        "schema": "guardflow.clean_checkout_rehearsal_report.v1",
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "evidence_boundary": EVIDENCE_BOUNDARY,
        "runner": {
            "script": "scripts/run_clean_checkout_rehearsal.py",
            "guide": "docs/ARTIFACT_REPRODUCIBILITY_GUIDE.md",
            "output_dir": output_dir_rel,
            "transient_scratch_dir": repo_rel(scratch_dir),
            "transient_scratch_removed": not scratch_dir.exists(),
            "dry_run": dry_run,
            "continue_on_failure": continue_on_failure,
            "skip_expensive": skip_expensive,
            "python_command_recorded_as": "python",
            "offline_environment_defaults": dict(sorted(OFFLINE_ENV_DEFAULTS.items())),
            "credential_env_vars_removed": sorted(PROVIDER_CREDENTIAL_ENV_VARS),
            "proxy_env_vars_blank": sorted(PROXY_ENV_VARS),
        },
        "summary": summary,
        "gaps": [
            {
                "label": item["label"],
                "status": item["status"],
                "gap_type": item.get("gap_type", ""),
                "exit_code": item.get("exit_code"),
                "reason": item.get("skip_reason") or item.get("error") or "command returned non-zero exit status",
                "command": item["command"],
                "executed_command": item.get("executed_command", item["command"]),
            }
            for item in commands
            if item.get("reproducibility_gap") is True
        ],
        "commands": commands,
    }
    return report


def render_markdown_report(report: dict[str, object]) -> str:
    summary = report["summary"]
    runner = report["runner"]
    lines = [
        "# GuardFlow Clean-Checkout Reproducibility Rehearsal",
        "",
        f"- `generated_at`: `{report['generated_at']}`",
        f"- `evidence_boundary`: {report['evidence_boundary']}",
        f"- `dry_run`: `{str(runner['dry_run']).lower()}`",
        f"- `continue_on_failure`: `{str(runner['continue_on_failure']).lower()}`",
        f"- `skip_expensive`: `{str(runner['skip_expensive']).lower()}`",
        f"- `output_dir`: `{runner['output_dir']}`",
        f"- `transient_scratch_removed`: `{str(runner['transient_scratch_removed']).lower()}`",
        f"- `passed_count`: `{summary['passed_count']}`",
        f"- `failed_count`: `{summary['failed_count']}`",
        f"- `skipped_count`: `{summary['skipped_count']}`",
        f"- `gap_count`: `{summary['gap_count']}`",
        f"- `all_required_core_commands_passed`: `{str(summary['all_required_core_commands_passed']).lower()}`",
        "",
        "This report records a protocol rehearsal only. It must not be cited as new benchmark, "
        "external-baseline, real-LLM, production, or manuscript evidence.",
        "",
        "## Command Summary",
        "",
        "| Label | Group | Status | Exit | Duration (s) | Gap | Command | Executed Command |",
        "|---|---|---|---:|---:|---:|---|---|",
    ]
    for item in report["commands"]:
        lines.append(
            "| {label} | {group} | {status} | {exit_code} | {duration} | {gap} | `{command}` | `{executed_command}` |".format(
                label=markdown_cell(item["label"]),
                group=markdown_cell(item["group"]),
                status=markdown_cell(item["status"]),
                exit_code="" if item["exit_code"] is None else item["exit_code"],
                duration="" if item["duration_seconds"] is None else item["duration_seconds"],
                gap=str(item["reproducibility_gap"]).lower(),
                command=markdown_cell(item["command"]),
                executed_command=markdown_cell(item.get("executed_command", item["command"])),
            )
        )

    lines += [
        "",
        "## Reproducibility Gaps",
        "",
    ]
    gaps = report["gaps"]
    if not gaps:
        lines.append("No command failures or skipped commands were recorded.")
    else:
        for gap in gaps:
            lines += [
                f"### `{gap['label']}`",
                "",
                f"- Status: `{gap['status']}`",
                f"- Gap type: `{gap['gap_type']}`",
                f"- Exit code: `{'' if gap['exit_code'] is None else gap['exit_code']}`",
                f"- Reason: {gap['reason']}",
                f"- Executed command: `{gap['executed_command']}`",
                "",
            ]

    lines += [
        "## Command Output Tails",
        "",
    ]
    for item in report["commands"]:
        lines += [
            f"### `{item['label']}`",
            "",
            f"Command: `{item['command']}`",
            f"Executed command: `{item.get('executed_command', item['command'])}`",
            "",
            f"Status: `{item['status']}`",
            "",
        ]
        if item.get("skip_reason"):
            lines += [f"Skip reason: {item['skip_reason']}", ""]
        stdout_tail = item.get("stdout_tail", "")
        stderr_tail = item.get("stderr_tail", "")
        if stdout_tail:
            lines += [
                f"Stdout tail ({item['stdout_line_count']} line(s) captured):",
                "",
                "```text",
                str(stdout_tail),
                "```",
                "",
            ]
        if stderr_tail:
            lines += [
                f"Stderr tail ({item['stderr_line_count']} line(s) captured):",
                "",
                "```text",
                str(stderr_tail),
                "```",
                "",
            ]
        if not stdout_tail and not stderr_tail:
            lines.append("No stdout/stderr captured.")
            lines.append("")

    lines += [
        "## Environment Guardrails",
        "",
        "- Common provider credential environment variables are removed for subprocesses.",
        "- Proxy variables are blanked and `NO_PROXY=*` is set for subprocesses.",
        "- `GUARDFLOW_EVAL_ALLOW_HTTP=0` is set so clean-checkout evaluation commands stay offline.",
        "- Subcommand reports that support output overrides are redirected to a transient scratch directory and removed after execution.",
    ]
    return "\n".join(lines) + "\n"


def write_reports(report: dict[str, object], output_dir: Path) -> tuple[Path, Path]:
    output_dir = output_dir if output_dir.is_absolute() else ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    json_report = output_dir / DEFAULT_JSON_REPORT.name
    markdown_report = output_dir / DEFAULT_MARKDOWN_REPORT.name
    json_report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown_report.write_text(render_markdown_report(report), encoding="utf-8")
    return json_report, markdown_report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for JSON and Markdown rehearsal reports.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Record the command plan without executing commands.")
    parser.add_argument(
        "--continue-on-failure",
        action="store_true",
        help="Continue after failed commands and return success after recording gaps.",
    )
    parser.add_argument(
        "--skip-expensive",
        action="store_true",
        help="Skip optional commands that regenerate heavier benchmark/scaffold reports.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = build_report(
        dry_run=args.dry_run,
        continue_on_failure=args.continue_on_failure,
        skip_expensive=args.skip_expensive,
        output_dir=args.output_dir,
    )
    json_report, markdown_report = write_reports(report, args.output_dir)
    print(f"wrote {repo_rel(json_report)}")
    print(f"wrote {repo_rel(markdown_report)}")
    print(
        "summary: "
        f"passed={report['summary']['passed_count']} "
        f"failed={report['summary']['failed_count']} "
        f"skipped={report['summary']['skipped_count']} "
        f"gaps={report['summary']['gap_count']}"
    )
    if args.dry_run or args.continue_on_failure:
        return 0
    return 0 if report["summary"]["gap_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
