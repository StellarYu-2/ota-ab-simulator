# OTA State Machine

## Normal Upgrade

```text
IDLE
-> CHECKING_UPDATE
-> DOWNLOADING
-> VERIFYING
-> WRITING_SLOT
-> PENDING_REBOOT
-> BOOTING_NEW_SLOT
-> HEALTH_CHECKING
-> SUCCESS
```

Key effects:

- Firmware zip is downloaded from `/api/v1/firmwares/{version}/download`.
- Zip is extracted to `client/device_runtime/downloads/{version}/`.
- Every manifest file is verified for size, MD5, and SHA256.
- Target slot is marked `bootable=true`, `successful=false`.
- Reboot changes `active_slot` to the target slot.
- Successful health check marks the target slot successful and updates
  `last_good_slot`.

## Checksum Failure

If any file is missing or has wrong size, MD5, or SHA256:

```text
VERIFYING -> FAILED_CHECKSUM
```

The client does not write the target slot, does not change `active_slot`, logs
`CHECKSUM_FAILED`, and exits with a clear failure.

## Health Check Failure

With `--simulate-fail`:

```text
HEALTH_CHECKING
-> BOOT_FAILED
-> ROLLING_BACK
-> ROLLBACK_SUCCESS
```

Final state:

```json
{
  "active_slot": "B",
  "last_good_slot": "B",
  "current_version": "1.0.0",
  "ota_state": "ROLLBACK_SUCCESS",
  "slots": {
    "A": {
      "version": "1.1.0",
      "bootable": true,
      "successful": false,
      "health": "failed"
    },
    "B": {
      "version": "1.0.0",
      "bootable": true,
      "successful": true,
      "health": "ok"
    }
  }
}
```

Rollback updates both `bootloader_env.json` and `state.json`.
