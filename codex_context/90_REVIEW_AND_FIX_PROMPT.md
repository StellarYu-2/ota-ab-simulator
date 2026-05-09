# 审查与修复提示词

请检查当前 `ota-ab-simulator` 项目是否满足所有验收条件，并直接修复不满足的地方。不要只给建议，请直接修改代码、测试、文档和脚本。

## 架构检查

请检查：

1. 是否真正是 C/S 架构？
2. Client 是否通过 HTTP 获取 latest、manifest 和 firmware？
3. Client 是否没有直接读取 `server/firmware_repo`？
4. Server 是否负责 firmware repo、manifest、download、events、dashboard？
5. Client 是否负责 OTA Agent 行为？
6. 是否实现 SlotBackend 抽象？
7. 状态机是否依赖 SlotBackend，而不是直接写死文件夹路径？
8. 是否默认只启用 FileSystemSlotBackend？
9. LoopDeviceSlotBackend 和 BlockDeviceSlotBackend 是否只是安全骨架或文档？
10. 是否默认禁止真实磁盘写入？

## 功能检查

请检查：

1. `make init` 是否能初始化 demo 数据？
2. `make server` 是否能启动 FastAPI Server？
3. `/health` 是否返回 `{"status":"ok"}`？
4. `ota-client status` 是否能显示当前状态？
5. 初始状态是否是：active_slot=B、current_version=1.0.0、last_good_slot=B、A 不可启动、B successful？
6. `check-update` 是否能发现 1.1.0？
7. `upgrade --target-slot A` 是否能正常升级？
8. 正常升级后是否是：active_slot=A、current_version=1.1.0、last_good_slot=A、A.successful=true、ota_state=SUCCESS？
9. `upgrade --target-slot A --simulate-fail` 是否真的回滚？
10. 失败回滚后是否是：active_slot=B、current_version=1.0.0、last_good_slot=B、B.successful=true、A.successful=false、A.health=failed、ota_state=ROLLBACK_SUCCESS？

## 校验检查

请检查：

1. 是否同时校验 MD5 和 SHA256？
2. 是否校验文件 size？
3. 校验失败后是否阻止写入 slot？
4. 校验失败后是否不会修改 active_slot？
5. 校验失败后是否上报或记录 CHECKSUM_FAILED？

## 事件和日志检查

请检查：

1. Server 是否写入 `server/data/events.jsonl`？
2. Client 是否写入 `client/device_runtime/logs/ota.log`？
3. 每个关键阶段是否上报事件？
4. Dashboard 是否展示最近事件？
5. Event report 失败是否不会破坏本地 OTA 流程？

## 测试检查

请检查 pytest 是否覆盖：

- test_checksum_success
- test_checksum_failure
- test_write_to_inactive_slot
- test_successful_upgrade_switches_B_to_A
- test_failed_health_check_rolls_back_to_B
- test_no_update_when_version_is_latest
- test_event_report_payload

请运行或确保 `make test` 可以通过。

## 文档检查

请检查 README 是否包含：

- Project Overview
- Features
- Architecture
- A/B Slot Model
- OTA State Machine
- Quick Start
- Normal Upgrade Demo
- Failed Upgrade and Rollback Demo
- API Reference
- Testing
- AI Assisted Development
- Productionization Roadmap
- Safety Notes
- Limitations
- Future Work

请检查 docs 是否包含：

- docs/architecture.md
- docs/api.md
- docs/ota_state_machine.md
- docs/productionization.md
- docs/test_report.md
- docs/ai/AI_ASSISTED_DEVELOPMENT.md
- docs/ai/prompts.md
- docs/ai/problem_solving_log.md

## Makefile 检查

请确保以下命令存在且可用：

- make init
- make reset
- make server
- make demo-success
- make demo-fail
- make test
- make lint

## 兼容性检查

请确保在未安装 console script 的情况下，也可以使用：

```bash
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
python -m client.ota_client.main logs
```

## 最终目标

请修复到以下命令可以作为演示流程：

终端 1：

```bash
make init
make server
```

终端 2：

```bash
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main status
```

失败回滚：

```bash
make reset
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
python -m client.ota_client.main status
```

测试：

```bash
make test
```

如果发现实现与需求不一致，请直接修复。
