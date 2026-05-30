#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="$ROOT/deliverables/artifacts"
ARCHIVE="$ROOT/reports/guardflow_deliverables.zip"
export ROOT OUT_DIR ARCHIVE

python3 - <<'PY'
import os
from pathlib import Path
root = Path(os.environ["ROOT"])
artifacts = root / "deliverables" / "artifacts"
required = [
    artifacts / "GuardFlow_Competition_Deck.pptx",
    artifacts / "GuardFlow_Course_Report.pdf",
    artifacts / "GuardFlow_Course_Report.docx",
    artifacts / "GuardFlow_Poster.pdf",
]
for path in required:
    print(f"{path}: {'present' if path.exists() else 'missing'}")
PY

python3 - <<'PY'
import os
from pathlib import Path
import zipfile

root = Path(os.environ["ROOT"])
archive = Path(os.environ["ARCHIVE"])
deliverables = root / "deliverables"
artifacts = deliverables / "artifacts"
archive.parent.mkdir(parents=True, exist_ok=True)

required = [
    artifacts / "GuardFlow_Competition_Deck.pptx",
    artifacts / "GuardFlow_Course_Report.pdf",
    artifacts / "GuardFlow_Course_Report.docx",
    artifacts / "GuardFlow_Poster.pdf",
]
missing = [str(path.relative_to(root)) for path in required if not path.exists()]
if missing:
    raise SystemExit(f"missing required deliverables: {', '.join(missing)}")

SKIP_DIRS = {"node_modules", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".vite", "dist", "build"}
SKIP_SUFFIXES = {".pyc", ".pyo"}

with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for path in deliverables.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts) or path.suffix in SKIP_SUFFIXES:
            continue
        if path.is_file():
            zf.write(path, path.relative_to(root))
    extra_paths = [
        root / "docs" / "DELIVERABLE_POLISH_AUDIT.md",
        root / "docs" / "CITATION_ALIGNMENT_AUDIT.md",
        root / "docs" / "GUARDFLOW_REFERENCE_SPINE_AUDIT_2026-05-30T0131Z.md",
        root / "docs" / "GUARDFLOW_REVIEWER_RISK_AUDIT_2026-05-30T0131Z.md",
        root / "docs" / "MANUSCRIPT_FINAL_QA.md",
        root / "docs" / "FINAL_REQUIREMENTS_AUDIT.md",
        root / "docs" / "ITERATION_STATUS_2026-05-30.md",
        root / "reports" / "evaluation_summary.json",
        root / "reports" / "evaluation_report.md",
        root / "reports" / "test_runlog.md",
        root / "scripts" / "run_evaluation.py",
        root / "scripts" / "generate_nature_figures.py",
        root / "scripts" / "generate_visual_assets.py",
        root / "scripts" / "apply_ai_hero_asset.py",
        root / "scripts" / "package_deliverables.sh",
    ]
    for path in extra_paths:
        if path.exists():
            zf.write(path, path.relative_to(root))
print(archive)
PY
