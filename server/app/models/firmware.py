from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class ManifestFile(BaseModel):
    path: str
    size: int
    md5: str
    sha256: str


class FirmwareManifest(BaseModel):
    version: str
    device_type: str = "smart-camera-v1"
    release_notes: str = "Dummy firmware for A/B OTA simulation"
    files: list[ManifestFile]
    created_at: str
    min_supported_version: str = "1.0.0"


class FirmwareSummary(BaseModel):
    version: str
    device_type: str
    file_count: int
    total_size: int
    manifest_path: str


class LatestFirmwareResponse(BaseModel):
    update_available: bool
    version: Optional[str]
    manifest_url: Optional[str] = None
    download_url: Optional[str] = None
