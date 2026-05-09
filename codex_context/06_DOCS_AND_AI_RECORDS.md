# 文档与 AI 开发记录

## README 要求

请生成专业 README，不要像课程作业。

README 必须包含：

```text
1. Project Overview
2. Features
3. Architecture
4. A/B Slot Model
5. OTA State Machine
6. Quick Start
7. Normal Upgrade Demo
8. Failed Upgrade and Rollback Demo
9. API Reference
10. Testing
11. AI Assisted Development
12. Productionization Roadmap
13. Safety Notes
14. Limitations
15. Future Work
```

README 开头请表达类似含义：

`ota-ab-simulator` 是一个 C/S 架构的智能硬件 OTA A/B 分区升级模拟器。OTA Server 负责管理固件仓库、升级清单、固件下载、设备事件和仪表盘。OTA Client 模拟设备端 OTA Agent，执行版本检查、固件下载、MD5/SHA256 校验、写入非活跃分区、模拟重启、标记启动成功，以及失败时自动回滚。默认使用安全的 FileSystemSlotBackend，不会写入真实磁盘。

可以使用中文或英文，但请保持专业。

README 必须包含 Mermaid 架构图和 Mermaid 状态机图。

## docs/architecture.md

请详细说明：

- 为什么采用 C/S 架构。
- Server 和 Client 的边界。
- 为什么 Server 不直接写设备分区。
- 为什么 Client 负责 OTA Agent 行为。
- SlotBackend 的意义。
- FileSystemSlotBackend 的实现方式。
- Bootloader Simulator 的实现方式。
- 失败回滚如何保护 last_good_slot。

## docs/api.md

请列出全部 API：

- GET /health
- GET /api/v1/firmwares/latest
- GET /api/v1/firmwares/{version}/manifest
- GET /api/v1/firmwares/{version}/download
- POST /api/v1/devices/{device_id}/events
- GET /api/v1/devices/{device_id}
- GET /api/v1/events
- GET /dashboard

每个 API 给出：请求参数、响应示例、错误情况。

## docs/ota_state_machine.md

请说明：

- 正常升级路径。
- Checksum 失败路径。
- Health check 失败路径。
- Rollback 机制。
- 状态文件变化。

## docs/productionization.md

必须包含以下观点：

本项目默认不写入真实磁盘分区。默认的 FileSystemSlotBackend 设计用于安全模拟、CI、本地演示和教学。

生产环境的 OTA 实现应使用制造或部署时预定义的 A/B 分区布局，正常升级中只写入非活跃分区。

三个阶段：FileSystemSlotBackend、LoopDeviceSlotBackend、BlockDeviceSlotBackend，逐步从安全模拟过渡到真实设备。

## docs/test_report.md

请说明：

- 测试范围。
- 如何运行测试。
- 覆盖的关键路径。
- 未覆盖的生产场景。

## AI 辅助开发记录

必须生成：

- docs/ai/AI_ASSISTED_DEVELOPMENT.md
- docs/ai/prompts.md
- docs/ai/problem_solving_log.md

### AI_ASSISTED_DEVELOPMENT.md

内容应包含：

本项目在 AI 辅助下完成。AI 用于：需求分解、C/S 架构设计、OTA A/B 状态机建模、后端抽象设计、测试用例设计、文档编写、调试和优化。所有 AI 生成的建议均经过开发者的审查、修改和验证，AI 没有替代工程判断力。

### prompts.md

请记录示例 Prompt：

1. 需求分解提示词。
2. 架构设计提示词。
3. 状态机提示词。
4. 校验实现提示词。
5. 回滚调试提示词。

### problem_solving_log.md

请记录至少 4 个问题及其症状、根因、修复和验证方法。

## recordings/README.md

请生成录屏说明，推荐三个演示录屏：

1. terminal-success-demo.mp4 — 正常升级流程。
2. terminal-rollback-demo.mp4 — 失败回滚流程。
3. web-dashboard-demo.mp4 — Dashboard 事件展示。
