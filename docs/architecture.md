# 架构设计

## 为什么采用 C/S 架构

OTA 系统天然分为发布系统和设备端代理两部分。Server 负责管理固件、记录设备事件；Client 负责管理当前启动分区、本地健康状态、bootloader 状态和回滚策略。

这种边界划分使模拟器贴近真实 OTA 架构：

- Server 负责发布固件、清单、下载、事件和仪表盘。
- Client 负责版本检查、下载、校验、分区写入、重启、健康检查、提交和回滚。
- Web console 只是浏览器控制台外壳；后端 simulator 端点复用 HTTP `APIClient + OTAStateMachine`，不会绕过 Server API 直接读取固件仓库完成升级。

Server 从不写入设备分区，因为真实设备不会被 OTA 发布基础设施直接挂载。分区写入是设备端代理的职责。

## 模块职责

Server：

- `server/app/main.py`：创建 FastAPI app，注册路由和仪表盘。
- `server/app/api/firmware_routes.py`：最新版本、清单、下载、摘要。
- `server/app/api/device_routes.py`：设备最新状态。
- `server/app/api/event_routes.py`：事件接收和查询。
- `server/app/services/firmware_service.py`：扫描仓库、版本比较、生成下载 zip。
- `server/app/services/manifest_service.py`：生成清单。
- `server/app/services/device_service.py`：聚合设备最新状态。

Client：

- `client/ota_client/main.py`：CLI 入口。
- `client/ota_client/api_client.py`：服务端 HTTP API 调用。
- `client/ota_client/checksum.py`：MD5/SHA256 校验。
- `client/ota_client/downloader.py`：Zip 下载和解压。
- `client/ota_client/backends/filesystem_backend.py`：安全的分区模拟。
- `client/ota_client/state_machine.py`：OTA 流程。
- `client/ota_client/reporter.py`：本地日志和服务端事件上报。
- `client/ota_client/bootloader.py`：模拟 bootloader 环境。

## 架构图

```mermaid
flowchart LR
  Server[OTA Server] --> Repo[server/firmware_repo]
  Server --> Events[server/data/events.jsonl]
  Server --> UI[Dashboard]
  Client[OTA Client] --> Server
  Client --> State[state.json]
  Client --> Boot[bootloader_env.json]
  Client --> Backend[SlotBackend]
  Backend --> A[partition A]
  Backend --> B[partition B]
```

## SlotBackend 抽象

状态机依赖 `SlotBackend` 接口，而不是硬编码的分区文件夹路径。默认的 `FileSystemSlotBackend` 将 A 和 B 映射到 `client/device_runtime/partitions` 下的目录。它将解压后的固件文件复制到目标分区，读取 `VERSION` 文件，标记可启动/升级成功状态，并支持将 `active_slot` 恢复到 `last_good_slot`。

`LoopDeviceSlotBackend` 和 `BlockDeviceSlotBackend` 是禁用的安全骨架，仅用于文档说明扩展点，避免默认情况下可能发生的破坏性块设备写入。

## Bootloader 模拟器

`bootloader_env.json` 记录以下字段：

```json
{
  "boot_slot": "B",
  "pending_slot": null,
  "last_good_slot": "B",
  "boot_attempts_left": 0
}
```

升级成功时，bootloader 将目标分区提交为 `last_good_slot`。升级失败时，回滚将 `boot_slot` 恢复为 `last_good_slot`，同时后端将 `state.json` 恢复到同一个分区。这一机制保护了最后一次正常启动的配置。
