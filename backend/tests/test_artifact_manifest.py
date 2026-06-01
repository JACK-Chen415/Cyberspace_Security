from __future__ import annotations

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_artifact_manifest.py"


def load_module():
    spec = importlib.util.spec_from_file_location("guardflow_check_artifact_manifest", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def write_manifest(root: Path, payload: dict) -> Path:
    path = root / "artifact_manifest.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def minimal_manifest(path: str = "present.txt") -> dict:
    return {
        "schema": "guardflow.artifact_manifest.v1",
        "guide": "guide.md",
        "evidence_boundary": "Synthetic/prototype-only test fixture.",
        "categories": [
            {
                "name": "test",
                "description": "test category",
                "artifacts": [
                    {
                        "path": path,
                        "kind": "file",
                        "required": True,
                        "availability": "committed",
                        "description": "required fixture",
                    }
                ],
            }
        ],
    }


def test_real_artifact_manifest_passes():
    mod = load_module()

    assert mod.check_manifest(ROOT / "configs" / "evaluation" / "artifact_manifest.json", ROOT) == []


def test_artifact_manifest_checker_catches_missing_required_file(tmp_path):
    mod = load_module()
    (tmp_path / "guide.md").write_text("Synthetic/prototype-only guide.\n", encoding="utf-8")
    manifest_path = write_manifest(tmp_path, minimal_manifest("missing.txt"))

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert "required file is missing: missing.txt" in errors


def test_artifact_manifest_checker_catches_secret_shaped_string(tmp_path):
    mod = load_module()
    (tmp_path / "present.txt").write_text("ok\n", encoding="utf-8")
    secret_value = "sk-" + "live" + "Reviewer" + "Secret" + "Token0000000000"
    (tmp_path / "guide.md").write_text(
        "Do not commit this value: " + secret_value + "\n",
        encoding="utf-8",
    )
    manifest_path = write_manifest(tmp_path, minimal_manifest())

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert any("secret-shaped string: OpenAI-style key" in error for error in errors)


def test_artifact_manifest_checker_catches_local_home_path(tmp_path):
    mod = load_module()
    (tmp_path / "present.txt").write_text("ok\n", encoding="utf-8")
    home_path = "".join(["/", "home", "/", "alice", "/", "project", "/", "secrets"])
    (tmp_path / "guide.md").write_text(f"Do not write {home_path} into reports.\n", encoding="utf-8")
    manifest_path = write_manifest(tmp_path, minimal_manifest())

    errors = mod.check_manifest(manifest_path, tmp_path)

    assert any("forbidden local Unix home path" in error for error in errors)
