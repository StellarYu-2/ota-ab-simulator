# ota-ab-simulator

## 项目概述

`ota-ab-simulator` 是一个 C/S 架构的智能硬件 OTA A/B 分区升级模拟器。

OTA Server 负责管理固件仓库、升级清单、固件下载、设备事件和仪表盘。OTA Client 模拟设备端 OTA Agent，执行版本检查、固件下载、MD5/SHA256 校验、写入非活跃分区、模拟重启、标记启动成功，以及失败时自动回滚。

默认使用安全的 `FileSystemSlotBackend`，不会写入真实磁盘。

## 功能特性

- FastAPI OTA Server，提供 `/api/v1` 固件、事件和设备 API。
- Typer CLI 客户端，支持 `status`、`check-update`、`upgrade`、`logs` 命令。
- Dummy 固件仓库，包含版本目录和自动生成的 manifest。
- HTTP 固件 Zip 下载。
- 逐文件的 size、MD5、SHA256 三重校验。
- 文件系统级别的 A/B 分区模拟。
- Bootloader 环境模拟。
- 正常升级和健康检查失败回滚两种流程。
- JSONL 格式服务端事件存储和本地 `ota.log`。
- Jinja2 仪表盘展示最近设备事件。
- pytest 覆盖校验、分区写入、升级成功、回滚、无更新和事件上报。

## 架构

```mermaid
flowchart LR
  CLI[OTA Client CLI] --> Agent[OTA State Machine]
  Agent --> API[HTTP API Client]
  API --> Server[FastAPI OTA Server]
  Server --> Repo[Firmware Repo]
  Server --> Events[events.jsonl]
  Server --> Dashboard[Dashboard]
  Agent --> Backend[SlotBackend]
  Backend --> Slots[A/B Slot Directories]
  Agent --> Boot[bootloader_env.json]
  Agent --> State[state.json]
  Agent --> Log[logs/ota.log]
```

Server 只负责发布固件和记录事件，不写设备分区。Client 拥有全部 OTA Agent 行为，因为分区切换、bootloader 状态和回滚是设备端的职责。

`/console` 是浏览器控制台外壳。它调用 `/api/v1/simulator/*`，这些 simulator 端点内部复用 `APIClient + OTAStateMachine`，通过 HTTP 访问 latest、manifest 和 download API，不会直接读取 `server/firmware_repo` 来完成升级流程。

## A/B 分区模型

设备初始状态：

```text
device_id       = demo-device-001
device_type     = smart-camera-v1
active_slot     = B
last_good_slot  = B
current_version = 1.0.0
slot A          = 空 / 不可启动 / 未成功
slot B          = version 1.0.0 / 可启动 / 升级成功 / 健康正常
```

`FileSystemSlotBackend` 将分区映射到：

```text
client/device_runtime/partitions/A
client/device_runtime/partitions/B
```

写入固件时将解压后的更新包复制到目标分区目录，分区版本通过 `VERSION` 文件读取。

## OTA 状态机

```mermaid
stateDiagram-v2
  [*] --> IDLE
  IDLE --> CHECKING_UPDATE
  CHECKING_UPDATE --> DOWNLOADING
  DOWNLOADING --> VERIFYING
  VERIFYING --> WRITING_SLOT
  VERIFYING --> FAILED_CHECKSUM
  WRITING_SLOT --> PENDING_REBOOT
  WRITING_SLOT --> WRITE_FAILED
  PENDING_REBOOT --> BOOTING_NEW_SLOT
  BOOTING_NEW_SLOT --> HEALTH_CHECKING
  HEALTH_CHECKING --> SUCCESS
  HEALTH_CHECKING --> BOOT_FAILED
  BOOT_FAILED --> ROLLING_BACK
  ROLLING_BACK --> ROLLBACK_SUCCESS
```

失败回滚是真实的持久化操作：`state.json` 和 `bootloader_env.json` 都会被恢复到上一个 last good slot。

## 快速开始

推荐使用 conda 环境：

```bash
conda env create -f environment.yml
conda activate ota
```

手动安装：

