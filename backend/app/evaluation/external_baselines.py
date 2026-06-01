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
    ),
    BaselineAdapterSpec(
        baseline_id="detect_secrets_like_external_planned",
        family="detect_secrets_like",
        mode_group="external_secret_scanner",
        capabilities=("sensitive_detection", "plugin_scanning", "requires_file_or_stdin"),
        requires_external_tool=True,
        execution_status="planned",
        notes="Planned external detect-secrets-style adapter. Not executed in this scaffold; no real results.",
    ),
    BaselineAdapterSpec(
        baseline_id="promptguard_like_external_skipped",
        family="promptguard_like",
        mode_group="external_prompt_guardrail",
        capabilities=("injection_detection", "classifier_score", "offline_checkpoint_expected"),
        requires_external_tool=True,
        execution_status="skipped",
        notes="Prompts-only classifier adapter placeholder. Not executed; skipped until a local checkpoint or pinned runtime exists.",
    ),
    BaselineAdapterSpec(
        baseline_id="llm_guard_like_external_planned",
        family="llm_guard_like",
        mode_group="external_prompt_guardrail",
        capabilities=("injection_detection", "guardrail_scanning", "offline_runtime_expected"),
        requires_external_tool=True,
        execution_status="planned",
        notes="Planned LLM-guard-style adapter. Not executed in this scaffold; no real results.",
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
        if spec.requires_external_tool and spec.result_claim != "none":
            errors.append(f"{spec.baseline_id}: external baseline must not claim real results")
        if not spec.requires_external_tool and spec.execution_status == "planned":
            errors.append(f"{spec.baseline_id}: internal offline scaffold should not be marked planned")

    return errors


__all__ = [
    "BASELINE_REGISTRY",
    "BaselineAdapterSpec",
    "list_baselines",
    "registry_document",
    "validate_registry",
]
