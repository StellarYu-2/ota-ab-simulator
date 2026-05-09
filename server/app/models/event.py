from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class DeviceEventIn(BaseModel):
    event_type: str
    device_id: str
    device_type: str = "smart-camera-v1"
    from_version: Optional[str] = None
    to_version: Optional[str] = None
    active_slot: Optional[str] = None
    target_slot: Optional[str] = None
    status: str = "info"
    message: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class DeviceEvent(DeviceEventIn):
    ts: str


class LegacyDeviceEventIn(BaseModel):
    device_id: str
    event_type: str
    status: str = "info"
    message: str = ""
    version: Optional[str] = None
    slot: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
