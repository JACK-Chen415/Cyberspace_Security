from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Final


VALID_EXECUTION_STATUSES: Final[set[str]] = {"planned", "scaffold", "available", "skipped"}
VALID_MODE_GROUPS: Final[set[str]] = {
    "internal_offline_scaffold",
    "external_secret_scanner",
    "external_prompt_guardrail",
    "offline_judge_scaffold",
}
VALID_INPUT_MODES: Final[set[str]] = {
    "temporary_file_tree",
    "jsonl_text_records",
    "jsonl_prompt_records",
}


@dataclass(frozen=True, slots=True)
class BaselineAdapterSpec:
    baseline_id: str
    family: str
    mode_group: str
    capabilities: tuple[str, ...]
    requires_external_tool: bool
    execution_status: str
    notes: str
    result_claim: str = "none"
    command_template: str | None = None
    expected_input_mode: str | None = None
    expected_output_path: str | None = None
    version_pin_required: bool = False
    network_allowed: bool = False
    real_execution: bool = False
    skip_reason: str = ""

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["capabilities"] = list(self.capabilities)
        return payload


BASELINE_REGISTRY: tuple[BaselineAdapterSpec, ...] = (
    BaselineAdapterSpec(
        baseline_id="guardflow_secret_scanner_offline",
        family="guardflow_offline_rules",
        mode_group="internal_offline_scaffold",
        capabilities=("sensitive_detection", "regex_scanning", "offline_only"),
        requires_external_tool=False,
        execution_status="available",
        notes="Local strict regex/entropy scaffold for sensitive-data detection. Offline only.",
        result_claim="offline_scaffold_only",
    ),
    BaselineAdapterSpec(
        baseline_id="guardflow_prompt_injection_rule_offline",
        family="guardflow_offline_rules",
        mode_group="internal_offline_scaffold",
        capabilities=("injection_detection", "rule_scanning", "offline_only"),
        requires_external_tool=False,
        execution_status="available",
        notes="Local prompt-injection rule scaffold. Offline only.",
        result_claim="offline_scaffold_only",
    ),
    BaselineAdapterSpec(
        baseline_id="guardflow_offline_llm_judge_scaffold",
        family="guardflow_offline_judge",
        mode_group="offline_judge_scaffold",
        capabilities=("sensitive_detection", "injection_detection", "tool_policy_review", "offline_only"),
        requires_external_tool=False,
        execution_status="scaffold",
        notes="Deterministic dry-run LLM-judge scaffold. No real model call or network access.",
        result_claim="dry_run_scaffold_only",
    ),
    BaselineAdapterSpec(
        baseline_id="gitleaks_like_external_planned",
        family="gitleaks_like",
        mode_group="external_secret_scanner",
        capabilities=("sensitive_detection", "secret_scanning", "requires_file_or_stdin"),
        requires_external_tool=True,
        execution_status="planned",
        notes="Planned external secret-scanner adapter. Not executed in this scaffold; no real results.",
        command_template=(
            "gitleaks detect --no-git --source {input_path} "
            "--report-format json --report-path {output_path} --redact"
        ),
        expected_input_mode="temporary_file_tree",
        expected_output_path="reports/external_baselines/raw/gitleaks_like_external_planned.json",
        version_pin_required=True,
        network_allowed=False,
        real_execution=False,
        skip_reason="Plan-only skeleton; pinned local CLI/version and adapter parser are not verified in this slice.",
    ),
    BaselineAdapterSpec(
        baseline_id="detect_secrets_like_external_planned",
        family="detect_secrets_like",
        mode_group="external_secret_scanner",
        capabilities=("sensitive_detection", "plugin_scanning", "requires_file_or_stdin"),
        requires_external_tool=True,
        execution_status="planned",
        notes="Planned external detect-secrets-style adapter. Not executed in this scaffold; no real results.",
        command_template=(
            "detect-secrets scan --all-files {input_path} "
            "--baseline {output_path}"
        ),
        expected_input_mode="temporary_file_tree",
        expected_output_path="reports/external_baselines/raw/detect_secrets_like_external_planned.json",
        version_pin_required=True,
        network_allowed=False,
        real_execution=False,
        skip_reason="Plan-only skeleton; pinned plugin list/version and output normalization are not verified in this slice.",
    ),
    BaselineAdapterSpec(
        baseline_id="promptguard_like_external_skipped",
        family="promptguard_like",
        mode_group="external_prompt_guardrail",
        capabilities=("injection_detection", "classifier_score", "offline_checkpoint_expected"),
        requires_external_tool=True,
        execution_status="skipped",
        notes="Prompts-only classifier adapter placeholder. Not executed; skipped until a local checkpoint or pinned runtime exists.",
        command_template=(
            "python -m guardflow_external_adapters.promptguard_like "
            "--checkpoint {checkpoint_path} --input-jsonl {input_path} --output-jsonl {output_path}"
        ),
        expected_input_mode="jsonl_prompt_records",
        expected_output_path="reports/external_baselines/raw/promptguard_like_external_skipped.jsonl",
        version_pin_required=True,
        network_allowed=False,
        real_execution=False,
        skip_reason="Skipped by design; requires a local pinned checkpoint/runtime before any real execution can be considered.",
    ),
    BaselineAdapterSpec(
        baseline_id="llm_guard_like_external_planned",
        family="llm_guard_like",
        mode_group="external_prompt_guardrail",
        capabilities=("injection_detection", "guardrail_scanning", "offline_runtime_expected"),
        requires_external_tool=True,
        execution_status="planned",
        notes="Planned LLM-guard-style adapter. Not executed in this scaffold; no real results.",
        command_template=(
            "python -m guardflow_external_adapters.llm_guard_like "
            "--offline --input-jsonl {input_path} --output-jsonl {output_path}"
        ),
        expected_input_mode="jsonl_text_records",
        expected_output_path="reports/external_baselines/raw/llm_guard_like_external_planned.jsonl",
        version_pin_required=True,
        network_allowed=False,
        real_execution=False,
        skip_reason="Plan-only skeleton; local offline runtime, pinned package version, and parser are not verified in this slice.",
    ),
)


