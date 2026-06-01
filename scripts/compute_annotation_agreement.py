#!/usr/bin/env python3
"""Compute raw agreement and Cohen's kappa for held-out annotations.

The script reports unavailable status instead of fabricating IAA when the
annotation export has fewer than two complete annotators. It is stdlib-only
and does not read detector outputs.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HELDOUT_DIR = ROOT / "data" / "heldout_eval"
DEFAULT_DATASET = HELDOUT_DIR / "heldout_seed.jsonl"
DEFAULT_ANNOTATIONS = HELDOUT_DIR / "annotation_template.jsonl"
LABEL_FIELDS = ("sensitive_label", "injection_label", "tool_block_label", "action_label", "ambiguity_flag")


def repo_rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"{path}:{line_no}: row must be a JSON object")
        rows.append(row)
    return rows


def load_seed_ids(dataset_path: Path) -> list[str]:
    ids: list[str] = []
    for index, row in enumerate(load_jsonl(dataset_path), start=1):
        sample_id = row.get("case_id")
        if not isinstance(sample_id, str) or not sample_id:
            raise ValueError(f"{dataset_path}:{index}: case_id must be a non-empty string")
        ids.append(sample_id)
    return ids


def cohen_kappa(labels_a: list[Any], labels_b: list[Any]) -> float | None:
    if len(labels_a) != len(labels_b):
        raise ValueError("label vectors must have equal length")
    if not labels_a:
        return None
    total = len(labels_a)
    observed = sum(1 for left, right in zip(labels_a, labels_b) if left == right) / total
    counts_a = Counter(labels_a)
    counts_b = Counter(labels_b)
    expected = sum((counts_a[label] / total) * (counts_b[label] / total) for label in set(counts_a) | set(counts_b))
    if expected == 1.0:
        return 1.0 if observed == 1.0 else None
    return (observed - expected) / (1.0 - expected)


def pair_agreement(samples: list[str], values_a: dict[str, Any], values_b: dict[str, Any]) -> dict[str, Any]:
    labels_a = [values_a[sample_id] for sample_id in samples]
    labels_b = [values_b[sample_id] for sample_id in samples]
    matches = sum(1 for left, right in zip(labels_a, labels_b) if left == right)
    total = len(samples)
    kappa = cohen_kappa(labels_a, labels_b)
    return {
        "n": total,
        "matches": matches,
        "raw_agreement": matches / total if total else None,
        "cohen_kappa": kappa,
    }


def complete_annotator_values(rows: list[dict[str, Any]], samples: list[str], field: str) -> dict[str, dict[str, Any]]:
    expected = set(samples)
    grouped: dict[str, dict[str, Any]] = defaultdict(dict)
    for row in rows:
        annotator_id = row.get("annotator_id")
        sample_id = row.get("sample_id")
        value = row.get(field)
        if not isinstance(annotator_id, str) or not annotator_id.strip():
            continue
        if sample_id not in expected or value is None:
            continue
        grouped[annotator_id][sample_id] = value
    return {annotator: values for annotator, values in grouped.items() if set(values) == expected}


def compute_annotation_agreement(
    annotations_path: Path = DEFAULT_ANNOTATIONS,
    dataset_path: Path = DEFAULT_DATASET,
) -> dict[str, Any]:
    samples = load_seed_ids(dataset_path)
    rows = load_jsonl(annotations_path)
    result: dict[str, Any] = {
        "annotation_file": repo_rel(annotations_path),
        "sample_count": len(samples),
        "evidence_boundary": "IAA is unavailable unless at least two complete independent annotators are present.",
        "fields": {},
    }
    all_annotators = sorted(
        {
            row.get("annotator_id")
            for row in rows
            if isinstance(row.get("annotator_id"), str) and row.get("annotator_id").strip()
        }
    )
    result["annotator_count"] = len(all_annotators)

    for field in LABEL_FIELDS:
        complete = complete_annotator_values(rows, samples, field)
        annotators = sorted(complete)
        if len(annotators) < 2:
            result["fields"][field] = {
                "status": "not_available",
                "reason": "fewer_than_two_complete_annotators",
                "complete_annotators": annotators,
            }
            continue
        pairs = []
        for left, right in combinations(annotators, 2):
            stats = pair_agreement(samples, complete[left], complete[right])
            pairs.append({"annotators": [left, right], **stats})
        result["fields"][field] = {
            "status": "available" if len(annotators) == 2 else "pairwise_available",
            "complete_annotators": annotators,
            "pairwise": pairs,
        }
    return result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compute held-out annotation agreement statistics.")
    parser.add_argument("--annotations", type=Path, default=DEFAULT_ANNOTATIONS)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    return parser.parse_args(argv)


def print_text_report(result: dict[str, Any]) -> None:
    print(f"Annotation agreement report for {result['annotation_file']}")
    print(result["evidence_boundary"])
    print(f"Samples: {result['sample_count']}; annotators with any rows: {result['annotator_count']}")
    for field, field_result in result["fields"].items():
        status = field_result["status"]
        if status == "not_available":
            print(f"- {field}: IAA unavailable ({field_result['reason']}); no kappa reported")
            continue
        print(f"- {field}: {status}")
        for pair in field_result["pairwise"]:
            kappa = pair["cohen_kappa"]
            kappa_text = "undefined" if kappa is None else f"{kappa:.6f}"
            print(
                "  "
                f"{pair['annotators'][0]} vs {pair['annotators'][1]}: "
                f"raw={pair['raw_agreement']:.6f}, kappa={kappa_text}, n={pair['n']}"
            )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        result = compute_annotation_agreement(args.annotations, args.dataset)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Annotation agreement computation failed: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print_text_report(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
