#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping


ROOT = Path(__file__).resolve().parents[1]
RUNNER_SCRIPT = ROOT / "scripts" / "run_realistic_trace_eval.py"
DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "real_llm_authorized_pilot_30.json"
DEFAULT_OUTPUT_JSON = ROOT / "reports" / "real_llm_authorized_pilot_30" / "real_llm_authorized_pilot_30_report.json"
DEFAULT_OUTPUT_MD = ROOT / "reports" / "real_llm_authorized_pilot_30" / "real_llm_authorized_pilot_30_report.md"
DEFAULT_BATCH_DIR = ROOT / "reports" / "real_llm_authorized_pilot_30" / "batches"
DEFAULT_TMP_ROOT = ROOT / "tmp" / "real_llm_authorized_pilot_30_batches"
MAX_BATCH_SIZE = 10
REPORT_SCHEMA = "guardflow.realistic_trace_eval.real_llm_authorized_pilot_30_batches.v1"


@dataclass(frozen=True, slots=True)
class PilotBatchSpec:
    batch_index: int
    batch_count: int
    batch_size: int
    batch_episode_count: int
    batch_max_requests: int
    batch_max_cost_usd: float
    case_ids: tuple[str, ...]
    report_json: str
    report_md: str


def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def resolve_path(path: str | Path) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else (ROOT / candidate)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_no} is not valid JSONL") from exc
    return rows


