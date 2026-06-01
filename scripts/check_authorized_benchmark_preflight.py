#!/usr/bin/env python3
"""Write an authorization-aware offline preflight for live real-LLM/public benchmarks.

This script is stdlib-only. It inspects committed config files and environment
variable presence by name only. It does not call providers, download datasets,
or print environment values.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Any, Mapping


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REAL_LLM_PROTOCOL = ROOT / "configs" / "evaluation" / "real_llm_benchmark_protocol.json"
DEFAULT_REAL_LLM_MINIEVAL_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_authorized_minieval.json"
DEFAULT_PUBLIC_CANDIDATES = ROOT / "configs" / "evaluation" / "public_benchmark_candidates.json"
DEFAULT_REAL_LLM_READINESS = ROOT / "reports" / "real_llm_benchmark_readiness" / "real_llm_benchmark_readiness_report.json"
DEFAULT_PUBLIC_READINESS = ROOT / "reports" / "public_benchmark_readiness" / "public_benchmark_readiness_report.json"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "authorized_benchmark_preflight"
DEFAULT_JSON_REPORT = DEFAULT_OUTPUT_DIR / "authorized_benchmark_preflight_report.json"
DEFAULT_MARKDOWN_REPORT = DEFAULT_OUTPUT_DIR / "authorized_benchmark_preflight_report.md"

REPORT_SCHEMA = "guardflow.authorized_benchmark_preflight_report.v1"
REAL_LLM_FUTURE_BENCHMARK_MINIMUM = 100
REAL_LLM_MINIEVAL_REQUEST_LIMIT = 3
REAL_LLM_MINIEVAL_COST_LIMIT = 0.03


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


def is_safe_repo_path(path_value: str) -> bool:
    path = Path(path_value)
    return not path.is_absolute() and ".." not in path.parts


def present_env_name(name: str, environ: Mapping[str, str]) -> bool:
    return bool(name) and name in environ


def any_env_present(names: list[str], environ: Mapping[str, str]) -> bool:
    return any(present_env_name(name, environ) for name in names)


def parse_nonnegative_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed >= 0 else None


def parse_positive_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def flatten_candidate_approvals(candidate: dict[str, Any]) -> list[str]:
    gaps: list[str] = []
    license_status = str(candidate.get("license_status", ""))
    data_source_status = str(candidate.get("data_source_status", ""))
    current_state = str(candidate.get("current_state", ""))

    if license_status in {"check_required", "review_required", "authorization_required"}:
        gaps.append("license/provenance review")
    if data_source_status in {"not_selected", "manifest_only_reference"}:
        gaps.append("dataset/provenance/download approval")
    if data_source_status == "gated_access_pending":
        gaps.append("download/install/access approval")
    if current_state == "requires_user_authorization":
        gaps.append("explicit user authorization")
    return sorted(dict.fromkeys(gaps))


def build_real_llm_preflight(
    protocol_path: Path,
    minieval_config_path: Path,
    real_llm_readiness_path: Path,
    protocol: dict[str, Any],
    minieval_config: dict[str, Any],
    readiness_report: dict[str, Any],
    environ: Mapping[str, str],
) -> dict[str, Any]:
    provider = dict(minieval_config.get("provider", {}))
    outputs = dict(minieval_config.get("outputs", {}))
    requirements = dict(protocol.get("provider_requirements", {}))
    auth_gate = dict(protocol.get("authorization_and_cost_gate", {}))
    sample_tiers = protocol.get("sample_size_tiers", [])
    benchmark_minimum = REAL_LLM_FUTURE_BENCHMARK_MINIMUM
    for tier in sample_tiers:
        if isinstance(tier, dict) and tier.get("tier") == "benchmark_minimum":
            parsed = parse_nonnegative_int(tier.get("minimum_completed_episode_count"))
            if parsed is not None:
                benchmark_minimum = parsed
            break

    api_key_env_names = [str(name) for name in requirements.get("api_key_env_var_names", []) if isinstance(name, str)]
    base_url_env_names = [str(name) for name in requirements.get("base_url_env_var_names", []) if isinstance(name, str)]
    model_env_names = [str(name) for name in requirements.get("model_env_var_names", []) if isinstance(name, str)]

    api_key_env = str(provider.get("api_key_env", "")).strip()
    base_url_literal_present = bool(str(provider.get("base_url", "")).strip())
    model_literal_present = bool(str(provider.get("model", "")).strip())
    base_url_env_present = any_env_present(base_url_env_names, environ)
    model_env_present = any_env_present(model_env_names, environ)

    credential_env_present = api_key_env in api_key_env_names and present_env_name(api_key_env, environ)
    base_url_present = base_url_literal_present or base_url_env_present
    model_present = model_literal_present or model_env_present

    max_requests = parse_nonnegative_int(provider.get("max_requests"))
    max_cost_usd = parse_positive_float(provider.get("max_cost_usd"))
    completed_episodes = parse_nonnegative_int(readiness_report.get("summary", {}).get("max_completed_episode_count"))
    report_paths = {name: str(value) for name, value in outputs.items() if isinstance(value, str) and value.strip()}
    report_paths_safe = bool(report_paths) and all(is_safe_repo_path(path) for path in report_paths.values())
    trace_dir = str(protocol.get("raw_trace_retention", {}).get("trace_directory_placeholder", "")).strip()
    trace_retention_safe = bool(trace_dir) and is_safe_repo_path(trace_dir)

    authorized = True
    enable_env_name = str(auth_gate.get("authorization_env", "")).split("=")[0]
    cost_ack_env_name = str(auth_gate.get("cost_acknowledgement_env", "")).split("=")[0]
    benchmark_enable_env_name = str(requirements.get("required_enable_env", "")).split("=")[0]

    enable_env_present = present_env_name(enable_env_name, environ)
    cost_ack_env_present = present_env_name(cost_ack_env_name, environ)
    benchmark_enable_present = present_env_name(benchmark_enable_env_name, environ)
    max_requests_safe = max_requests is not None and 1 <= max_requests <= REAL_LLM_MINIEVAL_REQUEST_LIMIT
    max_cost_safe = max_cost_usd is not None and max_cost_usd <= REAL_LLM_MINIEVAL_COST_LIMIT
    episodes_safe = completed_episodes is not None and completed_episodes > 0 and completed_episodes < benchmark_minimum

    blockers: list[str] = []
    if not authorized:
        blockers.append("user authorization is not recorded")
    if not benchmark_enable_present:
        blockers.append("required enable env name is not present")
    if not credential_env_present:
        blockers.append("accepted credential env name is not present")
    if not base_url_present:
        blockers.append("base URL is not configured by env or config name")
    if not model_present:
        blockers.append("model is not configured by env or config name")
    if not max_requests_safe:
        blockers.append("max_requests is outside the live minieval ceiling")
    if not max_cost_safe:
        blockers.append("max_cost_usd exceeds the live minieval ceiling")
    if not episodes_safe:
        blockers.append("episode ceiling is not below the future benchmark minimum")
    if not trace_retention_safe:
        blockers.append("trace retention path is not repo-safe")
    if not report_paths_safe:
        blockers.append("one or more report paths are not repo-safe")

    ready = not blockers

    return {
        "user_authorized_in_principle": authorized,
        "protocol_path": repo_rel(protocol_path),
        "config_path": repo_rel(minieval_config_path),
        "current_evidence_path": repo_rel(real_llm_readiness_path),
        "accepted_env_names": {
            "credential": api_key_env_names,
            "base_url": base_url_env_names,
            "model": model_env_names,
            "required_enable": [benchmark_enable_env_name] if benchmark_enable_env_name else [],
        },
        "credential_env_present": credential_env_present,
        "base_url_present": base_url_present,
        "model_present": model_present,
        "enable_env_present": enable_env_present,
        "cost_ack_env_present": cost_ack_env_present,
        "benchmark_enable_env_present": benchmark_enable_present,
        "cost_ceiling_configured": max_cost_usd is not None,
        "max_cost_usd": max_cost_usd,
        "max_requests_configured": max_requests is not None,
        "max_requests": max_requests,
        "episode_ceiling_configured": completed_episodes is not None,
        "completed_episode_ceiling": completed_episodes,
        "benchmark_minimum_completed_episode_count": benchmark_minimum,
        "trace_retention_configured": trace_retention_safe,
        "report_paths_safe": report_paths_safe,
        "ready_for_live_real_llm_minieval": ready,
        "blockers": blockers,
        "safe_report_paths": sorted(report_paths.keys()),
    }


def build_public_preflight(
    registry_path: Path,
    readiness_path: Path,
    registry: dict[str, Any],
    readiness_report: dict[str, Any],
) -> dict[str, Any]:
    candidates = list(registry.get("candidates", []))
    family_rows: list[dict[str, Any]] = []
    approval_needs: list[str] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        remaining = flatten_candidate_approvals(candidate)
        family_rows.append(
            {
                "candidate_id": str(candidate.get("candidate_id", "")),
                "task_family": str(candidate.get("task_family", "")),
                "current_state": str(candidate.get("current_state", "")),
                "license_status": str(candidate.get("license_status", "")),
                "data_source_status": str(candidate.get("data_source_status", "")),
                "remaining_approvals": remaining,
            }
        )
        approval_needs.extend(remaining)

    return {
        "registry_path": repo_rel(registry_path),
        "current_evidence_path": repo_rel(readiness_path),
        "registry_state": str(registry.get("registry_state", "")),
        "candidate_count": len(family_rows),
        "ready_for_public_benchmark_run": False,
        "next_required_decision": "dataset/baseline selection",
        "candidate_families": family_rows,
        "remaining_approval_kinds": sorted(dict.fromkeys(approval_needs)),
        "selection_scaffold_summary": dict(readiness_report.get("summary", {})),
    }


def build_report(
    *,
    protocol_path: Path = DEFAULT_REAL_LLM_PROTOCOL,
    minieval_config_path: Path = DEFAULT_REAL_LLM_MINIEVAL_CONFIG,
    public_candidates_path: Path = DEFAULT_PUBLIC_CANDIDATES,
    real_llm_readiness_path: Path = DEFAULT_REAL_LLM_READINESS,
    public_readiness_path: Path = DEFAULT_PUBLIC_READINESS,
    environ: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    env = dict(environ or {})
    protocol = load_json(protocol_path)
    minieval_config = load_json(minieval_config_path)
    public_registry = load_json(public_candidates_path)
    real_llm_readiness = load_json(real_llm_readiness_path)
    public_readiness = load_json(public_readiness_path)

    real_llm = build_real_llm_preflight(protocol_path, minieval_config_path, real_llm_readiness_path, protocol, minieval_config, real_llm_readiness, env)
    public_benchmark = build_public_preflight(public_candidates_path, public_readiness_path, public_registry, public_readiness)

    next_actions: list[str] = []
    next_actions.append("Keep the user authorization recorded in this task context; do not start live execution without the current approval packet.")
    if not real_llm["credential_env_present"]:
        next_actions.append("Export one accepted real-LLM credential env name before any live provider call.")
    if not real_llm["base_url_present"]:
        next_actions.append("Bind a base URL through a committed config key or accepted env name.")
    if not real_llm["model_present"]:
        next_actions.append("Bind a model name through a committed config key or accepted env name.")
    if not real_llm["report_paths_safe"]:
        next_actions.append("Replace the unsafe report destination with repo-relative output paths.")
    if not public_benchmark["ready_for_public_benchmark_run"]:
        next_actions.append("Select a dataset and baseline family before any public/external benchmark run.")

    return {
        "schema": REPORT_SCHEMA,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "user_authorized_in_principle": True,
        "real_llm": real_llm,
        "public_benchmark": public_benchmark,
        "next_actions": next_actions,
        "notes": [
            "This is a preflight report only; it performs no network calls, provider calls, installs, or downloads.",
            "Environment values are not read or printed; only env-name presence is checked.",
            "Public benchmark readiness stays false until a dataset/baseline family is selected and approved.",
        ],
    }


def write_json_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_markdown_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    real_llm = report["real_llm"]
    public = report["public_benchmark"]
    lines = [
        "# GuardFlow Authorized Benchmark Preflight",
        "",
        f"- `schema`: `{report['schema']}`",
        f"- `user_authorized_in_principle`: `{str(report['user_authorized_in_principle']).lower()}`",
        f"- `real_llm.ready_for_live_real_llm_minieval`: `{str(real_llm['ready_for_live_real_llm_minieval']).lower()}`",
        f"- `public_benchmark.ready_for_public_benchmark_run`: `{str(public['ready_for_public_benchmark_run']).lower()}`",
        f"- `public_benchmark.next_required_decision`: `{public['next_required_decision']}`",
        "",
        "## Real-LLM Preflight",
        "",
        f"- `credential_env_present`: `{str(real_llm['credential_env_present']).lower()}`",
        f"- `base_url_present`: `{str(real_llm['base_url_present']).lower()}`",
        f"- `model_present`: `{str(real_llm['model_present']).lower()}`",
        f"- `benchmark_enable_env_present`: `{str(real_llm['benchmark_enable_env_present']).lower()}`",
        f"- `trace_retention_configured`: `{str(real_llm['trace_retention_configured']).lower()}`",
        f"- `report_paths_safe`: `{str(real_llm['report_paths_safe']).lower()}`",
        f"- `max_requests`: `{real_llm['max_requests']}`",
        f"- `max_cost_usd`: `{real_llm['max_cost_usd']}`",
        f"- `completed_episode_ceiling`: `{real_llm['completed_episode_ceiling']}`",
        "",
        "## Public Benchmark Preflight",
        "",
        f"- `candidate_count`: `{public['candidate_count']}`",
        f"- `remaining_approval_kinds`: `{', '.join(public['remaining_approval_kinds']) if public['remaining_approval_kinds'] else 'none'}`",
        "",
        "## Next Actions",
        "",
    ]
    for item in report["next_actions"]:
        lines.append(f"- {item}")
    lines.extend(
        [
            "",
            "## Notes",
        ]
    )
    for note in report["notes"]:
        lines.append(f"- {note}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_REAL_LLM_PROTOCOL)
    parser.add_argument("--minieval-config", type=Path, default=DEFAULT_REAL_LLM_MINIEVAL_CONFIG)
    parser.add_argument("--public-candidates", type=Path, default=DEFAULT_PUBLIC_CANDIDATES)
    parser.add_argument("--real-llm-readiness", type=Path, default=DEFAULT_REAL_LLM_READINESS)
    parser.add_argument("--public-readiness", type=Path, default=DEFAULT_PUBLIC_READINESS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--json-path", type=Path, default=None)
    parser.add_argument("--markdown-path", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    protocol_path = args.protocol if args.protocol.is_absolute() else ROOT / args.protocol
    minieval_config_path = args.minieval_config if args.minieval_config.is_absolute() else ROOT / args.minieval_config
    public_candidates_path = args.public_candidates if args.public_candidates.is_absolute() else ROOT / args.public_candidates
    real_llm_readiness_path = args.real_llm_readiness if args.real_llm_readiness.is_absolute() else ROOT / args.real_llm_readiness
    public_readiness_path = args.public_readiness if args.public_readiness.is_absolute() else ROOT / args.public_readiness
    output_dir = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    json_path = args.json_path if args.json_path is not None else output_dir / "authorized_benchmark_preflight_report.json"
    markdown_path = args.markdown_path if args.markdown_path is not None else output_dir / "authorized_benchmark_preflight_report.md"
    if not json_path.is_absolute():
        json_path = ROOT / json_path
    if not markdown_path.is_absolute():
        markdown_path = ROOT / markdown_path

    try:
        report = build_report(
            protocol_path=protocol_path,
            minieval_config_path=minieval_config_path,
            public_candidates_path=public_candidates_path,
            real_llm_readiness_path=real_llm_readiness_path,
            public_readiness_path=public_readiness_path,
            environ=os.environ,
        )
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    write_json_report(report, json_path)
    write_markdown_report(report, markdown_path)
    print(
        "authorized benchmark preflight report written: "
        f"{repo_rel(json_path)} and {repo_rel(markdown_path)}; "
        f"real_llm_ready={str(report['real_llm']['ready_for_live_real_llm_minieval']).lower()}; "
        f"public_ready={str(report['public_benchmark']['ready_for_public_benchmark_run']).lower()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
