from __future__ import annotations

from fastapi import APIRouter, Request, UploadFile, File, Form
from fastapi.responses import FileResponse

from server.app.models.firmware import (
    FirmwareImportRequest,
    FirmwareImportResponse,
    FirmwareManifest,
    FirmwareSummary,
    FirmwareUploadResponse,
    LatestFirmwareResponse,
)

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


@router.post("/import", response_model=FirmwareImportResponse)
def import_firmware(request: Request, payload: FirmwareImportRequest) -> FirmwareImportResponse:
    manifest = request.app.state.firmware_service.import_dummy_firmware(payload)
    return FirmwareImportResponse(
        ok=True,
        message=f"Imported dummy firmware {manifest.version}",
        manifest=manifest,
    )


@router.post("/upload", response_model=FirmwareUploadResponse)
async def upload_firmware(
    request: Request,
    version: str = Form(...),
    device_type: str = Form("smart-camera-v1"),
    files: list[UploadFile] = File(...),
) -> FirmwareUploadResponse:
    file_data: list[tuple[str, bytes]] = []
    for f in files:
        data = await f.read()
        if data:
            file_data.append((f.filename or f.name, data))
    return request.app.state.firmware_service.upload_firmware_files(
        version=version,
        device_type=device_type,
        files=file_data,
    )
