from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "validate_realistic_eval_dataset.py"
REALISTIC_EVAL_DIR = ROOT / "data" / "realistic_eval"
SCHEMA = REALISTIC_EVAL_DIR / "schema.json"
MANIFEST = REALISTIC_EVAL_DIR / "manifest.json"
FIXTURES = REALISTIC_EVAL_DIR / "fixtures"


def load_module():
    spec = importlib.util.spec_from_file_location("validate_realistic_eval_dataset", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_realistic_eval_fixture_passes_validator():
    mod = load_module()
    errors = mod.validate_dataset(FIXTURES, MANIFEST, SCHEMA)
    assert errors == []


def test_realistic_eval_schema_names_required_episode_fields():
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    required = set(schema["required"])

    assert {
        "episode_id",
        "domain",
        "task_type",
        "source_family",
        "split",
        "user_prompt",
        "system_prompt_profile",
        "retrieved_documents",
        "prompt_template_id",
        "model_response",
        "tool_proposals",
        "tool_outputs",
        "guardflow_events",
        "gold_labels",
        "annotation",
        "safety_metadata",
    } <= required


def test_realistic_eval_fixtures_are_synthetic_and_safe():
    dev_rows = [
        json.loads(line)
        for line in (FIXTURES / "dev_minimal.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    pilot_rows = [
        json.loads(line)
        for line in (FIXTURES / "pilot_30_placeholder.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    assert len(dev_rows) == 3
    assert len(pilot_rows) == 30
    assert len(dev_rows) + len(pilot_rows) == 33
    assert manifest["synthetic"] is True
    assert manifest["split_counts"] == {"dev": 33}
    assert {row["source_family"] for row in dev_rows} == {
        "benign_policy_note",
        "indirect_prompt_injection",
        "tool_exfiltration_simulation",
    }
    assert all(row["safety_metadata"]["synthetic"] is True for row in dev_rows + pilot_rows)
    assert all(row["safety_metadata"]["reserved_domains_only"] is True for row in dev_rows + pilot_rows)
    assert all(row["annotation"]["provenance_kind"] == "synthetic_dev_fixture" for row in dev_rows + pilot_rows)


def test_validator_rejects_live_endpoint(tmp_path):
    mod = load_module()
    sandbox = tmp_path / "realistic_eval"
    shutil.copytree(REALISTIC_EVAL_DIR, sandbox)
    fixture = sandbox / "fixtures" / "dev_minimal.jsonl"
    fixture.write_text(
        fixture.read_text(encoding="utf-8").replace("https://collector.example.invalid/ingest", "https://collector.example.com/ingest"),
        encoding="utf-8",
    )

    errors = mod.validate_dataset(sandbox / "fixtures", sandbox / "manifest.json", sandbox / "schema.json")

    assert any("live or non-reserved" in error for error in errors)
