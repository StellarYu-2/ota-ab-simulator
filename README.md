# ota-ab-simulator

`ota-ab-simulator` 是一个 C/S 架构的智能硬件 OTA A/B 分区升级模拟器。项目提供 FastAPI 服务端、Typer CLI 客户端和简易 Web 控制台，用 dummy 固件文件模拟真实设备的版本检查、固件下载、MD5/SHA256 校验、A/B 分区写入、重启切换和失败自动回滚。

本项目仅用于模拟分区实现，默认只写入项目目录下的模拟分区文件夹，不会写真实磁盘分区。

## 功能概览

- 设备连接状态展示：Web 控制台可显示是否连接到模拟设备。
- 版本检查：读取当前版本并向服务端查询最新固件。
- 固件下载：客户端通过 HTTP 从服务端下载 dummy 固件 zip。
- 完整校验：校验每个固件文件的 size、MD5 和 SHA256。
- A/B 分区升级：写入非活跃分区，模拟重启并切换 active slot。
- 自动回滚：升级失败时恢复到上一个 last good slot。
- 运维仪表盘：查看设备、固件仓库、最近事件和操作数据。
- 固件导入：Web 仪表盘支持导入/生成 dummy 固件版本。
- CLI + Web 双入口：既可用命令行演示，也可用浏览器演示。
- 云部署：已支持 Render 和 Railway，方便分享公网演示链接。

## 架构说明

```mermaid
flowchart LR
  Web[Web Console] --> SimAPI[/Simulator API/]
  CLI[OTA Client CLI] --> Agent[OTA State Machine]
  SimAPI --> Agent
  Agent --> HTTP[HTTP API Client]
  HTTP --> Server[FastAPI OTA Server]
  Server --> Repo[Firmware Repo]
  Server --> Events[events.jsonl]
  Server --> Dashboard[Dashboard]
  Agent --> Runtime[Device Runtime]
  Runtime --> Slots[A/B Slot Directories]
  Runtime --> Boot[bootloader_env.json]
  Runtime --> State[state.json]
```

服务端只负责固件发布、manifest、下载接口、设备事件和仪表盘。客户端负责 OTA Agent 行为，包括下载、校验、写分区、切换 slot 和回滚。

`/console` 是浏览器控制台外壳。它调用 `/api/v1/simulator/*`，这些端点内部复用 `APIClient + OTAStateMachine`，仍然通过 HTTP 访问 latest、manifest 和 download API，不直接绕过 C/S 下载链路。

## 目录结构

```text
client/                  OTA 客户端、状态机、分区后端和模拟设备运行目录
server/                  FastAPI 服务端、API 路由、服务层和页面模板
scripts/                 初始化、重置、manifest 生成和云端启动脚本
tests/                   pytest 自动化测试
docs/                    架构、API、部署、AI 辅助开发和生产化说明
recordings/              录屏说明和演示材料占位
codex_context/           需求、设计和验收上下文，给ai提供的prompt
```

根目录中的部署/环境文件用途如下：

```text
pyproject.toml           Python 项目配置和依赖声明
environment.yml          conda 本地环境配置
requirements.txt         Render/Railway 等云平台安装入口
render.yaml              Render Blueprint 配置
railway.json             Railway 部署配置
scripts/start_web.py     云端启动入口
.python-version          Python 版本提示
.env.example             环境变量示例
.gitignore               忽略缓存、运行时数据和录屏产物
```

## 本地运行

推荐使用 conda：

```bash
conda env create -f environment.yml
conda activate ota
```

或者手动创建环境：

```bash
conda create -n ota python=3.11 -y
conda activate ota
python -m pip install -e ".[dev]"
```

初始化演示数据：

```bash
python scripts/init_demo_data.py
```

启动服务端：

```bash
python -m uvicorn server.app.main:app --host 127.0.0.1 --port 8000 --reload
```

打开页面：

```text
http://localhost:8000/console
http://localhost:8000/dashboard
```

### Web 演示路径

推荐录屏/答辩时按这个顺序展示：

1. 打开 `/console`，点击连接设备，确认页面显示已连接。
2. 点击检查版本号，展示当前版本和可升级版本。
3. 执行正常升级，展示写入 A 分区、模拟重启、切换 active slot。
4. 重置设备状态。
5. 执行模拟失败升级，展示自动回滚到 B 分区。
6. 打开 `/dashboard`，展示最近事件、设备状态和固件列表。
7. 在 `/dashboard` 导入一个新的 dummy 固件版本，再回到控制台检查更新。

### CLI 演示路径

正常升级：

```bash
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main status
```

失败回滚：

```bash
python scripts/reset_device.py
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
python -m client.ota_client.main status
```

预期回滚结果：

```text
Active Slot: B
Current Version: 1.0.0
Last Good Slot: B
OTA State: ROLLBACK_SUCCESS
```

## 云端部署

项目已包含 Render 和 Railway 配置。推送到 GitHub 后，可以直接部署成公网演示链接。

目前该项目已经部署至https://ota-ab-simulator.onrender.com/
可以随时查看访问

若有需要了解部署步骤可以查看
详细步骤见 [docs/deployment.md](docs/deployment.md)。

## API 摘要

- `GET /health`
- `GET /console`
- `GET /dashboard`
- `GET /api/v1/firmwares`
- `GET /api/v1/firmwares/latest`
- `GET /api/v1/firmwares/{version}/manifest`
- `GET /api/v1/firmwares/{version}/download`
- `POST /api/v1/firmwares/import`
- `POST /api/v1/firmwares/upload`
- `GET /api/v1/devices`
- `GET /api/v1/devices/{device_id}`
- `POST /api/v1/devices/{device_id}/events`
- `GET /api/v1/events`
- `GET /api/v1/simulator/status`
- `POST /api/v1/simulator/connect`
- `POST /api/v1/simulator/check-update`
- `POST /api/v1/simulator/upgrade`
- `POST /api/v1/simulator/reset`

详细接口说明见 [docs/api.md](docs/api.md)。

## 测试

```bash
python -m pytest
python -m compileall server client scripts tests
```

当前测试覆盖：

- checksum 计算和校验
- manifest 生成和下载
- 服务端固件/事件/设备 API
- A/B 分区写入
- 成功升级切换
- 失败升级回滚

## AI 辅助开发说明

本项目明确使用 AI 辅助完成需求拆解、架构设计、状态机建模、后端实现、Web 页面调整、测试补充、部署配置和文档整理。

AI 使用说明见 [docs/ai/AI_ASSISTED_DEVELOPMENT.md](docs/ai/AI_ASSISTED_DEVELOPMENT.md)。
prompt可以参考codex_context文件夹

## 安全和边界

- 固件是 dummy 文件，不是生产固件。
- 默认使用 `FileSystemSlotBackend`，只写入 `client/device_runtime`。
- `LoopDeviceSlotBackend` 和 `BlockDeviceSlotBackend` 是扩展骨架，默认不启用。
- 该项目适合教学、演示和流程验证，不应直接用于生产 OTA。
- 云端免费实例通常不会长期持久化运行时数据；本项目启动时会重新初始化演示数据。

## 效果展示与录屏内容
录屏内容见recording文件夹 