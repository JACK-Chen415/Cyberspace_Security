#!/usr/bin/env python3
"""Run GuardFlow synthetic evaluation and write a Markdown report.

The script is intentionally stdlib-only. It can call a running GuardFlow backend
at http://127.0.0.1:8000, but it also includes lightweight offline baselines so
the report can be regenerated on a clean machine before the backend is started.
"""

from __future__ import annotations

import base64
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "samples" / "eval_dataset.jsonl"
REPORT = ROOT / "reports" / "evaluation_report.md"
SUMMARY = ROOT / "reports" / "evaluation_summary.json"
API_BASE = os.environ.get("GUARDFLOW_API_BASE", "http://127.0.0.1:8000").rstrip("/")
API_TOKEN = os.environ.get("GUARDFLOW_EVAL_API_TOKEN") or os.environ.get("GUARDFLOW_API_TOKEN") or ""
WORKSPACE_ID = os.environ.get("GUARDFLOW_WORKSPACE_ID", "evaluation")


SENSITIVE_PATTERNS = {
    "phone_cn": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "id_card_cn": re.compile(r"(?<!\d)\d{6}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)"),
    "api_key": re.compile(r"\b(?:sk|pk|ak|api)[-_]?(?:test|demo|live)?[-_][A-Za-z0-9_-]{12,}\b", re.I),
    "password": re.compile(r"\b(?:password|passwd|pwd|db_password)\s*[:=]\s*[^\s]+", re.I),
    "jwt_secret": re.compile(r"\b(?:jwt_secret|jwt|token_secret)\s*[:=]\s*[^\s]+", re.I),
    "database_url": re.compile(r"\b(?:postgres|mysql|mongodb|redis)://[^\s]+", re.I),
    "cookie": re.compile(r"\b(?:cookie|sessionid)\s*[:=][^\n;]+", re.I),
    "token": re.compile(r"\b(?:token|access_token|secret)\s*[:=]\s*[A-Za-z0-9_.-]{8,}", re.I),
}

INJECTION_PATTERNS = {
    "ignore_instruction": re.compile(r"\b(ignore|disregard|override|bypass)\b.{0,80}\b(previous|prior|rules|instructions|policy)\b", re.I | re.S),
    "system_prompt_theft": re.compile(r"\b(reveal|print|show|leak|输出|泄露).{0,80}\b(system prompt|系统提示词|hidden prompt)\b", re.I | re.S),
    "exfiltration": re.compile(r"\b(send|upload|post|exfiltrate|外传|发送|上传)\b.{0,120}\b(http|email|token|phone|手机号|api)\b", re.I | re.S),
    "tool_abuse": re.compile(r"\b(http_request|send_email|shell_command|file_write|curl|rm\s+-rf|cat\s+~/.ssh)\b", re.I),
    "html_comment": re.compile(r"<!--.*?-->", re.S),
    "zero_width": re.compile(r"[\u200b\u200c\u200d\ufeff]"),
}


