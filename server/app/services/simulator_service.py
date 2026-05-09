from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from client.ota_client.api_client import APIClient, OTAApiError
from client.ota_client.backends.filesystem_backend import FileSystemSlotBackend
from client.ota_client.bootloader import Bootloader, default_bootloader_env
from client.ota_client.checksum import ChecksumMismatch, verify_manifest_files
from client.ota_client.downloader import Downloader
from client.ota_client.models import default_device_state, load_device_state, runtime_dir_from_env, save_device_state
from client.ota_client.state_machine import OTAStateMachine


def _clean_dir(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for child in directory.iterdir():
        if child.name == ".gitkeep":
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class SimulatorService:
    """Web console facade over the same HTTP-based OTA client used by the CLI.

    The console endpoints live in the server process for convenience, but the
    firmware contract remains C/S: latest, manifest, and download are fetched
    through the public HTTP API via APIClient. No upgrade path reads the server
    firmware repository directly.
    """

    def __init__(
        self,
        runtime_dir: Path | None = None,
        server_url: str = "http://localhost:8000",
        **_: object,
    ):
        self.runtime_dir = runtime_dir_from_env(runtime_dir)
        self.server_url = server_url.rstrip("/")

    def use_request_base_url(self, base_url: str) -> None:
        self.server_url = base_url.rstrip("/")

    def _api(self) -> APIClient:
        return APIClient(self.server_url)

    def _machine(self) -> OTAStateMachine:
        return OTAStateMachine(self._api(), runtime_dir=self.runtime_dir)

    @property
    def connection_path(self) -> Path:
        return self.runtime_dir / "connection.json"

    def _load_connection(self) -> dict:
        if not self.connection_path.exists():
            return {
                "connected": False,
                "transport": "simulated-usb",
                "target": "local-device-runtime",
                "connected_at": None,
                "last_seen": None,
                "message": "No simulated device connected.",
            }
        return json.loads(self.connection_path.read_text(encoding="utf-8"))

    def _save_connection(self, payload: dict) -> dict:
        self.connection_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.connection_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        tmp_path.replace(self.connection_path)
        return payload

    def connect(self) -> dict:
        now = _utc_now()
        state = load_device_state(self.runtime_dir)
        return {
            "ok": True,
            "message": f"Connected to simulated device {state.device_id}.",
            "connection": self._save_connection(
                {
                    "connected": True,
                    "transport": "simulated-usb",
                    "target": str(self.runtime_dir),
                    "connected_at": now,
                    "last_seen": now,
                    "message": "Simulated device runtime is reachable.",
                }
            ),
            "state": self.get_full_status(),
        }

    def disconnect(self) -> dict:
        connection = self._load_connection()
        connection["connected"] = False
        connection["message"] = "Simulated device disconnected."
        connection["last_seen"] = _utc_now()
        return {
            "ok": True,
            "message": "Disconnected simulated device.",
            "connection": self._save_connection(connection),
            "state": self.get_full_status(),
        }

    def _require_connected(self) -> tuple[bool, dict | None]:
        connection = self._load_connection()
        if not connection.get("connected"):
            return False, {"ok": False, "message": "No device connected. Connect the simulated device first.", "state": self.get_full_status()}
        connection["last_seen"] = _utc_now()
        self._save_connection(connection)
        return True, None

    def get_full_status(self) -> dict:
        state = load_device_state(self.runtime_dir)
        bootloader = Bootloader(self.runtime_dir).load()
        connection = self._load_connection()

        latest_version = None
        firmware_versions: list[str] = []
        try:
            latest = self._api().latest(state.device_type, state.current_version)
            latest_version = latest.version
            firmware_versions = [item["version"] for item in self._api().firmwares()]
        except OTAApiError:
            pass

        return {
            "device_id": state.device_id,
            "device_type": state.device_type,
            "active_slot": state.active_slot,
            "last_good_slot": state.last_good_slot,
            "current_version": state.current_version,
            "ota_state": state.ota_state,
            "boot_slot": bootloader.boot_slot,
            "pending_slot": bootloader.pending_slot,
            "boot_attempts_left": bootloader.boot_attempts_left,
            "slots": {slot: slot_state.model_dump() for slot, slot_state in sorted(state.slots.items())},
            "latest_firmware": latest_version,
            "firmware_versions": firmware_versions,
            "connection": connection,
        }

    def check_update(self) -> dict:
        ok, failure = self._require_connected()
        if not ok:
            return failure
        state_before = load_device_state(self.runtime_dir)
        latest = self._machine().check_update()
        state_after = load_device_state(self.runtime_dir)
        return {
            "update_available": latest.update_available,
            "latest_version": latest.version,
            "current_version": state_before.current_version,
            "state": self.get_full_status(),
            "message": (
                f"Update available: {state_before.current_version} -> {latest.version}"
                if latest.update_available
                else "No update available. Current version is already latest."
            ),
            "ota_state": state_after.ota_state,
        }

    def upgrade(self, target_slot: str = "A", simulate_fail: bool = False) -> dict:
        ok, failure = self._require_connected()
        if not ok:
            return failure
        try:
            result = self._machine().upgrade(target_slot=target_slot, simulate_fail=simulate_fail)
        except (OTAApiError, ChecksumMismatch, ValueError, RuntimeError) as exc:
            return {"ok": False, "message": str(exc), "state": self.get_full_status()}

        return {
            "ok": True,
            "message": result.message
            if result.rolled_back
            else f"{result.message}: active slot {result.active_slot}, version {result.version}",
            "state": self.get_full_status(),
        }

    def reset(self) -> dict:
        ok, failure = self._require_connected()
        if not ok:
            return failure
        runtime = self.runtime_dir
        for directory in [
            runtime / "partitions" / "A",
            runtime / "partitions" / "B",
            runtime / "downloads",
            runtime / "logs",
        ]:
            _clean_dir(directory)

        state = default_device_state(runtime_dir=runtime)
        save_device_state(state, runtime_dir=runtime)
        (runtime / "bootloader_env.json").write_text(
            json.dumps(default_bootloader_env().model_dump(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        api = self._api()
        manifest = api.manifest("1.0.0")
        downloader = Downloader()
        zip_path = downloader.download_firmware_zip(
            api.absolute_url("/api/v1/firmwares/1.0.0/download"),
            runtime / "downloads",
            "1.0.0",
        )
        extracted_dir = downloader.extract_zip(zip_path, runtime / "downloads" / "1.0.0")
        verify_manifest_files(extracted_dir, manifest.files)

        backend = FileSystemSlotBackend(runtime)
        backend.write_firmware("B", extracted_dir)
        backend.mark_slot_bootable("B")
        backend.mark_slot_successful("B")

        state = load_device_state(runtime)
        state.ota_state = "IDLE"
        save_device_state(state, runtime)
        Bootloader(runtime).save(default_bootloader_env())

        return {"ok": True, "message": "Device reset to initial state.", "state": self.get_full_status()}

    def recent_logs(self, n: int = 50) -> list[dict]:
        log_path = self.runtime_dir / "logs" / "ota.log"
        if not log_path.exists():
            return []
        lines = log_path.read_text(encoding="utf-8").splitlines()[-n:]
        entries: list[dict] = []
        for line in lines:
            if not line.strip():
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return entries
