from __future__ import annotations

import argparse
import shutil
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "deliverables" / "assets"
CANONICAL = ASSET_DIR / "guardflow_gateway_hero.png"
MODEL_COPY = ASSET_DIR / "guardflow_gateway_hero_ai.png"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Install a true model-generated GuardFlow hero image as the canonical "
            "asset used by the poster, report, and PPT generators."
        )
    )
    parser.add_argument("image", type=Path, help="Path to the AI-generated PNG/JPG/WebP image")
    parser.add_argument("--no-backup", action="store_true", help="Do not keep a timestamped backup of the current canonical image")
    args = parser.parse_args()

    source = args.image.expanduser().resolve()
    if not source.exists() or not source.is_file():
        raise SystemExit(f"Image file not found: {source}")
    if source.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise SystemExit("Expected a PNG, JPG, JPEG, or WebP image.")

    ASSET_DIR.mkdir(parents=True, exist_ok=True)

    if CANONICAL.exists() and not args.no_backup:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = ASSET_DIR / f"guardflow_gateway_hero_local_backup_{stamp}{CANONICAL.suffix}"
        shutil.copy2(CANONICAL, backup)
        print(f"Backed up current hero: {backup}")

    shutil.copy2(source, MODEL_COPY)
    shutil.copy2(source, CANONICAL)
    print(f"Installed AI hero as: {CANONICAL}")
    print(f"Preserved AI hero copy: {MODEL_COPY}")
    print("Next: regenerate poster/report/PPT and package deliverables.")


if __name__ == "__main__":
    main()
