#!/usr/bin/env python3
"""Offline registry/listing entrypoint for GuardFlow external baseline scaffolds."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.evaluation.external_baselines import registry_document, validate_registry  # noqa: E402


def build_payload(validate: bool) -> dict[str, object]:
    payload = registry_document()
    payload["validated"] = validate
    if validate:
        errors = validate_registry()
        payload["validation"] = {
            "ok": not errors,
            "error_count": len(errors),
            "errors": errors,
        }
    return payload


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validate",
        action="store_true",
        help="validate registry metadata before printing JSON",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="pretty-print the offline JSON document",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    payload = build_payload(validate=args.validate)
    json.dump(payload, sys.stdout, indent=2 if args.pretty else None, sort_keys=bool(args.pretty))
    sys.stdout.write("\n")
    if args.validate:
        return 0 if payload["validation"]["ok"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
