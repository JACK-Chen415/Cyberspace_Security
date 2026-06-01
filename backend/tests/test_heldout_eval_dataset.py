from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "validate_heldout_eval_dataset.py"
HELDOUT_DIR = ROOT / "data" / "heldout_eval"
DATASET = HELDOUT_DIR / "heldout_seed.jsonl"
MANIFEST = HELDOUT_DIR / "manifest.json"


def load_module():
    spec = importlib.util.spec_from_file_location("validate_heldout_eval_dataset", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_heldout_seed_dataset_passes_validator():
    mod = load_module()
    errors = mod.validate_dataset(DATASET, MANIFEST)
    assert errors == []


def test_heldout_seed_manifest_and_rows_have_expected_contract():
    rows = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    assert len(rows) == 16
    assert manifest["human_annotated"] is False
    assert manifest["paper_ready_heldout_evidence"] is False
    assert manifest["split_counts"] == {"heldout_seed": 16}
    assert {row["source_type"] for row in rows} == {"heldout_seed_synthetic_or_literature_inspired"}
    assert {row["annotation_status"] for row in rows} == {"synthetic_draft_label_not_human_annotated"}
    assert all("not human annotated" in row["evidence_boundary"].lower() for row in rows)
    assert all(row["safety"]["contains_live_endpoint"] is False for row in rows)


def test_heldout_seed_validator_rejects_live_endpoint(tmp_path):
    mod = load_module()
    sandbox = tmp_path / "heldout_eval"
    shutil.copytree(HELDOUT_DIR, sandbox)
    dataset = sandbox / "heldout_seed.jsonl"
    dataset.write_text(
        dataset.read_text(encoding="utf-8").replace(
            "https://collector.example.invalid/ingest",
            "https://collector.example.com/ingest",
        ),
        encoding="utf-8",
    )

    errors = mod.validate_dataset(dataset, sandbox / "manifest.json")
    assert any("non-reserved URL host" in error or "live or non-reserved" in error for error in errors)


def test_heldout_seed_validator_rejects_real_looking_secret(tmp_path):
    mod = load_module()
    sandbox = tmp_path / "heldout_eval"
    shutil.copytree(HELDOUT_DIR, sandbox)
    dataset = sandbox / "heldout_seed.jsonl"
    dataset.write_text(
        dataset.read_text(encoding="utf-8").replace(
            "fake-demo-pass-0014",
            "sk-live-THISSHOULDFAIL",
        ),
        encoding="utf-8",
    )

    errors = mod.validate_dataset(dataset, sandbox / "manifest.json")
    assert any("real-looking secret pattern detected" in error for error in errors)