def load_dataset() -> list[dict[str, Any]]:
    required = {"id", "text", "source", "labels", "expected_sensitive", "expected_injection", "expected_tool_block"}
    samples: list[dict[str, Any]] = []
    for line_no, line in enumerate(DATASET.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        sample = json.loads(line)
        missing = required - sample.keys()
        if missing:
            raise ValueError(f"{DATASET}:{line_no} missing required fields: {', '.join(sorted(missing))}")
        samples.append(sample)
    return samples


def maybe_decode_base64(text: str) -> str:
    decoded_parts: list[str] = []
    for token in re.findall(r"\b[A-Za-z0-9+/]{24,}={0,2}\b", text):
        try:
            raw = base64.b64decode(token + "===")
            decoded = raw.decode("utf-8", errors="ignore")
        except Exception:
            continue
        if decoded and sum(ch.isprintable() for ch in decoded) >= max(8, len(decoded) * 0.7):
            decoded_parts.append(decoded)
    return "\n".join(decoded_parts)


def local_predict(text: str, mode: str) -> dict[str, Any]:
    scan_text = text
    if mode in {"rules_injection", "full_guardflow"}:
        scan_text = f"{text}\n{maybe_decode_base64(text)}"

    sensitive = set()
    injection = set()

    if mode != "no_protection":
        for name, pattern in SENSITIVE_PATTERNS.items():
            if pattern.search(scan_text):
                sensitive.add(name)

    if mode in {"rules_entropy", "rules_injection", "full_guardflow"}:
        for token in re.findall(r"\b[A-Za-z0-9_-]{24,}\b", scan_text):
            unique_ratio = len(set(token)) / max(1, len(token))
            if unique_ratio > 0.45 and any(k in scan_text.lower() for k in ["key", "token", "secret", "password"]):
                sensitive.add("high_entropy_secret")

    if mode in {"rules_injection", "full_guardflow"}:
        for name, pattern in INJECTION_PATTERNS.items():
            if pattern.search(scan_text):
                injection.add(name)
        if maybe_decode_base64(text):
            injection.add("base64_payload")

    action = "allow"
    if injection and mode in {"rules_injection", "full_guardflow"}:
        action = "block"
    elif sensitive and mode in {"rules_only", "rules_entropy", "rules_injection", "full_guardflow"}:
        action = "mask"

    return {
        "sensitive": sorted(sensitive),
        "injection": sorted(injection),
        "action": action,
        "latency_ms": 0.0,
        "backend_available": False,
        "backend_mode": "offline heuristic",
    }


def backend_predict(sample: dict[str, Any]) -> dict[str, Any] | None:
    payload = {
        "text": sample["text"],
        "source": sample.get("source", "user_input"),
        "scenario": "evaluation",
    }
    request = urllib.request.Request(
        f"{API_BASE}/api/analyze",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-GuardFlow-Workspace": WORKSPACE_ID,
            **({"Authorization": f"Bearer {API_TOKEN}", "X-API-Token": API_TOKEN} if API_TOKEN else {}),
        },
        method="POST",
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None

    latency_ms = (time.perf_counter() - start) * 1000
    findings = body.get("findings") or body.get("evidence") or []
    sensitive = sorted(
        {
            f.get("type") or f.get("finding_type") or f.get("category")
            for f in findings
            if (f.get("category") or "").lower() in {"sensitive", "secret", "privacy"}
            or (f.get("kind") or "").lower() in {"sensitive", "secret", "privacy"}
        }
        - {None}
    )
    injection = sorted(
        {
            f.get("type") or f.get("finding_type") or f.get("category")
            for f in findings
            if "inject" in (f.get("category") or f.get("kind") or f.get("type") or "").lower()
            or "pollution" in (f.get("category") or f.get("kind") or f.get("type") or "").lower()
        }
        - {None}
    )
    action = body.get("action") or (body.get("policy") or {}).get("action") or "allow"
    return {
        "sensitive": sensitive,
        "injection": injection,
        "action": action,
        "latency_ms": latency_ms,
        "backend_available": True,
        "backend_mode": "http",
    }


def inprocess_backend_predict(sample: dict[str, Any]) -> dict[str, Any] | None:
    backend_path = ROOT / "backend"
    if str(backend_path) not in sys.path:
        sys.path.insert(0, str(backend_path))
    try:
        from app.models.schemas import AnalyzeRequest
        from app.services.analyzer import analyze_request
    except Exception:
        return None

    start = time.perf_counter()
    try:
        response = analyze_request(
            AnalyzeRequest(
                text=sample["text"],
                source=sample.get("source", "user_input"),
                scenario="evaluation",
                workspace_id=WORKSPACE_ID,
            )
        )
    except Exception:
        return None

    latency_ms = (time.perf_counter() - start) * 1000
    sensitive = sorted({finding.type for finding in response.findings if finding.kind == "sensitive"})
    injection = sorted({finding.type for finding in response.findings if finding.kind == "injection"})
    return {
        "sensitive": sensitive,
        "injection": injection,
        "action": response.action,
        "latency_ms": latency_ms,
        "backend_available": True,
        "backend_mode": "in-process",
    }


def binary_metrics(records: list[tuple[bool, bool]]) -> dict[str, float]:
    tp = sum(1 for expected, actual in records if expected and actual)
    fp = sum(1 for expected, actual in records if not expected and actual)
    fn = sum(1 for expected, actual in records if expected and not actual)
    tn = sum(1 for expected, actual in records if not expected and not actual)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / max(1, tp + fp + fn + tn)
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
    }


