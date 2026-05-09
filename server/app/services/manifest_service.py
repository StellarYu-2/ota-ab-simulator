from __future__ import annotations

import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from server.app.models.firmware import FirmwareManifest, ManifestFile


class ManifestService:
    def build_manifest(
        self,
        version_dir: Path,
        version: str,
        device_type: str = "smart-camera-v1",
        release_notes: str = "",
        min_supported_version: str = "1.0.0",
    ) -> FirmwareManifest:
        if not version_dir.exists() or not version_dir.is_dir():
            raise FileNotFoundError(f"firmware version directory not found: {version_dir}")

        files: list[ManifestFile] = []
        for path in sorted(version_dir.rglob("*")):
            if not path.is_file() or path.name == "manifest.json":
                continue
            md5 = hashlib.md5()
            sha256 = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    md5.update(chunk)
                    sha256.update(chunk)
            files.append(
                ManifestFile(
                    path=path.relative_to(version_dir).as_posix(),
                    size=path.stat().st_size,
                    md5=md5.hexdigest(),
                    sha256=sha256.hexdigest(),
                )
            )

        return FirmwareManifest(
            version=version,
            device_type=device_type,
            release_notes=release_notes or "Dummy firmware for A/B OTA simulation",
            files=files,
            created_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            min_supported_version=min_supported_version,
        )

    def write_manifest(self, manifest: FirmwareManifest, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(manifest.model_dump(), indent=2) + "\n", encoding="utf-8")
