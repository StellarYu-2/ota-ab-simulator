from __future__ import annotations

import json
import re
import shutil
import zipfile
from pathlib import Path

from fastapi import HTTPException

from server.app.models.firmware import FirmwareImportRequest, FirmwareUploadResponse
from server.app.services.manifest_service import ManifestService
from server.app.models.firmware import (
    FirmwareManifest,
    FirmwareSummary,
    LatestFirmwareResponse,
)


def _version_key(version: str) -> tuple[int, ...]:
    parts = [int(part) for part in re.findall(r"\d+", version)]
    return tuple(parts or [0])


def _validate_version(version: str) -> None:
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise HTTPException(status_code=400, detail="version must look like 1.2.3")


class FirmwareService:
    def __init__(self, firmware_repo: Path, data_dir: Path | None = None):
        self.firmware_repo = firmware_repo
        self.data_dir = data_dir or firmware_repo
        self.firmware_repo.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def list_manifests(self) -> list[FirmwareManifest]:
        manifests: list[FirmwareManifest] = []
        for path in sorted(self.firmware_repo.glob("*/manifest.json")):
            try:
                manifests.append(FirmwareManifest(**json.loads(path.read_text(encoding="utf-8"))))
            except (json.JSONDecodeError, TypeError, ValueError) as exc:
                raise HTTPException(status_code=500, detail=f"invalid manifest {path.name}: {exc}") from exc
        return sorted(manifests, key=lambda item: _version_key(item.version))

    def latest_manifest(self) -> FirmwareManifest | None:
        manifests = self.list_manifests()
        return manifests[-1] if manifests else None

    def get_manifest(self, version: str, device_type: str | None = None) -> FirmwareManifest:
        manifest_path = self.firmware_repo / version / "manifest.json"
        if not manifest_path.exists():
            raise HTTPException(status_code=404, detail=f"manifest not found for version {version}")
        try:
            manifest = FirmwareManifest(**json.loads(manifest_path.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=500, detail=f"invalid manifest {manifest_path.name}: {exc}") from exc
        if device_type and manifest.device_type != device_type:
            raise HTTPException(status_code=404, detail=f"firmware {version} not available for {device_type}")
        return manifest

    def latest_response(self, device_type: str, current_version: str) -> LatestFirmwareResponse:
        manifests = [item for item in self.list_manifests() if item.device_type == device_type]
        latest = manifests[-1] if manifests else None
        if latest is None:
            return LatestFirmwareResponse(
                update_available=False,
                version=None,
            )

        update_available = _version_key(latest.version) > _version_key(current_version)
        return LatestFirmwareResponse(
            update_available=update_available,
            version=latest.version,
            manifest_url=f"/api/v1/firmwares/{latest.version}/manifest" if update_available else None,
            download_url=f"/api/v1/firmwares/{latest.version}/download" if update_available else None,
        )

    def build_download_zip(self, version: str) -> Path:
        version_dir = (self.firmware_repo / version).resolve()
        repo = self.firmware_repo.resolve()
        if repo not in version_dir.parents and version_dir != repo:
            raise HTTPException(status_code=400, detail="invalid firmware version")
        if not version_dir.exists() or not version_dir.is_dir():
            raise HTTPException(status_code=404, detail=f"firmware not found: {version}")

        cache_dir = self.data_dir / "firmware_zips"
        cache_dir.mkdir(parents=True, exist_ok=True)
        zip_path = cache_dir / f"firmware-{version}.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(version_dir.rglob("*")):
                if path.is_file() and path.name != "manifest.json":
                    archive.write(path, path.relative_to(version_dir).as_posix())
        return zip_path

    def summaries(self) -> list[FirmwareSummary]:
        return [
            FirmwareSummary(
                version=manifest.version,
                device_type=manifest.device_type,
                file_count=len(manifest.files),
                total_size=sum(item.size for item in manifest.files),
                manifest_path=f"{manifest.version}/manifest.json",
            )
            for manifest in self.list_manifests()
        ]

    def import_dummy_firmware(self, payload: FirmwareImportRequest) -> FirmwareManifest:
        _validate_version(payload.version)
        version_dir = (self.firmware_repo / payload.version).resolve()
        repo = self.firmware_repo.resolve()
        if repo not in version_dir.parents:
            raise HTTPException(status_code=400, detail="invalid firmware version path")
        if version_dir.exists():
            if not payload.overwrite:
                raise HTTPException(status_code=409, detail=f"firmware {payload.version} already exists")
            shutil.rmtree(version_dir)
        version_dir.mkdir(parents=True, exist_ok=True)

        (version_dir / "VERSION").write_text(f"{payload.version}\n", encoding="utf-8")
        (version_dir / "rootfs.img").write_text(
            f"rootfs for {payload.device_type} version {payload.version}\n{payload.rootfs_text}\n",
            encoding="utf-8",
        )
        (version_dir / "app.bin").write_text(
            f"app payload for {payload.device_type} version {payload.version}\n{payload.app_text}\n",
            encoding="utf-8",
        )

        manifest = ManifestService().build_manifest(
            version_dir,
            version=payload.version,
            device_type=payload.device_type,
            release_notes=payload.release_notes,
            min_supported_version=payload.min_supported_version,
        )
        ManifestService().write_manifest(manifest, version_dir / "manifest.json")
        zip_path = self.data_dir / "firmware_zips" / f"firmware-{payload.version}.zip"
        if zip_path.exists():
            zip_path.unlink()
        return manifest

    def upload_firmware_files(
        self,
        version: str,
        device_type: str = "smart-camera-v1",
        files: list[tuple[str, bytes]] | None = None,
    ) -> FirmwareUploadResponse:
        """Accept uploaded file bytes and register them as a new firmware version."""
        _validate_version(version)
        version_dir = (self.firmware_repo / version).resolve()
        repo = self.firmware_repo.resolve()
        if repo not in version_dir.parents:
            raise HTTPException(status_code=400, detail="invalid firmware version path")

        if version_dir.exists():
            shutil.rmtree(version_dir)
        version_dir.mkdir(parents=True, exist_ok=True)

        for name, data in (files or []):
            target = version_dir / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)

        # Ensure VERSION file exists
        version_file = version_dir / "VERSION"
        if not version_file.exists():
            version_file.write_text(f"{version}\n", encoding="utf-8")

        manifest = ManifestService().build_manifest(
            version_dir,
            version=version,
            device_type=device_type,
            release_notes=f"Uploaded firmware {version}",
            min_supported_version="1.0.0",
        )
        ManifestService().write_manifest(manifest, version_dir / "manifest.json")

        zip_path = self.data_dir / "firmware_zips" / f"firmware-{version}.zip"
        if zip_path.exists():
            zip_path.unlink()

        return FirmwareUploadResponse(
            ok=True,
            message=f"Uploaded firmware {version} with {len(manifest.files)} files",
            version=version,
            file_count=len(manifest.files),
            manifest=manifest,
        )
