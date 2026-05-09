from __future__ import annotations

from pathlib import Path

from client.ota_client.backends.base import SlotBackend
from client.ota_client.models import FirmwareManifest


class LoopDeviceSlotBackend(SlotBackend):
    """Design stub for loop-device based slots.

    This simulator intentionally does not mount, format, or write loop devices.
    A real implementation must require an explicit safety gate and a separate
    operator-reviewed script.
    """

    def __init__(self, allow_real_block_device: bool = False):
        if not allow_real_block_device:
            raise RuntimeError("LoopDeviceSlotBackend is disabled by default")

    def get_active_slot(self) -> str:
        raise NotImplementedError("loop device reads are intentionally not implemented")

    def get_inactive_slot(self) -> str:
        raise NotImplementedError("loop device reads are intentionally not implemented")

    def read_slot_version(self, slot: str) -> str | None:
        raise NotImplementedError("loop device reads are intentionally not implemented")

    def write_firmware(self, slot: str, firmware_path: Path) -> None:
        raise NotImplementedError("loop device writes are intentionally not implemented")

    def verify_slot(self, slot: str, manifest: FirmwareManifest) -> bool:
        raise NotImplementedError("loop device verification is intentionally not implemented")

    def mark_slot_bootable(self, slot: str) -> None:
        raise NotImplementedError("loop device writes are intentionally not implemented")

    def mark_slot_successful(self, slot: str) -> None:
        raise NotImplementedError("loop device writes are intentionally not implemented")

    def mark_slot_failed(self, slot: str) -> None:
        raise NotImplementedError("loop device writes are intentionally not implemented")

    def switch_active_slot(self, slot: str, version: str) -> None:
        raise NotImplementedError("loop device boot switching is intentionally not implemented")

    def rollback_to_last_good_slot(self) -> None:
        raise NotImplementedError("loop device rollback is intentionally not implemented")
