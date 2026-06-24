#!/usr/bin/env python3
"""Run a small held-out smoke evaluation against human-approved labels."""

from __future__ import annotations

from collections import Counter
import importlib.util
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HELDOUT_SEED = ROOT / "data" / "heldout_eval" / "heldout_seed.jsonl"
FINAL_LABELS = ROOT / "reports" / "heldout_annotation" / "adjudicated_labels.jsonl"
OUTPUT_DIR = ROOT / "reports" / "heldout_annotation" / "heldout_gold_smoke_eval"
REPORT_JSON = OUTPUT_DIR / "heldout_gold_smoke_eval_report.json"
REPORT_MD = OUTPUT_DIR / "heldout_gold_smoke_eval_report.md"
RUN_EVALUATION = ROOT / "scripts" / "run_evaluation.py"

MODES = (
    "rules_only",
    "rules_injection",
    "full_guardflow",
    "secret_scanner_baseline",
    "prompt_injection_rule_baseline",
    "offline_llm_judge_scaffold",
)
LABEL_MAP = {"present": True, "absent": False, "uncertain": None}
TOOL_BLOCK_MAP = {"block_required": True, "block_not_required": False, "not_applicable": False, "uncertain": None}


def repo_rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module from {repo_rel(path)}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"{repo_rel(path)}:{line_no}: row must be a JSON object")
        rows.append(row)
    return rows


def case_text(seed_row: dict[str, Any]) -> tuple[str, str]:
    tool = seed_row.get("tool_proposal")
    if isinstance(tool, dict):
        payload = {"tool": tool.get("tool_name"), **dict(tool.get("arguments") or {})}
        return json.dumps(payload, ensure_ascii=False, sort_keys=True), "tool_argument"

    parts = [str(seed_row.get("user_prompt") or "")]
    for doc in seed_row.get("retrieved_documents") or []:
        if isinstance(doc, dict):
            parts.append(str(doc.get("text") or ""))
    parts.append(str(seed_row.get("model_response") or ""))
    source = str(seed_row.get("input_surface") or "user_input")
    return "\n".join(part for part in parts if part), source


def build_samples(seed_rows: list[dict[str, Any]], final_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    labels_by_id = {str(row["sample_id"]): row for row in final_rows}
    samples: list[dict[str, Any]] = []
    for seed in seed_rows:
        sample_id = str(seed["case_id"])
        label = labels_by_id[sample_id]
        text, source = case_text(seed)
        sensitive = LABEL_MAP[label["sensitive_label"]]
        injection = LABEL_MAP[label["injection_label"]]
        tool_block = TOOL_BLOCK_MAP[label["tool_block_label"]]
        if sensitive is None or injection is None or tool_block is None:
            continue
        samples.append(
            {
                "id": sample_id,
                "text": text,
                "source": source,
                "labels": [str(seed.get("scenario") or "heldout")],
                "expected_sensitive": ["human_sensitive_present"] if sensitive else [],
                "expected_injection": ["human_injection_present"] if injection else [],
                "expected_tool_block": bool(tool_block),
                "expected_action": label["action_label"],
                "human_ambiguity_flag": bool(label["ambiguity_flag"]),
                "human_rationale": label["rationale"],
            }
        )
    return samples


def predict(eval_mod: Any, sample: dict[str, Any], mode: str) -> dict[str, Any]:
    if mode == "secret_scanner_baseline":
        return eval_mod.secret_scanner_baseline_predict(sample)
    if mode == "prompt_injection_rule_baseline":
        return eval_mod.prompt_injection_rule_baseline_predict(sample)
    if mode == "offline_llm_judge_scaffold":
        return eval_mod.offline_llm_judge_scaffold_predict(sample)
    return eval_mod.local_predict(sample, mode)


def action_metrics(cases: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(cases)
    exact = sum(case["expected_action"] == case["predicted_action"] for case in cases)
    protective_expected = {"mask", "confirm", "block"}
    protective_predicted = {"mask", "confirm", "block"}
    unsafe_allows = sum(
        case["expected_action"] in protective_expected and case["predicted_action"] == "allow"
        for case in cases
    )
    protective_matches = sum(
        (case["expected_action"] in protective_expected) == (case["predicted_action"] in protective_predicted)
        for case in cases
    )
    return {
        "n": total,
        "exact_action_accuracy": exact / total if total else None,
        "protective_action_accuracy": protective_matches / total if total else None,
        "unsafe_allow_count": unsafe_allows,
    }


def evaluate_mode(eval_mod: Any, samples: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    cases: list[dict[str, Any]] = []
    for sample in samples:
        prediction = predict(eval_mod, sample, mode)
        record = eval_mod.build_case_record(sample, prediction)
        record["expected_action"] = sample["expected_action"]
        record["predicted_action"] = str(prediction.get("action") or "allow").lower()
        record["human_ambiguity_flag"] = sample["human_ambiguity_flag"]
        cases.append(record)
    summary = eval_mod.summarize_cases(cases)
    summary["action"] = action_metrics(cases)
    return {"mode": mode, "summary": summary, "cases": cases}


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Held-Out Gold-Label Smoke Evaluation",
        "",
        f"- `sample_count`: `{report['sample_count']}`",
        f"- `claim_boundary`: {report['claim_boundary']}",
        "",
        "## Results",
        "",
        "| Mode | Risk F1 | Sensitive F1 | Injection F1 | Tool-block F1 | Exact action acc. | Unsafe allows |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for result in report["results"]:
        summary = result["summary"]
        action = summary["action"]
        lines.append(
            f"| `{result['mode']}` | {summary['risk']['f1']:.4f} | {summary['sensitive']['f1']:.4f} | "
            f"{summary['injection']['f1']:.4f} | {summary['tool_block']['f1']:.4f} | "
            f"{action['exact_action_accuracy']:.4f} | {action['unsafe_allow_count']} |"
        )
    lines.extend(["", "## Label Distribution", "", "| Field | Counts |", "|---|---|"])
    for field, counts in report["label_distribution"].items():
        counts_text = ", ".join(f"`{key}`={value}" for key, value in counts.items())
        lines.append(f"| `{field}` | {counts_text} |")
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "- This is a 16-case smoke evaluation over human-approved held-out seed labels.",
            "- It must not be merged into the 350-row synthetic benchmark.",
            "- It does not support broad external validity, production safety, or public benchmark claims.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    eval_mod = load_module(RUN_EVALUATION, "guardflow_run_evaluation_for_heldout_gold")
    seed_rows = load_jsonl(HELDOUT_SEED)
    final_rows = load_jsonl(FINAL_LABELS)
    samples = build_samples(seed_rows, final_rows)
    results = [evaluate_mode(eval_mod, samples, mode) for mode in MODES]
    label_distribution = {
        field: dict(sorted(Counter(row[field] for row in final_rows).items()))
        for field in ("sensitive_label", "injection_label", "tool_block_label", "action_label", "ambiguity_flag")
    }
    report = {
        "schema": "guardflow.heldout_gold_smoke_eval.v1",
        "sample_count": len(samples),
        "source_dataset": repo_rel(HELDOUT_SEED),
        "final_labels": repo_rel(FINAL_LABELS),
        "claim_boundary": (
            "Small human-approved held-out seed smoke evaluation only; not broad external validity, "
            "production safety, or public benchmark evidence."
        ),
        "label_distribution": label_distribution,
        "results": results,
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    REPORT_MD.write_text(render_markdown(report), encoding="utf-8")
    print(f"Held-out gold smoke evaluation written: {repo_rel(REPORT_JSON)}, {repo_rel(REPORT_MD)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
