# API 与数据契约

## Server API

必须实现以下接口：

```text
GET  /health
GET  /api/v1/firmwares/latest?device_type=smart-camera-v1&current_version=1.0.0
GET  /api/v1/firmwares/{version}/manifest
GET  /api/v1/firmwares/{version}/download
POST /api/v1/devices/{device_id}/events
GET  /api/v1/devices/{device_id}
GET  /api/v1/events
GET  /dashboard
```

### GET /health

返回：

```json
{"status": "ok"}
```

### GET /api/v1/firmwares/latest

Query 参数：

- `device_type`
- `current_version`

如果有更新：

```json
{
  "update_available": true,
  "version": "1.1.0",
  "manifest_url": "/api/v1/firmwares/1.1.0/manifest",
  "download_url": "/api/v1/firmwares/1.1.0/download"
}
```

如果没有更新：

```json
{
  "update_available": false,
  "version": "1.1.0",
  "manifest_url": null,
  "download_url": null
}
```

版本比较请使用简单语义版本比较，不要用字符串直接比较。

### GET /api/v1/firmwares/{version}/manifest

返回 manifest。示例：

```json
{
  "version": "1.1.0",
  "device_type": "smart-camera-v1",
  "release_notes": "Dummy firmware for A/B OTA simulation",
  "files": [
    {"path": "rootfs.img", "size": 1024, "md5": "xxx", "sha256": "yyy"},
    {"path": "app.bin", "size": 512, "md5": "xxx", "sha256": "yyy"},
    {"path": "VERSION", "size": 5, "md5": "xxx", "sha256": "yyy"}
  ],
  "created_at": "2026-05-09T00:00:00Z",
  "min_supported_version": "1.0.0"
}
```

### GET /api/v1/firmwares/{version}/download

返回该版本固件包。

推荐实现方式：Server 将 `server/firmware_repo/{version}/` 下除了 manifest 之外的文件打包成 zip。返回 zip 文件。Client 下载后解压到 `client/device_runtime/downloads/{version}/`。

也可以包含 manifest，但 Client 应以 Server manifest 接口返回内容为准。

### POST /api/v1/devices/{device_id}/events

请求示例：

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

Server 应补充 timestamp，并写入 `server/data/events.jsonl`。

写入 JSONL 示例：

```json
{"ts":"2026-05-09T12:00:01Z","event_type":"CHECKSUM_VERIFIED","device_id":"demo-device-001","device_type":"smart-camera-v1","from_version":"1.0.0","to_version":"1.1.0","active_slot":"B","target_slot":"A","status":"success","message":"MD5 and SHA256 verified"}
```

### GET /api/v1/events

返回最近事件。支持 query 参数 `limit=50`。默认返回最近 50 条。

### GET /api/v1/devices/{device_id}

从事件日志聚合该 device 的最近状态。

返回示例：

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

如果没有事件，可以返回 404 或默认状态。

### GET /dashboard

简单 HTML 页面即可，不需要复杂前端。

Dashboard 至少显示：

- device_id
- event_type
- active_slot
- target_slot
- from_version
- to_version
- status
- message
- timestamp

可以使用 Jinja2 template。

## Client 本地 state.json

初始状态：

```json
{
  "device_id": "demo-device-001",
  "device_type": "smart-camera-v1",
  "active_slot": "B",
  "last_good_slot": "B",
  "current_version": "1.0.0",
  "ota_state": "IDLE",
  "slots": {
    "A": {
      "version": null,
      "bootable": false,
      "successful": false,
      "health": "unknown"
    },
    "B": {
      "version": "1.0.0",
      "bootable": true,
      "successful": true,
      "health": "ok"
    }
  }
}
```

## Client 本地 bootloader_env.json

初始状态：

```json
{
  "boot_slot": "B",
  "pending_slot": null,
  "last_good_slot": "B",
  "boot_attempts_left": 0
}
```

## 事件类型建议

请尽量使用以下事件名：

```text
CHECK_UPDATE_STARTED
UPDATE_AVAILABLE
NO_UPDATE_AVAILABLE
DOWNLOAD_STARTED
DOWNLOAD_COMPLETED
VERIFY_STARTED
CHECKSUM_VERIFIED
CHECKSUM_FAILED
WRITE_SLOT_STARTED
WRITE_SLOT_COMPLETED
REBOOT_STARTED
BOOT_SLOT_CHANGED
HEALTH_CHECK_STARTED
HEALTH_CHECK_PASSED
HEALTH_CHECK_FAILED
SUCCESS
ROLLBACK_STARTED
ROLLBACK_SUCCESS
ROLLBACK_FAILED
ERROR
```

## 固件仓库

Server 目录结构：

```text
server/firmware_repo/
  1.0.0/
    rootfs.img
    app.bin
    VERSION
    manifest.json
  1.1.0/
    rootfs.img
    app.bin
    VERSION
    manifest.json
```

请实现脚本 `python scripts/init_demo_data.py`，它应：

1. 创建 `server/firmware_repo/1.0.0`。
2. 创建 `server/firmware_repo/1.1.0`。
3. 写 dummy `rootfs.img`、`app.bin`、`VERSION`。
4. 生成 manifest。
5. 创建 `server/data/events.jsonl`。
6. 初始化 client device runtime。
