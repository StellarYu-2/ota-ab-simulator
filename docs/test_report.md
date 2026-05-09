# 测试报告

运行：

```bash
make test
```

测试覆盖：

- `test_checksum_success` — 校验成功
- `test_checksum_failure` — 校验失败
- `test_write_to_inactive_slot` — 写入非活跃分区
- `test_successful_upgrade_switches_B_to_A` — 正常升级从 B 切换到 A
- `test_failed_health_check_rolls_back_to_B` — 健康检查失败回滚到 B
- `test_no_update_when_version_is_latest` — 当前版本已最新时无更新
- `test_event_report_payload` — 事件上报数据结构

测试使用 `tmp_path` 创建运行时、固件和服务端数据临时目录，不会污染 `client/device_runtime`。

未覆盖的生产场景：

- 写入或启动过程中的断电。
- 真实 bootloader 集成。
- 签名固件验证。
- 断点续传。
- 真实块设备。
