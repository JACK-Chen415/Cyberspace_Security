from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "run_threshold_sensitivity_policy_sweep.py"
CONFIG = ROOT / "configs" / "evaluation" / "threshold_sensitivity_policy_triplets.json"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_threshold_sensitivity_policy_sweep", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_policy_triplet_sweep_requires_exact_dataset_hash(tmp_path):
    mod = load_module()
    payload = mod.build_payload(CONFIG)
    assert payload["validation"]["ok"] is True
    assert payload["dataset"]["fixed_hash_gate_satisfied"] is True

    altered = json.loads(CONFIG.read_text(encoding="utf-8"))
    altered["inputs"]["fixed_dataset_sha256"] = "deadbeef"
    tmp_config = tmp_path / "threshold_sensitivity_policy_triplets_bad_hash.json"
    tmp_config.write_text(json.dumps(altered, indent=2) + "\n", encoding="utf-8")
    try:
        bad_payload = mod.build_payload(tmp_config)
        assert bad_payload["validation"]["ok"] is False
        assert any("dataset SHA-256" in err for err in bad_payload["validation"]["errors"])
    finally:
        tmp_config.unlink(missing_ok=True)


def test_policy_triplet_sweep_injects_policy_profile_without_runtime_default_mutation():
    mod = load_module()
    before = mod.parse_policy_constants(ROOT / "backend" / "app" / "services" / "policy.py")
    payload = mod.build_payload(CONFIG)
    after = mod.parse_policy_constants(ROOT / "backend" / "app" / "services" / "policy.py")

    assert payload["isolated_injection"]["isolated_policy_profile_supported"] is True
    assert payload["runtime_defaults_unchanged"] is True
    assert before == after
    assert payload["policy_defaults_before"]["action_thresholds"] == {"confirm": 25, "mask": 55, "block": 80}


def test_policy_triplet_sweep_is_offline_only_and_keeps_boundary():
    mod = load_module()
    payload = mod.build_payload(CONFIG)

    assert payload["synthetic_prototype_only"] is True
    assert payload["offline_only"] is True
    assert payload["external_services_called"] is False
    assert payload["real_llm_calls"] is False
    assert payload["network_access"] is False
    assert "bounded sweep varies only policy action threshold triplets" in payload["claim_boundary"]


def test_policy_triplet_sweep_output_shape_is_deterministic():
    mod = load_module()
    payload1 = mod.build_payload(CONFIG)
    payload2 = mod.build_payload(CONFIG)

    assert payload1 == payload2
    assert len(payload1["results"]) == 4
    assert sum(1 for item in payload1["results"] if item["is_current_default"]) == 1
    assert payload1["results"][1]["is_current_default"] is True
    assert payload1["evidence_class"] == "synthetic-threshold-sensitivity-policy-triplet-sweep-prototype"
