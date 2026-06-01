#!/usr/bin/env python3
"""Bootstrap CIs for GuardFlow internal synthetic benchmark metrics.

This scaffold intentionally limits itself to the current internal synthetic
benchmark. It regenerates per-case records in memory with the existing
evaluation runner, disables HTTP regardless of environment, and writes bounded
JSON/Markdown artifacts for reviewer inspection.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RUN_EVALUATION = ROOT / "scripts" / "run_evaluation.py"
DEFAULT_OUTPUT_DIR = ROOT / "reports" / "statistical_uncertainty"
DEFAULT_JSON = "internal_synthetic_bootstrap_ci.json"
DEFAULT_MARKDOWN = "internal_synthetic_bootstrap_ci.md"
DATASET_ID = "D0_SYNTHETIC_CORE"
DEFAULT_ITERATIONS = 1000
DEFAULT_SEED = 1337
CONFIDENCE_LEVEL = 0.95
GENERATED_AT = "2026-06-01T00:00:00Z"
PRIMARY_MODE = "full_guardflow"
METRIC_FAMILIES = ("sensitive", "injection", "risk")
METRICS = ("precision", "recall", "f1")
EVIDENCE_BOUNDARY = (
    "These confidence intervals quantify bootstrap sampling uncertainty on the current "
    "internal synthetic benchmark only. They do not address dataset construction bias, "
    "synthetic circularity, missing human annotation, missing external baselines, or "
    "external validity."
)


def repo_rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def load_evaluation_module() -> Any:
    os.environ.pop("GUARDFLOW_EVAL_ALLOW_HTTP", None)
    spec = importlib.util.spec_from_file_location("guardflow_run_evaluation_for_bootstrap", RUN_EVALUATION)
    module = importlib.util.module_from_spec(spec)
    if spec.loader is None:
        raise RuntimeError(f"cannot load {repo_rel(RUN_EVALUATION)}")
    spec.loader.exec_module(module)
    module.HTTP_BACKEND_ENABLED = False
    module.API_TOKEN = ""
    return module


def binary_metrics(records: list[tuple[bool, bool]]) -> dict[str, float | int]:
    tp = sum(1 for expected, actual in records if expected and actual)
    fp = sum(1 for expected, actual in records if not expected and actual)
    fn = sum(1 for expected, actual in records if expected and not actual)
    tn = sum(1 for expected, actual in records if not expected and not actual)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
    }


def summarize_family(cases: list[dict[str, Any]], family: str) -> dict[str, float | int]:
    return binary_metrics(
        [(bool(case["expected_flags"][family]), bool(case["predicted_flags"][family])) for case in cases]
    )


def percentile_from_sorted(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    index = int((pct / 100.0) * (len(values) - 1))
    return values[index]


def ci_object(point: float, bootstrap_values: list[float]) -> dict[str, float]:
    ordered = sorted(bootstrap_values)
    lower_pct = (1.0 - CONFIDENCE_LEVEL) / 2.0 * 100.0
    upper_pct = (1.0 + CONFIDENCE_LEVEL) / 2.0 * 100.0
    return {
        "point": point,
        "lower": percentile_from_sorted(ordered, lower_pct),
        "upper": percentile_from_sorted(ordered, upper_pct),
    }


def bootstrap_metric_cis(cases: list[dict[str, Any]], *, iterations: int, seed: int) -> dict[str, Any]:
    if iterations < 1:
        raise ValueError("iterations must be >= 1")
    if not cases:
        raise ValueError("cannot bootstrap an empty case set")

    rng = random.Random(seed)
    n = len(cases)
    originals = {family: summarize_family(cases, family) for family in METRIC_FAMILIES}
    sampled: dict[str, dict[str, list[float]]] = {
        family: {metric: [] for metric in METRICS} for family in METRIC_FAMILIES
    }

    for _ in range(iterations):
        sample = [cases[rng.randrange(n)] for _ in range(n)]
        for family in METRIC_FAMILIES:
            metrics = summarize_family(sample, family)
            for metric in METRICS:
                sampled[family][metric].append(float(metrics[metric]))

    result: dict[str, Any] = {}
    for family in METRIC_FAMILIES:
        result[family] = {
            metric: ci_object(float(originals[family][metric]), sampled[family][metric]) for metric in METRICS
        }
        result[family]["confusion"] = {key: int(originals[family][key]) for key in ("tp", "fp", "tn", "fn")}
    return result


def build_artifact(*, iterations: int, seed: int) -> dict[str, Any]:
    evaluation = load_evaluation_module()
    samples = evaluation.load_dataset()
    result = evaluation.evaluate_mode(samples, PRIMARY_MODE, bootstrap_iters=1, bootstrap_seed=seed)
    cases = result["cases"]
    metrics = bootstrap_metric_cis(cases, iterations=iterations, seed=seed)

    input_refs = [
        repo_rel(evaluation.DATASET),
        repo_rel(RUN_EVALUATION),
        repo_rel(ROOT / "reports" / "evaluation_summary.json"),
    ]
    return {
        "schema": "guardflow.internal_bootstrap_ci.v1",
        "dataset_id": DATASET_ID,
        "generated_at": GENERATED_AT,
        "generated_at_note": "Fixed timestamp for deterministic artifact regeneration; not a wall-clock run claim.",
        "synthetic_internal_only": True,
        "external_validity": False,
        "no_external_baseline": True,
        "no_human_annotation": True,
        "paper_ready_external_validity": False,
        "mode": PRIMARY_MODE,
        "sample_count": len(samples),
        "case_count": len(cases),
        "bootstrap_seed": seed,
        "bootstrap_iterations": iterations,
        "confidence_level": CONFIDENCE_LEVEL,
        "input_refs": input_refs,
        "prediction_source": (
            "Per-case predictions are regenerated in memory from the current evaluator because "
            "reports/evaluation_summary.json stores compact metrics and error cases rather than "
            "the full per-case prediction table."
        ),
        "http_backend_enabled": False,
        "real_network_calls": False,
        "real_llm_calls": False,
        "metrics": metrics,
        "evidence_boundary": EVIDENCE_BOUNDARY,
        "methodological_limits": [
            "Internal synthetic/prototype benchmark only.",
            "No independent human annotation or adjudication.",
            "No real external baseline execution.",
            "No claim that bootstrap intervals correct dataset construction bias or circularity.",
            "No production, deployment, or external-validity claim.",
        ],
    }


def fmt_pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def fmt_ci(ci: dict[str, float]) -> str:
    return f"{fmt_pct(ci['point'])} [{fmt_pct(ci['lower'])}, {fmt_pct(ci['upper'])}]"


def render_markdown(artifact: dict[str, Any]) -> str:
    lines = [
        "# GuardFlow Internal Synthetic Bootstrap Confidence Intervals",
        "",
        artifact["evidence_boundary"],
        "",
        "## Metadata",
        "",
        f"- Dataset ID: `{artifact['dataset_id']}`",
        f"- Mode: `{artifact['mode']}`",
        f"- Samples: {artifact['sample_count']}",
        f"- Bootstrap iterations: {artifact['bootstrap_iterations']}",
        f"- Bootstrap seed: {artifact['bootstrap_seed']}",
        "- Synthetic/internal only: `true`",
        "- External validity: `false`",
        "- External baseline evidence: `false`",
        "- Human annotation evidence: `false`",
        "",
        "## Primary Metrics",
        "",
        "| Metric family | Precision | Recall | F1 | Confusion (TP/FP/TN/FN) |",
        "|---|---:|---:|---:|---:|",
    ]
    for family in METRIC_FAMILIES:
        block = artifact["metrics"][family]
        confusion = block["confusion"]
        lines.append(
            "| {family} | {precision} | {recall} | {f1} | {tp}/{fp}/{tn}/{fn} |".format(
                family=family,
                precision=fmt_ci(block["precision"]),
                recall=fmt_ci(block["recall"]),
                f1=fmt_ci(block["f1"]),
                tp=confusion["tp"],
                fp=confusion["fp"],
                tn=confusion["tn"],
                fn=confusion["fn"],
            )
        )

    lines += [
        "",
        "## Inputs",
        "",
    ]
    lines.extend(f"- `{path}`" for path in artifact["input_refs"])
    lines += [
        "",
        "## Limitations",
        "",
    ]
    lines.extend(f"- {item}" for item in artifact["methodological_limits"])
    lines += [
        "",
        "The intervals above quantify sampling uncertainty on the current internal synthetic benchmark only. They do not address dataset construction bias/circularity or external validity.",
    ]
    return "\n".join(lines) + "\n"


def write_artifacts(artifact: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / DEFAULT_JSON
    markdown_path = output_dir / DEFAULT_MARKDOWN
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    markdown_path.write_text(render_markdown(artifact), encoding="utf-8")
    return json_path, markdown_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    artifact = build_artifact(iterations=args.iterations, seed=args.seed)
    json_path, markdown_path = write_artifacts(artifact, args.output_dir)
    print(f"Wrote {repo_rel(json_path)}")
    print(f"Wrote {repo_rel(markdown_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
