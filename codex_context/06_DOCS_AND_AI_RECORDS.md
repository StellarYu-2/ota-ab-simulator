# Documentation and AI Records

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
README 项目简介建议

README 开头请表达类似含义：

`ota-ab-simulator` is a C/S architecture simulator for smart device OTA A/B partition upgrades.

The OTA Server manages firmware repository, manifests, downloads, device events and dashboard.
The OTA Client simulates a device-side OTA agent that checks versions, downloads firmware, verifies MD5/SHA256, writes the inactive slot, simulates reboot, marks successful boot, and rolls back automatically on failure.

The default backend is a safe FileSystemSlotBackend. It does not write real disks.

可以使用中文或英文，但请保持专业。建议 README 用英文为主，补充中文说明也可以。

Mermaid 架构图

README 必须包含：

Mermaid 状态机图

README 必须包含：

docs/architecture.md

请详细说明：

为什么采用 C/S 架构。
Server 和 Client 的边界。
为什么 Server 不直接写设备分区。
为什么 Client 负责 OTA Agent 行为。
SlotBackend 的意义。
FileSystemSlotBackend 的实现方式。
Bootloader Simulator 的实现方式。
失败回滚如何保护 last_good_slot。
docs/api.md

请列出全部 API：

GET /health
GET /api/v1/firmwares/latest
GET /api/v1/firmwares/{version}/manifest
GET /api/v1/firmwares/{version}/download
POST /api/v1/devices/{device_id}/events
GET /api/v1/devices/{device_id}
GET /api/v1/events
GET /dashboard

每个 API 给出：

请求参数。
响应示例。
错误情况。
docs/ota_state_machine.md

请说明：

正常升级路径。
Checksum 失败路径。
Health check 失败路径。
Rollback 机制。
状态文件变化。
docs/productionization.md

必须包含以下观点：

# Productionization Roadmap

This project does not write real disk partitions by default.

The default FileSystemSlotBackend is designed for safe simulation, CI, local demo and teaching.

A production OTA implementation should normally use a pre-defined A/B partition layout created during manufacturing or provisioning. OTA should write only the inactive slot and should not repartition the device during normal updates.

## Phase 1: FileSystemSlotBackend

- Safe folder simulation.
- No root permission required.
- Suitable for development, demo and tests.

## Phase 2: LoopDeviceSlotBackend

- Use virtual disk image.
- Use loop device to simulate real block partitions.
- Suitable for advanced Linux demo.
- Not enabled by default.

## Phase 3: BlockDeviceSlotBackend

- Use real devices such as /dev/mmcblk0pX, /dev/sdX, MTD/UBI.
- Requires bootloader integration such as U-Boot, GRUB, EFI or vendor boot control.
- Requires root permission.
- Disabled by default to avoid destructive writes.
docs/test_report.md

请说明：

测试范围。
如何运行测试。
覆盖的关键路径。
未覆盖的生产场景。
AI 辅助开发记录

必须生成：

docs/ai/AI_ASSISTED_DEVELOPMENT.md
docs/ai/prompts.md
docs/ai/problem_solving_log.md
AI_ASSISTED_DEVELOPMENT.md

内容应包含：

# AI Assisted Development

This project was developed with AI assistance.

AI was used for:

1. Requirement decomposition.
2. C/S architecture design.
3. OTA A/B state machine modeling.
4. Backend abstraction design.
5. Test case design.
6. Documentation drafting.
7. Debugging and refinement.

All AI-generated suggestions were reviewed, modified and validated by the developer.
AI did not replace engineering judgment.
prompts.md

请记录示例 Prompt：

# AI Prompts

## Prompt 1: Requirement Decomposition

I need to build a C/S OTA A/B partition upgrade simulator for smart hardware.
It must check version, download dummy firmware, verify MD5/SHA256, write inactive slot A, simulate reboot and rollback to B on failure.
Please decompose the requirements and propose a professional architecture.

## Prompt 2: Architecture Design

Design a Python FastAPI + CLI architecture for an OTA A/B simulator.
The server manages firmware, manifests and events.
The client simulates a device OTA agent.
Please include SlotBackend abstraction for FileSystem, LoopDevice and BlockDevice backends.

## Prompt 3: State Machine

Design an OTA state machine with states:
IDLE, CHECKING_UPDATE, DOWNLOADING, VERIFYING, WRITING_SLOT, PENDING_REBOOT, BOOTING_NEW_SLOT, HEALTH_CHECKING, SUCCESS, BOOT_FAILED, ROLLING_BACK, ROLLBACK_SUCCESS.

## Prompt 4: Checksum Verification

Implement MD5 and SHA256 verification for downloaded firmware files based on manifest metadata.

## Prompt 5: Rollback Debugging

The simulated upgrade writes slot A and switches active_slot to A, but after health check failure the state does not roll back to B.
Please identify the root cause and propose a fix.
problem_solving_log.md

请记录至少 4 个问题：

# Problem Solving Log

## Issue 1: Rollback did not restore active_slot

### Symptom
After running upgrade with --simulate-fail, active_slot was still A.

### Root Cause
rollback_to_last_good_slot updated bootloader_env.json but did not update state.json.

### Fix
Update both bootloader_env.json and state.json during rollback.

### Verification
Added test_failed_health_check_rolls_back_to_B.

## Issue 2: Checksum failure still allowed slot writing

### Symptom
When manifest SHA256 was wrong, state machine continued to WRITING_SLOT.

### Root Cause
verify_downloaded_firmware returned False but caller did not stop execution.

### Fix
Raise ChecksumVerificationError and transition to FAILED_CHECKSUM.

### Verification
Added test_checksum_failure.

## Issue 3: Client accidentally depended on local firmware_repo path

### Symptom
Client test passed locally but did not use HTTP download.

### Root Cause
Downloader read server/firmware_repo directly.

### Fix
Client now calls GET /manifest and GET /download only.

### Verification
Manual demo and test_no_update_when_version_is_latest.

## Issue 4: Event report failure interrupted OTA

### Symptom
If Server was unavailable during event report, local OTA flow crashed.

### Root Cause
Reporter did not handle requests exceptions.

### Fix
Reporter writes local logs first and treats Server report failure as warning.

### Verification
Manual test with Server stopped after download.
recordings/README.md

请生成：

# Recordings

This directory is reserved for demo recordings.

Recommended recordings:

1. `terminal-success-demo.mp4`
   - Start server.
   - Show status B / 1.0.0.
   - Check update.
   - Upgrade to A / 1.1.0.
   - Show final status.

2. `terminal-rollback-demo.mp4`
   - Reset device.
   - Show status B / 1.0.0.
   - Run upgrade with --simulate-fail.
   - Show rollback to B / 1.0.0.

3. `web-dashboard-demo.mp4`
   - Open http://localhost:8000/dashboard.
   - Show events for SUCCESS and ROLLBACK_SUCCESS.