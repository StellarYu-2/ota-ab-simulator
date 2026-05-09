from __future__ import annotations

from typing import Any
from urllib.parse import urljoin

import requests

from client.ota_client.models import FirmwareManifest, LatestFirmwareResponse


class OTAApiError(RuntimeError):
    pass


class APIClient:
    def __init__(self, base_url: str, timeout: float = 15.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def absolute_url(self, path_or_url: str) -> str:
        if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
            return path_or_url
        return urljoin(self.base_url + "/", path_or_url.lstrip("/"))

    def _request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        url = self.absolute_url(path)
        try:
            response = requests.request(method, url, timeout=self.timeout, **kwargs)
        except requests.RequestException as exc:
            raise OTAApiError(f"request failed: {url}: {exc}") from exc
        if response.status_code >= 400:
            raise OTAApiError(f"server returned {response.status_code}: {response.text}")
        return response

    def latest(self, device_type: str, current_version: str) -> LatestFirmwareResponse:
        response = self._request(
            "GET",
            "/api/v1/firmwares/latest",
            params={"device_type": device_type, "current_version": current_version},
        )
        return LatestFirmwareResponse(**response.json())

    def manifest(self, version: str) -> FirmwareManifest:
        response = self._request("GET", f"/api/v1/firmwares/{version}/manifest")
        return FirmwareManifest(**response.json())

    def firmwares(self) -> list[dict[str, Any]]:
        response = self._request("GET", "/api/v1/firmwares")
        return response.json()

    def post_event(self, device_id: str, payload: dict[str, Any]) -> None:
        self._request("POST", f"/api/v1/devices/{device_id}/events", json=payload)
