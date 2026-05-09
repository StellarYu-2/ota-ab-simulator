# 问题解决记录

## 问题 1：回滚没有恢复 active_slot

### 症状

使用 `--simulate-fail` 运行升级后，`active_slot` 仍然是 A。

### 根因

回滚更新了 bootloader 状态，但没有更新 `state.json`。

### 修复

在回滚时同时更新 `bootloader_env.json` 和 `state.json`。

### 验证

添加了 `test_failed_health_check_rolls_back_to_B` 测试。

## 问题 2：校验失败仍然允许写入分区

### 症状

当 manifest 中的 SHA256 错误时，状态机仍然继续执行 `WRITING_SLOT`。

### 根因

校验返回了失败结果，但调用方没有停止执行流程。

### 修复

抛出 `ChecksumMismatch` 异常并转换到 `FAILED_CHECKSUM` 状态。

### 验证

添加了 `test_checksum_failure` 测试。

## 问题 3：Client 意外依赖本地 firmware_repo 路径

### 症状

Client 测试在本地通过，但没有证明 HTTP 下载行为。

### 根因

最初的下载器设计太容易被替换为本地文件路径。

### 修复

生产 Client 通过 HTTP API 调用 latest、manifest 和 download 端点。测试仅在 API 边界使用假实现。

### 验证

手动演示路径和 `test_no_update_when_version_is_latest` 测试。

## 问题 4：事件上报失败中断了 OTA 流程

### 症状

如果事件上报时服务端不可用，本地 OTA 流程会崩溃。

### 根因

Reporter 没有将服务端上报错误与本地状态变更隔离。

### 修复

Reporter 先写本地 `ota.log`，将服务端上报失败作为本地警告处理。

### 验证

通过状态机事件假实现覆盖了 Reporter 行为，并可在服务端停止的情况下手动验证。
