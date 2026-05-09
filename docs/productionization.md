# 生产化路线图

本项目默认不写入真实磁盘分区。

默认的 `FileSystemSlotBackend` 设计用于安全模拟、CI、本地演示和教学。

生产环境的 OTA 实现应使用制造或部署时预定义的 A/B 分区布局。正常升级中只写入非活跃分区，不应该重新分区。

## 第一阶段：FileSystemSlotBackend

- 安全的文件夹模拟。
- 不需要 root 权限。
- 适用于开发、演示和测试。

## 第二阶段：LoopDeviceSlotBackend

- 使用虚拟磁盘镜像。
- 使用 loop 设备模拟真实块分区。
- 适用于高级 Linux 演示。
- 默认不启用。

## 第三阶段：BlockDeviceSlotBackend

- 使用真实设备，如 `/dev/mmcblk0pX`、`/dev/sdX`、MTD 或 UBI。
- 需要 bootloader 集成，如 U-Boot、GRUB、EFI 或厂商启动控制。
- 需要 root 权限。
- 默认禁用，避免破坏性写入。

## 额外生产化需求

- 签名清单和更新包。
- TLS 和设备认证。
- 防降级策略。
- 断点续传。
- 每个状态转换的断电测试。
- 批量升级控制和分阶段部署。
- 指标监控和审计追踪。
