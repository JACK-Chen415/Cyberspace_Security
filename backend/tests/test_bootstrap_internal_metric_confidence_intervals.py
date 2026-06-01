from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "bootstrap_internal_metric_confidence_intervals.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_internal_bootstrap_ci", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_case(expected: dict[str, bool], predicted: dict[str, bool]) -> dict:
    return {
        "expected_flags": expected,
        "predicted_flags": predicted,
    }


def test_binary_metric_counts_and_values():
    mod = load_module()

    metrics = mod.binary_metrics([(True, True), (False, True), (True, False), (False, False)])

    assert metrics["tp"] == 1
    assert metrics["fp"] == 1
    assert metrics["fn"] == 1
    assert metrics["tn"] == 1
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == 0.5
    assert metrics["f1"] == 0.5


def test_bootstrap_is_deterministic_for_same_seed():
    mod = load_module()
    cases = [
        make_case({"sensitive": True, "injection": False, "risk": True}, {"sensitive": True, "injection": False, "risk": True}),
        make_case({"sensitive": True, "injection": True, "risk": True}, {"sensitive": False, "injection": True, "risk": True}),
        make_case({"sensitive": False, "injection": True, "risk": True}, {"sensitive": False, "injection": False, "risk": False}),
        make_case({"sensitive": False, "injection": False, "risk": False}, {"sensitive": True, "injection": False, "risk": True}),
    ]

    first = mod.bootstrap_metric_cis(cases, iterations=50, seed=7)
    second = mod.bootstrap_metric_cis(cases, iterations=50, seed=7)

    assert first == second
    assert first["sensitive"]["confusion"] == {"tp": 1, "fp": 1, "tn": 1, "fn": 1}
    assert set(first) == {"sensitive", "injection", "risk"}


def test_markdown_keeps_evidence_boundaries():
    mod = load_module()
    artifact = {
        "evidence_boundary": mod.EVIDENCE_BOUNDARY,
        "dataset_id": mod.DATASET_ID,
        "mode": mod.PRIMARY_MODE,
        "sample_count": 4,
        "bootstrap_iterations": 10,
        "bootstrap_seed": 1,
        "metrics": {
            family: {
                "precision": {"point": 1.0, "lower": 1.0, "upper": 1.0},
                "recall": {"point": 1.0, "lower": 1.0, "upper": 1.0},
                "f1": {"point": 1.0, "lower": 1.0, "upper": 1.0},
                "confusion": {"tp": 1, "fp": 0, "tn": 3, "fn": 0},
            }
            for family in mod.METRIC_FAMILIES
        },
        "input_refs": ["data/samples/eval_dataset.jsonl", "scripts/run_evaluation.py"],
        "methodological_limits": ["Internal synthetic/prototype benchmark only."],
    }

    markdown = mod.render_markdown(artifact)

    assert "External validity: `false`" in markdown
    assert "Human annotation evidence: `false`" in markdown
    assert "do not address dataset construction bias/circularity or external validity" in markdown
