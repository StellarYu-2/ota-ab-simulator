# API 文档

## `GET /health`

响应：

```json
{"status": "ok"}
```

## `GET /api/v1/firmwares/latest`

查询参数：

- `device_type`：例如 `smart-camera-v1`。
- `current_version`：例如 `1.0.0`。

有更新时响应：

```json
{
  "update_available": true,
  "version": "1.1.0",
  "manifest_url": "/api/v1/firmwares/1.1.0/manifest",
  "download_url": "/api/v1/firmwares/1.1.0/download"
}
```

无更新时响应：

```json
{
  "update_available": false,
  "version": "1.1.0",
  "manifest_url": null,
  "download_url": null
}
```

错误处理：找不到匹配固件时返回 `update_available=false`，`version=null`。

## `GET /api/v1/firmwares/{version}/manifest`

响应：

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

错误处理：版本或设备类型不可用时返回 `404`。

## `GET /api/v1/firmwares/{version}/download`

返回 `firmware-{version}.zip`，包含 `server/firmware_repo/{version}` 目录下除 `manifest.json` 外的所有文件。

错误处理：版本不可用时返回 `404`。

## `POST /api/v1/devices/{device_id}/events`

请求体：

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

响应中包含服务端时间戳 `ts`。事件以 JSONL 格式追加到 `server/data/events.jsonl`。

错误处理：路径和请求体中的 `device_id` 不一致时返回 `400`。

## `GET /api/v1/devices/{device_id}`

响应：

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

错误处理：设备没有事件记录时返回 `404`。

## `GET /api/v1/events`

查询参数：

- `limit`：默认 `50`。

返回最近事件，按时间倒序排列。

## `GET /dashboard`

服务端渲染的 HTML 仪表盘，展示设备、固件和最近事件。