def list_baselines() -> list[dict[str, object]]:
    return [spec.to_dict() for spec in BASELINE_REGISTRY]


def registry_document() -> dict[str, object]:
    return {
        "registry_name": "guardflow_external_baseline_registry",
        "registry_version": 1,
        "offline_default": True,
        "network_access": False,
        "external_tools_executed": False,
        "baselines": list_baselines(),
    }


def planned_external_baseline_runs() -> list[dict[str, object]]:
    planned_runs: list[dict[str, object]] = []

    for spec in BASELINE_REGISTRY:
        if not spec.requires_external_tool:
            continue
        planned_runs.append(
            {
                "baseline_id": spec.baseline_id,
                "execution_status": spec.execution_status,
                "command_template": spec.command_template,
                "expected_input_mode": spec.expected_input_mode,
                "expected_output_path": spec.expected_output_path,
                "version_pin_required": spec.version_pin_required,
                "network_allowed": spec.network_allowed,
                "real_execution": spec.real_execution,
                "skip_reason": spec.skip_reason,
            }
        )

    return planned_runs


def dry_run_execution_plan() -> dict[str, object]:
    planned_runs = planned_external_baseline_runs()
    return {
        "plan_name": "guardflow_external_baseline_dry_run_plan",
        "plan_version": 1,
        "plan_only": True,
        "external_tools_executed": False,
        "network_access": False,
        "real_results": False,
        "planned_run_count": len(planned_runs),
        "planned_runs": planned_runs,
        "disclaimer": (
            "Dry-run execution plan only. No external baseline CLI, API, LLM, "
            "network request, or real tool execution was run."
        ),
    }


def validate_registry() -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()

    for index, spec in enumerate(BASELINE_REGISTRY, start=1):
        if spec.baseline_id in seen_ids:
            errors.append(f"duplicate baseline_id at position {index}: {spec.baseline_id}")
        seen_ids.add(spec.baseline_id)

        if not spec.baseline_id.strip():
            errors.append(f"baseline at position {index} missing baseline_id")
        if not spec.family.strip():
            errors.append(f"{spec.baseline_id}: missing family")
        if not spec.mode_group.strip():
            errors.append(f"{spec.baseline_id}: missing mode_group")
        if spec.mode_group not in VALID_MODE_GROUPS:
            errors.append(f"{spec.baseline_id}: invalid mode_group {spec.mode_group!r}")
        if spec.expected_input_mode is not None and spec.expected_input_mode not in VALID_INPUT_MODES:
            errors.append(f"{spec.baseline_id}: invalid expected_input_mode {spec.expected_input_mode!r}")
        if not spec.capabilities:
            errors.append(f"{spec.baseline_id}: capabilities must not be empty")
        if not all(isinstance(item, str) and item.strip() for item in spec.capabilities):
            errors.append(f"{spec.baseline_id}: capabilities must be non-empty strings")
        if not isinstance(spec.requires_external_tool, bool):
            errors.append(f"{spec.baseline_id}: requires_external_tool must be boolean")
        if spec.execution_status not in VALID_EXECUTION_STATUSES:
            errors.append(f"{spec.baseline_id}: invalid execution_status {spec.execution_status!r}")
        if not spec.notes.strip():
            errors.append(f"{spec.baseline_id}: notes must not be empty")
        if spec.requires_external_tool and spec.execution_status in {"planned", "skipped"}:
            if "no real results" not in spec.notes.lower() and "not executed" not in spec.notes.lower():
                errors.append(f"{spec.baseline_id}: planned external baseline must explicitly say it was not executed")
            if not spec.command_template:
                errors.append(f"{spec.baseline_id}: external baseline plan requires command_template")
            if not spec.expected_input_mode:
                errors.append(f"{spec.baseline_id}: external baseline plan requires expected_input_mode")
            if not spec.expected_output_path:
                errors.append(f"{spec.baseline_id}: external baseline plan requires expected_output_path")
            if not spec.version_pin_required:
                errors.append(f"{spec.baseline_id}: external baseline plan must require a version pin")
            if spec.network_allowed:
                errors.append(f"{spec.baseline_id}: external baseline dry-run plan must keep network_allowed=false")
            if spec.real_execution:
                errors.append(f"{spec.baseline_id}: external baseline dry-run plan must keep real_execution=false")
            if not spec.skip_reason.strip():
                errors.append(f"{spec.baseline_id}: external baseline plan requires skip_reason")
        if spec.requires_external_tool and spec.result_claim != "none":
            errors.append(f"{spec.baseline_id}: external baseline must not claim real results")
        if not spec.requires_external_tool and spec.execution_status == "planned":
            errors.append(f"{spec.baseline_id}: internal offline scaffold should not be marked planned")

    return errors


__all__ = [
    "BASELINE_REGISTRY",
    "BaselineAdapterSpec",
    "dry_run_execution_plan",
    "list_baselines",
    "planned_external_baseline_runs",
    "registry_document",
    "validate_registry",
]
