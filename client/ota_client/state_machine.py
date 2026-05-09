from __future__ import annotations

from pathlib import Path

from client.ota_client.api_client import APIClient
from client.ota_client.backends.base import SlotBackend
from client.ota_client.backends.filesystem_backend import FileSystemSlotBackend
from client.ota_client.bootloader import Bootloader
from client.ota_client.checksum import ChecksumMismatch, verify_manifest_files
from client.ota_client.downloader import Downloader
from client.ota_client.models import (
    DeviceState,
    FirmwareManifest,
    LatestFirmwareResponse,
    OTAState,
    UpgradeResult,
    load_device_state,
    runtime_dir_from_env,
    save_device_state,
)
from client.ota_client.reporter import Reporter


class OTAStateMachine:
    def __init__(
        self,
        api_client: APIClient,
        runtime_dir: Path | None = None,
        backend: SlotBackend | None = None,
        bootloader: Bootloader | None = None,
        reporter: Reporter | None = None,
        downloader: Downloader | None = None,
    ):
        self.api_client = api_client
        self.runtime_dir = runtime_dir_from_env(runtime_dir)
        self.backend = backend or FileSystemSlotBackend(self.runtime_dir)
        self.bootloader = bootloader or Bootloader(self.runtime_dir)
        state = load_device_state(self.runtime_dir)
        self.reporter = reporter or Reporter(api_client.base_url, state.device_id, state.device_type, self.runtime_dir)
        self.downloader = downloader or Downloader()

    def check_update(self) -> LatestFirmwareResponse:
        state = load_device_state(self.runtime_dir)
        self._transition(state, OTAState.CHECKING_UPDATE)
        self._report(
            "CHECK_UPDATE_STARTED",
            "info",
            "Checking for firmware update",
            state.current_version,
            None,
            state.active_slot,
            None,
        )
        latest = self.api_client.latest(state.device_type, state.current_version)
        if latest.update_available:
            self._report(
                "UPDATE_AVAILABLE",
                "success",
                f"Update available: {state.current_version} -> {latest.version}",
                state.current_version,
                latest.version,
                state.active_slot,
                None,
            )
            self._transition(state, OTAState.IDLE)
        else:
            self._transition(state, OTAState.IDLE)
            self._report(
                "NO_UPDATE_AVAILABLE",
                "success",
                "No update available. Current version is already latest.",
                state.current_version,
                latest.version,
                state.active_slot,
                None,
            )
        return latest

    def upgrade(self, target_slot: str | None = None, simulate_fail: bool = False) -> UpgradeResult:
        state = load_device_state(self.runtime_dir)
        selected_slot = (target_slot or self.backend.get_inactive_slot()).upper()
        if selected_slot not in {"A", "B"}:
            raise ValueError("target slot must be A or B")
        if selected_slot == state.active_slot:
            raise ValueError("Refusing to write active slot.")

        latest = self.check_update()
        state = load_device_state(self.runtime_dir)
        if not latest.update_available or latest.version is None:
            return UpgradeResult(
                success=True,
                version=state.current_version,
                active_slot=state.active_slot,
                message="no update available",
            )

        manifest = self.api_client.manifest(latest.version)
        extracted_dir = self._download_and_verify(manifest, latest, state, selected_slot)
        self._write_slot(manifest, extracted_dir, state, selected_slot)
        self._prepare_and_reboot(manifest, state, selected_slot)

        if simulate_fail:
            return self._fail_and_rollback(manifest, selected_slot)

        return self._commit_success(manifest, selected_slot)

    def _download_and_verify(
        self,
        manifest: FirmwareManifest,
        latest: LatestFirmwareResponse,
        state: DeviceState,
        target_slot: str,
    ) -> Path:
        self._transition(state, OTAState.DOWNLOADING)
        self._report("DOWNLOAD_STARTED", "info", "Downloading firmware zip", state.current_version, manifest.version, state.active_slot, target_slot)
        download_url = latest.download_url or f"/api/v1/firmwares/{manifest.version}/download"
        zip_path = self.downloader.download_firmware_zip(
            self.api_client.absolute_url(download_url),
            self.runtime_dir / "downloads",
            manifest.version,
        )
        self._report("DOWNLOAD_COMPLETED", "success", "Firmware zip downloaded", state.current_version, manifest.version, state.active_slot, target_slot)

        extracted_dir = self.runtime_dir / "downloads" / manifest.version
        self.downloader.extract_zip(zip_path, extracted_dir)
        self._transition(state, OTAState.VERIFYING)
        self._report("VERIFY_STARTED", "info", "Verifying firmware files", state.current_version, manifest.version, state.active_slot, target_slot)
        try:
            verify_manifest_files(extracted_dir, manifest.files)
        except ChecksumMismatch as exc:
            self._transition(state, OTAState.FAILED_CHECKSUM)
            self._report("CHECKSUM_FAILED", "failed", str(exc), state.current_version, manifest.version, state.active_slot, target_slot)
            raise
        self._report("CHECKSUM_VERIFIED", "success", "MD5, SHA256 and size verified", state.current_version, manifest.version, state.active_slot, target_slot)
        return extracted_dir

    def _write_slot(self, manifest: FirmwareManifest, extracted_dir: Path, state: DeviceState, target_slot: str) -> None:
        self._transition(state, OTAState.WRITING_SLOT)
        self._report("WRITE_SLOT_STARTED", "info", "Writing inactive slot", state.current_version, manifest.version, state.active_slot, target_slot)
        try:
            self.backend.write_firmware(target_slot, extracted_dir)
            self.backend.mark_slot_bootable(target_slot)
            if not self.backend.verify_slot(target_slot, manifest):
                raise RuntimeError("slot verification failed after write")
        except Exception as exc:
            self._transition(state, OTAState.WRITE_FAILED)
            self._report("ERROR", "failed", f"Slot write failed: {exc}", state.current_version, manifest.version, state.active_slot, target_slot)
            raise
        self._report("WRITE_SLOT_COMPLETED", "success", "Firmware written to inactive slot", state.current_version, manifest.version, state.active_slot, target_slot)

    def _prepare_and_reboot(self, manifest: FirmwareManifest, state: DeviceState, target_slot: str) -> None:
        state = load_device_state(self.runtime_dir)
        self._transition(state, OTAState.PENDING_REBOOT)
        self.bootloader.prepare_boot(target_slot)
        self._report("REBOOT_STARTED", "info", "Simulating reboot", state.current_version, manifest.version, state.active_slot, target_slot)

        self._transition(state, OTAState.BOOTING_NEW_SLOT)
        self.bootloader.reboot_to_pending()
        self.backend.switch_active_slot(target_slot, manifest.version)
        state = load_device_state(self.runtime_dir)
        self._report("BOOT_SLOT_CHANGED", "success", "Booted into target slot", state.current_version, manifest.version, state.active_slot, target_slot)
        self._transition(state, OTAState.HEALTH_CHECKING)
        self._report("HEALTH_CHECK_STARTED", "info", "Running simulated health check", state.current_version, manifest.version, state.active_slot, target_slot)

    def _commit_success(self, manifest: FirmwareManifest, target_slot: str) -> UpgradeResult:
        pre_commit_state = load_device_state(self.runtime_dir)
        previous_slot = "A" if target_slot == "B" else "B"
        previous_version = pre_commit_state.slots.get(previous_slot).version if previous_slot in pre_commit_state.slots else None
        self.backend.mark_slot_successful(target_slot)
        self.bootloader.commit_boot(target_slot)
        state = load_device_state(self.runtime_dir)
        self._report("HEALTH_CHECK_PASSED", "success", "Health check passed", state.current_version, manifest.version, state.active_slot, target_slot)
        self._transition(state, OTAState.SUCCESS)
        state = load_device_state(self.runtime_dir)
        self._report("SUCCESS", "success", "Upgrade committed", previous_version, manifest.version, state.active_slot, target_slot)
        return UpgradeResult(success=True, version=manifest.version, active_slot=target_slot, message="upgrade succeeded")

    def _fail_and_rollback(self, manifest: FirmwareManifest, failed_slot: str) -> UpgradeResult:
        state = load_device_state(self.runtime_dir)
        rollback_slot = state.last_good_slot
        rollback_version = state.slots[rollback_slot].version or state.current_version
        self.backend.mark_slot_failed(failed_slot)
        state = load_device_state(self.runtime_dir)
        self._transition(state, OTAState.BOOT_FAILED)
        self._report("HEALTH_CHECK_FAILED", "failed", "Simulated health check failure", state.current_version, manifest.version, state.active_slot, failed_slot)

        state = load_device_state(self.runtime_dir)
        self._transition(state, OTAState.ROLLING_BACK)
        self._report("ROLLBACK_STARTED", "info", f"Rolling back to slot {rollback_slot}", state.current_version, rollback_version, state.active_slot, rollback_slot)
        self.bootloader.rollback()
        self.backend.rollback_to_last_good_slot()
        state = load_device_state(self.runtime_dir)
        self._transition(state, OTAState.ROLLBACK_SUCCESS)
        self._report("ROLLBACK_SUCCESS", "success", "Rollback completed", manifest.version, state.current_version, state.active_slot, failed_slot)
        return UpgradeResult(
            success=False,
            version=state.current_version,
            active_slot=state.active_slot,
            rolled_back=True,
            message=f"[ROLLBACK] Slot {failed_slot} boot failed. Rolling back to slot {state.active_slot} version {state.current_version}.",
        )

    def _transition(self, state: DeviceState, ota_state: OTAState) -> None:
        state.ota_state = ota_state.value
        save_device_state(state, self.runtime_dir)

    def _report(
        self,
        event_type: str,
        status: str,
        message: str,
        from_version: str | None,
        to_version: str | None,
        active_slot: str | None,
        target_slot: str | None,
    ) -> None:
        state = load_device_state(self.runtime_dir)
        self.reporter.report(
            event_type,
            status=status,
            message=message,
            from_version=from_version,
            to_version=to_version,
            active_slot=active_slot,
            target_slot=target_slot,
            metadata={"ota_state": state.ota_state},
        )
