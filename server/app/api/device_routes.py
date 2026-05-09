from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from server.app.models.device import DeviceRecord

router = APIRouter(prefix="/api/v1/devices", tags=["devices"])


@router.get("", response_model=list[DeviceRecord])
def list_devices(request: Request) -> list[DeviceRecord]:
    return request.app.state.device_service.list_devices()


@router.get("/{device_id}", response_model=DeviceRecord)
def get_device(request: Request, device_id: str) -> DeviceRecord:
    record = request.app.state.device_service.get_device(device_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"device not found: {device_id}")
    return record
