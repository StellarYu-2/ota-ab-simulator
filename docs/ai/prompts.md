# AI 提示词记录

## 提示词 1：需求分解

我需要构建一个 C/S 架构的 OTA A/B 分区升级模拟器，用于智能硬件。它必须能检查版本、下载 dummy 固件、验证 MD5/SHA256、写入非活跃分区 A、模拟重启，以及在失败时回滚到 B。请帮我分解需求并提出专业的架构建议。

## 提示词 2：架构设计

请为 OTA A/B 模拟器设计一个 Python FastAPI + CLI 架构。Server 管理固件、清单和事件。Client 模拟设备 OTA Agent。请包含 SlotBackend 抽象，支持 FileSystem、LoopDevice 和 BlockDevice 三种后端。

## 提示词 3：状态机

请设计一个 OTA 状态机，包含以下状态：IDLE、CHECKING_UPDATE、DOWNLOADING、VERIFYING、WRITING_SLOT、PENDING_REBOOT、BOOTING_NEW_SLOT、HEALTH_CHECKING、SUCCESS、BOOT_FAILED、ROLLING_BACK、ROLLBACK_SUCCESS。

## 提示词 4：校验实现

请基于 manifest 元数据，实现对已下载固件文件的 MD5 和 SHA256 校验。

## 提示词 5：回滚调试

模拟升级写入了 A 分区并将 active_slot 切换到了 A，但健康检查失败后状态没有回滚到 B。请定位根因并提供修复方案。
