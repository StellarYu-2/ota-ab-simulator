from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from server.app.models.event import DeviceEvent, DeviceEventIn

router = APIRouter(tags=["events"])


@router.post("/api/v1/devices/{device_id}/events", response_model=DeviceEvent)
def ingest_event(request: Request, device_id: str, event: DeviceEventIn) -> DeviceEvent:
    if event.device_id != device_id:
        raise HTTPException(status_code=400, detail="device_id in path and body must match")
    stored = request.app.state.event_service.append(event)
    request.app.state.device_service.record_event(stored)
    return stored


@router.get("/api/v1/events", response_model=list[DeviceEvent])
def recent_events(request: Request, limit: int = Query(50, ge=1, le=500)) -> list[DeviceEvent]:
    return request.app.state.event_service.recent(limit=limit)
