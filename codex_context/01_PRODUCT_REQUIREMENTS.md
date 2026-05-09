# 产品需求

## 项目名称

`ota-ab-simulator`

## 项目背景

智能硬件经常需要 OTA 升级。为了避免升级失败导致设备无法启动，常见方案是 A/B 分区升级：

- 当前系统运行在一个 slot。
- 新版本写入另一个 inactive slot。
- 重启后尝试从新 slot 启动。
- 如果健康检查成功，则新 slot 成为 last good slot。
- 如果健康检查失败，则自动回滚到旧 slot。

本项目不操作真实磁盘，使用文件夹模拟 A/B 分区，同时通过 SlotBackend 抽象预留真实 block device 的扩展路径。

## 必须满足的任务要求

项目必须实现：

1. 检查当前版本号。
2. 下载"新固件"。
   - 新固件本质是 Server 本地文件夹中的 dummy 文件。
   - Client 必须通过 HTTP 从 Server 下载，不能直接读 Server 文件夹。
3. 校验 MD5 和 SHA256。
4. 模拟写入 A 分区并重启切换。
5. 模拟升级失败时自动回滚到 B 分区。
6. 明确使用 AI 辅助开发。
7. 整体设计为 C/S 结构。
8. 提供代码、录屏脚本、AI Prompt 与问题解决记录。

## 项目范围

### 范围内

- FastAPI Server。
- CLI Client。
- 本地 dummy firmware repo。
- Manifest。
- MD5/SHA256 校验。
- A/B slot 状态模拟。
- Bootloader 环境模拟。
- Reboot 模拟。
- Health check 模拟。
- 自动 rollback。
- Server Dashboard。
- JSONL 事件日志。
- pytest。
- README。
- AI 使用记录。

### 范围外

- 真实设备刷写。
- 真实 U-Boot 环境变量修改。
- 真实 GRUB/EFI 配置修改。
- 默认写 `/dev/sdX`、`/dev/mmcblkX` 或 MTD/UBI 分区。
- 真实远程设备管理系统。
- 复杂前端框架。

## 推荐技术栈

- Python 3.11+
- FastAPI
- Uvicorn
- Pydantic
- Typer
- requests
- rich
- Jinja2
- pytest
- JSON / JSONL

## 初始状态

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

Server 中存在版本：

```text
1.0.0
1.1.0
```

其中 1.1.0 是新固件。

## 正常升级预期

执行：

```bash
ota-client upgrade --server http://localhost:8000 --target-slot A
```

流程：

1. Client 读取本地状态。
2. Client 调用 Server 查询最新固件。
3. Server 返回 1.1.0。
4. Client 下载 1.1.0。
5. Client 校验 MD5/SHA256。
6. Client 写入 A 分区。
7. Client 设置 A bootable=true, successful=false。
8. Client 模拟 reboot。
9. active_slot 从 B 切换为 A。
10. 健康检查成功。
11. A 标记 successful=true。
12. last_good_slot=A。
13. current_version=1.1.0。
14. 上报 SUCCESS 事件。

最终状态：

```text
active_slot     = A
last_good_slot  = A
current_version = 1.1.0
slot A          = version 1.1.0 / 可启动 / 升级成功 / 健康正常
slot B          = version 1.0.0 / 可启动 / 升级成功 / 健康正常
ota_state       = SUCCESS
```

## 失败回滚预期

执行：

```bash
ota-client upgrade --server http://localhost:8000 --target-slot A --simulate-fail
```

流程：

1. Client 下载固件。
2. Client 校验固件。
3. Client 写入 A。
4. Client 设置 A bootable=true, successful=false。
5. Client 模拟 reboot 到 A。
6. 健康检查失败。
7. Bootloader Simulator 自动回滚到 last_good_slot（即 B）。
8. active_slot 恢复为 B。
9. current_version 恢复为 1.0.0。
10. A.successful=false。
11. B.successful=true。
12. 上报 ROLLBACK_SUCCESS 事件。

最终状态：

```text
active_slot     = B
last_good_slot  = B
current_version = 1.0.0
slot A          = version 1.1.0 / 可启动 / 未成功 / 健康异常
slot B          = version 1.0.0 / 可启动 / 升级成功 / 健康正常
ota_state       = ROLLBACK_SUCCESS
```

CLI 必须输出类似：

```text
[ROLLBACK] Slot A boot failed. Rolling back to slot B version 1.0.0.
```

## 重要约束

- 不能把升级失败只做成打印日志。
- 失败后必须真的修改 state.json 和 bootloader_env.json。
- 校验失败时不能写入 A。
- Server 事件上报失败不能破坏 Client 本地 OTA 流程，但要记录本地 warning。
- Client 必须有本地日志文件。
- Server 必须有 JSONL 事件日志。
