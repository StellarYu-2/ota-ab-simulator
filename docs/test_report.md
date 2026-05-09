# Test Report

Run:

```bash
make test
```

Coverage:

- `test_checksum_success`
- `test_checksum_failure`
- `test_write_to_inactive_slot`
- `test_successful_upgrade_switches_B_to_A`
- `test_failed_health_check_rolls_back_to_B`
- `test_no_update_when_version_is_latest`
- `test_event_report_payload`

The tests use `tmp_path` for runtime, firmware, and server data so they do not
pollute `client/device_runtime`.

Production scenarios not covered:

- Power loss during write or boot.
- Real bootloader integration.
- Signed firmware verification.
- Resumable downloads.
- Real block devices.
