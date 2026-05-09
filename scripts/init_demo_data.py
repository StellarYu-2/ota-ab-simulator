from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.reset_device import reset_device
from server.app.services.manifest_service import ManifestService


VERSIONS = {
    "1.0.0": {
        "rootfs.img": b"rootfs image for smart-camera-v1 version 1.0.0\n",
        "app.bin": b"camera application payload version 1.0.0\n",
    },
    "1.1.0": {
        "rootfs.img": b"rootfs image for smart-camera-v1 version 1.1.0 with ota improvements\n",
        "app.bin": b"camera application payload version 1.1.0 with ota improvements\n",
    },
}


def _clean_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    for child in repo.iterdir():
        if child.name == ".gitkeep":
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def main() -> None:
    firmware_repo = ROOT_DIR / "server" / "firmware_repo"
    data_dir = ROOT_DIR / "server" / "data"
    _clean_repo(firmware_repo)
    data_dir.mkdir(parents=True, exist_ok=True)

    manifest_service = ManifestService()
    for version, files in VERSIONS.items():
        version_dir = firmware_repo / version
        version_dir.mkdir(parents=True, exist_ok=True)
        for filename, payload in files.items():
            (version_dir / filename).write_bytes(payload)
        (version_dir / "VERSION").write_text(f"{version}\n", encoding="utf-8")
        manifest = manifest_service.build_manifest(
            version_dir,
            version=version,
            device_type="smart-camera-v1",
            release_notes="Dummy firmware for A/B OTA simulation",
            min_supported_version="1.0.0",
        )
        manifest_service.write_manifest(manifest, version_dir / "manifest.json")

    (data_dir / "events.jsonl").write_text("", encoding="utf-8")
    (data_dir / "devices.json").write_text(json.dumps({}, indent=2) + "\n", encoding="utf-8")
    reset_device()
    print(f"initialized demo firmware repository at {firmware_repo}")


if __name__ == "__main__":
    main()
