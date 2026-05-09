from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path

from server.app.services.firmware_service import FirmwareService

from client.ota_client.backends.filesystem_backend import FileSystemSlotBackend
from client.ota_client.bootloader import Bootloader, default_bootloader_env
from client.ota_client.checksum import ChecksumMismatch, verify_manifest_files
from client.ota_client.downloader import Downloader
from client.ota_client.models import (
    DeviceState,
    OTAState,
    UpgradeResult,
    default_device_state,
    load_device_state,
    runtime_dir_from_env,
    save_device_state,
)
from client.ota_client.reporter import Reporter


def _clean_dir(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for child in directory.iterdir():
        if child.name == ".gitkeep":
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


class SimulatorService:
    def __init__(
        self,
        firmware_service: FirmwareService,
        runtime_dir: Path | None = None,
        server_url: str = "http://localhost:8000",
    ):
        self.firmware_service = firmware_service
        self.runtime_dir = runtime_dir_from_env(runtime_dir)
        self.server_url = server_url.rstrip("/")

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _backend(self) -> FileSystemSlotBackend:
        return FileSystemSlotBackend(self.runtime_dir)

    def _bootloader(self) -> Bootloader:
        return Bootloader(self.runtime_dir)

    def _reporter(self) -> Reporter:
        state = load_device_state(self.runtime_dir)
        return Reporter(self.server_url, state.device_id, state.device_type, self.runtime_dir)

    def _state_and_boot(self) -> tuple[DeviceState, object]:
        state = load_device_state(self.runtime_dir)
        bl = self._bootloader().load()
        return state, bl

    def _transition(self, ota_state: OTAState) -> None:
        state = load_device_state(self.runtime_dir)
        state.ota_state = ota_state.value
        save_device_state(state, self.runtime_dir)

    def _report(self, event_type: str, status: str, message: str, **kwargs: object) -> None:
        self._reporter().report(event_type, status=status, message=message, **kwargs)

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------

    def get_full_status(self) -> dict:
        state, bl = self._state_and_boot()
        latest_manifest = self.firmware_service.latest_manifest()
        summaries = self.firmware_service.summaries()
        return {
            "device_id": state.device_id,
            "device_type": state.device_type,
            "active_slot": state.active_slot,
            "last_good_slot": state.last_good_slot,
            "current_version": state.current_version,
            "ota_state": state.ota_state,
            "boot_slot": bl.boot_slot,
            "pending_slot": bl.pending_slot,
            "boot_attempts_left": bl.boot_attempts_left,
            "slots": {
                slot: s.model_dump() for slot, s in sorted(state.slots.items())
            },
            "latest_firmware": latest_manifest.version if latest_manifest else None,
            "firmware_versions": [s.version for s in summaries],
        }

    def check_update(self) -> dict:
        state = load_device_state(self.runtime_dir)
        self._transition(OTAState.CHECKING_UPDATE)
        self._report(
            "CHECK_UPDATE_STARTED", "info",
            "Checking for firmware update",
            from_version=state.current_version, to_version=None,
            active_slot=state.active_slot, target_slot=None,
        )
        response = self.firmware_service.latest_response(state.device_type, state.current_version)
        if response.update_available and response.version:
            self._report(
                "UPDATE_AVAILABLE", "success",
                f"Update available: {state.current_version} -> {response.version}",
                from_version=state.current_version, to_version=response.version,
                active_slot=state.active_slot, target_slot=None,
            )
        else:
            self._report(
                "NO_UPDATE_AVAILABLE", "success",
                "No update available. Current version is already latest.",
                from_version=state.current_version, to_version=response.version,
                active_slot=state.active_slot, target_slot=None,
            )
        self._transition(OTAState.IDLE)
        state = load_device_state(self.runtime_dir)
        return {
            "update_available": response.update_available,
            "latest_version": response.version,
            "current_version": state.current_version,
            "state": self.get_full_status(),
        }

    def upgrade(self, target_slot: str = "A", simulate_fail: bool = False) -> dict:
        state = load_device_state(self.runtime_dir)
        backend = self._backend()

        selected = target_slot.upper()
        if selected not in {"A", "B"}:
            return {"ok": False, "message": "Target slot must be A or B"}
        if selected == state.active_slot:
            return {"ok": False, "message": "Refusing to write active slot."}

        # -- check update ---------------------------------------------------
        latest = self.firmware_service.latest_response(state.device_type, state.current_version)
        if not latest.update_available or latest.version is None:
            return {"ok": True, "message": "Already on latest version."}

        manifest = self.firmware_service.get_manifest(latest.version)

        # -- download (server-side: build zip & extract locally) ------------
        self._transition(OTAState.DOWNLOADING)
        self._report(
            "DOWNLOAD_STARTED", "info", "Building firmware package",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )
        zip_path = self.firmware_service.build_download_zip(manifest.version)
        downloads_dir = self.runtime_dir / "downloads"
        extracted_dir = downloads_dir / manifest.version
        self._report(
            "DOWNLOAD_COMPLETED", "success", "Firmware package ready",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )
        downloader = Downloader()
        downloader.extract_zip(zip_path, extracted_dir)

        # -- verify ---------------------------------------------------------
        self._transition(OTAState.VERIFYING)
        self._report(
            "VERIFY_STARTED", "info", "Verifying firmware files",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )
        try:
            verify_manifest_files(extracted_dir, manifest.files)
        except ChecksumMismatch as exc:
            self._transition(OTAState.FAILED_CHECKSUM)
            self._report(
                "CHECKSUM_FAILED", "failed", str(exc),
                from_version=state.current_version, to_version=manifest.version,
                active_slot=state.active_slot, target_slot=selected,
            )
            return {"ok": False, "message": f"Checksum verification failed: {exc}"}
        self._report(
            "CHECKSUM_VERIFIED", "success", "MD5, SHA256 and size verified",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )

        # -- write slot -----------------------------------------------------
        self._transition(OTAState.WRITING_SLOT)
        self._report(
            "WRITE_SLOT_STARTED", "info", f"Writing firmware to slot {selected}",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )
        try:
            backend.write_firmware(selected, extracted_dir)
            backend.mark_slot_bootable(selected)
            if not backend.verify_slot(selected, manifest):
                raise RuntimeError("slot verification failed after write")
        except Exception as exc:
            self._transition(OTAState.WRITE_FAILED)
            self._report(
                "ERROR", "failed", str(exc),
                from_version=state.current_version, to_version=manifest.version,
                active_slot=state.active_slot, target_slot=selected,
            )
            return {"ok": False, "message": f"Slot write failed: {exc}"}
        self._report(
            "WRITE_SLOT_COMPLETED", "success", f"Firmware written to slot {selected}",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )

        # -- reboot ---------------------------------------------------------
        state = load_device_state(self.runtime_dir)
        self._transition(OTAState.PENDING_REBOOT)
        bl = self._bootloader()
        bl.prepare_boot(selected)
        self._report(
            "REBOOT_STARTED", "info", "Simulating reboot",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )

        self._transition(OTAState.BOOTING_NEW_SLOT)
        bl.reboot_to_pending()
        backend.switch_active_slot(selected, manifest.version)
        state = load_device_state(self.runtime_dir)
        self._report(
            "BOOT_SLOT_CHANGED", "success", f"Booted into slot {selected}",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )

        # -- health check ---------------------------------------------------
        self._transition(OTAState.HEALTH_CHECKING)
        self._report(
            "HEALTH_CHECK_STARTED", "info", "Running simulated health check",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=selected,
        )

        if simulate_fail:
            return self._fail_and_rollback(manifest, selected)
        return self._commit_success(manifest, selected)

    def _commit_success(self, manifest, target_slot: str) -> dict:
        state_before = load_device_state(self.runtime_dir)
        previous_slot = "A" if target_slot == "B" else "B"
        previous_version = (
            state_before.slots[previous_slot].version
            if previous_slot in state_before.slots
            else None
        )

        backend = self._backend()
        backend.mark_slot_successful(target_slot)
        self._bootloader().commit_boot(target_slot)

        state = load_device_state(self.runtime_dir)
        self._report(
            "HEALTH_CHECK_PASSED", "success", "Health check passed",
            from_version=previous_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=target_slot,
        )
        self._transition(OTAState.SUCCESS)
        state = load_device_state(self.runtime_dir)
        self._report(
            "SUCCESS", "success", "Upgrade committed",
            from_version=previous_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=target_slot,
        )
        return {
            "ok": True,
            "message": f"upgrade succeeded: active slot {target_slot}, version {manifest.version}",
            "state": self.get_full_status(),
        }

    def _fail_and_rollback(self, manifest, failed_slot: str) -> dict:
        state = load_device_state(self.runtime_dir)
        rollback_slot = state.last_good_slot
        rollback_version = state.slots[rollback_slot].version or state.current_version

        backend = self._backend()
        backend.mark_slot_failed(failed_slot)

        state = load_device_state(self.runtime_dir)
        self._transition(OTAState.BOOT_FAILED)
        self._report(
            "HEALTH_CHECK_FAILED", "failed", "Simulated health check failure",
            from_version=state.current_version, to_version=manifest.version,
            active_slot=state.active_slot, target_slot=failed_slot,
        )

        self._transition(OTAState.ROLLING_BACK)
        self._report(
            "ROLLBACK_STARTED", "info", f"Rolling back to slot {rollback_slot}",
            from_version=manifest.version, to_version=rollback_version,
            active_slot=state.active_slot, target_slot=rollback_slot,
        )

        self._bootloader().rollback()
        backend.rollback_to_last_good_slot()
        state = load_device_state(self.runtime_dir)

        self._transition(OTAState.ROLLBACK_SUCCESS)
        self._report(
            "ROLLBACK_SUCCESS", "success", "Rollback completed",
            from_version=manifest.version, to_version=state.current_version,
            active_slot=state.active_slot, target_slot=failed_slot,
        )

        return {
            "ok": True,
            "message": f"[ROLLBACK] Slot {failed_slot} boot failed. Rolling back to slot {state.active_slot} version {state.current_version}.",
            "state": self.get_full_status(),
        }

    def reset(self) -> dict:
        runtime = self.runtime_dir

        # clean partitions, downloads, logs
        for d in [
            runtime / "partitions" / "A",
            runtime / "partitions" / "B",
            runtime / "downloads",
            runtime / "logs",
        ]:
            _clean_dir(d)

        # restore initial firmware to slot B
        source = self.firmware_service.firmware_repo / "1.0.0"
        target = runtime / "partitions" / "B"
        if source.exists():
            for item in source.iterdir():
                if item.name == "manifest.json":
                    continue
                dest = target / item.name
                if item.is_dir():
                    shutil.copytree(item, dest)
                else:
                    shutil.copyfile(item, dest)
        else:
            target.mkdir(parents=True, exist_ok=True)
            (target / "VERSION").write_text("1.0.0\n", encoding="utf-8")
            (target / "rootfs.img").write_bytes(b"factory rootfs 1.0.0\n")
            (target / "app.bin").write_bytes(b"factory app 1.0.0\n")

        # write fresh state
        state = default_device_state(runtime_dir=runtime)
        save_device_state(state, runtime_dir=runtime)
        (runtime / "bootloader_env.json").write_text(
            json.dumps(default_bootloader_env().model_dump(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return {"ok": True, "message": "Device reset to initial state.", "state": self.get_full_status()}

    def recent_logs(self, n: int = 50) -> list[dict]:
        log_path = self.runtime_dir / "logs" / "ota.log"
        if not log_path.exists():
            return []
        lines = log_path.read_text(encoding="utf-8").splitlines()[-n:]
        result: list[dict] = []
        for line in lines:
            if line.strip():
                try:
                    result.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
        return result
