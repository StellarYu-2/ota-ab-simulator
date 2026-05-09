from __future__ import annotations

import zipfile

from client.ota_client.backends.filesystem_backend import FileSystemSlotBackend
from client.ota_client.bootloader import Bootloader, default_bootloader_env
from client.ota_client.checksum import calculate_checksums
from client.ota_client.models import (
    FirmwareManifest,
    LatestFirmwareResponse,
    ManifestFile,
    default_device_state,
    load_device_state,
    save_device_state,
)
from client.ota_client.state_machine import OTAStateMachine


class FakeAPI:
    base_url = "http://testserver"

    def __init__(self, manifest: FirmwareManifest):
        self._manifest = manifest

    def latest(self, device_type: str, current_version: str) -> LatestFirmwareResponse:
        if current_version == self._manifest.version:
            return LatestFirmwareResponse(update_available=False, version=self._manifest.version)
        return LatestFirmwareResponse(
            update_available=True,
            version=self._manifest.version,
            manifest_url=f"/api/v1/firmwares/{self._manifest.version}/manifest",
            download_url=f"/api/v1/firmwares/{self._manifest.version}/download",
        )

    def manifest(self, version: str) -> FirmwareManifest:
        return self._manifest

    def absolute_url(self, path_or_url: str) -> str:
        return path_or_url


class FakeDownloader:
    def download_firmware_zip(self, url: str, destination_dir, version: str):
        return self.zip_path

    def extract_zip(self, zip_path, destination_dir):
        destination_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(destination_dir)
        return destination_dir


class FakeReporter:
    def __init__(self):
        self.events = []

    def report(
        self,
        event_type,
        status="info",
        message="",
        from_version=None,
        to_version=None,
        active_slot=None,
        target_slot=None,
        metadata=None,
    ):
        self.events.append(
            {
                "event_type": event_type,
                "from_version": from_version,
                "to_version": to_version,
                "active_slot": active_slot,
                "target_slot": target_slot,
                "status": status,
                "message": message,
            }
        )


def _firmware_manifest(version_dir, version="1.1.0"):
    files = []
    for path in sorted(version_dir.iterdir()):
        if path.is_file():
            checksums = calculate_checksums(path)
            files.append(
                ManifestFile(
                    path=path.name,
                    size=path.stat().st_size,
                    md5=checksums["md5"],
                    sha256=checksums["sha256"],
                )
            )
    return FirmwareManifest(
        version=version,
        device_type="smart-camera-v1",
        release_notes="test",
        files=files,
        created_at="2026-05-09T00:00:00Z",
        min_supported_version="1.0.0",
    )


def _prepare_machine(tmp_path, current_version="1.0.0"):
    state = default_device_state(runtime_dir=tmp_path)
    state.current_version = current_version
    if current_version == "1.1.0":
        state.active_slot = "A"
        state.last_good_slot = "A"
        state.slots["A"].version = "1.1.0"
        state.slots["A"].bootable = True
        state.slots["A"].successful = True
        state.slots["A"].health = "ok"
    save_device_state(state, tmp_path)
    Bootloader(tmp_path).save(default_bootloader_env())
    (tmp_path / "partitions" / "B").mkdir(parents=True)
    (tmp_path / "partitions" / "B" / "VERSION").write_text("1.0.0\n", encoding="utf-8")

    firmware_dir = tmp_path / "firmware" / "1.1.0"
    firmware_dir.mkdir(parents=True)
    (firmware_dir / "VERSION").write_text("1.1.0\n", encoding="utf-8")
    (firmware_dir / "rootfs.img").write_bytes(b"updated rootfs")
    (firmware_dir / "app.bin").write_bytes(b"updated app")
    manifest = _firmware_manifest(firmware_dir)

    zip_path = tmp_path / "firmware-1.1.0.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        for file_path in firmware_dir.iterdir():
            archive.write(file_path, file_path.name)

    downloader = FakeDownloader()
    downloader.zip_path = zip_path
    reporter = FakeReporter()
    machine = OTAStateMachine(
        FakeAPI(manifest),
        runtime_dir=tmp_path,
        backend=FileSystemSlotBackend(tmp_path),
        bootloader=Bootloader(tmp_path),
        reporter=reporter,
        downloader=downloader,
    )
    return machine, reporter


def test_successful_upgrade_switches_B_to_A(tmp_path):
    machine, reporter = _prepare_machine(tmp_path)

    result = machine.upgrade(target_slot="A")

    state = load_device_state(tmp_path)
    bootloader = Bootloader(tmp_path).load()
    assert result.success is True
    assert state.active_slot == "A"
    assert state.current_version == "1.1.0"
    assert state.last_good_slot == "A"
    assert state.slots["A"].successful is True
    assert state.ota_state == "SUCCESS"
    assert bootloader.boot_slot == "A"
    assert bootloader.last_good_slot == "A"
    assert any(event["event_type"] == "SUCCESS" for event in reporter.events)


def test_no_update_when_version_is_latest(tmp_path):
    machine, reporter = _prepare_machine(tmp_path, current_version="1.1.0")

    latest = machine.check_update()

    state = load_device_state(tmp_path)
    assert latest.update_available is False
    assert state.ota_state == "IDLE"
    assert any(event["event_type"] == "NO_UPDATE_AVAILABLE" for event in reporter.events)
