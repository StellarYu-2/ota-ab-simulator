from __future__ import annotations

import json
from pathlib import Path

from server.app.models.device import DeviceRecord
from server.app.models.event import DeviceEvent


class DeviceService:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.devices_path = self.data_dir / "devices.json"

    def _load(self) -> dict[str, DeviceRecord]:
        if not self.devices_path.exists():
            return {}
        raw = json.loads(self.devices_path.read_text(encoding="utf-8"))
        return {device_id: DeviceRecord(**payload) for device_id, payload in raw.items()}

    def _save(self, devices: dict[str, DeviceRecord]) -> None:
        payload = {device_id: record.model_dump() for device_id, record in devices.items()}
        tmp_path = self.devices_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        tmp_path.replace(self.devices_path)

    def record_event(self, event: DeviceEvent) -> DeviceRecord:
        devices = self._load()
        current_version = event.to_version or event.from_version
        active_slot = event.active_slot or event.target_slot
        record = DeviceRecord(
            device_id=event.device_id,
            device_type=event.device_type,
            active_slot=active_slot,
            current_version=current_version,
            last_event=event.event_type,
            last_status=event.status,
            last_seen=event.ts,
            from_version=event.from_version,
            to_version=event.to_version,
            target_slot=event.target_slot,
            message=event.message,
        )
        devices[event.device_id] = record
        self._save(devices)
        return record

    def list_devices(self) -> list[DeviceRecord]:
        return sorted(self._load().values(), key=lambda item: item.last_seen, reverse=True)

    def get_device(self, device_id: str) -> DeviceRecord | None:
        return self._load().get(device_id)
