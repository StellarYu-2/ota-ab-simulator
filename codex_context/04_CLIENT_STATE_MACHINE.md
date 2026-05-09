# Client CLI 与 OTA 状态机

## CLI 命令

必须实现以下命令：

```bash
ota-client status
ota-client check-update --server http://localhost:8000
ota-client upgrade --server http://localhost:8000 --target-slot A
ota-client upgrade --server http://localhost:8000 --target-slot A --simulate-fail
ota-client logs
```

如果 Typer console script 未安装，也必须支持：

```bash
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
python -m client.ota_client.main logs
```

## status 输出

status 必须展示：

- Device ID
- Device Type
- Active Slot
- Current Version
- Last Good Slot
- OTA State
- Slot A version / bootable / successful / health
- Slot B version / bootable / successful / health

推荐使用 rich table。

## check-update 行为

执行 `ota-client check-update --server http://localhost:8000` 流程：

1. 读取本地 state。
2. 请求 Server latest API。
3. 如果有更新，输出：`Update available: 1.0.0 -> 1.1.0`
4. 如果没有更新，输出：`No update available. Current version is already latest.`
5. 上报事件。

## upgrade 行为

执行 `ota-client upgrade --server http://localhost:8000 --target-slot A` 必须执行完整 OTA 状态机。

- 如果当前 active_slot 是 B，target_slot 应为 A。
- 如果用户传入的 target_slot 等于 active_slot，应拒绝，并提示：`Refusing to write active slot.`
- 如果未传 target-slot，可以默认选择 inactive slot。

## --simulate-fail 行为

含义：

1. 下载成功。
2. 校验成功。
3. 写入 A 成功。
4. 模拟 reboot 到 A。
5. 健康检查失败。
6. 自动回滚到 B。

必须真实修改 state。

## OTA 状态

实现状态常量或 enum：

```text
IDLE
CHECKING_UPDATE
DOWNLOADING
VERIFYING
WRITING_SLOT
PENDING_REBOOT
BOOTING_NEW_SLOT
HEALTH_CHECKING
SUCCESS
FAILED_CHECKSUM
WRITE_FAILED
BOOT_FAILED
ROLLING_BACK
ROLLBACK_SUCCESS
ERROR
```

## 正常状态流转

```text
IDLE
-> CHECKING_UPDATE
-> DOWNLOADING
-> VERIFYING
-> WRITING_SLOT
-> PENDING_REBOOT
-> BOOTING_NEW_SLOT
-> HEALTH_CHECKING
-> SUCCESS
```

## 失败回滚状态流转

```text
IDLE
-> CHECKING_UPDATE
-> DOWNLOADING
-> VERIFYING
-> WRITING_SLOT
-> PENDING_REBOOT
-> BOOTING_NEW_SLOT
-> HEALTH_CHECKING
-> BOOT_FAILED
-> ROLLING_BACK
-> ROLLBACK_SUCCESS
```

## 关键状态变更

### 写入 A 前

```json
{
  "active_slot": "B",
  "last_good_slot": "B",
  "current_version": "1.0.0"
}
```

### 写入 A 后

```json
{
  "slots": {
    "A": {
      "version": "1.1.0",
      "bootable": true,
      "successful": false,
      "health": "unknown"
    }
  }
}
```

### 模拟 reboot 到 A 后

```json
{
  "active_slot": "A",
  "current_version": "1.1.0",
  "ota_state": "HEALTH_CHECKING"
}
```

### 健康检查成功后

```json
{
  "active_slot": "A",
  "last_good_slot": "A",
  "current_version": "1.1.0",
  "ota_state": "SUCCESS",
  "slots": {
    "A": {
      "version": "1.1.0",
      "bootable": true,
      "successful": true,
      "health": "ok"
    }
  }
}
```

### 健康检查失败并回滚后

```json
{
  "active_slot": "B",
  "last_good_slot": "B",
  "current_version": "1.0.0",
  "ota_state": "ROLLBACK_SUCCESS",
  "slots": {
    "A": {
      "version": "1.1.0",
      "bootable": true,
      "successful": false,
      "health": "failed"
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

## 下载和校验要求

Client 从 Server 下载 zip 后：

1. 保存到 `client/device_runtime/downloads/firmware-1.1.0.zip`
2. 解压到 `client/device_runtime/downloads/1.1.0/`
3. 根据 manifest 校验每个文件的 md5、sha256、size

所有文件都通过才允许写入 slot。

如果校验失败：

- ota_state = FAILED_CHECKSUM
- 不写 A
- 不切换 active_slot
- 上报 CHECKSUM_FAILED
- CLI 返回非零退出或明确失败提示

## 本地日志

Client 应写本地日志 `client/device_runtime/logs/ota.log`。

日志中至少包含：

- timestamp
- event
- message
- version
- slot
