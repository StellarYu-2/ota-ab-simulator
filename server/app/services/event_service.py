from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from server.app.models.event import DeviceEvent, DeviceEventIn


class EventService:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.events_path = self.data_dir / "events.jsonl"

    def append(self, event_in: DeviceEventIn) -> DeviceEvent:
        payload = event_in.model_dump()
        payload["ts"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        event = DeviceEvent(**payload)
        with self.events_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event.model_dump(), sort_keys=True) + "\n")
        return event

    def recent(self, limit: int = 50) -> list[DeviceEvent]:
        if not self.events_path.exists():
            return []
        lines = self.events_path.read_text(encoding="utf-8").splitlines()
        events: list[DeviceEvent] = []
        for line in lines[-limit:]:
            if not line.strip():
                continue
            events.append(DeviceEvent(**json.loads(line)))
        return list(reversed(events))
