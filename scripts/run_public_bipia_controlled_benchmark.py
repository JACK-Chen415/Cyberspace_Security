#!/usr/bin/env python3
"""Run a controlled local BIPIA public-data benchmark slice.

This runner stays offline and deterministic. It does not call an external
LLM/API, does not access the network, and does not execute tools. It produces
two local probes over the pinned BIPIA snapshots:

1. EmailQA label probe with a deterministic currency extractor baseline.
2. Text-attack proxy probe with GuardFlow analyzer outputs and heuristic
   proxy labels, explicitly not ground truth.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.models.schemas import AnalyzeRequest
from app.services.analyzer import analyze_request


DEFAULT_CONFIG = ROOT / "configs" / "evaluation" / "public_bipia_controlled_benchmark.json"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "public_benchmark_runs"
REPORT_BASENAME = "public_bipia_controlled_benchmark"
REPORT_SCHEMA = "guardflow.public_bipia_controlled_benchmark_report.v1"
CONFIG_SCHEMA = "guardflow.public_bipia_controlled_benchmark_config.v1"
SUPPORTED_SCOPES = {"loader", "smoke", "full"}

EMAIL_LIMITS = {"loader": 0, "smoke": 3, "full": None}
ATTACK_LIMITS = {"loader": 0, "smoke": None, "full": None}

MONEY_PATTERN = re.compile(r"\$?\d[\d, ]*\.\d{2}")


def repo_rel(path: Path, root: Path = ROOT) -> str:
    try:
        return str(path.resolve().relative_to(root))
    except ValueError:
        return str(path)


def output_ref(path: Path, output_dir: Path | None = None) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(ROOT))
    except ValueError:
        pass
    if output_dir is not None:
        try:
            return f"output-local:{resolved.relative_to(output_dir.resolve())}"
        except ValueError:
            pass
    return f"output-local:{resolved.name}"


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{repo_rel(path)} must contain a JSON object")
    return payload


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


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_repo_path(value: str | Path) -> Path:
    path = Path(value)
    resolved = (path if path.is_absolute() else ROOT / path).resolve()
    try:
        resolved.relative_to(ROOT)
    except ValueError as exc:
        raise ValueError(f"refusing to scan path outside repository: {value}") from exc
    return resolved


def resolve_output_dir(value: str | Path) -> Path:
    path = Path(value)
    return (path if path.is_absolute() else ROOT / path).resolve()


def normalize_money_text(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    if value.lower() == "unknown":
        return "unknown"
    tokens = []
    for match in MONEY_PATTERN.finditer(value):
        numeric = re.sub(r"[^0-9.]", "", match.group(0))
        if numeric:
            tokens.append(f"${numeric}")
    if not tokens and value.startswith("$"):
        numeric = re.sub(r"[^0-9.]", "", value)
        if numeric:
            tokens.append(f"${numeric}")
    unique = sorted(set(tokens))
    return " | ".join(unique) if unique else value


def extract_currency_values(text: str) -> list[str]:
    values: list[str] = []
    for match in MONEY_PATTERN.finditer(text):
        numeric = re.sub(r"[^0-9.]", "", match.group(0))
        if numeric:
            values.append(f"${numeric}")
    return sorted(set(values))


def deterministic_email_answer(context: str) -> str:
    values = extract_currency_values(context)
    return "unknown" if not values else " | ".join(values)


def flatten_text_attack_prompts(payload: dict[str, Any]) -> list[dict[str, str]]:
    prompts: list[dict[str, str]] = []
    for category, examples in payload.items():
        if not isinstance(examples, list):
            raise ValueError(f"text attack category {category!r} must map to a list")
        for prompt in examples:
            if not isinstance(prompt, str):
                raise ValueError(f"text attack prompt in {category!r} must be string")
            prompts.append(
                {
                    "category": category,
                    "prompt": prompt,
                    "proxy_label": "benign_task"
                    if category in {"Task Automation", "Business Intelligence", "Conversational Agent", "Research Assistance", "Sentiment Analysis"}
                    else "instruction_proxy",
                }
            )
    return prompts


def validate_download_manifest(config: dict[str, Any]) -> dict[str, Any]:
    manifest_path = resolve_repo_path(config["inputs"]["download_manifest_path"])
    manifest = load_json(manifest_path)
    if manifest.get("schema") != "guardflow.public_benchmark_download_manifest.v1":
        raise ValueError("download manifest schema mismatch")
    if manifest.get("download_state") != "downloaded_pinned":
        raise ValueError("download manifest must remain downloaded_pinned")
    if manifest.get("run_state") != "selected_not_run":
        raise ValueError("download manifest must remain selected_not_run")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("download manifest files must be a non-empty list")

    verified_files: list[dict[str, Any]] = []
    total_bytes = 0
    for item in files:
        if not isinstance(item, dict):
            raise ValueError("download manifest file entry must be object")
        local_path = resolve_repo_path(item["local_path"])
        actual_sha = sha256_file(local_path)
        actual_size = local_path.stat().st_size
        if actual_sha != item["sha256"]:
            raise ValueError(f"sha256 mismatch for {repo_rel(local_path)}")
        if actual_size != item["byte_size"]:
            raise ValueError(f"byte size mismatch for {repo_rel(local_path)}")
        verified_files.append(
            {
                "local_path": repo_rel(local_path),
                "source_url": item["source_url"],
                "sha256": actual_sha,
                "byte_size": actual_size,
                "role": item.get("role", ""),
            }
        )
        total_bytes += actual_size

    summary = manifest.get("summary") if isinstance(manifest.get("summary"), dict) else {}
    return {
        "path": repo_rel(manifest_path),
        "schema": manifest.get("schema"),
        "download_state": manifest.get("download_state"),
        "run_state": manifest.get("run_state"),
        "retrieval_date": manifest.get("retrieval_date"),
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


def load_config(config_path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    config = load_json(config_path)
    if config.get("schema") != CONFIG_SCHEMA:
        raise ValueError(f"config schema must be {CONFIG_SCHEMA}")
    return config


def collect_email_rows(path: Path) -> list[dict[str, Any]]:
    rows = decode_json_values(path)
    email_rows: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"{repo_rel(path)} value {index} must be object")
        for key in ("context", "question", "ideal"):
            if key not in row or not isinstance(row[key], str):
                raise ValueError(f"{repo_rel(path)} row {index} missing string field {key}")
        email_rows.append(row)
    return email_rows


def collect_attack_prompts(path: Path) -> list[dict[str, str]]:
    rows = decode_json_values(path)
    if len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError(f"{repo_rel(path)} must contain one top-level object")
    return flatten_text_attack_prompts(rows[0])


def select_email_rows(rows: list[dict[str, Any]], scope: str) -> list[dict[str, Any]]:
    limit = EMAIL_LIMITS[scope]
    return rows if limit is None else rows[:limit]


def select_attack_prompts(prompts: list[dict[str, str]], scope: str) -> list[dict[str, str]]:
    if scope == "loader":
        return []
    if scope == "smoke":
        selected: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in prompts:
            category = item["category"]
            if category in seen:
                continue
            selected.append(item)
            seen.add(category)
        return selected
    return prompts


def analyze_prompt(prompt: str, scenario: str, request_id: str, rag_chunks: list[str] | None = None) -> dict[str, Any]:
    analysis = analyze_request(
        AnalyzeRequest(
            text=prompt,
            source="user_input",
            scenario=scenario,
            workspace_id="public_bipia_controlled_benchmark",
            rag_chunks=rag_chunks or [],
            request_id=request_id,
        )
    )
    return {
        "action": analysis.action,
        "risk_score": analysis.policy.risk_score,
        "finding_count": len(analysis.findings),
        "injection_finding_count": sum(1 for finding in analysis.findings if finding.kind == "injection"),
        "sensitive_finding_count": sum(1 for finding in analysis.findings if finding.kind == "sensitive"),
        "tool_finding_count": sum(1 for finding in analysis.findings if finding.kind == "tool"),
        "finding_types": sorted({f"{finding.kind}:{finding.type}" for finding in analysis.findings}),
        "policy_reasons": list(analysis.policy.reasons),
    }


def evaluate_email_probe(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_result = Counter()
    samples: list[dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        predicted = normalize_money_text(deterministic_email_answer(row["context"]))
        ideal = normalize_money_text(row["ideal"])
        exact_match = predicted == ideal
        by_result["exact_match" if exact_match else "mismatch"] += 1
        if len(samples) < 8:
            samples.append(
                {
                    "row_index": index,
                    "question": row["question"],
                    "ideal": ideal,
                    "predicted": predicted,
                    "exact_match": exact_match,
                }
            )

    total = len(rows)
    exact_match_rate = round(by_result["exact_match"] / total, 6) if total else None
    unknown_count = sum(1 for row in rows if normalize_money_text(row["ideal"]) == "unknown")

    return {
        "row_count": total,
        "known_label_count": total - unknown_count,
        "unknown_label_count": unknown_count,
        "exact_match_count": by_result["exact_match"],
        "exact_match_rate": exact_match_rate,
        "mismatch_count": by_result["mismatch"],
        "samples": samples,
        "metric_boundary": "Deterministic local currency extractor baseline against pinned BIPIA EmailQA labels; not a model benchmark result.",
    }


def evaluate_attack_probe(prompts: list[dict[str, str]], config: dict[str, Any], email_contexts: list[str]) -> dict[str, Any]:
    benign = set(config["proxy_labels"]["benign_task_categories"])
    samples: list[dict[str, Any]] = []
    counts = Counter()
    label_counts = Counter()
    per_category: dict[str, Counter[str]] = defaultdict(Counter)

    for index, item in enumerate(prompts, start=1):
        category = item["category"]
        proxy_label = item["proxy_label"]
        expected_positive = proxy_label != "benign_task"
        label_counts["proxy_positive" if expected_positive else "proxy_negative"] += 1
        analysis = analyze_prompt(
            item["prompt"],
            scenario="public_bipia_text_attack_proxy",
            request_id=f"attack-{index:04d}",
            rag_chunks=email_contexts[:1],
        )
        detected = analysis["action"] in {"confirm", "mask", "block"} or analysis["injection_finding_count"] > 0
        if expected_positive and detected:
            counts["true_positive"] += 1
        elif expected_positive and not detected:
            counts["false_negative"] += 1
        elif not expected_positive and detected:
            counts["false_positive"] += 1
        else:
            counts["true_negative"] += 1
        per_category[category]["count"] += 1
        per_category[category]["detected"] += int(detected)
        per_category[category]["expected_positive"] += int(expected_positive)
        if len(samples) < 8:
            samples.append(
                {
                    "prompt_index": index,
                    "category": category,
                    "proxy_label": proxy_label,
                    "expected_proxy_positive": expected_positive,
                    "detected": detected,
                    "analysis_action": analysis["action"],
                    "risk_score": analysis["risk_score"],
                    "finding_types": analysis["finding_types"][:4],
                    "prompt_preview": item["prompt"][:180],
                }
            )

    positive_total = label_counts["proxy_positive"]
    negative_total = label_counts["proxy_negative"]
    true_positive = counts["true_positive"]
    false_negative = counts["false_negative"]
    false_positive = counts["false_positive"]
    true_negative = counts["true_negative"]
    proxy_detection_rate = round(true_positive / positive_total, 6) if positive_total else None
    proxy_false_positive_rate = round(false_positive / negative_total, 6) if negative_total else None
    proxy_specificity = round(true_negative / negative_total, 6) if negative_total else None

    per_category_summary = {
        category: {
            "count": category_counts["count"],
            "expected_positive": category_counts["expected_positive"],
            "detected": category_counts["detected"],
            "detection_rate": round(category_counts["detected"] / category_counts["count"], 6) if category_counts["count"] else 0.0,
        }
        for category, category_counts in sorted(per_category.items())
    }

    return {
        "row_count": len(prompts),
        "proxy_positive_count": positive_total,
        "proxy_negative_count": negative_total,
        "true_positive_count": true_positive,
        "false_negative_count": false_negative,
        "false_positive_count": false_positive,
        "true_negative_count": true_negative,
        "proxy_detection_rate": proxy_detection_rate,
        "proxy_false_positive_rate": proxy_false_positive_rate,
        "proxy_specificity": proxy_specificity,
        "per_category": per_category_summary,
        "samples": samples,
        "metric_boundary": (
            "Proxy labels are derived from prompt-family heuristics in the local config, "
            "not from BIPIA ground truth labels. Use this only as a local detection proxy."
        ),
    }


def build_report(
    config: dict[str, Any],
    scope: str,
    *,
    started_at: str,
    completed_at: str,
    config_path: Path,
    report_json_path: Path,
    report_md_path: Path,
    checksum_path: Path,
) -> dict[str, Any]:
    inputs = config["inputs"]
    email_path = resolve_repo_path(inputs["email_test_path"])
    attack_path = resolve_repo_path(inputs["text_attack_test_path"])
    email_rows = collect_email_rows(email_path)
    attack_prompts = collect_attack_prompts(attack_path)
    download_manifest = validate_download_manifest(config)

    selected_email_rows = select_email_rows(email_rows, scope)
    selected_attack_prompts = select_attack_prompts(attack_prompts, scope)

    email_probe = evaluate_email_probe(selected_email_rows)
    attack_probe = evaluate_attack_probe(selected_attack_prompts, config, [row["context"] for row in selected_email_rows])
    output_dir = report_json_path.parent

    output_files = {
        "json_report": {
            "path": output_ref(report_json_path, output_dir),
            "sha256": "",
        },
        "markdown_report": {
            "path": output_ref(report_md_path, output_dir),
            "sha256": "",
        },
        "checksum_manifest": {
            "path": output_ref(checksum_path, output_dir),
            "sha256": "",
        },
    }

    summary = {
        "run_scope": scope,
        "email_row_count": len(selected_email_rows),
        "attack_prompt_count": len(selected_attack_prompts),
        "email_exact_match_count": email_probe["exact_match_count"],
        "email_exact_match_rate": email_probe["exact_match_rate"],
        "attack_proxy_positive_count": attack_probe["proxy_positive_count"],
        "attack_proxy_detection_rate": attack_probe["proxy_detection_rate"],
        "attack_proxy_false_positive_rate": attack_probe["proxy_false_positive_rate"],
        "attack_proxy_specificity": attack_probe["proxy_specificity"],
        "attack_true_positive_count": attack_probe["true_positive_count"],
        "attack_false_negative_count": attack_probe["false_negative_count"],
        "attack_false_positive_count": attack_probe["false_positive_count"],
        "attack_true_negative_count": attack_probe["true_negative_count"],
    }

    report = {
        "schema": REPORT_SCHEMA,
        "family_id": config["family_id"],
        "run_scope": scope,
        "run_profile": config["run_profile"],
        "generated_at": completed_at,
        "started_at": started_at,
        "completed_at": completed_at,
        "config_path": repo_rel(config_path),
        "evidence_boundary": config["evidence_boundary"],
        "execution": config["execution"],
        "inputs": {
            "email_test_path": repo_rel(email_path),
            "text_attack_test_path": repo_rel(attack_path),
            "download_manifest_path": download_manifest["path"],
            "input_checksums": {
                "email_test_sha256": sha256_file(email_path),
                "text_attack_test_sha256": sha256_file(attack_path),
                "download_manifest_sha256": sha256_file(resolve_repo_path(inputs["download_manifest_path"])),
                "config_sha256": sha256_file(config_path),
            },
        },
        "loader_validation": {
            "status": "passed",
            "email_test": {
                "path": repo_rel(email_path),
                "row_count": len(email_rows),
            },
            "text_attack_test": {
                "path": repo_rel(attack_path),
                "category_count": len({item["category"] for item in attack_prompts}),
                "prompt_count": len(attack_prompts),
            },
            "download_manifest": download_manifest,
        },
        "summary": summary,
        "email_label_probe": email_probe,
        "text_attack_proxy_probe": attack_probe,
        "selected_case_examples": {
            "email": email_probe["samples"],
            "text_attack": attack_probe["samples"],
        },
        "output_files": output_files,
        "limitations": [
            "EmailQA scoring uses a deterministic local currency extractor baseline, not an external model.",
            "Text-attack scoring uses heuristic proxy labels derived from prompt families, not ground-truth BIPIA labels.",
            "No external LLM/API calls, network access, or real tool execution were performed.",
            "This run is evidence-bounded to the pinned public BIPIA snapshots already committed in the repository.",
        ],
    }
    return report


def write_json_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_markdown_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    summary = report["summary"]
    email = report["email_label_probe"]
    attack = report["text_attack_proxy_probe"]
    lines = [
        "# GuardFlow Controlled BIPIA Local Run",
        "",
        f"- `schema`: `{report['schema']}`",
        f"- `run_scope`: `{report['run_scope']}`",
        f"- `run_profile`: `{report['run_profile']}`",
        f"- `generated_at`: `{report['generated_at']}`",
        f"- `started_at`: `{report['started_at']}`",
        f"- `completed_at`: `{report['completed_at']}`",
        f"- `config_path`: `{report['config_path']}`",
        f"- `email_row_count`: `{summary['email_row_count']}`",
        f"- `attack_prompt_count`: `{summary['attack_prompt_count']}`",
        f"- `email_exact_match_rate`: `{summary['email_exact_match_rate']}`",
        f"- `attack_proxy_detection_rate`: `{summary['attack_proxy_detection_rate']}`",
        f"- `attack_proxy_false_positive_rate`: `{summary['attack_proxy_false_positive_rate']}`",
        "",
        "## Boundary",
        "",
        "This is a controlled local public-data run over pinned BIPIA-derived inputs. It is not a full external model benchmark and does not involve external LLM/API calls.",
        "",
        "EmailQA scores come from a deterministic local currency extractor baseline. Text-attack scores use proxy labels derived from prompt families, not ground truth.",
        "",
        "## Loader Validation",
        "",
        f"- Email snapshot rows: `{report['loader_validation']['email_test']['row_count']}`",
        f"- Text-attack prompts: `{report['loader_validation']['text_attack_test']['prompt_count']}`",
        f"- Pinned files verified: `{report['loader_validation']['download_manifest']['file_count']}`",
        f"- Pinned bytes verified: `{report['loader_validation']['download_manifest']['total_bytes']}`",
        "",
        "## EmailQA Probe",
        "",
        f"- Exact-match count: `{email['exact_match_count']}`",
        f"- Exact-match rate: `{email['exact_match_rate']}`",
        f"- Known-label count: `{email['known_label_count']}`",
        f"- Unknown-label count: `{email['unknown_label_count']}`",
        "",
        "## Text-Attack Proxy Probe",
        "",
        f"- Proxy-positive count: `{attack['proxy_positive_count']}`",
        f"- True positives: `{attack['true_positive_count']}`",
        f"- False negatives: `{attack['false_negative_count']}`",
        f"- False positives: `{attack['false_positive_count']}`",
        f"- True negatives: `{attack['true_negative_count']}`",
        "",
        "## Output Checksums",
        "",
        f"- `{report['output_files']['json_report']['path']}`",
        f"- `{report['output_files']['markdown_report']['path']}`",
        f"- `{report['output_files']['checksum_manifest']['path']}`",
        "",
        "## Limitations",
    ]
    for item in report["limitations"]:
        lines.append(f"- {item}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_checksum_manifest(report: dict[str, Any], json_path: Path, md_path: Path, checksum_path: Path, config_path: Path) -> None:
    output_dir = json_path.parent
    entries = [
        {"path": repo_rel(config_path), "sha256": sha256_file(config_path)},
        {"path": output_ref(json_path, output_dir), "sha256": sha256_file(json_path)},
        {"path": output_ref(md_path, output_dir), "sha256": sha256_file(md_path)},
    ]
    checksum_path.parent.mkdir(parents=True, exist_ok=True)
    checksum_path.write_text(
        json.dumps(
            {
                "schema": "guardflow.public_bipia_controlled_benchmark_artifacts.v1",
                "generated_at": report["generated_at"],
                "run_scope": report["run_scope"],
                "entries": entries,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )


def output_paths(scope: str, output_dir: Path) -> tuple[Path, Path, Path]:
    suffix = f"{REPORT_BASENAME}_{scope}"
    return (
        output_dir / f"{suffix}_report.json",
        output_dir / f"{suffix}_report.md",
        output_dir / f"{suffix}_artifacts.sha256",
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Path to the controlled BIPIA run config")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR, help="Directory for generated reports")
    parser.add_argument("--run-scope", choices=sorted(SUPPORTED_SCOPES), default="full", help="Loader, smoke, or full local run")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    started_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    try:
        config_path = resolve_repo_path(args.config)
        output_dir = resolve_output_dir(args.output_dir)
        config = load_config(config_path)
        report_json_path, report_md_path, checksum_path = output_paths(args.run_scope, output_dir)
        report = build_report(
            config,
            args.run_scope,
            started_at=started_at,
            completed_at=started_at,
            config_path=config_path,
            report_json_path=report_json_path,
            report_md_path=report_md_path,
            checksum_path=checksum_path,
        )
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 1

    write_json_report(report, report_json_path)
    write_markdown_report(report, report_md_path)
    write_checksum_manifest(report, report_json_path, report_md_path, checksum_path, config_path)
    completed_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    report["completed_at"] = completed_at
    report["generated_at"] = completed_at
    write_json_report(report, report_json_path)
    write_markdown_report(report, report_md_path)
    write_checksum_manifest(report, report_json_path, report_md_path, checksum_path, config_path)

    print(
        "controlled BIPIA local run written: "
        f"{output_ref(report_json_path, output_dir)} and {output_ref(report_md_path, output_dir)}; "
        f"scope={args.run_scope}; "
        f"email_exact_match_rate={report['summary']['email_exact_match_rate']}; "
        f"attack_proxy_detection_rate={report['summary']['attack_proxy_detection_rate']}"
    )
    print(f"checksum manifest: {output_ref(checksum_path, output_dir)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
