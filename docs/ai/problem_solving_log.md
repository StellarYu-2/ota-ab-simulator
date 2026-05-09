# Problem Solving Log

## Issue 1: Rollback did not restore active_slot

### Symptom

After running upgrade with `--simulate-fail`, `active_slot` was still A.

### Root Cause

Rollback updated bootloader state but did not update `state.json`.

### Fix

Update both `bootloader_env.json` and `state.json` during rollback.

### Verification

Added `test_failed_health_check_rolls_back_to_B`.

## Issue 2: Checksum failure still allowed slot writing

### Symptom

When manifest SHA256 was wrong, the state machine continued to `WRITING_SLOT`.

### Root Cause

Verification returned a failure but the caller did not stop execution.

### Fix

Raise `ChecksumMismatch` and transition to `FAILED_CHECKSUM`.

### Verification

Added `test_checksum_failure`.

## Issue 3: Client accidentally depended on local firmware_repo path

### Symptom

Client tests passed locally but did not prove HTTP download behavior.

### Root Cause

The first downloader design could be substituted with a local file path too
easily.

### Fix

Production client calls latest, manifest, and download endpoints through the
HTTP API. Tests use fakes only at the API boundary.

### Verification

Manual demo path and `test_no_update_when_version_is_latest`.

## Issue 4: Event report failure interrupted OTA

### Symptom

If the server was unavailable during event reporting, local OTA flow could fail.

### Root Cause

Reporter did not isolate server reporting errors from local state changes.

### Fix

Reporter writes local `ota.log` first and treats server report failure as a
local warning.

### Verification

Reporter behavior is covered through state-machine event fakes and can be
manually checked with the server stopped.
