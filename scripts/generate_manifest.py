from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from server.app.services.manifest_service import ManifestService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a firmware manifest JSON file.")
    parser.add_argument("version_dir", type=Path, help="Firmware version directory.")
    parser.add_argument("--version", required=True, help="Firmware version.")
    parser.add_argument("--device-type", default="smart-camera-v1", help="Target device type.")
    parser.add_argument("--output", type=Path, help="Manifest output path.")
    parser.add_argument("--release-notes", default="Dummy firmware for A/B OTA simulation", help="Release notes.")
    parser.add_argument("--min-supported-version", default="1.0.0", help="Minimum supported version.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    version_dir = args.version_dir.resolve()
    output = args.output or version_dir / "manifest.json"
    service = ManifestService()
    manifest = service.build_manifest(
        version_dir,
        version=args.version,
        device_type=args.device_type,
        release_notes=args.release_notes,
        min_supported_version=args.min_supported_version,
    )
    service.write_manifest(manifest, output)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
