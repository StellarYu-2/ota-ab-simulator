from __future__ import annotations

from pathlib import Path

from client.ota_client.backends.base import SlotBackend
from client.ota_client.models import FirmwareManifest


class BlockDeviceSlotBackend(SlotBackend):
    """Explicitly disabled placeholder for real block device support."""

    def __init__(self, device_path: Path, allow_real_block_device: bool = False):
        self.device_path = device_path
        if not allow_real_block_device:
            raise RuntimeError(
                "BlockDeviceSlotBackend is disabled. Pass --allow-real-block-device "
                "only in a reviewed production fork."
            )

    def get_active_slot(self) -> str:
        raise NotImplementedError("real block device reads are not implemented in this simulator")

    def get_inactive_slot(self) -> str:
        raise NotImplementedError("real block device reads are not implemented in this simulator")

    def read_slot_version(self, slot: str) -> str | None:
        raise NotImplementedError("real block device reads are not implemented in this simulator")

    def write_firmware(self, slot: str, firmware_path: Path) -> None:
        raise NotImplementedError("real block device writes are not implemented in this simulator")

    def verify_slot(self, slot: str, manifest: FirmwareManifest) -> bool:
        raise NotImplementedError("real block device verification is not implemented in this simulator")

    def mark_slot_bootable(self, slot: str) -> None:
        raise NotImplementedError("real block device writes are not implemented in this simulator")

    def mark_slot_successful(self, slot: str) -> None:
        raise NotImplementedError("real block device writes are not implemented in this simulator")

    def mark_slot_failed(self, slot: str) -> None:
        raise NotImplementedError("real block device writes are not implemented in this simulator")

    def switch_active_slot(self, slot: str, version: str) -> None:
        raise NotImplementedError("real block device boot switching is not implemented in this simulator")

    def rollback_to_last_good_slot(self) -> None:
        raise NotImplementedError("real block device rollback is not implemented in this simulator")
