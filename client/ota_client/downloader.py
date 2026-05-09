from __future__ import annotations

from pathlib import Path
import zipfile

import requests


class DownloadError(RuntimeError):
    pass


class Downloader:
    def __init__(self, timeout: float = 60.0):
        self.timeout = timeout

    def download(self, url: str, destination_dir: Path, filename: str | None = None) -> Path:
        destination_dir.mkdir(parents=True, exist_ok=True)
        target_name = filename or url.rstrip("/").split("/")[-1] or "firmware.bin"
        target = destination_dir / target_name
        tmp_target = target.with_suffix(target.suffix + ".tmp")

        try:
            with requests.get(url, stream=True, timeout=self.timeout) as response:
                if response.status_code >= 400:
                    raise DownloadError(f"download failed with HTTP {response.status_code}: {url}")
                with tmp_target.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        if chunk:
                            handle.write(chunk)
        except requests.RequestException as exc:
            raise DownloadError(f"download failed: {url}: {exc}") from exc

        tmp_target.replace(target)
        return target

    def download_firmware_zip(self, url: str, destination_dir: Path, version: str) -> Path:
        return self.download(url, destination_dir, f"firmware-{version}.zip")

    def extract_zip(self, zip_path: Path, destination_dir: Path) -> Path:
        destination_dir.mkdir(parents=True, exist_ok=True)
        base = destination_dir.resolve()
        with zipfile.ZipFile(zip_path) as archive:
            for member in archive.infolist():
                target = (base / member.filename).resolve()
                if base not in target.parents and target != base:
                    raise DownloadError(f"zip member escapes destination: {member.filename}")
            archive.extractall(base)
        return destination_dir
