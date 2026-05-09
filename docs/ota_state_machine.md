# OTA 状态机

## 正常升级流程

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

关键变更：

- 固件 zip 从 `/api/v1/firmwares/{version}/download` 下载。
- Zip 解压到 `client/device_runtime/downloads/{version}/`。
- 对 manifest 中每个文件校验 size、MD5 和 SHA256。
- 目标分区标记为 `bootable=true`、`successful=false`。
- Reboot 将 `active_slot` 切换为目标分区。
- 健康检查通过后，目标分区标记为成功，并更新 `last_good_slot`。

## 校验失败流程

任何文件缺失或 size、MD5、SHA256 不匹配时：

```text
VERIFYING -> FAILED_CHECKSUM
```

Client 不会写入目标分区，不会改变 `active_slot`，记录 `CHECKSUM_FAILED` 事件，并以明确错误信息退出。

## 健康检查失败流程

使用 `--simulate-fail` 参数时：

```text
HEALTH_CHECKING
-> BOOT_FAILED
-> ROLLING_BACK
-> ROLLBACK_SUCCESS
```

最终状态：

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

回滚操作同时更新 `bootloader_env.json` 和 `state.json`。
