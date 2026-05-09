# Architecture

## Why C/S

OTA is naturally split between a publishing system and a device-side agent. The
server knows what firmware exists and records device events. The client knows
the current boot slot, local health, bootloader state, and rollback policy.

This boundary keeps the simulator close to a real OTA architecture:

- Server publishes firmware, manifests, downloads, events, and dashboard.
- Client performs version checks, downloads, verification, slot writes, reboot,
  health check, commit, and rollback.

The server never writes device partitions because real devices are not directly
mounted by OTA publishing infrastructure. Slot writes are a local device-agent
responsibility.

## Module Responsibilities

Server:

- `server/app/main.py`: create FastAPI app, register routers and dashboard.
- `server/app/api/firmware_routes.py`: latest, manifest, download, summaries.
- `server/app/api/device_routes.py`: latest device status.
- `server/app/api/event_routes.py`: event ingest and recent events.
- `server/app/services/firmware_service.py`: scan repo, compare versions, zip downloads.
- `server/app/services/manifest_service.py`: generate manifests.
- `server/app/services/device_service.py`: aggregate latest device state.

Client:

- `client/ota_client/main.py`: CLI.
- `client/ota_client/api_client.py`: server HTTP API.
- `client/ota_client/checksum.py`: MD5/SHA256/size verification.
- `client/ota_client/downloader.py`: zip download and extraction.
- `client/ota_client/backends/filesystem_backend.py`: safe slot simulation.
- `client/ota_client/state_machine.py`: OTA flow.
- `client/ota_client/reporter.py`: local log and server events.
- `client/ota_client/bootloader.py`: simulated bootloader env.

## Diagram

```mermaid
flowchart LR
  Server[OTA Server] --> Repo[server/firmware_repo]
  Server --> Events[server/data/events.jsonl]
  Server --> UI[Dashboard]
  Client[OTA Client] --> Server
  Client --> State[state.json]
  Client --> Boot[bootloader_env.json]
  Client --> Backend[SlotBackend]
  Backend --> A[partition A]
  Backend --> B[partition B]
```

## SlotBackend

The state machine depends on `SlotBackend`, not hard-coded partition folders.
The default `FileSystemSlotBackend` maps A and B to directories under
`client/device_runtime/partitions`. It copies extracted firmware files into the
target slot, reads the `VERSION` file, marks bootable/successful state, and can
restore `active_slot` to `last_good_slot`.

`LoopDeviceSlotBackend` and `BlockDeviceSlotBackend` are disabled safety
skeletons. They document the extension point without making destructive block
device writes possible by default.

## Bootloader Simulator

`bootloader_env.json` tracks:

```json
{
  "boot_slot": "B",
  "pending_slot": null,
  "last_good_slot": "B",
  "boot_attempts_left": 0
}
```

On success, the bootloader commits the target slot as `last_good_slot`. On
failure, rollback restores `boot_slot` to `last_good_slot`, while the backend
restores `state.json` to the same slot. This protects the last known good boot.
