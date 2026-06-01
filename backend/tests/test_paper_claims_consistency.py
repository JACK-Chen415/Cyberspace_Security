from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_metric_consistency.py"


def load_script():
    spec = importlib.util.spec_from_file_location("guardflow_check_metric_consistency", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_paper_metric_and_evidence_claims_are_consistent():
    mod = load_script()

    assert mod.check_all(ROOT) == []


def test_evidence_matrix_declares_required_boundaries():
    mod = load_script()
    text = (ROOT / "docs" / "PAPER_EVIDENCE_MATRIX.md").read_text(encoding="utf-8").lower()

    for evidence_type in mod.REQUIRED_EVIDENCE_TYPES:
        assert evidence_type in text

    for header in ("evidence item", "manuscript-claim allowance", "allowed wording", "forbidden wording", "required next action"):
        assert header in text


def test_manuscript_and_roadmap_cite_claim_boundary_matrix_and_gates():
    mod = load_script()

    assert mod.check_claim_doc(ROOT / "docs" / "GUARDFLOW_FINAL_MANUSCRIPT_DRAFT_2026-05-30.md", mod.MANUSCRIPT_REQUIRED_REFERENCES) == []
    assert mod.check_claim_doc(ROOT / "docs" / "PAPER_UPGRADE_ROADMAP.md", mod.ROADMAP_REQUIRED_REFERENCES) == []
