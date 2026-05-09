from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class DeviceRecord(BaseModel):
    device_id: str
    device_type: str = "smart-camera-v1"
    active_slot: str | None = None
    current_version: str | None = None
    last_event: str
    last_status: str
    last_seen: str
    from_version: Optional[str] = None
    to_version: Optional[str] = None
    target_slot: Optional[str] = None
    message: str = ""
