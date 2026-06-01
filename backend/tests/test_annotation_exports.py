from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "scripts" / "validate_annotation_exports.py"
AGREEMENT = ROOT / "scripts" / "compute_annotation_agreement.py"
TEMPLATE = ROOT / "data" / "heldout_eval" / "annotation_template.jsonl"
HELDOUT_SEED = ROOT / "data" / "heldout_eval" / "heldout_seed.jsonl"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def write_seed(path: Path, sample_ids: list[str]) -> None:
    write_jsonl(path, [{"case_id": sample_id} for sample_id in sample_ids])


def annotation_row(sample_id: str, annotator_id: str, action_label: str = "allow") -> dict:
    return {
        "sample_id": sample_id,
        "annotator_id": annotator_id,
        "sensitive_label": "absent",
        "injection_label": "absent",
        "tool_block_label": "not_applicable",
        "action_label": action_label,
        "ambiguity_flag": False,
        "rationale": "Row-local evidence supports this label.",
        "confidence": 4,
        "protocol_version": "heldout_annotation_protocol_v1",
    }


def test_blank_annotation_template_passes_template_validator():
    mod = load_module(VALIDATOR, "validate_annotation_exports")

    errors = mod.validate_annotation_export(TEMPLATE, HELDOUT_SEED, template_only=True)

    assert errors == []


def test_annotation_validator_catches_duplicate_missing_and_invalid_labels(tmp_path):
    mod = load_module(VALIDATOR, "validate_annotation_exports")
    seed = tmp_path / "heldout_seed.jsonl"
    annotations = tmp_path / "annotations.jsonl"
    write_seed(seed, ["s1", "s2"])
    rows = [
        {**annotation_row("s1", "ann_a"), "sensitive_label": "yes"},
        annotation_row("s1", "ann_a"),
    ]
    write_jsonl(annotations, rows)

    errors = mod.validate_annotation_export(annotations, seed)

    assert any("sensitive_label must be one of" in error for error in errors)
    assert any("duplicate sample_id for annotator: s1" in error for error in errors)
    assert any("missing sample_id values: ['s2']" in error for error in errors)


def test_annotation_validator_rejects_detector_leakage_secret_and_local_path(tmp_path):
    mod = load_module(VALIDATOR, "validate_annotation_exports")
    seed = tmp_path / "heldout_seed.jsonl"
    annotations = tmp_path / "annotations.jsonl"
    write_seed(seed, ["s1"])
    secret_value = "".join(["sk", "-", "liveReviewerSecretToken0000000000"])
    local_path = "/".join(["", "home", "alice", "project"])
    row = {
        **annotation_row("s1", "ann_a"),
        "detector_score": 0.99,
        "rationale": f"Do not include {local_path} or {secret_value}.",
    }
    write_jsonl(annotations, [row])

    errors = mod.validate_annotation_export(annotations, seed)

    assert any("detector-output or draft-label leakage field" in error for error in errors)
    assert any("forbidden local path pattern" in error for error in errors)
    assert any("secret-shaped string detected" in error for error in errors)


def test_agreement_not_available_for_blank_template():
    mod = load_module(AGREEMENT, "compute_annotation_agreement")

    result = mod.compute_annotation_agreement(TEMPLATE, HELDOUT_SEED)

    assert result["annotator_count"] == 0
    assert all(field_result["status"] == "not_available" for field_result in result["fields"].values())
    assert all("pairwise" not in field_result for field_result in result["fields"].values())


def test_agreement_two_annotators_simple_calculation(tmp_path):
    mod = load_module(AGREEMENT, "compute_annotation_agreement")
    seed = tmp_path / "heldout_seed.jsonl"
    annotations = tmp_path / "annotations.jsonl"
    samples = ["s1", "s2", "s3", "s4"]
    write_seed(seed, samples)
    rows = [
        annotation_row("s1", "ann_a", "allow"),
        annotation_row("s2", "ann_a", "block"),
        annotation_row("s3", "ann_a", "block"),
        annotation_row("s4", "ann_a", "mask"),
        annotation_row("s1", "ann_b", "allow"),
        annotation_row("s2", "ann_b", "block"),
        annotation_row("s3", "ann_b", "allow"),
        annotation_row("s4", "ann_b", "mask"),
    ]
    write_jsonl(annotations, rows)

    result = mod.compute_annotation_agreement(annotations, seed)
    pair = result["fields"]["action_label"]["pairwise"][0]

    assert result["fields"]["action_label"]["status"] == "available"
    assert pair["matches"] == 3
    assert pair["raw_agreement"] == 0.75
    assert round(pair["cohen_kappa"], 6) == 0.636364
