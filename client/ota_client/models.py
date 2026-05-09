from __future__ import annotations

import json
import os
from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DEVICE_ID = "demo-device-001"
DEFAULT_DEVICE_TYPE = "smart-camera-v1"


class OTAState(str, Enum):
    IDLE = "IDLE"
    CHECKING_UPDATE = "CHECKING_UPDATE"
    DOWNLOADING = "DOWNLOADING"
    VERIFYING = "VERIFYING"
    WRITING_SLOT = "WRITING_SLOT"
    PENDING_REBOOT = "PENDING_REBOOT"
    BOOTING_NEW_SLOT = "BOOTING_NEW_SLOT"
    HEALTH_CHECKING = "HEALTH_CHECKING"
    SUCCESS = "SUCCESS"
    FAILED_CHECKSUM = "FAILED_CHECKSUM"
    WRITE_FAILED = "WRITE_FAILED"
    BOOT_FAILED = "BOOT_FAILED"
    ROLLING_BACK = "ROLLING_BACK"
    ROLLBACK_SUCCESS = "ROLLBACK_SUCCESS"
    ERROR = "ERROR"


class ManifestFile(BaseModel):
    path: str
    size: int
    md5: str
    sha256: str


class FirmwareManifest(BaseModel):
    version: str
    device_type: str = DEFAULT_DEVICE_TYPE
    release_notes: str = "Dummy firmware for A/B OTA simulation"
    files: list[ManifestFile]
    created_at: str
    min_supported_version: str = "1.0.0"


class LatestFirmwareResponse(BaseModel):
    update_available: bool
    version: Optional[str]
    manifest_url: Optional[str] = None
    download_url: Optional[str] = None


class SlotState(BaseModel):
    version: Optional[str] = None
    bootable: bool = False
    successful: bool = False
    health: str = "unknown"


class DeviceState(BaseModel):
    device_id: str = DEFAULT_DEVICE_ID
    device_type: str = DEFAULT_DEVICE_TYPE
    active_slot: str = "B"
    last_good_slot: str = "B"
    current_version: str = "1.0.0"
    ota_state: str = OTAState.IDLE.value
    slots: dict[str, SlotState] = Field(default_factory=dict)


class UpgradeResult(BaseModel):
    success: bool
    version: Optional[str]
    active_slot: str
    rolled_back: bool = False
    message: str


def runtime_dir_from_env(runtime_dir: Path | None = None) -> Path:
    if runtime_dir is not None:
        return runtime_dir
    value = os.getenv("OTA_DEVICE_RUNTIME")
    if value:
        path = Path(value)
        return path if path.is_absolute() else ROOT_DIR / path
    return ROOT_DIR / "client" / "device_runtime"


def default_device_state(device_id: str | None = None, runtime_dir: Path | None = None) -> DeviceState:
    return DeviceState(
        device_id=device_id or os.getenv("OTA_DEVICE_ID", DEFAULT_DEVICE_ID),
        device_type=os.getenv("OTA_DEVICE_TYPE", DEFAULT_DEVICE_TYPE),
        active_slot="B",
        last_good_slot="B",
        current_version="1.0.0",
        ota_state=OTAState.IDLE.value,
        slots={
            "A": SlotState(version=None, bootable=False, successful=False, health="unknown"),
            "B": SlotState(version="1.0.0", bootable=True, successful=True, health="ok"),
        },
    )


def state_path(runtime_dir: Path | None = None) -> Path:
    return runtime_dir_from_env(runtime_dir) / "state.json"


def save_device_state(state: DeviceState, runtime_dir: Path | None = None) -> None:
    path = state_path(runtime_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(state.model_dump(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp_path.replace(path)


def load_device_state(runtime_dir: Path | None = None) -> DeviceState:
    path = state_path(runtime_dir)
    if not path.exists():
        state = default_device_state(runtime_dir=runtime_dir)
        save_device_state(state, runtime_dir=runtime_dir)
        return state
    return DeviceState(**json.loads(path.read_text(encoding="utf-8")))
