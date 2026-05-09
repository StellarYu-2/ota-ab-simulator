# 测试与验收标准

## pytest 要求

请使用 pytest，至少实现以下测试：

```text
test_checksum_success
test_checksum_failure
test_write_to_inactive_slot
test_successful_upgrade_switches_B_to_A
test_failed_health_check_rolls_back_to_B
test_no_update_when_version_is_latest
test_event_report_payload
```

可以使用 `tmp_path` 创建临时 runtime，避免测试污染真实 `client/device_runtime`。

## 测试重点

### test_checksum_success

- 创建 dummy 文件。
- 计算 md5/sha256。
- manifest 与文件一致。
- verify 返回 True。

### test_checksum_failure

- 创建 dummy 文件。
- manifest 使用错误 sha256。
- verify 返回 False 或抛出明确异常。
- 状态机不能继续写入 slot。

### test_write_to_inactive_slot

- 初始 active_slot=B。
- target_slot=A。
- 写入 dummy firmware。
- A/VERSION 存在。
- B 未被修改。

### test_successful_upgrade_switches_B_to_A

- 初始 B/1.0.0。
- Server mock 或本地假 API 返回 1.1.0。
- 状态机执行成功升级。
- 最终：active_slot = A、current_version = 1.1.0、last_good_slot = A、A.successful = true、ota_state = SUCCESS。

### test_failed_health_check_rolls_back_to_B

- 初始 B/1.0.0。
- 执行升级并 simulate_fail=True。
- 最终：active_slot = B、current_version = 1.0.0、last_good_slot = B、B.successful = true、A.successful = false、A.health = failed、ota_state = ROLLBACK_SUCCESS。

### test_no_update_when_version_is_latest

- current_version=1.1.0。
- Server latest=1.1.0。
- update_available=false。

### test_event_report_payload

- 构造事件。
- 检查字段包含：event_type、device_id、from_version、to_version、active_slot、target_slot、status、message。

## Makefile 要求

必须支持：

```bash
make init
make reset
make server
make demo-success
make demo-fail
make test
make lint
```

`make lint` 可以使用 ruff。如果不配置 ruff，也要保证命令不会让项目无法使用。

## 演示脚本

### scripts/demo_success.sh

```bash
#!/usr/bin/env bash
set -e

python scripts/reset_device.py

python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main status
```

### scripts/demo_fail_rollback.sh

```bash
#!/usr/bin/env bash
set -e

python scripts/reset_device.py

python -m client.ota_client.main status
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
python -m client.ota_client.main status
```

## 最终验收命令

### 初始化

```bash
make init
```

应创建：

- server/firmware_repo/1.0.0
- server/firmware_repo/1.1.0
- server/data/events.jsonl
- client/device_runtime/state.json
- client/device_runtime/bootloader_env.json
- client/device_runtime/partitions/A
- client/device_runtime/partitions/B

### 启动 Server

```bash
make server
```

应启动 http://localhost:8000。

### Health check

```bash
curl http://localhost:8000/health
```

返回：

```json
{"status": "ok"}
```

### 正常升级

```bash
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main status
```

最终 status 应显示：

```text
Active Slot: A
Current Version: 1.1.0
OTA State: SUCCESS
```

### 失败回滚

```bash
make reset
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
python -m client.ota_client.main status
```

最终 status 应显示：

```text
Active Slot: B
Current Version: 1.0.0
OTA State: ROLLBACK_SUCCESS
```

CLI 中必须出现：

```text
[ROLLBACK] Slot A boot failed. Rolling back to slot B version 1.0.0.
```

### 测试

```bash
make test
```

必须通过。

## 失败不可接受的情况

以下情况视为不合格：

- Client 直接读取 server/firmware_repo，没有通过 HTTP。
- 只校验 MD5，没有校验 SHA256。
- 校验失败后仍然写入 A。
- `--simulate-fail` 只是打印 rollback，没有修改 state。
- 失败后 active_slot 仍然是 A。
- 成功后 last_good_slot 没有更新为 A。
- 没有 C/S 架构。
- 没有 AI 辅助开发记录。
- README 不说明生产化路径。
- 默认操作真实磁盘。
