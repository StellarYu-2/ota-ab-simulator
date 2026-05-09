# API

## `GET /health`

Response:

```json
{"status": "ok"}
```

## `GET /api/v1/firmwares/latest`

Query:

- `device_type`: example `smart-camera-v1`.
- `current_version`: example `1.0.0`.

Update response:

```json
{
  "update_available": true,
  "version": "1.1.0",
  "manifest_url": "/api/v1/firmwares/1.1.0/manifest",
  "download_url": "/api/v1/firmwares/1.1.0/download"
}
```

No-update response:

```json
{
  "update_available": false,
  "version": "1.1.0",
  "manifest_url": null,
  "download_url": null
}
```

Errors: no matching firmware returns `update_available=false` with `version=null`.

## `GET /api/v1/firmwares/{version}/manifest`

Response:

```json
{
  "version": "1.1.0",
  "device_type": "smart-camera-v1",
  "release_notes": "Dummy firmware for A/B OTA simulation",
  "files": [
    {"path": "rootfs.img", "size": 1024, "md5": "xxx", "sha256": "yyy"},
    {"path": "app.bin", "size": 512, "md5": "xxx", "sha256": "yyy"},
    {"path": "VERSION", "size": 6, "md5": "xxx", "sha256": "yyy"}
  ],
  "created_at": "2026-05-09T00:00:00Z",
  "min_supported_version": "1.0.0"
}
```

Errors: `404` when the version or device type is unavailable.

## `GET /api/v1/firmwares/{version}/download`

Returns `firmware-{version}.zip` containing files from
`server/firmware_repo/{version}` excluding `manifest.json`.

Errors: `404` when the version is unavailable.

## `POST /api/v1/devices/{device_id}/events`

Request:

```json
{
  "event_type": "CHECKSUM_VERIFIED",
  "device_id": "demo-device-001",
  "device_type": "smart-camera-v1",
  "from_version": "1.0.0",
  "to_version": "1.1.0",
  "active_slot": "B",
  "target_slot": "A",
  "status": "success",
  "message": "MD5 and SHA256 verified"
}
```

Response includes `ts`, the server timestamp. Events are appended to
`server/data/events.jsonl`.

Errors: `400` when path and body `device_id` differ.

## `GET /api/v1/devices/{device_id}`

Response:

```json
{
  "device_id": "demo-device-001",
  "device_type": "smart-camera-v1",
  "active_slot": "A",
  "current_version": "1.1.0",
  "last_event": "SUCCESS",
  "last_status": "success"
}
```

Errors: `404` if the device has no recorded events.

## `GET /api/v1/events`

Query:

- `limit`: default `50`.

Returns recent events, newest first.

## `GET /dashboard`

Server-rendered HTML dashboard showing devices, firmware, and recent events.
