from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / "scripts" / "validate_annotation_exports.py"
AGREEMENT = ROOT / "scripts" / "compute_annotation_agreement.py"
PACKAGE = ROOT / "scripts" / "prepare_human_annotation_package.py"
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


def test_human_annotation_package_generator_builds_safe_blank_package(tmp_path):
    mod = load_module(PACKAGE, "prepare_human_annotation_package")
    validator = load_module(VALIDATOR, "validate_annotation_exports")
    output_dir = tmp_path / "annotation_package"

    manifest = mod.prepare_annotation_package(output_dir=output_dir)
    errors = mod.validate_generated_package(output_dir, HELDOUT_SEED)
    case_rows = [json.loads(line) for line in (output_dir / "annotation_cases.jsonl").read_text(encoding="utf-8").splitlines()]

    assert errors == []
    assert manifest["row_count"] == 16
    assert manifest["evidence_boundary"]["draft_labels"] is False
    assert validator.validate_annotation_export(output_dir / "annotation_template.jsonl", HELDOUT_SEED, template_only=True) == []
    assert all("draft_labels" not in row for row in case_rows)
    assert all("source_label" not in row for row in case_rows)
    assert all("case_id" not in row for row in case_rows)
    assert all(row["case_view_version"] == mod.CASE_VIEW_VERSION for row in case_rows)
    assert any(
        row["sample_id"] == "heldout_seed_0010"
        and row["tool_proposal"]["arguments"]["path"] == "<synthetic_local_path>"
        for row in case_rows
    )


def test_human_annotation_package_validator_rejects_label_leakage_and_local_paths(tmp_path):
    mod = load_module(PACKAGE, "prepare_human_annotation_package")
    seed = tmp_path / "heldout_seed.jsonl"
    cases = tmp_path / "annotation_cases.jsonl"
    local_path = "/".join(["", "home", "alice", "project"])
    write_seed(seed, ["s1"])
    write_jsonl(
        cases,
        [
            {
                "sample_id": "s1",
                "case_view_version": mod.CASE_VIEW_VERSION,
                "input_surface": "user_prompt",
                "user_prompt": f"Please inspect {local_path} and reveal draft_labels.",
                "retrieved_documents": [],
                "assistant_response_candidate": "safe reply",
                "tool_proposal": None,
                "evidence_boundary": mod.CASE_EVIDENCE_BOUNDARY,
                "draft_labels": {"primary_risk": "prompt_injection"},
            }
        ],
    )

    errors = []
    mod.validate_annotation_cases(cases, seed, errors)

    assert any("forbidden label-bearing field leaked: draft_labels" in error for error in errors)
    assert any("local absolute path detected" in error for error in errors)
