# 主提示词：ota-ab-simulator

你是一名资深后端工程师、嵌入式 Linux OTA 工程师和开源项目维护者。

请从零实现一个完整项目：`ota-ab-simulator`。

这是一个用于模拟智能硬件 OTA A/B 分区升级流程的 C/S 架构系统。

请阅读并遵守以下上下文文件：

- `01_PRODUCT_REQUIREMENTS.md`
- `02_ARCHITECTURE_DESIGN.md`
- `03_API_AND_DATA_CONTRACT.md`
- `04_CLIENT_STATE_MACHINE.md`
- `05_TEST_AND_ACCEPTANCE.md`
- `06_DOCS_AND_AI_RECORDS.md`

你的任务是直接生成可运行代码、测试、文档和脚本。

## 项目核心目标

实现一个专业级 OTA A/B 分区升级模拟系统。

系统必须分为：

1. OTA Server
   - 管理本地 dummy 固件仓库。
   - 提供最新版本查询接口。
   - 提供 manifest 查询接口。
   - 提供 firmware 下载接口。
   - 接收设备端事件上报。
   - 提供简易 Web Dashboard。

2. OTA Client
   - 模拟设备端 OTA Agent。
   - 提供 CLI。
   - 检查当前版本。
   - 从 Server 下载新固件。
   - 校验 MD5 和 SHA256。
   - 写入 inactive slot（即 A 分区）。
   - 模拟 reboot 切换到 A。
   - 模拟健康检查。
   - 支持升级失败时自动回滚到 B。

## 技术栈

请使用 Python 实现。

优先使用：

- FastAPI
- Uvicorn
- Pydantic
- Typer
- requests
- rich
- Jinja2
- pytest
- JSON / JSONL 文件存储

不要引入复杂数据库。

## 安全要求

默认绝对不要操作真实磁盘。

默认只实现并启用：

```text
FileSystemSlotBackend
```

可以提供以下后端的接口骨架或文档说明，但不要默认执行真实磁盘写入：

```text
LoopDeviceSlotBackend
BlockDeviceSlotBackend
```

如果存在真实 block device 相关代码，必须默认禁用，并要求显式参数：

```text
--allow-real-block-device
```

不要生成任何默认会执行 dd、parted、mkfs、mount /dev/sdX、mount /dev/mmcblkX 的危险命令。

可以提供 `scripts/create_virtual_disk.sh` 作为设计参考，但脚本中必须有明显警告，并且默认不在 Makefile 中执行。

## 实现优先级

请按以下顺序实现：

1. 项目骨架。
2. pyproject.toml。
3. Makefile。
4. Server API。
5. 固件仓库初始化脚本。
6. manifest 生成脚本。
7. Client CLI。
8. 下载与 MD5/SHA256 校验。
9. FileSystemSlotBackend。
10. OTA 状态机。
11. 正常升级流程。
12. `--simulate-fail` 失败回滚流程。
13. 事件上报和本地日志。
14. Web Dashboard。
15. pytest 测试。
16. README 和 docs。
17. AI 辅助开发记录。

## 最终项目目录

请生成如下项目结构：

```text
ota-ab-simulator/
  README.md
  Makefile
  pyproject.toml
  .gitignore
  .env.example

  server/
    __init__.py
    app/
      __init__.py
      main.py
      api/
        __init__.py
        firmware_routes.py
        device_routes.py
        event_routes.py
      core/
        __init__.py
        config.py
        logging.py
      services/
        __init__.py
        firmware_service.py
        manifest_service.py
        device_service.py
      models/
        __init__.py
        firmware.py
        device.py
        event.py
      templates/
        dashboard.html
    firmware_repo/
    data/

  client/
    __init__.py
    ota_client/
      __init__.py
      main.py
      api_client.py
      checksum.py
      downloader.py
      state_machine.py
      reporter.py
      models.py
      bootloader.py
      backends/
        __init__.py
        base.py
        filesystem_backend.py
        loop_device_backend.py
        block_device_backend.py
    device_runtime/
      state.json
      bootloader_env.json
      partitions/
        A/
        B/
      downloads/
      logs/

  scripts/
    init_demo_data.py
    generate_manifest.py
    reset_device.py
    demo_success.sh
    demo_fail_rollback.sh
    create_virtual_disk.sh

  tests/
    test_checksum.py
    test_slot_backend.py
    test_state_machine_success.py
    test_state_machine_rollback.py
    test_server_api.py

  docs/
    architecture.md
    api.md
    ota_state_machine.md
    productionization.md
    test_report.md
    ai/
      AI_ASSISTED_DEVELOPMENT.md
      prompts.md
      problem_solving_log.md

  recordings/
    README.md
```

## 命令要求

项目完成后，以下命令应可运行：

```bash
make init
make server
```

另一个终端可以运行：

```bash
ota-client status
ota-client check-update --server http://localhost:8000
ota-client upgrade --server http://localhost:8000 --target-slot A
ota-client status
```

失败回滚：

```bash
make reset
ota-client upgrade --server http://localhost:8000 --target-slot A --simulate-fail
ota-client status
```

测试：

```bash
make test
```

Web Dashboard：

```text
http://localhost:8000/dashboard
```

如果命令行入口 ota-client 在未安装项目时不可用，请在 README 中同时提供兼容命令：

```bash
python -m client.ota_client.main status
python -m client.ota_client.main check-update --server http://localhost:8000
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A
python -m client.ota_client.main upgrade --server http://localhost:8000 --target-slot A --simulate-fail
```

## 质量要求

代码必须：

- 模块化。
- 可测试。
- 有清晰错误处理。
- 不要把所有逻辑写进一个文件。
- 状态变化必须真实落盘到 JSON。
- 失败回滚不能只打印日志，必须真的恢复 state。
- Client 必须通过 HTTP 访问 Server，不能直接读取 Server 本地固件目录。
- 校验失败后不能写入 slot。
- Server 事件必须写入 JSONL。
- Dashboard 必须能展示最近事件。

请直接实现完整项目，不要只给伪代码。
