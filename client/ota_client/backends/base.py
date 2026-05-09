from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from client.ota_client.models import FirmwareManifest


class SlotBackend(ABC):
    @abstractmethod
    def get_active_slot(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_inactive_slot(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def read_slot_version(self, slot: str) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def write_firmware(self, slot: str, firmware_path: Path) -> None:
        raise NotImplementedError

    @abstractmethod
    def verify_slot(self, slot: str, manifest: FirmwareManifest) -> bool:
        raise NotImplementedError

    @abstractmethod
    def mark_slot_bootable(self, slot: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def mark_slot_successful(self, slot: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def mark_slot_failed(self, slot: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def switch_active_slot(self, slot: str, version: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def rollback_to_last_good_slot(self) -> None:
        raise NotImplementedError