```bash
conda create -n ota python=3.11 -y
conda activate ota
python -m pip install -e ".[dev]"
```

必要运行时依赖：`fastapi`、`uvicorn`、`pydantic`、`typer`、`requests`、`rich`、`jinja2`。测试依赖：`pytest`、`httpx`。

初始化演示数据并重置设备：

```bash
make init
```

Windows 上如果没有 `make`，使用等效命令：

```bash
python scripts/init_demo_data.py
```

启动服务器：

```bash
make server
```

等效命令：

```bash
python -m uvicorn server.app.main:app --host 127.0.0.1 --port 8000 --reload
```

交互控制台：

```text
http://localhost:8000/console
```

仪表盘：

```text
http://localhost:8000/dashboard
```

## 云端一键演示

项目已包含 Render 和 Railway 部署配置。推送到 GitHub 后，可以让平台直接运行：

```bash
pip install -r requirements.txt
python scripts/start_web.py
```

部署完成后，把公网地址发给别人即可：

```text
https://你的服务名.onrender.com/console
https://你的服务名.up.railway.app/console
```

详细步骤见 [docs/deployment.md](docs/deployment.md)。

## 正常升级演示

```bash
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main status
```

最终状态预期：

```text
Active Slot: A
Current Version: 1.1.0
Last Good Slot: A
OTA State: SUCCESS
```

如果安装了 console script，也可以用：

```bash
ota-client status
ota-client check-update --server http://localhost:8000
ota-client upgrade --server http://localhost:8000 --target-slot A
```

## 失败升级和回滚演示

```bash
make reset
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
python -m client.ota_client.main status
```

CLI 会输出：

```text
[ROLLBACK] Slot A boot failed. Rolling back to slot B version 1.0.0.
```

最终状态预期：

```text
Active Slot: B
Current Version: 1.0.0
Last Good Slot: B
OTA State: ROLLBACK_SUCCESS
```

## API 参考

- `GET /health`
- `GET /api/v1/firmwares/latest?device_type=smart-camera-v1&current_version=1.0.0`
- `GET /api/v1/firmwares/{version}/manifest`
- `GET /api/v1/firmwares/{version}/download`
- `POST /api/v1/devices/{device_id}/events`
- `GET /api/v1/devices/{device_id}`
- `GET /api/v1/events?limit=50`
- `GET /dashboard`

详见 [docs/api.md](docs/api.md) 的请求和响应示例。

## 测试

```bash
make test
make lint
```

Windows 上等效命令：

```bash
python -m pytest
python -m compileall server client scripts tests
```

`make lint` 执行 Python 字节码编译，即使没有安装额外的 lint 工具也能发挥作用。

## AI 辅助开发

本项目在 AI 辅助下完成，涵盖需求分解、架构设计、状态机建模、后端抽象、测试设计、文档编写和调试。详见 [docs/ai/AI_ASSISTED_DEVELOPMENT.md](docs/ai/AI_ASSISTED_DEVELOPMENT.md)。

## 生产化路线图

本项目默认不写入真实磁盘分区。生产环境的 OTA 应使用制造或部署时预定义的 A/B 分区布局，正常升级中只写入非活跃分区。

阶段：

- 文件系统模拟：用于开发、演示、CI 和教学。
- Loop 设备模拟：用于高级 Linux 演示，默认禁用。
- 真实块设备集成：仅在经过评审的生产分支中使用。

详见 [docs/productionization.md](docs/productionization.md)。

## 安全说明

默认后端只在 `client/device_runtime` 下写入。Loop 设备和块设备后端均为禁用的安全骨架。Makefile 不会执行 `dd`、`parted`、`mkfs`、`mount` 或真实的块设备操作。

## 局限性

- 固件为 dummy 内容，不是经过签名的生产制品。
- 下载使用简单 HTTP 请求，不支持断点续传。
- Bootloader 行为通过 JSON 模拟。
- 仪表盘设计简洁，服务端渲染。

## 未来工作

- 签名清单和固件包。
- TLS 和设备认证。
- 断点续传和重试策略。
- 批量设备升级控制。
- 可选的 loop 设备演示后端（需显式开启）。
