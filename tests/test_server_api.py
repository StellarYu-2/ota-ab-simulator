from __future__ import annotations

import json

from fastapi.testclient import TestClient

from server.app.core.config import Settings
from server.app.main import create_app
from server.app.services.manifest_service import ManifestService


def _make_firmware(repo, version):
    version_dir = repo / version
    version_dir.mkdir(parents=True)
    (version_dir / "VERSION").write_text(f"{version}\n", encoding="utf-8")
    (version_dir / "rootfs.img").write_bytes(f"rootfs {version}".encode("utf-8"))
    (version_dir / "app.bin").write_bytes(f"app {version}".encode("utf-8"))
    manifest = ManifestService().build_manifest(version_dir, version=version)
    ManifestService().write_manifest(manifest, version_dir / "manifest.json")
    return manifest


def test_server_firmware_and_event_api(tmp_path):
    firmware_repo = tmp_path / "firmware_repo"
    data_dir = tmp_path / "data"
    firmware_repo.mkdir()
    data_dir.mkdir()
    manifest = _make_firmware(firmware_repo, "1.1.0")

    app = create_app(
        Settings(
            root_dir=tmp_path,
            firmware_repo=firmware_repo,
            data_dir=data_dir,
            public_base_url="http://testserver",
        )
    )
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}

    latest = client.get(
        "/api/v1/firmwares/latest",
        params={"device_type": "smart-camera-v1", "current_version": "1.0.0"},
    )
    assert latest.status_code == 200
    assert latest.json() == {
        "update_available": True,
        "version": "1.1.0",
        "manifest_url": "/api/v1/firmwares/1.1.0/manifest",
        "download_url": "/api/v1/firmwares/1.1.0/download",
    }

    manifest_response = client.get("/api/v1/firmwares/1.1.0/manifest")
    assert manifest_response.status_code == 200
    assert manifest_response.json()["files"][0]["sha256"] == manifest.files[0].sha256

    download = client.get("/api/v1/firmwares/1.1.0/download")
    assert download.status_code == 200
    assert download.content.startswith(b"PK")

    event = {
        "event_type": "CHECKSUM_VERIFIED",
        "device_id": "demo-device-001",
        "device_type": "smart-camera-v1",
        "from_version": "1.0.0",
        "to_version": "1.1.0",
        "active_slot": "B",
        "target_slot": "A",
        "status": "success",
        "message": "MD5 and SHA256 verified",
    }
    posted = client.post("/api/v1/devices/demo-device-001/events", json=event)
    assert posted.status_code == 200
    assert posted.json()["ts"]

    recent = client.get("/api/v1/events")
    assert recent.status_code == 200
    assert recent.json()[0]["event_type"] == "CHECKSUM_VERIFIED"

    device = client.get("/api/v1/devices/demo-device-001")
    assert device.status_code == 200
    assert device.json()["current_version"] == "1.1.0"

    events_path = data_dir / "events.jsonl"
    assert events_path.exists()
    assert json.loads(events_path.read_text(encoding="utf-8").splitlines()[0])["event_type"] == "CHECKSUM_VERIFIED"

    dashboard = client.get("/dashboard")
    assert dashboard.status_code == 200
    assert "最近事件" in dashboard.text
    assert "导入固件" in dashboard.text

    imported = client.post(
        "/api/v1/firmwares/import",
        json={
            "version": "1.2.0",
            "device_type": "smart-camera-v1",
            "release_notes": "dashboard import test",
            "rootfs_text": "new rootfs",
            "app_text": "new app",
        },
    )
    assert imported.status_code == 200
    assert imported.json()["manifest"]["version"] == "1.2.0"
    assert (firmware_repo / "1.2.0" / "rootfs.img").exists()


def test_event_report_payload(tmp_path):
    firmware_repo = tmp_path / "firmware_repo"
    data_dir = tmp_path / "data"
    firmware_repo.mkdir()
    data_dir.mkdir()
    _make_firmware(firmware_repo, "1.1.0")
    client = TestClient(create_app(Settings(tmp_path, firmware_repo, data_dir)))

    payload = {
        "event_type": "SUCCESS",
        "device_id": "demo-device-001",
        "device_type": "smart-camera-v1",
        "from_version": "1.0.0",
        "to_version": "1.1.0",
        "active_slot": "A",
        "target_slot": "A",
        "status": "success",
        "message": "Upgrade completed",
    }
    response = client.post("/api/v1/devices/demo-device-001/events", json=payload)

    assert response.status_code == 200
    body = response.json()
    for field in [
        "event_type",
        "device_id",
        "from_version",
        "to_version",
        "active_slot",
        "target_slot",
        "status",
        "message",
    ]:
        assert body[field] == payload[field]
