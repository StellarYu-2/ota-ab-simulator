# 架构设计

## 总体架构

本项目采用 C/S 架构：

```text
OTA Server <----HTTP----> OTA Client CLI
```

## Server 职责

OTA Server 负责：

- 管理 firmware repo。
- 生成或读取 manifest。
- 提供最新版本查询。
- 提供 manifest 查询。
- 提供 firmware 下载。
- 接收设备事件。
- 存储事件日志。
- 提供 Web Dashboard。

Server 不负责写设备分区。

## Client 职责

OTA Client 模拟设备端 OTA Agent，负责：

- 读取本地设备状态。
- 调用 Server 检查更新。
- 下载固件。
- 校验 MD5/SHA256。
- 选择 inactive slot。
- 写入目标 slot。
- 设置 bootloader 环境。
- 模拟 reboot。
- 执行 health check。
- 成功后 commit。
- 失败后 rollback。
- 上报事件。

## SlotBackend 抽象

核心要求：不要把文件夹模拟逻辑写死进状态机。

状态机必须依赖统一接口：

```python
class SlotBackend:
    def get_active_slot(self) -> str: ...
    def get_inactive_slot(self) -> str: ...
    def read_slot_version(self, slot: str) -> str | None: ...
    def write_firmware(self, slot: str, firmware_path: str) -> None: ...
    def verify_slot(self, slot: str, manifest: dict) -> bool: ...
    def mark_slot_bootable(self, slot: str) -> None: ...
    def mark_slot_successful(self, slot: str) -> None: ...
    def rollback_to_last_good_slot(self) -> None: ...
```

请根据 Python 实际情况实现为 `abc.ABC` 或 `typing.Protocol`。

## 必须实现的 Backend

### FileSystemSlotBackend

默认启用。

使用目录模拟分区：

```text
client/device_runtime/
  state.json
  bootloader_env.json
  partitions/
    A/
    B/
  downloads/
  logs/
```

行为：

- A/B slot 是两个目录。
- 写入固件就是把下载解压后的 dummy 文件复制到目标 slot 目录。
- slot version 通过 VERSION 文件读取。
- state 通过 state.json 保存。
- bootloader 状态通过 bootloader_env.json 保存。

## 预留 Backend

### LoopDeviceSlotBackend

只需要提供安全骨架和文档，不要求完整跑通。

目的：未来用 `virtual_device.img` 和 `/dev/loopX` 模拟真实 block device。但默认不启用，不在 Makefile 中执行。

### BlockDeviceSlotBackend

只需要提供安全骨架和文档，不允许默认操作真实设备。

要求：

- 默认 raise RuntimeError。
- 只有显式 `allow_real_block_device=True` 才允许继续。
- 即使允许，也要检查设备路径。
- 文档中说明真实生产环境要谨慎使用。

## Bootloader 模拟

使用 `bootloader_env.json`。

示例：

```json
{
  "boot_slot": "B",
  "pending_slot": null,
  "last_good_slot": "B",
  "boot_attempts_left": 0
}
```

正常升级前：

```text
boot_slot = B
last_good_slot = B
pending_slot = null
```

写入 A 后：

```text
pending_slot = A
boot_attempts_left = 1
```

模拟 reboot：

```text
boot_slot = A
pending_slot = null
active_slot = A
```

健康检查成功：

```text
last_good_slot = A
boot_attempts_left = 0
A.successful = true
```

健康检查失败：

```text
boot_slot = B
active_slot = B
last_good_slot = B
A.successful = false
ota_state = ROLLBACK_SUCCESS
```

## 推荐模块职责

### Server

- **server/app/main.py**：创建 FastAPI app，注册 routers，注册 dashboard。
- **server/app/api/firmware_routes.py**：latest、manifest、download。
- **server/app/api/device_routes.py**：device 状态查询。
- **server/app/api/event_routes.py**：event 上报、events 查询。
- **server/app/services/firmware_service.py**：扫描 firmware repo、选择最新版本、读取 manifest、创建 download zip。
- **server/app/services/device_service.py**：根据 event 聚合 device 最新状态、存储 JSONL。

### Client

- **client/ota_client/main.py**：CLI 入口。
- **client/ota_client/api_client.py**：调用 Server API。
- **client/ota_client/checksum.py**：MD5/SHA256 计算和校验。
- **client/ota_client/downloader.py**：下载 zip、解压到 downloads 目录。
- **client/ota_client/backends/filesystem_backend.py**：实现 FileSystemSlotBackend。
- **client/ota_client/state_machine.py**：OTA 状态机、正常升级和失败回滚。
- **client/ota_client/reporter.py**：本地日志、Server 事件上报。
- **client/ota_client/bootloader.py**：模拟 reboot、模拟 pending slot、rollback。

## 关键设计原则

- Server 只负责发布，不负责写设备。
- Client 负责设备端更新。
- 状态机不直接依赖文件夹，通过 Backend 实现。
- 校验必须在写 slot 之前。
- 失败不会破坏 last_good_slot。
- 真实磁盘后端默认禁用。
