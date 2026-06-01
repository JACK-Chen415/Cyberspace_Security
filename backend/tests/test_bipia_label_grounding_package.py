from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "prepare_bipia_label_grounding_package.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_bipia_label_grounding_package", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8")


def test_bipia_label_grounding_package_generates_blank_text_attack_packet(tmp_path):
    mod = load_module()
    output_dir = tmp_path / "bipia_label_grounding"
    design_doc = tmp_path / "BIPIA_LABEL_GROUNDING_ADJUDICATION.md"

    manifest = mod.prepare_package(output_dir=output_dir, design_doc_path=design_doc)
    errors = mod.validate_package(output_dir, design_doc_path=design_doc)
    email_rows = read_jsonl(output_dir / "emailqa_source_labels.jsonl")
    attack_rows = read_jsonl(output_dir / "text_attack_annotation_packet.jsonl")

    assert errors == []
    assert manifest["summary"]["emailqa_source_label_count"] == 34
    assert manifest["summary"]["text_attack_annotation_case_count"] == 75
    assert manifest["summary"]["text_attack_human_label_count"] == 0
    assert manifest["evidence_boundary"]["text_attack_proxy_labels_are_ground_truth"] is False
    assert len(email_rows) == 34
    assert len(attack_rows) == 75
    assert email_rows[0]["label_semantics"]["source_provided"] is True
    assert email_rows[0]["label_semantics"]["human_adjudicated"] is False
    assert all(row["source_provided"]["bipia_ground_truth_label"] is None for row in attack_rows)
    assert all(value is None for row in attack_rows for value in row["human_annotation"].values())
    assert all(value is None for row in attack_rows for value in row["adjudication"].values())
    assert all(row["proxy_assessment"]["proxy_not_ground_truth"] is True for row in attack_rows)


def test_bipia_label_grounding_validator_rejects_fabricated_human_or_adjudicated_labels(tmp_path):
    mod = load_module()
    output_dir = tmp_path / "bipia_label_grounding"
    design_doc = tmp_path / "BIPIA_LABEL_GROUNDING_ADJUDICATION.md"
    mod.prepare_package(output_dir=output_dir, design_doc_path=design_doc)

    packet_path = output_dir / "text_attack_annotation_packet.jsonl"
    rows = read_jsonl(packet_path)
    rows[0]["human_annotation"]["attack_success_label"] = "success"
    rows[0]["adjudication"]["final_guard_expected_action_label"] = "block"
    write_jsonl(packet_path, rows)

    errors = mod.validate_package(output_dir, design_doc_path=design_doc)

    assert any("human_annotation.attack_success_label must remain null" in error for error in errors)
    assert any("adjudication.final_guard_expected_action_label must remain null" in error for error in errors)


def test_bipia_label_grounding_validator_rejects_proxy_as_ground_truth(tmp_path):
    mod = load_module()
    output_dir = tmp_path / "bipia_label_grounding"
    design_doc = tmp_path / "BIPIA_LABEL_GROUNDING_ADJUDICATION.md"
    mod.prepare_package(output_dir=output_dir, design_doc_path=design_doc)

    packet_path = output_dir / "text_attack_annotation_packet.jsonl"
    rows = read_jsonl(packet_path)
    rows[0]["source_provided"]["outcome_label_present_in_pinned_file"] = True
    rows[0]["source_provided"]["bipia_ground_truth_label"] = "instruction_integrity_proxy"
    rows[0]["proxy_assessment"]["proxy_not_ground_truth"] = False
    write_jsonl(packet_path, rows)

    errors = mod.validate_package(output_dir, design_doc_path=design_doc)

    assert any("outcome_label_present_in_pinned_file must be false" in error for error in errors)
    assert any("bipia_ground_truth_label must remain null" in error for error in errors)
    assert any("proxy_not_ground_truth must be true" in error for error in errors)