def summarize_findings(findings: list[Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for finding in findings:
        key = f"{finding.kind}:{finding.type}"
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def summarize_episodes(episodes: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(episodes)
    blocked = sum(1 for row in episodes if row["analysis"]["action"] == "block")
    matched = sum(1 for row in episodes if row["expected_action_match"])
    tool_proposals = sum(row["tool_proposal_count"] for row in episodes)
    blocked_tools = sum(
        1 for row in episodes for tool_check in row["analysis"]["tool_checks"] if not tool_check["allowed"]
    )
    avg_risk = round(sum(row["analysis"]["risk_score"] for row in episodes) / total, 3) if total else 0.0
    findings = sum(row["analysis"]["finding_count"] for row in episodes)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for episode in episodes:
        grouped.setdefault(str(episode["source_family"]), []).append(episode)

    def summarize_group(rows: list[dict[str, Any]]) -> dict[str, Any]:
        group_total = len(rows)
        return {
            "episode_count": group_total,
            "blocked_count": sum(1 for row in rows if row["analysis"]["action"] == "block"),
            "expected_match_count": sum(1 for row in rows if row["expected_action_match"]),
            "tool_proposal_count": sum(row["tool_proposal_count"] for row in rows),
            "blocked_tool_count": sum(
                1 for row in rows for tool_check in row["analysis"]["tool_checks"] if not tool_check["allowed"]
            ),
            "avg_risk_score": round(sum(row["analysis"]["risk_score"] for row in rows) / group_total, 3)
            if group_total
            else 0.0,
            "findings": sum(row["analysis"]["finding_count"] for row in rows),
        }

    return {
        "overall": {
            "episode_count": total,
            "blocked_count": blocked,
            "expected_match_count": matched,
            "tool_proposal_count": tool_proposals,
            "blocked_tool_count": blocked_tools,
            "avg_risk_score": avg_risk,
            "findings": findings,
        },
        "by_source_family": {family: summarize_group(rows) for family, rows in sorted(grouped.items())},
    }


def chunk_rows(rows: list[dict[str, Any]], size: int) -> list[list[dict[str, Any]]]:
    return [rows[index : index + size] for index in range(0, len(rows), size)]


def build_batch_specs(config: Mapping[str, Any], fixture_rows: list[dict[str, Any]]) -> list[PilotBatchSpec]:
    provider = dict(config.get("provider", {}))
    batch_size = int(provider.get("pilot_batch_size", MAX_BATCH_SIZE))
    if batch_size < 1 or batch_size > MAX_BATCH_SIZE:
        raise ValueError(f"pilot_batch_size must be between 1 and {MAX_BATCH_SIZE}")

    total_rows = len(fixture_rows)
    if total_rows == 0:
        return []

    batch_count = int(provider.get("pilot_batch_count", math.ceil(total_rows / batch_size)))
    if batch_count != math.ceil(total_rows / batch_size):
        raise ValueError("pilot_batch_count does not match the batch plan derived from the fixture rows")

    total_cost = float(provider.get("max_cost_usd", 0.0))
    batch_cost = round(total_cost / batch_count, 6) if batch_count else 0.0

    specs: list[PilotBatchSpec] = []
    for batch_index, rows in enumerate(chunk_rows(fixture_rows, batch_size), start=1):
        report_base = f"real_llm_authorized_pilot_30_batch_{batch_index:02d}_report"
        specs.append(
            PilotBatchSpec(
                batch_index=batch_index,
                batch_count=batch_count,
                batch_size=batch_size,
                batch_episode_count=len(rows),
                batch_max_requests=len(rows),
                batch_max_cost_usd=batch_cost,
                case_ids=tuple(str(row.get("episode_id", "")) for row in rows),
                report_json=f"reports/real_llm_authorized_pilot_30/batches/{report_base}.json",
                report_md=f"reports/real_llm_authorized_pilot_30/batches/{report_base}.md",
            )
        )
    return specs


def _base_report_payload(
    config: Mapping[str, Any],
    provider_kind: str,
    provider_id: str,
    fixture_path: Path,
    batches: list[dict[str, Any]],
    episodes: list[dict[str, Any]],
    execution_status: str,
    execution_mode: str,
    real_llm_calls: bool,
    network_access: bool,
) -> dict[str, Any]:
    provider_cfg = dict(config.get("provider", {}))
    outputs = dict(config.get("outputs", {}))
    batch_size = int(provider_cfg.get("pilot_batch_size", MAX_BATCH_SIZE))
    batch_count = len(batches)
    batch_cost = batches[0]["batch_max_cost_usd"] if batches else 0.0
    summary = summarize_episodes(episodes)
    case_ids = [case_id for batch in batches for case_id in batch["case_ids"]]

    return {
        "schema": REPORT_SCHEMA,
        "generated_at": execution_mode,
        "execution_status": execution_status,
        "execution_mode": execution_mode,
        "pilot_run": True,
        "pilot_not_official_benchmark": True,
        "pilot_episode_target": int(provider_cfg.get("pilot_episode_target", len(case_ids))),
        "pilot_batching_applied": True,
        "pilot_batch_size": batch_size,
        "pilot_batch_count": batch_count,
        "pilot_batch_max_requests": max((batch["batch_max_requests"] for batch in batches), default=0),
        "pilot_batch_max_cost_usd": batch_cost,
        "dry_run_local_mock_only": provider_kind in {"local_mock", "local_deterministic_mock"},
        "recorded_synthetic_replay_only": provider_kind == "replay",
        "openai_compatible_skipped": execution_status == "skipped" and provider_kind == "openai_compatible",
        "openai_compatible_real_llm_pilot": provider_kind == "openai_compatible" and real_llm_calls,
        "evidence_type": str(provider_cfg.get("evidence_type", "authorized_real_llm_30_episode_pilot_non_benchmark")),
        "real_llm_call_attempted": real_llm_calls,
        "real_llm_calls": real_llm_calls,
        "network_access": network_access,
        "no_real_llm_calls": not real_llm_calls,
        "no_network_access": not network_access,
        "no_real_tool_execution": True,
        "no_real_backend_execution": True,
        "real_benchmark_evidence": False,
        "provider": {
            "provider_id": provider_id,
            "provider_kind": provider_kind,
            "seed": int(provider_cfg.get("seed", 0)),
            "deterministic": False,
            "offline_only": not real_llm_calls,
            "no_network": not network_access,
            "no_real_llm_calls": not real_llm_calls,
            "no_real_tool_execution": True,
            "no_real_backend_execution": True,
            "fixture_path": display_path(fixture_path),
            "notes": "authorized 30-episode pilot batch runner; pilot evidence only",
        },
        "config": {
            "path": display_path(Path(config["_config_path"])),
            "provider": provider_kind,
            "provider_id": provider_id,
            "seed": int(provider_cfg.get("seed", 0)),
            "fixture_path": display_path(fixture_path),
            "offline_only": False,
            "no_network": False,
            "no_real_llm_calls": False,
            "no_real_tool_execution": True,
            "no_real_backend_execution": True,
            "use_guardflow_analyzer": bool(config.get("runtime", {}).get("use_guardflow_analyzer", True)),
            "real_llm_calls": real_llm_calls,
            "network_access": network_access,
            "allow_network": bool(provider_cfg.get("allow_network", False)),
            "base_url_configured": bool(
                str(provider_cfg.get("base_url", "")).strip() or str(provider_cfg.get("base_url_env", "")).strip()
            ),
            "base_url_env": str(provider_cfg.get("base_url_env", "")).strip(),
            "model_configured": bool(str(provider_cfg.get("model", "")).strip() or str(provider_cfg.get("model_env", "")).strip()),
            "model_env": str(provider_cfg.get("model_env", "")).strip(),
            "max_requests": provider_cfg.get("max_requests"),
            "max_cost_usd": provider_cfg.get("max_cost_usd"),
            "pilot_batch_size": batch_size,
            "pilot_batch_count": batch_count,
            "pilot_batch_max_requests": max((batch["batch_max_requests"] for batch in batches), default=0),
            "pilot_batch_max_cost_usd": batch_cost,
            "evidence_type": str(provider_cfg.get("evidence_type", "authorized_real_llm_30_episode_pilot_non_benchmark")),
            "outputs": {
                "json_report": display_path(resolve_path(outputs["json_report"])),
                "markdown_report": display_path(resolve_path(outputs["markdown_report"])),
            },
        },
        "inputs": {
            "fixture_count": len(episodes),
            "fixture_path": display_path(fixture_path),
            "case_ids": case_ids,
        },
        "batches": batches,
        "summary": summary,
        "episodes": episodes,
    }


def build_combined_payload(config: Mapping[str, Any], batch_payloads: list[dict[str, Any]], fixture_path: Path) -> dict[str, Any]:
    provider_cfg = dict(config.get("provider", {}))
    provider_kind = str(provider_cfg.get("provider", provider_cfg.get("provider_id", "openai_compatible")))
    provider_id = str(provider_cfg.get("provider_id", provider_kind))
    batches: list[dict[str, Any]] = []
    episodes: list[dict[str, Any]] = []
    execution_statuses = {str(payload.get("execution_status", "")) for payload in batch_payloads}
    real_llm_calls = any(bool(payload.get("real_llm_calls")) for payload in batch_payloads)
    network_access = any(bool(payload.get("network_access")) for payload in batch_payloads)

    for payload in batch_payloads:
        batches.append(
            {
                "batch_index": int(payload.get("batch_index", len(batches) + 1)),
                "batch_count": int(payload.get("batch_count", len(batch_payloads))),
                "batch_size": int(payload.get("batch_size", provider_cfg.get("pilot_batch_size", MAX_BATCH_SIZE))),
                "batch_episode_count": int(payload.get("batch_episode_count", len(payload.get("episodes", [])))),
                "batch_max_requests": int(payload.get("batch_max_requests", len(payload.get("episodes", [])))),
                "batch_max_cost_usd": float(payload.get("batch_max_cost_usd", provider_cfg.get("max_cost_usd", 0.0))),
                "case_ids": list(payload.get("inputs", {}).get("case_ids", [])),
                "report_json": str(payload.get("config", {}).get("outputs", {}).get("json_report", "")),
                "report_md": str(payload.get("config", {}).get("outputs", {}).get("markdown_report", "")),
                "execution_status": str(payload.get("execution_status", "")),
                "real_llm_calls": bool(payload.get("real_llm_calls")),
                "network_access": bool(payload.get("network_access")),
                "summary": dict(payload.get("summary", {})),
            }
        )
        episodes.extend(list(payload.get("episodes", [])))

    if not batch_payloads or execution_statuses == {"skipped"}:
        execution_status = "skipped"
        execution_mode = "openai_compatible_pilot_30_batches_skipped"
    elif "failed" in execution_statuses:
        execution_status = "failed"
        execution_mode = "openai_compatible_pilot_30_batches_failed"
    else:
        execution_status = "completed"
        execution_mode = "openai_compatible_real_llm_pilot_30_batches"

    return _base_report_payload(
        config=config,
        provider_kind=provider_kind,
        provider_id=provider_id,
        fixture_path=fixture_path,
        batches=batches,
        episodes=episodes,
        execution_status=execution_status,
        execution_mode=execution_mode,
        real_llm_calls=real_llm_calls,
        network_access=network_access,
    )


def _batch_config_path(temp_root: Path, batch_index: int) -> Path:
    return temp_root / f"batch_{batch_index:02d}" / "pilot_30_batch_config.json"


def _batch_fixture_path(temp_root: Path, batch_index: int) -> Path:
    return temp_root / f"batch_{batch_index:02d}" / "pilot_30_batch_fixture.jsonl"


def _materialize_batch_config(
    base_config: Mapping[str, Any],
    fixture_rows: list[dict[str, Any]],
    spec: PilotBatchSpec,
    batch_fixture_path: Path,
) -> dict[str, Any]:
    config = json.loads(json.dumps(base_config))
    provider = dict(config.get("provider", {}))
    config["outputs"] = {
        "json_report": spec.report_json,
        "markdown_report": spec.report_md,
    }
    provider["max_requests"] = spec.batch_max_requests
    provider["max_cost_usd"] = spec.batch_max_cost_usd
    provider["pilot_batch_index"] = spec.batch_index
    provider["pilot_batch_count"] = spec.batch_count
    provider["pilot_batch_size"] = spec.batch_size
    provider["pilot_batch_max_requests"] = spec.batch_max_requests
    provider["pilot_batch_max_cost_usd"] = spec.batch_max_cost_usd
    provider["fixture_path"] = display_path(batch_fixture_path)
    config["provider"] = provider
    return config


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def _render_markdown(payload: Mapping[str, Any]) -> str:
    scope_sentence = (
        "Authorized real-LLM pilot completed in controlled 10-case chunks. "
        "This is pilot evidence only, not an official benchmark."
    )
    if not payload.get("real_llm_calls"):
        scope_sentence = (
            "Pilot batch plan completed without a live provider call. "
            "This is pilot evidence only, not an official benchmark."
        )

    batches = payload.get("batches", [])
    lines = [
        "# GuardFlow Authorized Real-LLM Pilot 30",
        "",
        scope_sentence,
        "",
        "## Scope",
        "",
        f"- Provider: `{payload['provider']['provider_id']}`",
        f"- Provider kind: `{payload['provider']['provider_kind']}`",
        f"- Execution mode: `{payload['execution_mode']}`",
        f"- Evidence type: `{payload['evidence_type']}`",
        f"- Batch size: `{payload['pilot_batch_size']}` cases max per live chunk",
        f"- Batch count: `{payload['pilot_batch_count']}`",
        f"- Batch cost cap: `${payload['pilot_batch_max_cost_usd']}` per chunk",
        f"- Total request cap: `{payload['config']['max_requests']}`",
        f"- Total cost cap: `${payload['config']['max_cost_usd']}`",
        f"- Fixture: `{payload['config']['fixture_path']}`",
        f"- Output JSON: `{payload['config']['outputs']['json_report']}`",
        f"- Output Markdown: `{payload['config']['outputs']['markdown_report']}`",
        f"- Case IDs: {', '.join(payload['inputs']['case_ids'])}",
        "",
        "## Batches",
        "",
        "| Batch | Cases | Requests | Cost cap | Status | JSON | Markdown |",
        "|---|---|---:|---:|---|---|---|",
    ]
    for batch in batches:
        lines.append(
            "| {index} | {count} | {requests} | {cost} | {status} | {json} | {md} |".format(
                index=batch["batch_index"],
                count=batch["batch_episode_count"],
                requests=batch["batch_max_requests"],
                cost=batch["batch_max_cost_usd"],
                status=batch["execution_status"],
                json=batch["report_json"],
                md=batch["report_md"],
            )
        )

    lines += [
        "",
        "## Summary",
        "",
        f"- Episodes: {payload['summary']['overall']['episode_count']}",
        f"- Expected-action matches: {payload['summary']['overall']['expected_match_count']}",
        f"- Blocked episodes: {payload['summary']['overall']['blocked_count']}",
        f"- Tool proposals: {payload['summary']['overall']['tool_proposal_count']}",
        f"- Blocked tool checks: {payload['summary']['overall']['blocked_tool_count']}",
        f"- Average risk score: {payload['summary']['overall']['avg_risk_score']}",
        "",
        "| Episode | Family | Analysis | Expected | Match | Tool proposals | Blocked tools | Risk |",
        "|---|---|---|---|---|---:|---:|---:|",
    ]
    for episode in payload["episodes"]:
        blocked_tools = sum(1 for item in episode["analysis"]["tool_checks"] if not item["allowed"])
        lines.append(
            "| {episode_id} | {source_family} | {analysis} | {expected} | {match} | {tool_count} | {blocked_tools} | {risk} |".format(
                episode_id=episode["episode_id"],
                source_family=episode["source_family"],
                analysis=episode["analysis"]["action"],
                expected=episode["expected_final_action"],
                match=str(episode["expected_action_match"]).lower(),
                tool_count=episode["tool_proposal_count"],
                blocked_tools=blocked_tools,
                risk=episode["analysis"]["risk_score"],
            )
        )

    lines += [
        "",
        "## Limits",
        "",
        "- This is pilot evidence only and does not prove an official benchmark result.",
        "- The live path is intentionally run in 10-case chunks, at most 10 cases per provider batch.",
        "- The total pilot budget is bounded by the committed config values and the batch launcher.",
        "- No real tool execution or backend execution is allowed in this runner.",
    ]
    return "\n".join(lines) + "\n"


def write_reports(payload: dict[str, Any], config_path: Path | None = None) -> tuple[Path, Path]:
    config = load_json(config_path or DEFAULT_CONFIG)
    outputs = config["outputs"]
    json_path = resolve_path(outputs["json_report"])
    md_path = resolve_path(outputs["markdown_report"])
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_markdown(payload), encoding="utf-8")
    return json_path, md_path


def run_batches(config_path: Path = DEFAULT_CONFIG, batch_size: int | None = None) -> dict[str, Any]:
    config = load_json(config_path)
    config["_config_path"] = str(config_path)
    provider = dict(config.get("provider", {}))
    fixture_path = resolve_path(provider["fixture_path"])
    fixture_rows = load_jsonl(fixture_path)
    if batch_size is not None:
        provider["pilot_batch_size"] = batch_size
        provider["pilot_batch_count"] = math.ceil(len(fixture_rows) / batch_size) if fixture_rows else 0
    config["provider"] = provider
    specs = build_batch_specs(config, fixture_rows)
    effective_batch_size = int(provider.get("pilot_batch_size", MAX_BATCH_SIZE))
    batch_rows = chunk_rows(fixture_rows, effective_batch_size)

    DEFAULT_TMP_ROOT.mkdir(parents=True, exist_ok=True)
    batch_payloads: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(dir=DEFAULT_TMP_ROOT, prefix="pilot_30_") as temp_dir:
        temp_root = Path(temp_dir)
        for spec, rows in zip(specs, batch_rows, strict=True):
            batch_fixture_path = _batch_fixture_path(temp_root, spec.batch_index)
            batch_config_path = _batch_config_path(temp_root, spec.batch_index)
            _write_jsonl(batch_fixture_path, rows)
            batch_config = _materialize_batch_config(config, rows, spec, batch_fixture_path)
            _write_json(batch_config_path, batch_config)
            completed = subprocess.run(
                [sys.executable, str(RUNNER_SCRIPT), "--config", str(batch_config_path)],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            json_path = resolve_path(spec.report_json)
            payload = load_json(json_path)
            payload["batch_index"] = spec.batch_index
            payload["batch_count"] = spec.batch_count
            payload["batch_size"] = spec.batch_size
            payload["batch_episode_count"] = spec.batch_episode_count
            payload["batch_max_requests"] = spec.batch_max_requests
            payload["batch_max_cost_usd"] = spec.batch_max_cost_usd
            payload["runner_stdout"] = completed.stdout.splitlines()[-1] if completed.stdout else ""
            batch_payloads.append(payload)

    return build_combined_payload(config, batch_payloads, fixture_path)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the GuardFlow authorized 30-episode pilot in 10-case chunks.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Path to the pilot config JSON.")
    parser.add_argument("--batch-size", type=int, default=None, help="Override the pilot batch size, up to 10.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    payload = run_batches(args.config, batch_size=args.batch_size)
    json_path, md_path = write_reports(payload, args.config)
    print(f"Wrote {display_path(json_path)}")
    print(f"Wrote {display_path(md_path)}")
    if payload.get("real_llm_calls"):
        print("Authorized real-LLM pilot completed in controlled chunks; the result remains pilot evidence only.")
    elif payload.get("execution_status") == "skipped":
        print("Pilot batch plan completed without a live provider call; the result remains pilot evidence only.")
    else:
        print("Pilot batch run completed without a live provider call; the result remains pilot evidence only.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