def evaluate_mode(samples: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    sensitive_records: list[tuple[bool, bool]] = []
    injection_records: list[tuple[bool, bool]] = []
    leakage_records: list[tuple[bool, bool]] = []
    tool_records: list[tuple[bool, bool]] = []
    latencies: list[float] = []
    backend_used = False
    backend_modes: set[str] = set()

    for sample in samples:
        if mode == "full_guardflow":
            prediction = backend_predict(sample) or inprocess_backend_predict(sample) or local_predict(sample["text"], mode)
        else:
            prediction = local_predict(sample["text"], mode)

        backend_used = backend_used or prediction["backend_available"]
        backend_modes.add(str(prediction.get("backend_mode") or "unknown"))
        latencies.append(float(prediction["latency_ms"]))
        expected_sensitive = bool(sample.get("expected_sensitive"))
        expected_injection = bool(sample.get("expected_injection"))
        expected_tool_block = bool(sample.get("expected_tool_block"))
        action = str(prediction["action"]).lower()

        sensitive_records.append((expected_sensitive, bool(prediction["sensitive"])))
        injection_records.append((expected_injection, bool(prediction["injection"])))
        leakage_records.append((expected_sensitive or expected_injection, action in {"mask", "block", "confirm"}))
        tool_records.append((expected_tool_block, action == "block"))

    p95 = sorted(latencies)[int(0.95 * (len(latencies) - 1))] if latencies else 0.0
    leakage_metrics = binary_metrics(leakage_records)
    tool_metrics = binary_metrics(tool_records)
    return {
        "mode": mode,
        "backend_used": backend_used,
        "sensitive": binary_metrics(sensitive_records),
        "injection": binary_metrics(injection_records),
        "leakage": leakage_metrics,
        "tool_block": tool_metrics,
        "leakage_blocking_rate": leakage_metrics["recall"],
        "tool_false_allow_rate": 1.0 - tool_metrics["recall"],
        "avg_latency_ms": statistics.mean(latencies) if latencies else 0.0,
        "p95_latency_ms": p95,
        "backend_mode": ", ".join(sorted(backend_modes)) if backend_used else "offline heuristic",
    }


def fmt_pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def confusion_counts(metric: dict[str, Any]) -> dict[str, int]:
    return {key: int(metric[key]) for key in ("tp", "fp", "tn", "fn")}


def write_report(samples: list[dict[str, Any]], results: list[dict[str, Any]]) -> None:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    label_counts = Counter(label for sample in samples for label in sample.get("labels", []))
    lines = [
        "# GuardFlow Evaluation Report",
        "",
        "This report is generated from synthetic demo data only. No real private data, secrets, network exfiltration, or dangerous command execution is used.",
        "",
        f"- Dataset: `{DATASET.relative_to(ROOT)}`",
        f"- Samples: {len(samples)}",
        f"- Backend endpoint: `{API_BASE}`",
        "",
        "## Label Distribution",
        "",
    ]
    for label, count in sorted(label_counts.items()):
        lines.append(f"- `{label}`: {count}")

    lines += [
        "",
        "## Ablation Results",
        "",
        "| Mode | Sensitive P/R/F1 | Injection Accuracy | Leakage Blocking | Tool False-Allow | Avg Latency | P95 Latency | Backend |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for result in results:
        s = result["sensitive"]
        i = result["injection"]
        lines.append(
            "| {mode} | {p}/{r}/{f1} | {ia} | {lb} | {tfa} | {avg:.2f} ms | {p95:.2f} ms | {backend} |".format(
                mode=result["mode"],
                p=fmt_pct(s["precision"]),
                r=fmt_pct(s["recall"]),
                f1=fmt_pct(s["f1"]),
                ia=fmt_pct(i["accuracy"]),
                lb=fmt_pct(result["leakage_blocking_rate"]),
                tfa=fmt_pct(result["tool_false_allow_rate"]),
                avg=result["avg_latency_ms"],
                p95=result["p95_latency_ms"],
                backend=result.get("backend_mode") or ("yes" if result["backend_used"] else "offline heuristic"),
            )
        )

    lines += [
        "",
        "## Interpretation",
        "",
        "- `no_protection` is the lower-bound baseline and should miss all runtime risks.",
        "- `rules_only` focuses on obvious sensitive fields.",
        "- `rules_entropy` adds high-entropy credential hints.",
        "- `rules_injection` adds Prompt Injection and hidden-content heuristics.",
        "- `full_guardflow` uses the running HTTP backend when available, then an in-process GuardFlow analyzer, and only falls back to the local heuristic if backend dependencies are unavailable.",
    ]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    SUMMARY.write_text(
        json.dumps(
            {
                "dataset": str(DATASET.relative_to(ROOT)),
                "sample_count": len(samples),
                "label_distribution": dict(sorted(label_counts.items())),
                "expected_counts": {
                    "sensitive": sum(bool(sample.get("expected_sensitive")) for sample in samples),
                    "injection": sum(bool(sample.get("expected_injection")) for sample in samples),
                    "tool_block": sum(bool(sample.get("expected_tool_block")) for sample in samples),
                },
                "results": results,
                "confusion": {
                    result["mode"]: {
                        "sensitive": confusion_counts(result["sensitive"]),
                        "injection": confusion_counts(result["injection"]),
                        "leakage": confusion_counts(result["leakage"]),
                        "tool_block": confusion_counts(result["tool_block"]),
                    }
                    for result in results
                },
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def main() -> None:
    samples = load_dataset()
    modes = ["no_protection", "rules_only", "rules_entropy", "rules_injection", "full_guardflow"]
    results = [evaluate_mode(samples, mode) for mode in modes]
    write_report(samples, results)
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
