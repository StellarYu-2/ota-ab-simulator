from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from server.app.models.firmware import FirmwareManifest, FirmwareSummary, LatestFirmwareResponse

router = APIRouter(prefix="/api/v1/firmwares", tags=["firmware"])


@router.get("/latest", response_model=LatestFirmwareResponse)
def latest_firmware(
    request: Request,
    device_type: str = "smart-camera-v1",
    current_version: str = "0.0.0",
) -> LatestFirmwareResponse:
    return request.app.state.firmware_service.latest_response(device_type, current_version)


@router.get("/{version}/manifest", response_model=FirmwareManifest)
def firmware_manifest(request: Request, version: str, device_type: str | None = None) -> FirmwareManifest:
    if device_type:
        return request.app.state.firmware_service.get_manifest(version, device_type=device_type)
    return request.app.state.firmware_service.get_manifest(version)


@router.get("/{version}/download")
def download_firmware(request: Request, version: str) -> FileResponse:
    path = request.app.state.firmware_service.build_download_zip(version)
    return FileResponse(path, filename=path.name, media_type="application/octet-stream")


@router.get("", response_model=list[FirmwareSummary])
def list_firmware(request: Request) -> list[FirmwareSummary]:
    return request.app.state.firmware_service.summaries()
