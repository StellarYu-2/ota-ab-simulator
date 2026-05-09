from __future__ import annotations

import shutil
from pathlib import Path

from client.ota_client.backends.base import SlotBackend
from client.ota_client.checksum import ChecksumMismatch, verify_manifest_files
from client.ota_client.models import (
    FirmwareManifest,
    SlotState,
    load_device_state,
    runtime_dir_from_env,
    save_device_state,
)


class FileSystemSlotBackend(SlotBackend):
    def __init__(self, runtime_dir: Path | None = None):
        self.runtime_dir = runtime_dir_from_env(runtime_dir)
        self.partitions_dir = self.runtime_dir / "partitions"

    def _slot_dir(self, slot: str) -> Path:
        normalized = slot.upper()
        if normalized not in {"A", "B"}:
            raise ValueError("slot must be A or B")
        path = self.partitions_dir / normalized
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _state(self):
        return load_device_state(self.runtime_dir)

    def get_active_slot(self) -> str:
        return self._state().active_slot

    def get_inactive_slot(self) -> str:
        return "A" if self.get_active_slot() == "B" else "B"

    def read_slot_version(self, slot: str) -> str | None:
        version_path = self._slot_dir(slot) / "VERSION"
        if version_path.exists():
            return version_path.read_text(encoding="utf-8").strip()
        return self._state().slots.get(slot.upper(), SlotState()).version

    def write_firmware(self, slot: str, firmware_path: Path) -> None:
        source = firmware_path.resolve()
        if not source.exists() or not source.is_dir():
            raise FileNotFoundError(f"firmware directory not found: {firmware_path}")
        slot_dir = self._slot_dir(slot)
        for child in slot_dir.iterdir():
            if child.name == ".gitkeep":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()

        for path in sorted(source.rglob("*")):
            relative = path.relative_to(source)
            target = slot_dir / relative
            if path.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)

        version = self.read_slot_version(slot)
        state = self._state()
        state.slots[slot.upper()] = SlotState(
            version=version,
            bootable=False,
            successful=False,
            health="unknown",
        )
        save_device_state(state, self.runtime_dir)

    def verify_slot(self, slot: str, manifest: FirmwareManifest) -> bool:
        try:
            verify_manifest_files(self._slot_dir(slot), manifest.files)
        except ChecksumMismatch:
            return False
        return True

    def mark_slot_bootable(self, slot: str) -> None:
        normalized = slot.upper()
        state = self._state()
        slot_state = state.slots.get(normalized, SlotState())
        slot_state.version = self.read_slot_version(normalized)
        slot_state.bootable = True
        slot_state.successful = False
        slot_state.health = "unknown"
        state.slots[normalized] = slot_state
        save_device_state(state, self.runtime_dir)

    def mark_slot_successful(self, slot: str) -> None:
        normalized = slot.upper()
        state = self._state()
        slot_state = state.slots.get(normalized, SlotState())
        slot_state.version = self.read_slot_version(normalized)
        slot_state.bootable = True
        slot_state.successful = True
        slot_state.health = "ok"
        state.slots[normalized] = slot_state
        state.active_slot = normalized
        state.last_good_slot = normalized
        state.current_version = slot_state.version or state.current_version
        save_device_state(state, self.runtime_dir)

    def mark_slot_failed(self, slot: str) -> None:
        normalized = slot.upper()
        state = self._state()
        slot_state = state.slots.get(normalized, SlotState())
        slot_state.version = self.read_slot_version(normalized)
        slot_state.bootable = True
        slot_state.successful = False
        slot_state.health = "failed"
        state.slots[normalized] = slot_state
        save_device_state(state, self.runtime_dir)

    def switch_active_slot(self, slot: str, version: str) -> None:
        normalized = slot.upper()
        state = self._state()
        state.active_slot = normalized
        state.current_version = version
        save_device_state(state, self.runtime_dir)

    def rollback_to_last_good_slot(self) -> None:
        state = self._state()
        rollback_slot = state.last_good_slot
        state.active_slot = rollback_slot
        rollback_state = state.slots.get(rollback_slot, SlotState())
        state.current_version = rollback_state.version or state.current_version
        save_device_state(state, self.runtime_dir)

    def clear_slot(self, slot: str) -> None:
        slot_dir = self._slot_dir(slot)
        for child in slot_dir.iterdir():
            if child.name == ".gitkeep":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
