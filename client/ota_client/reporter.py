from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from client.ota_client.api_client import APIClient, OTAApiError
from client.ota_client.models import DEFAULT_DEVICE_TYPE, runtime_dir_from_env


class Reporter:
    def __init__(
        self,
        server_url: str | None,
        device_id: str,
        device_type: str = DEFAULT_DEVICE_TYPE,
        runtime_dir: Path | None = None,
    ):
        self.server_url = server_url.rstrip("/") if server_url else None
        self.device_id = device_id
        self.device_type = device_type
        self.runtime_dir = runtime_dir_from_env(runtime_dir)
        self.log_dir = self.runtime_dir / "logs"
        self.log_path = self.log_dir / "ota.log"
        self.api = APIClient(self.server_url) if self.server_url else None

    def report(
        self,
        event_type: str,
        status: str = "info",
        message: str = "",
        from_version: str | None = None,
        to_version: str | None = None,
        active_slot: str | None = None,
        target_slot: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        payload = {
            "event_type": event_type,
            "device_id": self.device_id,
            "device_type": self.device_type,
            "from_version": from_version,
            "to_version": to_version,
            "active_slot": active_slot,
            "target_slot": target_slot,
            "status": status,
            "message": message,
            "metadata": metadata or {},
        }
        self._write_local(payload)

        if self.api is None:
            return
        try:
            self.api.post_event(self.device_id, payload)
        except OTAApiError as exc:
            self._write_local(
                {
                    "event_type": "EVENT_REPORT_WARNING",
                    "device_id": self.device_id,
                    "device_type": self.device_type,
                    "from_version": from_version,
                    "to_version": to_version,
                    "active_slot": active_slot,
                    "target_slot": target_slot,
                    "status": "warning",
                    "message": f"server event report failed: {exc}",
                    "metadata": {"original_event_type": event_type},
                }
            )

    def _write_local(self, payload: dict[str, Any]) -> None:
        self.log_dir.mkdir(parents=True, exist_ok=True)
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "event": payload.get("event_type"),
            "message": payload.get("message", ""),
            "version": payload.get("to_version") or payload.get("from_version"),
            "slot": payload.get("target_slot") or payload.get("active_slot"),
            **payload,
        }
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
